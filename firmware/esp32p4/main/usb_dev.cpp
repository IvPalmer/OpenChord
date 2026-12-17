// USB composta da placa (issue #7). Veja usb_dev.h para as tarefas e firmware/usb/usb_desc.h para o
// mapa de interfaces e endpoints.
#include "usb_dev.h"

#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include <atomic>

#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "tinyusb.h"
#include "tinyusb_cdc_acm.h"
#include "tusb.h"
#include "uac.h"
#include "update.h"
#include "usb_desc.h"
#include "usb_midi.h"

using namespace openchord::usb;

static const char* TAG = "usb";

// As opções do áudio vão para o TinyUSB pelo CMakeLists (o tusb_config.h do esp_tinyusb não tem UAC).
static_assert(CFG_TUD_AUDIO == 1 && CFG_TUD_AUDIO_ENABLE_EP_IN == 1 && CFG_TUD_AUDIO_EP_IN_FLOW_CONTROL == 0,
              "UAC2 de entrada, sem o controle de fluxo do TinyUSB (o tamanho do pacote é do UacPacer)");
static_assert(CFG_TUD_AUDIO_FUNC_1_EP_IN_SZ_MAX == kAudioEpSize, "endpoint de áudio de 49 quadros");
static_assert(CFG_TUD_AUDIO_FUNC_1_EP_IN_SW_BUF_SZ >= 2 * kAudioEpSize, "dois pacotes na FIFO do TinyUSB");
static_assert(CFG_TUD_CDC == 1 && CFG_TUD_MIDI == 1, "uma CDC e uma MIDI (sdkconfig.defaults)");

static uint8_t s_config[kLenTotal];
static TaskHandle_t s_task = nullptr;
static std::atomic<bool> s_mounted{false}, s_suspended{false};

static inline uint32_t now_ms() { return (uint32_t)(esp_timer_get_time() / 1000); }

// ------------------------------------------------------------------ estado do barramento
static void on_event(tinyusb_event_t* ev, void*) {
  switch (ev->id) {
    case TINYUSB_EVENT_ATTACHED: s_mounted = true; s_suspended = false; break;
    case TINYUSB_EVENT_DETACHED: s_mounted = false; s_suspended = false; break;
    // Sem pino de VBUS: tirar o cabo aparece como suspend (o barramento parou), e o repouso volta a valer.
    case TINYUSB_EVENT_SUSPENDED: s_suspended = true; break;
    case TINYUSB_EVENT_RESUMED: s_suspended = false; break;
  }
}

bool usb_host_connected() { return s_mounted && !s_suspended; }

// ------------------------------------------------------------------ áudio (UAC2, aparelho → computador)
static UacRing s_ring;
static UacPacer s_pacer;
static std::atomic<bool> s_streaming{false}, s_restart{false};

void usb_audio_push(const float* L, const float* R, int n) {
  if (!s_streaming.load(std::memory_order_relaxed)) return;
  int16_t lr[2 * 48];
  while (n > 0) {
    int k = n < 48 ? n : 48;
    for (int i = 0; i < k; i++) {
      float l = L[i] > 1.f ? 1.f : L[i] < -1.f ? -1.f : L[i];
      float r = R[i] > 1.f ? 1.f : R[i] < -1.f ? -1.f : R[i];
      lr[2 * i] = (int16_t)lrintf(l * 32767.f);
      lr[2 * i + 1] = (int16_t)lrintf(r * 32767.f);
    }
    s_ring.push(lr, k);
    L += k;
    R += k;
    n -= k;
  }
}

// Na interrupção da USB, a cada pacote que saiu: monta o próximo (47, 48 ou 49 quadros).
extern "C" bool tud_audio_tx_done_isr(uint8_t, uint16_t, uint8_t, uint8_t, uint8_t) {
  if (s_restart.exchange(false)) {  // o computador acabou de abrir o stream
    s_ring.drain();
    s_pacer.reset();
  }
  static int16_t pkt[2 * kAudioMaxFrames];  // fora da pilha da interrupção (1,5 KB)
  UacPacket p = s_pacer.next(s_ring.fill());
  int got = s_ring.pop(pkt, p.from_ring);
  for (int i = 2 * got; i < 2 * p.frames; i++) pkt[i] = 0;
  tud_audio_write(pkt, (uint16_t)(p.frames * kAudioFrameBytes));
  return true;
}

extern "C" bool tud_audio_set_itf_cb(uint8_t, tusb_control_request_t const* req) {
  if (tu_u16_low(req->wIndex) == kItfAudioStream && tu_u16_low(req->wValue) != 0) {
    s_restart = true;
    s_streaming = true;
  }
  return true;
}

extern "C" bool tud_audio_set_itf_close_ep_cb(uint8_t, tusb_control_request_t const* req) {
  if (tu_u16_low(req->wIndex) == kItfAudioStream) s_streaming = false;
  return true;
}

