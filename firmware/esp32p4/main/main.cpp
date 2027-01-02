// Firmware da placa: liga o núcleo portátil (openchord::Device) ao hardware.
//   núcleo 1, prioridade alta: áudio, blocos de 48 quadros (1 ms) para os dois I2S
//   núcleo 0, a cada 1 ms:     control_tick() (teclas, encoder, joystick, bateria), MIDI na UART e na USB
//   núcleo 0, prioridade baixa: OLED, só quando a tela muda
//   núcleo 0, abaixo do controle: a USB composta (usb_dev.h: serial, áudio e MIDI)
// O núcleo e a síntese conversam por uma fila sem trava (Synth::post), então controle e áudio
// rodam em núcleos diferentes sem mutex.
//
// Energia (a política é do núcleo, power.h; aqui só se age conforme Device::power_state()):
//   escurecido  contraste baixo no OLED
//   repouso     OLED desligado e amplificador desligado. A CPU segue: as teclas e o joystick passam
//               pelo mux analógico até o ADC, e um light sleep com acordar por GPIO não os veria.
//   desligar    (bateria crítica, 3 s depois do aviso) deep sleep com o timer de 1 min; ao acordar, só
//               mede a bateria e volta a dormir até ela passar de 3,5 V (carregando).
//
// Rollback (issue #7): uma imagem nova, vinda da atualização pela USB, liga "pendente". Ela só se marca
// válida depois que o áudio e o controle rodaram (BootCheck); se não chegarem lá em 20 s, ou se a placa
// reiniciar antes, o bootloader volta à imagem anterior.
#include <string.h>

#include "audio_out.h"
#include "board_pins.h"
#include "config.h"
#include "device.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/uart.h"
#include "esp_log.h"
#include "esp_memory_utils.h"
#include "esp_ota_ops.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "hal_esp.h"
#include "nvs_flash.h"
#include "oled.h"
#include "update.h"
#include "usb_dev.h"

static const char* TAG = "openchord";

static constexpr int kBlock = 48;  // 1 ms a 48 kHz
static constexpr uart_port_t kMidiUart = UART_NUM_1;

static EspHal s_hal;
static openchord::Device s_dev;  // estático: o objeto é grande demais para a pilha

static SemaphoreHandle_t s_fb_lock;
static uint8_t s_fb[openchord::Display::kBytes];
static volatile uint32_t s_fb_id = 0;
static volatile openchord::PowerState s_power = openchord::kPowerAwake;

static constexpr uint64_t kOffWakeUs = 60ull * 1000 * 1000;  // desligado: confere a bateria a cada 1 min

static void deep_sleep() {
  audio_speaker(false);
  esp_sleep_enable_timer_wakeup(kOffWakeUs);
  esp_deep_sleep_start();
}

// Medições de CPU (µs acumulados por janela de 2 s), para calibrar o orçamento na placa.
static volatile int64_t s_ctrl_us = 0, s_ctrl_max = 0, s_audio_us = 0, s_audio_max = 0;
// Blocos de áudio e tiques de controle desde o boot (o BootCheck do rollback).
static volatile uint32_t s_audio_blocks = 0, s_ctrl_ticks = 0;

// O MIDI sai igual no jack TRS (UART a 31250) e na USB: a mesma fila do núcleo, duas portas.
struct UartMidiSink final : openchord::MidiSink {
  void midi_write(const uint8_t* bytes, int n) override;
};

static void midi_init() {
  uart_config_t c = {};
  c.baud_rate = 31250;
  c.data_bits = UART_DATA_8_BITS;
  c.parity = UART_PARITY_DISABLE;
  c.stop_bits = UART_STOP_BITS_1;
  c.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
  c.source_clk = UART_SCLK_DEFAULT;
  // Com a fila cheia, uart_write_bytes() para a tarefa de controle: a 31250 baud, 512 bytes enchem com
  // acordes rápidos e toques se perdem (medido na placa). 4096 guardam 1,3 s de MIDI.
  ESP_ERROR_CHECK(uart_driver_install(kMidiUart, 256, 4096, 0, nullptr, 0));
  ESP_ERROR_CHECK(uart_param_config(kMidiUart, &c));
  ESP_ERROR_CHECK(uart_set_pin(kMidiUart, PIN_MIDI_TX, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE,
                               UART_PIN_NO_CHANGE));
  // O GPIO25 é o D+ do PHY 0 da USB, que sai do reset com pull-up (1,4 a 2,4 kΩ). Para o TX do MIDI
  // ele só carregaria a saída; gpio_pullup_dis desliga também o pull-up do USB Serial/JTAG.
  ESP_ERROR_CHECK(gpio_pullup_dis((gpio_num_t)PIN_MIDI_TX));
}

void UartMidiSink::midi_write(const uint8_t* bytes, int n) { uart_write_bytes(kMidiUart, bytes, n); }

