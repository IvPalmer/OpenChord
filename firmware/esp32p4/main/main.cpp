// Firmware da placa: liga o núcleo portátil (openchord::Device) ao hardware.
//   núcleo 1, prioridade alta: áudio, blocos de 48 quadros (1 ms) para os dois I2S
//   núcleo 0, a cada 1 ms:     control_tick() (teclas, encoder, joystick, bateria), MIDI na UART
//   núcleo 0, prioridade baixa: OLED, só quando a tela muda
// O núcleo e a síntese conversam por uma fila sem trava (Synth::post), então controle e áudio
// rodam em núcleos diferentes sem mutex.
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
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "hal_esp.h"
#include "nvs_flash.h"
#include "oled.h"

static const char* TAG = "openchord";

static constexpr int kBlock = 48;  // 1 ms a 48 kHz
static constexpr uart_port_t kMidiUart = UART_NUM_1;

static EspHal s_hal;
static openchord::Device s_dev;  // estático: o objeto é grande demais para a pilha

static SemaphoreHandle_t s_fb_lock;
static uint8_t s_fb[openchord::Display::kBytes];
static volatile uint32_t s_fb_id = 0;

// Medições de CPU (µs acumulados por janela de 2 s), para calibrar o orçamento na placa.
static volatile int64_t s_ctrl_us = 0, s_ctrl_max = 0, s_audio_us = 0, s_audio_max = 0;

static void midi_init() {
  uart_config_t c = {};
  c.baud_rate = 31250;
  c.data_bits = UART_DATA_8_BITS;
  c.parity = UART_PARITY_DISABLE;
  c.stop_bits = UART_STOP_BITS_1;
  c.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
  c.source_clk = UART_SCLK_DEFAULT;
  ESP_ERROR_CHECK(uart_driver_install(kMidiUart, 256, 512, 0, nullptr, 0));
  ESP_ERROR_CHECK(uart_param_config(kMidiUart, &c));
  ESP_ERROR_CHECK(uart_set_pin(kMidiUart, PIN_MIDI_TX, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE,
                               UART_PIN_NO_CHANGE));
  // O GPIO25 é o D+ do PHY 0 da USB, que sai do reset com pull-up (1,4 a 2,4 kΩ). Para o TX do MIDI
  // ele só carregaria a saída; gpio_pullup_dis desliga também o pull-up do USB Serial/JTAG.
  ESP_ERROR_CHECK(gpio_pullup_dis((gpio_num_t)PIN_MIDI_TX));
}

static void control_task(void*) {
  TickType_t last = xTaskGetTickCount();
  uint32_t shown = s_dev.frame_id();
  bool speaker = !s_dev.speaker_enabled();  // força a primeira atualização
  uint8_t midi[64];
  for (;;) {
    int64_t t0 = esp_timer_get_time();
    s_dev.control_tick();

    int n;
    while ((n = s_dev.midi_pop(midi, sizeof midi)) > 0) uart_write_bytes(kMidiUart, midi, n);

    if (s_dev.speaker_enabled() != speaker) {
      speaker = s_dev.speaker_enabled();
      audio_speaker(speaker);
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
    audio_write(L, R, kBlock);  // bloqueia no DMA: é o relógio desta tarefa
  }
}

static void display_task(void*) {
  static uint8_t fb[openchord::Display::kBytes];
  uint32_t drawn = 0;
  for (;;) {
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

  // NVS (slots de som e favoritos). Partição cheia ou de outra versão do IDF: apaga e recomeça; o
  // aparelho volta aos sons de fábrica.
  esp_err_t nvs = nvs_flash_init();
  if (nvs == ESP_ERR_NVS_NO_FREE_PAGES || nvs == ESP_ERR_NVS_NEW_VERSION_FOUND) {
    ESP_ERROR_CHECK(nvs_flash_erase());
    nvs = nvs_flash_init();
  }
  if (nvs != ESP_OK) ESP_LOGE(TAG, "nvs: %s, os sons do usuário não serão gravados", esp_err_to_name(nvs));

  s_hal.init();
  midi_init();
  audio_init(bus);
  bool oled = oled_init(bus);

  static openchord::Config cfg;
  openchord::config_7_keys(cfg);  // variante de 14 teclas: openchord::config_14_keys(cfg)
  s_dev.init(&s_hal, cfg);
  // A linha do delay (576 KB) vem do malloc do init: na PSRAM (sdkconfig.defaults).
  const void* dly = s_dev.synth().delay_memory();
  ESP_LOGI(TAG, "delay: %s", !dly ? "sem memória, mudo" : esp_ptr_external_ram(dly) ? "linha na PSRAM" : "linha na RAM interna");

  s_fb_lock = xSemaphoreCreateMutex();
  memcpy(s_fb, s_dev.framebuffer(), sizeof s_fb);
  s_fb_id = s_dev.frame_id() + 1;  // desenha a primeira tela

  xTaskCreatePinnedToCore(audio_task, "audio", 6144, nullptr, configMAX_PRIORITIES - 2, nullptr, 1);
  xTaskCreatePinnedToCore(control_task, "ctrl", 6144, nullptr, configMAX_PRIORITIES - 3, nullptr, 0);
  if (oled) xTaskCreatePinnedToCore(display_task, "oled", 4096, nullptr, 2, nullptr, 0);

  // Relatório de carga a cada 2 s no console (USB serial).
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(2000));
    int64_t c = s_ctrl_us, a = s_audio_us;
    s_ctrl_us = 0;
    s_audio_us = 0;
    ESP_LOGI(TAG, "CPU: controle %.1f%% (máx %lld µs), áudio %.1f%% (máx %lld µs/bloco de 1 ms), vozes %d+%d",
             c / 20000.0, (long long)s_ctrl_max, a / 20000.0, (long long)s_audio_max,
             s_dev.synth().active_voices(0), s_dev.synth().active_voices(1));
    s_ctrl_max = 0;
    s_audio_max = 0;
  }
}