// O relógio de 48 kHz: frequência, faixa e "válido". Outro pedido: STALL.
extern "C" bool tud_audio_get_req_entity_cb(uint8_t rhport, tusb_control_request_t const* req) {
  uint8_t buf[16];
  int n = audio_clock_get(tu_u16_high(req->wIndex), tu_u16_high(req->wValue), req->bRequest, buf, sizeof buf);
  if (n < 0) return false;
  return tud_audio_buffer_and_schedule_control_xfer(rhport, req, buf, (uint16_t)n);
}

extern "C" bool tud_audio_set_req_entity_cb(uint8_t, tusb_control_request_t const* req, uint8_t* data) {
  return audio_clock_set(tu_u16_high(req->wIndex), tu_u16_high(req->wValue), data, req->wLength);
}

// ------------------------------------------------------------------ MIDI
namespace {
struct UsbMidiSink final : openchord::MidiSink {
  void midi_write(const uint8_t* bytes, int n) override {
    if (!tud_midi_mounted()) return;
    uint8_t pkt[16][4];
    while (n > 0) {
      int k = midi_pack(bytes, n, pkt, 16);
      if (k == 0) return;
      for (int i = 0; i < k; i++)
        if (!tud_midi_packet_write(pkt[i])) return;  // computador sem ler: descarta, não trava o controle
      // Quantos bytes os k pacotes levaram.
      int used = 0;
      for (int i = 0; i < k; i++) used += openchord::midi_msg_len(pkt[i][1]);
      bytes += used;
      n -= used;
    }
  }
};
UsbMidiSink s_midi;
}  // namespace

openchord::MidiSink& usb_midi_sink() { return s_midi; }

// ------------------------------------------------------------------ logs na CDC
// O vprintf dos logs continua indo para a UART0 (a USB-C da DEV-KIT) e também é copiado para um anel;
// a tarefa usb o manda pela CDC quando há um terminal aberto (DTR) e nenhuma atualização em curso.
// O printf comum (o firmware não usa) fica só na UART.
static vprintf_like_t s_uart_vprintf = nullptr;
static portMUX_TYPE s_log_mux = portMUX_INITIALIZER_UNLOCKED;
static char s_log[4096];
static uint32_t s_log_head = 0, s_log_tail = 0;
static std::atomic<bool> s_log_open{false};

static int log_vprintf(const char* fmt, va_list ap) {
  va_list copy;
  va_copy(copy, ap);
  int r = s_uart_vprintf(fmt, ap);
  if (s_log_open.load(std::memory_order_relaxed)) {
    char line[192];
    int n = vsnprintf(line, sizeof line, fmt, copy);
    if (n > (int)sizeof line - 1) n = (int)sizeof line - 1;
    if (n > 0) {
      portENTER_CRITICAL_SAFE(&s_log_mux);
      if (sizeof s_log - (s_log_head - s_log_tail) >= (uint32_t)n) {  // cheio: a linha se perde
        for (int i = 0; i < n; i++) s_log[(s_log_head + (uint32_t)i) % sizeof s_log] = line[i];
        s_log_head += (uint32_t)n;
      }
      portEXIT_CRITICAL_SAFE(&s_log_mux);
    }
  }
  va_end(copy);
  return r;
}

static int log_take(uint8_t* out, int max) {
  portENTER_CRITICAL(&s_log_mux);
  int n = (int)(s_log_head - s_log_tail);
  if (n > max) n = max;
  for (int i = 0; i < n; i++) out[i] = (uint8_t)s_log[(s_log_tail + (uint32_t)i) % sizeof s_log];
  s_log_tail += (uint32_t)n;
  portEXIT_CRITICAL(&s_log_mux);
  return n;
}

// ------------------------------------------------------------------ atualização
namespace {
// A partição OTA que não está rodando, pelo esp_ota_*. Grava apagando setor a setor
// (OTA_WITH_SEQUENTIAL_WRITES), para não parar tudo com um apagão de 3 MB no BEGIN.
struct EspTarget final : UpdateTarget {
  const esp_partition_t* part = nullptr;
  esp_ota_handle_t handle = 0;
  bool open = false;