static void control_task(void*) {
  TickType_t last = xTaskGetTickCount();
  uint32_t shown = s_dev.frame_id();
  bool speaker = !s_dev.speaker_enabled();  // força a primeira atualização
  static UartMidiSink uart_midi;
  openchord::MidiSink* const midi_out[] = {&uart_midi, &usb_midi_sink()};
  int off_ms = 0;
  for (;;) {
    int64_t t0 = esp_timer_get_time();
    s_dev.control_tick();

    openchord::midi_fanout(s_dev, midi_out, 2);

    // O amplificador só com o alto-falante em uso e acordado (no repouso o áudio está parado).
    bool spk = s_dev.speaker_enabled() && s_dev.audio_active();
    if (spk != speaker) {
      speaker = spk;
      audio_speaker(speaker);
    }
    s_power = s_dev.power_state();
    // Desligar: o MIDI já saiu e a memória já foi gravada; dá 100 ms para a tarefa do OLED apagá-lo.
    if (s_power == openchord::kPowerOff && ++off_ms > 100) {
      uart_wait_tx_done(kMidiUart, pdMS_TO_TICKS(20));
      deep_sleep();
    }
    if (s_dev.frame_id() != shown && xSemaphoreTake(s_fb_lock, 0) == pdTRUE) {
      memcpy(s_fb, s_dev.framebuffer(), sizeof s_fb);
      shown = s_dev.frame_id();
      s_fb_id = shown;
      xSemaphoreGive(s_fb_lock);
    }
    int64_t dt = esp_timer_get_time() - t0;
    s_ctrl_us += dt;
    if (dt > s_ctrl_max) s_ctrl_max = dt;
    s_ctrl_ticks = s_ctrl_ticks + 1;
    vTaskDelayUntil(&last, 1);
  }
}

static void audio_task(void*) {
  static float L[kBlock], R[kBlock];
  for (;;) {
    int64_t t0 = esp_timer_get_time();
    s_dev.render(L, R, kBlock);
    int64_t dt = esp_timer_get_time() - t0;
    s_audio_us += dt;
    if (dt > s_audio_max) s_audio_max = dt;
    usb_audio_push(L, R, kBlock);  // cópia em 16 bits, só com o stream aberto no computador
    audio_write(L, R, kBlock);     // bloqueia no DMA: é o relógio desta tarefa
    s_audio_blocks = s_audio_blocks + 1;
  }
}

