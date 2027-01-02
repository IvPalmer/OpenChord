#include "hal_esp.h"

#include "board_pins.h"
#include "driver/gpio.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "nvs.h"

static const char* TAG = "hal";

// Tempo para o SIG do multiplexador assentar depois de trocar S0..S3. Quem carrega o SIG é o
// pull-up interno (~45 kΩ) nas teclas e o divisor de 100 kΩ + 100 kΩ (50 kΩ) na bateria, contra
// ~100 pF do multiplexador, do fio e do ADC: constante de ~5 µs. Estimativa: medir na placa.
static constexpr uint32_t kMuxSettleKeyUs = 20;      // passa de 2/3 da escala com folga
static constexpr uint32_t kMuxSettleAnalogUs = 50;   // ~10 constantes; só na leitura da bateria

static const gpio_num_t kMuxSel[4] = {(gpio_num_t)PIN_MUX_S0, (gpio_num_t)PIN_MUX_S1,
                                      (gpio_num_t)PIN_MUX_S2, (gpio_num_t)PIN_MUX_S3};

// Mesma ordem de openchord::Pin.
static const gpio_num_t kInputs[openchord::kPinCount] = {
    (gpio_num_t)PIN_FN_GRAY, (gpio_num_t)PIN_FN_YELLOW, (gpio_num_t)PIN_FN_RED,
    (gpio_num_t)PIN_ENC_A,   (gpio_num_t)PIN_ENC_B,     (gpio_num_t)PIN_ENC_SW,
    (gpio_num_t)PIN_JACK_DET};

static adc_channel_t adc1_channel(int gpio) {
  adc_unit_t unit;
  adc_channel_t ch;
  ESP_ERROR_CHECK(adc_oneshot_io_to_channel(gpio, &unit, &ch));
  if (unit != ADC_UNIT_1) ESP_LOGE(TAG, "GPIO%d não é do ADC1", gpio);
  return ch;
}

void EspHal::init() {
  gpio_config_t out = {};
  for (gpio_num_t p : kMuxSel) out.pin_bit_mask |= 1ULL << p;
  out.mode = GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&out));

  // O resistor interno puxa cada entrada para o nível de repouso, para um fio solto não parecer
  // contato fechado: pull-down nos botões de função (nível alto = apertado), pull-up no encoder e
  // no contato do jack de fone, que só tem esse.
  for (int p = 0; p < openchord::kPinCount; p++) {
    const bool fn = p <= openchord::kPinFnRed;
    gpio_config_t in = {};
    in.pin_bit_mask = 1ULL << kInputs[p];
    in.mode = GPIO_MODE_INPUT;
    in.pull_up_en = fn ? GPIO_PULLUP_DISABLE : GPIO_PULLUP_ENABLE;
    in.pull_down_en = fn ? GPIO_PULLDOWN_ENABLE : GPIO_PULLDOWN_DISABLE;
    ESP_ERROR_CHECK(gpio_config(&in));
  }

  adc_oneshot_unit_init_cfg_t unit = {};
  unit.unit_id = ADC_UNIT_1;
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit, &adc_));
  adc_oneshot_chan_cfg_t chan = {};
  chan.atten = ADC_ATTEN_DB_12;  // faixa inteira até ~3,3 V
  chan.bitwidth = ADC_BITWIDTH_DEFAULT;  // 12 bits no P4
  ch_sig_ = adc1_channel(PIN_MUX_SIG);
  ch_joy_[0] = adc1_channel(PIN_JOY_X);
  ch_joy_[1] = adc1_channel(PIN_JOY_Y);
  const adc_channel_t chans[] = {ch_sig_, ch_joy_[0], ch_joy_[1]};
  for (adc_channel_t ch : chans) ESP_ERROR_CHECK(adc_oneshot_config_channel(adc_, ch, &chan));

  adc_cali_curve_fitting_config_t cal = {};
  cal.unit_id = ADC_UNIT_1;
  cal.chan = ch_sig_;
  cal.atten = ADC_ATTEN_DB_12;
  cal.bitwidth = ADC_BITWIDTH_DEFAULT;
  if (adc_cali_create_scheme_curve_fitting(&cal, &cali_) != ESP_OK) {
    cali_ = nullptr;
    ESP_LOGW(TAG, "sem calibração de fábrica do ADC: tensão da bateria aproximada");
  }
}