  uint32_t slot_size() override {
    const esp_partition_t* p = esp_ota_get_next_update_partition(nullptr);
    return p ? (uint32_t)p->size : 0;
  }
  bool begin(uint32_t) override {
    part = esp_ota_get_next_update_partition(nullptr);
    if (!part) return false;
    // Com a imagem atual ainda pendente (logo depois de uma atualização), o IDF recusa: ESP_ERR_OTA_ROLLBACK_INVALID_STATE.
    esp_err_t e = esp_ota_begin(part, OTA_WITH_SEQUENTIAL_WRITES, &handle);
    if (e != ESP_OK) {
      ESP_LOGE(TAG, "atualização: esp_ota_begin em %s: %s", part->label, esp_err_to_name(e));
      return false;
    }
    open = true;
    ESP_LOGI(TAG, "atualização: gravando em %s", part->label);
    return true;
  }
  bool write(const uint8_t* p, int n) override { return esp_ota_write(handle, p, (size_t)n) == ESP_OK; }
  bool finish() override {
    open = false;
    esp_err_t e = esp_ota_end(handle);  // confere a imagem (cabeçalho, chip, checksum e hash do IDF)
    if (e == ESP_OK) e = esp_ota_set_boot_partition(part);
    if (e != ESP_OK) ESP_LOGE(TAG, "atualização: imagem recusada: %s", esp_err_to_name(e));
    else ESP_LOGI(TAG, "atualização: %s marcada para o próximo boot", part->label);
    return e == ESP_OK;
  }
  void abort() override {
    if (open) esp_ota_abort(handle);
    open = false;
  }
  bool pending_verify() override {
    esp_ota_img_states_t st;
    return esp_ota_get_state_partition(esp_ota_get_running_partition(), &st) == ESP_OK &&
           st == ESP_OTA_IMG_PENDING_VERIFY;
  }
  const char* version() override { return esp_app_get_description()->version; }
};

struct CdcLink final : UpdateLink {
  void send(const uint8_t* p, int n) override {
    for (int tries = 0; n > 0 && tries < 50; tries++) {
      uint32_t k = tud_cdc_write(p, (uint32_t)n);
      p += k;
      n -= (int)k;
      tud_cdc_write_flush();
      if (n > 0) vTaskDelay(1);
    }
  }
};

EspTarget s_target;
CdcLink s_link;
Updater s_update;
}  // namespace

static void on_cdc_rx(int, cdcacm_event_t*) {
  if (s_task) xTaskNotifyGive(s_task);
}

static void usb_task(void*) {
  static uint8_t buf[1024];
  for (;;) {
    ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(10));
    uint32_t n;
    while ((n = tud_cdc_available()) > 0) {
      n = tud_cdc_read(buf, n < sizeof buf ? n : sizeof buf);
      s_update.feed(buf, (int)n, now_ms());
    }
    s_update.tick(now_ms());
    if (s_update.reboot_requested()) {
      tud_cdc_write_flush();
      vTaskDelay(pdMS_TO_TICKS(200));  // a resposta do REBOOT sai antes
      esp_restart();
    }

    bool open = tud_cdc_connected() && !s_update.active();
    s_log_open = open;
    int k;
    while ((k = log_take(buf, open ? (int)tud_cdc_write_available() : (int)sizeof buf)) > 0)
      if (open) tud_cdc_write(buf, (uint32_t)k);
    if (open) tud_cdc_write_flush();

    // MIDI do computador: por enquanto descartado (tocar pelo computador fica para depois).
    uint8_t pkt[4];
    while (tud_midi_packet_read(pkt)) {
    }
  }
}

// ------------------------------------------------------------------ início
void usb_init() {
  int len = build_config(s_config, sizeof s_config);
  if (len != kLenTotal) {
    ESP_LOGE(TAG, "descritor de configuração com %d bytes", len);
    return;
  }
  tinyusb_config_t cfg = {};
  cfg.port = TINYUSB_PORT_FULL_SPEED_0;  // OTG 1.1, PHY interno nos GPIO26/27
  cfg.phy.skip_setup = false;
  cfg.phy.self_powered = false;
  cfg.phy.vbus_monitor_io = -1;
  cfg.task.size = 4096;
  cfg.task.priority = configMAX_PRIORITIES - 4;  // abaixo da tarefa de controle
  cfg.task.xCoreID = 0;                          // o núcleo 1 é só do áudio
  cfg.descriptor.device = (const tusb_desc_device_t*)kDeviceDescriptor;
  cfg.descriptor.string = const_cast<const char**>(kStrings);
  cfg.descriptor.string_count = kNumStrings;
  cfg.descriptor.full_speed_config = s_config;
  cfg.event_cb = on_event;
  esp_err_t e = tinyusb_driver_install(&cfg);
  if (e != ESP_OK) {
    ESP_LOGE(TAG, "tinyusb: %s", esp_err_to_name(e));
    return;
  }
  tinyusb_config_cdcacm_t acm = {};
  acm.cdc_port = TINYUSB_CDC_ACM_0;
  acm.callback_rx = on_cdc_rx;
  e = tinyusb_cdcacm_init(&acm);
  if (e != ESP_OK) ESP_LOGE(TAG, "cdc: %s", esp_err_to_name(e));

  s_update.init(&s_target, &s_link);
  s_uart_vprintf = esp_log_set_vprintf(log_vprintf);
  xTaskCreatePinnedToCore(usb_task, "usb", 4096, nullptr, 3, &s_task, 0);
  ESP_LOGI(TAG, "USB composta: serial, áudio 48 kHz e MIDI; FIFO %d de %d palavras", usb_fifo_words(),
           kOtgFsFifoWords);
}