static void display_task(void*) {
  static uint8_t fb[openchord::Display::kBytes];
  uint32_t drawn = 0;
  openchord::PowerState shown = openchord::kPowerAwake;
  for (;;) {
    openchord::PowerState p = s_power;
    if (p != shown) {  // painel ligado ou não, e o contraste
      bool on = p < openchord::kPowerSleep || p == openchord::kPowerShutdown;
      bool was = shown < openchord::kPowerSleep || shown == openchord::kPowerShutdown;
      if (on != was) oled_power(on);
      if (on) oled_contrast(p == openchord::kPowerDim ? kOledContrastDim : kOledContrast);
      shown = p;
    }
    if (s_fb_id != drawn && xSemaphoreTake(s_fb_lock, portMAX_DELAY) == pdTRUE) {
      memcpy(fb, s_fb, sizeof fb);
      drawn = s_fb_id;
      xSemaphoreGive(s_fb_lock);
      oled_draw(fb);  // ~25 ms a 400 kHz
    }
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

extern "C" void app_main(void) {
  i2c_master_bus_config_t bus_cfg = {};
  bus_cfg.i2c_port = I2C_NUM_0;
  bus_cfg.sda_io_num = (gpio_num_t)PIN_I2C_SDA;
  bus_cfg.scl_io_num = (gpio_num_t)PIN_I2C_SCL;
  bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
  bus_cfg.glitch_ignore_cnt = 7;
  bus_cfg.flags.enable_internal_pullup = true;
  i2c_master_bus_handle_t bus = nullptr;
  ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus));

  // NVS (slots de som, favoritos e presets). Partição cheia ou de outra versão do IDF: apaga e recomeça; o
  // aparelho volta aos sons de fábrica.
  esp_err_t nvs = nvs_flash_init();
  if (nvs == ESP_ERR_NVS_NO_FREE_PAGES || nvs == ESP_ERR_NVS_NEW_VERSION_FOUND) {
    ESP_ERROR_CHECK(nvs_flash_erase());
    nvs = nvs_flash_init();
  }
  if (nvs != ESP_OK) ESP_LOGE(TAG, "nvs: %s, os sons do usuário não serão gravados", esp_err_to_name(nvs));

  s_hal.init();
  static openchord::Config cfg;
  openchord::config_7_keys(cfg);  // variante de 14 teclas: openchord::config_14_keys(cfg)

  // Acordou do desligado pela bateria crítica: só mede a bateria (8 leituras do divisor). Abaixo do
  // limiar de religar, volta a dormir sem ligar o áudio nem a tela.
  if (esp_sleep_get_wakeup_causes() & (1u << ESP_SLEEP_WAKEUP_TIMER)) {
    static openchord::Input probe;
    uint32_t sum = 0;
    for (int i = 0; i < 8; i++) {
      probe.init(cfg, s_hal);
      sum += probe.state().battery_mv;
    }
    uint32_t mv = sum / 8;
    ESP_LOGI(TAG, "acordou desligado: bateria %u mV", (unsigned)mv);
    if (mv < openchord::kBatCriticalClearMv) deep_sleep();
  }

  midi_init();
  audio_init(bus);
  bool oled = oled_init(bus);

  s_dev.init(&s_hal, cfg);
  // A linha do delay (576 KB) vem do malloc do init: na PSRAM (sdkconfig.defaults).
  const void* dly = s_dev.synth().delay_memory();
  ESP_LOGI(TAG, "delay: %s", !dly ? "sem memória, mudo" : esp_ptr_external_ram(dly) ? "linha na PSRAM" : "linha na RAM interna");
  // O looper (4 trilhas e o desfazer, 19,2 MB) também: sem PSRAM, o malloc falha e ele fica desligado.
  const openchord::Looper& lp = s_dev.synth().looper();
  if (!lp.ok())
    ESP_LOGW(TAG, "loop: sem memória, looper desligado");
  else
    ESP_LOGI(TAG, "loop: %d trilhas de %u s %s", openchord::kLoopTracks, (unsigned)(lp.capacity() / 48000),
             esp_ptr_external_ram(lp.memory()) ? "na PSRAM" : "na RAM interna");

  usb_init();

  s_fb_lock = xSemaphoreCreateMutex();
  memcpy(s_fb, s_dev.framebuffer(), sizeof s_fb);
  s_fb_id = s_dev.frame_id() + 1;  // desenha a primeira tela

  xTaskCreatePinnedToCore(audio_task, "audio", 6144, nullptr, configMAX_PRIORITIES - 2, nullptr, 1);
  xTaskCreatePinnedToCore(control_task, "ctrl", 6144, nullptr, configMAX_PRIORITIES - 3, nullptr, 0);
  if (oled) xTaskCreatePinnedToCore(display_task, "oled", 4096, nullptr, 2, nullptr, 0);

  // Rollback: a imagem nova se confirma com o áudio e o controle rodando.
  esp_ota_img_states_t ota_state;
  bool pending = esp_ota_get_state_partition(esp_ota_get_running_partition(), &ota_state) == ESP_OK &&
                 ota_state == ESP_OTA_IMG_PENDING_VERIFY;
  openchord::usb::BootCheck boot;
  boot.start(pending, (uint32_t)(esp_timer_get_time() / 1000));
  if (pending) ESP_LOGW(TAG, "imagem nova: confirma quando o áudio e o controle rodarem");

  // Relatório de carga a cada 2 s no console (UART0 e a serial da USB). "Livre" é o tempo da tarefa ociosa.
  configRUN_TIME_COUNTER_TYPE idle_prev[2] = {ulTaskGetIdleRunTimeCounterForCore(0),
                                              ulTaskGetIdleRunTimeCounterForCore(1)};
  int64_t t_prev = esp_timer_get_time();
  uint32_t ticks_prev = s_ctrl_ticks;
  for (int tick = 1;; tick++) {
    vTaskDelay(pdMS_TO_TICKS(100));
    switch (boot.tick((uint32_t)(esp_timer_get_time() / 1000), s_audio_blocks, s_ctrl_ticks)) {
      case openchord::usb::kBootMarkValid:
        esp_ota_mark_app_valid_cancel_rollback();
        ESP_LOGI(TAG, "imagem nova confirmada (%u blocos de áudio, %u tiques)", (unsigned)s_audio_blocks,
                 (unsigned)s_ctrl_ticks);
        break;
      case openchord::usb::kBootRollback:
        ESP_LOGE(TAG, "imagem nova não subiu (áudio %u, controle %u): voltando à anterior", (unsigned)s_audio_blocks,
                 (unsigned)s_ctrl_ticks);
        esp_ota_mark_app_invalid_rollback_and_reboot();
        break;
      default:
        break;
    }
    if (tick % 20) continue;
    int64_t c = s_ctrl_us, a = s_audio_us;
    s_ctrl_us = 0;
    s_audio_us = 0;
    int64_t now = esp_timer_get_time();
    double win = (double)(now - t_prev) / 100.0;  // µs da janela por 1%
    uint32_t ticks = s_ctrl_ticks;
    double livre[2];
    for (int i = 0; i < 2; i++) {
      configRUN_TIME_COUNTER_TYPE r = ulTaskGetIdleRunTimeCounterForCore(i);
      livre[i] = (configRUN_TIME_COUNTER_TYPE)(r - idle_prev[i]) / win;
      idle_prev[i] = r;
    }
    ESP_LOGI(TAG, "CPU: controle %.1f%% (máx %lld µs, %.0f tiques/s), áudio %.1f%% (máx %lld µs/bloco de 1 ms), vozes %d+%d, "
             "livre: núcleo 0 %.1f%%, núcleo 1 %.1f%%",
             c / win, (long long)s_ctrl_max, (ticks - ticks_prev) * 10000.0 / win, a / win, (long long)s_audio_max,
             s_dev.synth().active_voices(0), s_dev.synth().active_voices(1), livre[0], livre[1]);
    t_prev = now;
    ticks_prev = ticks;
    s_ctrl_max = 0;
    s_audio_max = 0;
  }
}