void EspHal::mux_select(uint8_t channel, bool pull_up) {
  // adc_oneshot_config_channel() desliga o pull-up e a entrada digital do pino; aqui os dois são ligados
  // só para os contatos. Na bateria a tensão fica no meio da escala: a entrada digital sai do caminho.
  const gpio_num_t sig = (gpio_num_t)PIN_MUX_SIG;
  contact_ = pull_up;
  if (pull_up) {
    gpio_pullup_en(sig);
    gpio_input_enable(sig);
  } else {
    gpio_pullup_dis(sig);
    gpio_set_direction(sig, GPIO_MODE_DISABLE);
  }
  for (int b = 0; b < 4; b++) gpio_set_level(kMuxSel[b], (channel >> b) & 1);
  esp_rom_delay_us(pull_up ? kMuxSettleKeyUs : kMuxSettleAnalogUs);
}

// Uma leitura do ADC custa ~131 µs (medido na DEV-KIT, 2027-01-01). São 8 contatos por tique de 1 ms: pelo
// ADC o tique levava 1,3 ms e a tarefa de controle não largava o núcleo 0. Tecla é contato seco para o GND
// com pull-up, então basta o nível do pino (~1 µs), devolvido nos extremos da escala do ADC.
uint16_t EspHal::mux_read_raw() {
  if (contact_) return gpio_get_level((gpio_num_t)PIN_MUX_SIG) ? 4095 : 0;
  int v = 0;
  adc_oneshot_read(adc_, ch_sig_, &v);
  return (uint16_t)v;
}

uint16_t EspHal::raw_to_mv(uint16_t raw) {
  int mv = 0;
  if (cali_ && adc_cali_raw_to_voltage(cali_, raw, &mv) == ESP_OK) return (uint16_t)mv;
  return (uint16_t)(raw * 3300u / 4095u);
}

uint16_t EspHal::joy_read_raw(uint8_t axis) {
  int v = 2048;
  adc_oneshot_read(adc_, ch_joy_[axis & 1], &v);
  return (uint16_t)v;
}

bool EspHal::gpio_level(openchord::Pin pin) { return gpio_get_level(kInputs[pin]) != 0; }

// Dados do usuário na NVS (partição nvs da tabela padrão), namespace "openchord", um blob por área:
// "sons" (slots de som e favoritos), "presets" (P1–P4, a sessão salva e os tempos do SISTEMA) e "seq"
// (os 4 padrões do sequenciador; grava só com o SEQ parado). A NVS
// é iniciada no app_main. Gravar na flash desliga o cache dos dois núcleos por alguns ms: a tarefa de
// áudio pode perder um bloco (a DMA repete silêncio). Só grava quando o usuário grava um slot ou um
// preset, troca um favorito ou um tempo, e na bateria crítica.
static constexpr const char* kNvsNs = "openchord";
static const char* const kNvsKeys[openchord::kNumStoreAreas] = {"sons", "presets", "seq"};

int EspHal::storage_read(openchord::StoreArea area, uint8_t* buf, int max) {
  if (area >= openchord::kNumStoreAreas) return 0;
  nvs_handle_t h;
  if (nvs_open(kNvsNs, NVS_READONLY, &h) != ESP_OK) return 0;  // nada gravado ainda
  size_t len = (size_t)max;
  esp_err_t err = nvs_get_blob(h, kNvsKeys[area], buf, &len);
  nvs_close(h);
  if (err != ESP_OK) {
    if (err != ESP_ERR_NVS_NOT_FOUND) ESP_LOGW(TAG, "nvs: leitura de %s falhou (%s)", kNvsKeys[area], esp_err_to_name(err));
    return 0;
  }
  return (int)len;
}

bool EspHal::storage_write(openchord::StoreArea area, const uint8_t* buf, int len) {
  if (area >= openchord::kNumStoreAreas) return false;
  nvs_handle_t h;
  esp_err_t err = nvs_open(kNvsNs, NVS_READWRITE, &h);
  if (err == ESP_OK) {
    err = nvs_set_blob(h, kNvsKeys[area], buf, (size_t)len);
    if (err == ESP_OK) err = nvs_commit(h);
    nvs_close(h);
  }
  if (err != ESP_OK) ESP_LOGW(TAG, "nvs: gravação de %s falhou (%s)", kNvsKeys[area], esp_err_to_name(err));
  return err == ESP_OK;
}
