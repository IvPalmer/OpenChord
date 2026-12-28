#include "sim_hal.h"

namespace openchord {

void SimHal::configure(const Config& cfg) {
  cfg_ = cfg;
  for (auto& k : key_of_channel_) k = -1;
  for (int k = 0; k < cfg.num_keys; k++) key_of_channel_[cfg.keys[k].mux_channel & 15] = (int8_t)k;
  for (auto& k : keys_) k = false;
  for (auto& f : fn_) f = false;
  enc_sw_ = joy_sw_ = false;
  joy_[0] = joy_[1] = 0;
  pending_ = 0;
  phase_ = 0;
  quad_ = 3;
}

void SimHal::set_key(int k, bool down) {
  if (k >= 0 && k < kMaxKeys) keys_[k] = down;
}

void SimHal::set_fn(int f, bool down) {
  if (f >= 0 && f < kNumFn) fn_[f] = down;
}

void SimHal::set_joystick(float x, float y) {
  joy_[0] = x < -1 ? -1 : (x > 1 ? 1 : x);
  joy_[1] = y < -1 ? -1 : (y > 1 ? 1 : y);
}

void SimHal::encoder_step(int dir) {
  pending_ += dir > 0 ? 1 : -1;
  if (pending_ > 64) pending_ = 64;
  if (pending_ < -64) pending_ = -64;
}

// Um clique horário (+1 na tabela de quadratura da entrada): 11 → 01 → 00 → 10 → 11.
static const uint8_t kCw[4] = {1, 0, 2, 3};
static const uint8_t kCcw[4] = {2, 0, 1, 3};

void SimHal::tick() {
  if (!pending_) return;
  bool cw = pending_ > 0;
  if (cfg_.enc_reverse) cw = !cw;
  quad_ = (cw ? kCw : kCcw)[phase_];
  if (++phase_ == 4) {
    phase_ = 0;
    pending_ += pending_ > 0 ? -1 : 1;
  }
}

int SimHal::noise(int amp) {
  rng_ = rng_ * 1664525u + 1013904223u;
  return (int)((rng_ >> 16) % (uint32_t)(2 * amp + 1)) - amp;
}

static uint16_t clamp12(int v) { return (uint16_t)(v < 0 ? 0 : (v > 4095 ? 4095 : v)); }

uint16_t SimHal::mux_read_raw() {
  int k = key_of_channel_[ch_];
  // Contato aberto sem o pull-up do SIG: o pino flutua, como na placa.
  bool open = k >= 0 ? !keys_[k] : ch_ == cfg_.joy_sw_channel && !joy_sw_;
  if (open && !pull_up_) return clamp12(1900 + noise(500));
  if (k >= 0) {
    int n = noise(6);  // solta: pull-up satura o ADC perto de 4095
    return keys_[k] ? clamp12(18 + noise(12)) : clamp12(4095 - (n < 0 ? -n : n));
  }
  if (ch_ == cfg_.joy_sw_channel) return joy_sw_ ? clamp12(18 + noise(12)) : 4095;
  if (ch_ == cfg_.battery_channel) {
    int mv = battery_mv_ / 2;  // divisor 100k/100k
    if (pull_up_) mv = (mv * 45 + 3300 * 50) / 95;  // 45 kΩ interno contra os 50 kΩ do divisor
    return clamp12(mv * 4095 / 3300 + noise(4));
  }
  return clamp12(1900 + noise(500));  // canal sem nada: flutua
}

uint16_t SimHal::joy_read_raw(uint8_t axis) {
  // Potenciômetros do KY-023 a 3,3 V: centro em ~2048.
  float v = joy_[axis & 1];
  return clamp12((int)(2048.f + v * 2047.f) + noise(3));
}

bool SimHal::gpio_level(Pin pin) {
  switch (pin) {
    case kPinFnGray:
    case kPinFnYellow:
    case kPinFnRed: {
      bool down = fn_[pin - kPinFnGray];
      return cfg_.fn_active_low ? !down : down;
    }
    case kPinEncA: return (quad_ >> 1) & 1;
    case kPinEncB: return quad_ & 1;
    case kPinEncSw: return cfg_.enc_sw_active_low ? !enc_sw_ : enc_sw_;
    case kPinJack: return cfg_.jack_inserted_high ? jack_ : !jack_;
    default: return true;
  }
}

int SimHal::storage_read(StoreArea area, uint8_t* buf, int max) {
  int a = area_of(area);
  if (store_len_[a] <= 0 || store_len_[a] > max) return 0;
  for (int i = 0; i < store_len_[a]; i++) buf[i] = store_[a][i];
  return store_len_[a];
}

bool SimHal::storage_write(StoreArea area, const uint8_t* buf, int len) {
  int a = area_of(area);
  if (len < 0 || len > kStoreSize) return false;
  for (int i = 0; i < len; i++) store_[a][i] = buf[i];
  store_len_[a] = len;
  store_writes_[a]++;
  return true;
}

}  // namespace openchord
