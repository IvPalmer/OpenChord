#include "audio_out.h"

#include <math.h>

#include "board_pins.h"
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_codec_dev.h"
#include "esp_codec_dev_defaults.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"

static const char* TAG = "audio";
static constexpr uint32_t kRate = 48000;
static constexpr int kMaxFrames = 64;

static i2s_chan_handle_t s_pcm = nullptr;    // fone
static i2s_chan_handle_t s_codec = nullptr;  // alto-falante
static esp_codec_dev_handle_t s_dev = nullptr;
static int32_t s_pcm_buf[kMaxFrames * 2];
static int16_t s_codec_buf[kMaxFrames * 2];

static i2s_chan_handle_t new_tx(int port) {
  i2s_chan_config_t c = I2S_CHANNEL_DEFAULT_CONFIG(port, I2S_ROLE_MASTER);
  c.dma_desc_num = 4;
  c.dma_frame_num = 96;  // 2 ms por descritor, 8 ms de fila
  c.auto_clear = true;   // silêncio se a tarefa de áudio atrasar
  i2s_chan_handle_t h = nullptr;
  ESP_ERROR_CHECK(i2s_new_channel(&c, &h, nullptr));
  return h;
}

static void pcm5102_init() {
  s_pcm = new_tx(I2S_NUM_1);
  i2s_std_config_t std = {
      .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kRate),
      .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
      .gpio_cfg = {
          .mclk = I2S_GPIO_UNUSED,
          .bclk = (gpio_num_t)PIN_PCM_BCK,
          .ws = (gpio_num_t)PIN_PCM_WS,
          .dout = (gpio_num_t)PIN_PCM_DOUT,
          .din = I2S_GPIO_UNUSED,
          .invert_flags = {.mclk_inv = false, .bclk_inv = false, .ws_inv = false},
      },
  };
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_pcm, &std));
  ESP_ERROR_CHECK(i2s_channel_enable(s_pcm));
}

static void es8311_init(i2c_master_bus_handle_t bus) {
  s_codec = new_tx(I2S_NUM_0);
  i2s_std_config_t std = {
      .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kRate),
      .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
      .gpio_cfg = {
          .mclk = (gpio_num_t)PIN_CODEC_MCLK,
          .bclk = (gpio_num_t)PIN_CODEC_BCLK,
          .ws = (gpio_num_t)PIN_CODEC_WS,
          .dout = (gpio_num_t)PIN_CODEC_DOUT,
          .din = I2S_GPIO_UNUSED,
          .invert_flags = {.mclk_inv = false, .bclk_inv = false, .ws_inv = false},
      },
  };
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_codec, &std));
  // O open() do esp_codec_dev desabilita o canal para acertar o formato e o habilita de novo: se ele ainda
  // não estiver habilitado, o driver registra um erro. Até lá a DMA manda silêncio (auto_clear).
  ESP_ERROR_CHECK(i2s_channel_enable(s_codec));

  audio_codec_i2s_cfg_t i2s_cfg = {};
  i2s_cfg.port = 0;
  i2s_cfg.tx_handle = s_codec;
  const audio_codec_data_if_t* data_if = audio_codec_new_i2s_data(&i2s_cfg);

  audio_codec_i2c_cfg_t i2c_cfg = {};
  i2c_cfg.port = I2C_NUM_0;
  i2c_cfg.addr = ES8311_CODEC_DEFAULT_ADDR;  // 0x30 em 8 bits = 0x18
  i2c_cfg.bus_handle = bus;
  const audio_codec_ctrl_if_t* ctrl_if = audio_codec_new_i2c_ctrl(&i2c_cfg);
  const audio_codec_gpio_if_t* gpio_if = audio_codec_new_gpio();

  es8311_codec_cfg_t es = {};
  es.ctrl_if = ctrl_if;
  es.gpio_if = gpio_if;
  es.codec_mode = ESP_CODEC_DEV_WORK_MODE_DAC;
  es.pa_pin = -1;  // o NS4150B (GPIO53) é ligado por audio_speaker()
  es.use_mclk = true;
  es.hw_gain.pa_voltage = 5.0f;
  es.hw_gain.codec_dac_voltage = 3.3f;
  const audio_codec_if_t* codec_if = es8311_codec_new(&es);

  esp_codec_dev_cfg_t dev_cfg = {};
  dev_cfg.dev_type = ESP_CODEC_DEV_TYPE_OUT;
  dev_cfg.codec_if = codec_if;
  dev_cfg.data_if = data_if;
  s_dev = esp_codec_dev_new(&dev_cfg);
  if (!s_dev) {
    ESP_LOGE(TAG, "ES8311 não respondeu no I2C: alto-falante desligado");
    return;
  }
  esp_codec_dev_sample_info_t fs = {};
  fs.bits_per_sample = 16;
  fs.channel = 2;
  fs.sample_rate = kRate;
  if (esp_codec_dev_open(s_dev, &fs) != ESP_CODEC_DEV_OK) {
    ESP_LOGE(TAG, "esp_codec_dev_open falhou");
    s_dev = nullptr;
    return;
  }
  esp_codec_dev_set_out_vol(s_dev, 75);  // o volume do aparelho é aplicado no núcleo
}

void audio_init(i2c_master_bus_handle_t bus) {
  gpio_config_t pa = {};
  pa.pin_bit_mask = 1ULL << PIN_PA_CTRL;
  pa.mode = GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&pa));
  gpio_set_level((gpio_num_t)PIN_PA_CTRL, 0);
  pcm5102_init();
  es8311_init(bus);
}

void audio_speaker(bool on) { gpio_set_level((gpio_num_t)PIN_PA_CTRL, on && s_dev ? 1 : 0); }

static inline float clip1(float x) { return x > 1.f ? 1.f : (x < -1.f ? -1.f : x); }

// Fone: PCM5102 → TDA1308 (amplificador estéreo) → jack PJ-324 estéreo, L e R separados. O
// alto-falante do DEV-KIT (ES8311 → NS4150B) é um só: recebe a soma (L + R) / 2, que não passa de
// ±1 se L e R não passam. Sem fone, a síntese já manda L == R.
void audio_write(const float* L, const float* R, int n) {
  if (n > kMaxFrames) n = kMaxFrames;
  for (int i = 0; i < n; i++) {
    float l = clip1(L[i]), r = clip1(R[i]);
    s_pcm_buf[2 * i] = (int32_t)lrintf(l * 2147483520.f);
    s_pcm_buf[2 * i + 1] = (int32_t)lrintf(r * 2147483520.f);
    int16_t m = (int16_t)lrintf(0.5f * (l + r) * 32767.f);
    s_codec_buf[2 * i] = m;
    s_codec_buf[2 * i + 1] = m;
  }
  size_t done = 0;
  i2s_channel_write(s_pcm, s_pcm_buf, n * 2 * sizeof(int32_t), &done, portMAX_DELAY);
  if (s_dev) esp_codec_dev_write(s_dev, s_codec_buf, n * 2 * sizeof(int16_t));
}
