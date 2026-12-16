// Leitura das entradas: varre o multiplexador pelo ADC, filtra os botões (debounce),
// decodifica o encoder e quantiza o joystick em 8 direções. Produz eventos para a lógica.
#pragma once
#include <stdint.h>

#include "config.h"
#include "hal.h"
#include "theory.h"

namespace openchord {

enum EvType : uint8_t {
  kEvKeyDown,       // a = índice da tecla
  kEvKeyUp,
  kEvFnDown,        // a = 0 cinza, 1 amarelo, 2 vermelho
  kEvFnUp,
  kEvEncTurn,       // a = +1 horário, -1 anti-horário
  kEvEncDown,
  kEvEncUp,
  kEvJoyDir,        // a = JoyDir nova
  kEvJoyClickDown,
  kEvJoyClickUp,
  kEvJack,          // a = 1 plugue dentro, 0 fora
};

struct Event {
  uint8_t type;
  int8_t a;
};

struct EventList {
  static constexpr int kMax = 48;
  Event ev[kMax];
  int n = 0;
  void push(uint8_t type, int a) {
    if (n < kMax) ev[n++] = Event{type, (int8_t)a};
  }
};

// Estado lido, também exposto ao painel de depuração.
struct InputState {
  uint16_t mux_raw[kMuxChannels] = {};  // última leitura crua do ADC por canal
  uint16_t mux_pressed = 0;             // bit por canal: contato fechado (após debounce)
  uint16_t mux_scanned = 0;             // bit por canal: canais varridos
  uint8_t last_channel = 0;             // último canal selecionado (S3..S0)
  bool gpio[kPinCount] = {};            // nível elétrico de cada pino
  bool keys[kMaxKeys] = {};
  bool fn[kNumFn] = {};
  bool enc_sw = false, joy_sw = false;
  bool jack_inserted = false;
  uint16_t joy_raw[2] = {2048, 2048};
  float joy_x = 0, joy_y = 0;           // -1..1, y positivo para cima
  JoyDir joy_dir = kDirCenter;
  uint16_t battery_adc_mv = 0;          // tensão no C9 (metade da bateria)
  uint16_t battery_mv = 0;              // tensão estimada da bateria
  uint8_t battery_pct = 0;
  bool usb_host = false;                // um computador montou o aparelho pela USB (HAL)
};

class Input {
 public:
  void init(const Config& cfg, Hal& hal);
  void tick(Hal& hal, EventList& out);  // chamado a 1 kHz
  const InputState& state() const { return s_; }

  // Expostos para teste.
  static uint8_t battery_percent(uint16_t mv);

 private:
  struct Deb {
    bool state = false, cand = false;
    uint8_t count = 0;
    bool update(bool v, uint8_t need) {  // true quando o estado muda
      if (v == state) { count = 0; cand = v; return false; }
      if (v != cand) { cand = v; count = 0; }
      if (++count >= need) { state = v; count = 0; return true; }
      return false;
    }
  };

  bool read_channel(Hal& hal, uint8_t ch);  // devolve "fechado" com histerese
  void scan_joystick(Hal& hal, EventList& out);
  void scan_battery(Hal& hal);
  void scan_encoder(EventList& out);

  const Config* cfg_ = nullptr;
  InputState s_;
  Deb key_deb_[kMaxKeys];
  Deb joy_sw_deb_;
  Deb pin_deb_[kPinCount];
  uint8_t enc_prev_ = 3;
  int8_t enc_acc_ = 0;
  uint32_t ticks_ = 0;
  uint32_t joy_cal_sum_[2] = {};
  uint8_t joy_cal_n_ = 0;
  float joy_center_[2] = {2048, 2048};
  float battery_filt_ = 0;
};

}  // namespace openchord
