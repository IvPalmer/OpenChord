#include "input.h"

#include <math.h>

#include "util.h"

namespace openchord {

void Input::init(const Config& cfg, Hal& hal) {
  cfg_ = &cfg;
  s_ = InputState();
  for (auto& d : key_deb_) d = Deb();
  joy_sw_deb_ = Deb();
  ticks_ = 0;
  joy_cal_n_ = 0;
  joy_cal_sum_[0] = joy_cal_sum_[1] = 0;
  joy_center_[0] = joy_center_[1] = 2048;
  battery_filt_ = 0;
  enc_acc_ = 0;
  s_.mux_scanned = 0;
  for (int k = 0; k < cfg.num_keys; k++) s_.mux_scanned |= (uint16_t)(1u << cfg.keys[k].mux_channel);
  if (cfg.joy_sw_channel < kMuxChannels) s_.mux_scanned |= (uint16_t)(1u << cfg.joy_sw_channel);
  if (cfg.battery_channel < kMuxChannels) s_.mux_scanned |= (uint16_t)(1u << cfg.battery_channel);
  // Os botões começam no estado em que estão, sem gerar evento.
  for (int p = 0; p < kPinCount; p++) {
    bool level = hal.gpio_level((Pin)p);
    s_.gpio[p] = level;
    bool active;
    if (p <= kPinFnRed) active = cfg.fn_active_low ? !level : level;
    else if (p == kPinEncSw) active = cfg.enc_sw_active_low ? !level : level;
    else if (p == kPinJack) active = level == cfg.jack_inserted_high;
    else active = level;
    pin_deb_[p] = Deb();
    pin_deb_[p].state = pin_deb_[p].cand = active;
  }
  for (int f = 0; f < kNumFn; f++) s_.fn[f] = pin_deb_[kPinFnGray + f].state;
  s_.enc_sw = pin_deb_[kPinEncSw].state;
  s_.jack_inserted = pin_deb_[kPinJack].state;
  enc_prev_ = (uint8_t)((s_.gpio[kPinEncA] ? 2 : 0) | (s_.gpio[kPinEncB] ? 1 : 0));
  scan_battery(hal);
  s_.usb_host = hal.usb_host_connected();
}

bool Input::read_channel(Hal& hal, uint8_t ch) {
  hal.mux_select(ch, true);
  uint16_t raw = hal.mux_read_raw();
  s_.mux_raw[ch] = raw;
  s_.last_channel = ch;
  bool was = (s_.mux_pressed >> ch) & 1u;
  if (raw < cfg_->key_press_below) return true;
  if (raw > cfg_->key_release_above) return false;
  return was;  // zona de histerese: mantém
}

void Input::tick(Hal& hal, EventList& out) {
  const Config& c = *cfg_;
  // Teclas de acorde pelo multiplexador.
  for (int k = 0; k < c.num_keys; k++) {
    uint8_t ch = c.keys[k].mux_channel;
    bool closed = read_channel(hal, ch);
    if (closed) s_.mux_pressed |= (uint16_t)(1u << ch);
    else s_.mux_pressed &= (uint16_t)~(1u << ch);
    if (key_deb_[k].update(closed, c.debounce_ticks)) {
      s_.keys[k] = key_deb_[k].state;
      out.push(s_.keys[k] ? kEvKeyDown : kEvKeyUp, k);
    }
  }
  // Clique do joystick, também pelo multiplexador.
  if (c.joy_sw_channel < kMuxChannels) {
    uint8_t ch = c.joy_sw_channel;
    bool closed = read_channel(hal, ch);
    if (closed) s_.mux_pressed |= (uint16_t)(1u << ch);
    else s_.mux_pressed &= (uint16_t)~(1u << ch);
    if (joy_sw_deb_.update(closed, c.debounce_ticks)) {
      s_.joy_sw = joy_sw_deb_.state;
      out.push(s_.joy_sw ? kEvJoyClickDown : kEvJoyClickUp, 0);
    }
  }
  // GPIOs.
  for (int p = 0; p < kPinCount; p++) s_.gpio[p] = hal.gpio_level((Pin)p);
  for (int f = 0; f < kNumFn; f++) {
    bool level = s_.gpio[kPinFnGray + f];
    bool active = c.fn_active_low ? !level : level;
    if (pin_deb_[kPinFnGray + f].update(active, c.debounce_ticks)) {
      s_.fn[f] = active;
      out.push(active ? kEvFnDown : kEvFnUp, f);
    }
  }
  {
    bool level = s_.gpio[kPinEncSw];
    bool active = c.enc_sw_active_low ? !level : level;
    if (pin_deb_[kPinEncSw].update(active, c.debounce_ticks)) {
      s_.enc_sw = active;
      out.push(active ? kEvEncDown : kEvEncUp, 0);
    }
  }
  {
    bool inserted = s_.gpio[kPinJack] == c.jack_inserted_high;
    if (pin_deb_[kPinJack].update(inserted, 20)) {
      s_.jack_inserted = inserted;
      out.push(kEvJack, inserted ? 1 : 0);
    }
  }
  scan_encoder(out);
  if (c.joy_period_ticks == 0 || ticks_ % c.joy_period_ticks == 0) scan_joystick(hal, out);
  if (c.battery_period_ticks && ticks_ % c.battery_period_ticks == 0 && ticks_) scan_battery(hal);
  s_.usb_host = hal.usb_host_connected();
  ticks_++;
}

// Tabela de transições de quadratura: índice = (estado anterior << 2) | estado atual,
// estado = (A << 1) | B. Transição inválida (pulou um passo) vale 0.
static const int8_t kQuad[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};

void Input::scan_encoder(EventList& out) {
  uint8_t cur = (uint8_t)((s_.gpio[kPinEncA] ? 2 : 0) | (s_.gpio[kPinEncB] ? 1 : 0));
  if (cur == enc_prev_) return;
  enc_acc_ = (int8_t)(enc_acc_ + kQuad[(enc_prev_ << 2) | cur]);
  enc_prev_ = cur;
  int per = cfg_->enc_transitions_per_detent;
  bool rest = per >= 4 ? cur == 3 : (cur == 3 || cur == 0);
  if (!rest) return;
  int step = 0;
  if (enc_acc_ >= per / 2) step = 1;
  else if (enc_acc_ <= -per / 2) step = -1;
  enc_acc_ = 0;
  if (step) out.push(kEvEncTurn, cfg_->enc_reverse ? -step : step);
}

void Input::scan_joystick(Hal& hal, EventList& out) {
  const Config& c = *cfg_;
  uint16_t raw[2] = {hal.joy_read_raw(0), hal.joy_read_raw(1)};
  s_.joy_raw[0] = raw[0];
  s_.joy_raw[1] = raw[1];
  // Calibra o centro nas primeiras 8 leituras (o stick está solto ao ligar).
  if (joy_cal_n_ < 8) {
    joy_cal_sum_[0] += raw[0];
    joy_cal_sum_[1] += raw[1];
    if (++joy_cal_n_ == 8) {
      for (int a = 0; a < 2; a++) {
        float ctr = (float)joy_cal_sum_[a] / 8.f;
        joy_center_[a] = (ctr > 1000.f && ctr < 3100.f) ? ctr : 2048.f;
      }
    }
    return;
  }
  float v[2];
  for (int a = 0; a < 2; a++) {
    float d = (float)raw[a] - joy_center_[a];
    float span = d > 0 ? 4095.f - joy_center_[a] : joy_center_[a];
    v[a] = clampf(d / (span > 1.f ? span : 1.f), -1.f, 1.f);
  }
  float x = c.joy_swap_xy ? v[1] : v[0];
  float y = c.joy_swap_xy ? v[0] : v[1];
  if (c.joy_invert_x) x = -x;
  if (c.joy_invert_y) y = -y;
  s_.joy_x = x;
  s_.joy_y = y;
  float mag = sqrtf(x * x + y * y);
  JoyDir dir = s_.joy_dir;
  if (dir == kDirCenter) {
    if (mag > c.joy_deadzone) dir = kDirUp;  // provisório, o ângulo decide abaixo
  } else if (mag < c.joy_deadzone * 0.75f) {
    dir = kDirCenter;
  }
  if (dir != kDirCenter) {
    float ang = atan2f(x, y) * 57.2957795f;  // 0 = cima, sentido horário
    if (ang < 0) ang += 360.f;
    int sector = (int)((ang + 22.5f) / 45.f) % 8;
    JoyDir cand = (JoyDir)(kDirUp + sector);
    if (s_.joy_dir != kDirCenter && cand != s_.joy_dir) {
      // Histerese angular: só troca de setor 7,5° além da fronteira.
      float center = (float)(s_.joy_dir - kDirUp) * 45.f;
      float diff = ang - center;
      while (diff > 180.f) diff -= 360.f;
      while (diff < -180.f) diff += 360.f;
      if (diff < 30.f && diff > -30.f) cand = s_.joy_dir;
    }
    dir = cand;
  }
  if (dir != s_.joy_dir) {
    s_.joy_dir = dir;
    out.push(kEvJoyDir, dir);
  }
}

uint8_t Input::battery_percent(uint16_t mv) {
  // Curva de descarga típica de LiPo em repouso (aproximada).
  static const uint16_t kMv[] = {3300, 3500, 3600, 3650, 3700, 3750, 3800, 3900, 4000, 4100, 4200};
  static const uint8_t kPct[] = {0, 5, 12, 20, 30, 40, 50, 65, 80, 90, 100};
  constexpr int n = sizeof(kMv) / sizeof(kMv[0]);
  if (mv <= kMv[0]) return 0;
  if (mv >= kMv[n - 1]) return 100;
  for (int i = 1; i < n; i++) {
    if (mv <= kMv[i]) {
      int span = kMv[i] - kMv[i - 1];
      return (uint8_t)(kPct[i - 1] + (kPct[i] - kPct[i - 1]) * (mv - kMv[i - 1]) / span);
    }
  }
  return 100;
}

void Input::scan_battery(Hal& hal) {
  const Config& c = *cfg_;
  if (c.battery_channel >= kMuxChannels) return;
  hal.mux_select(c.battery_channel, false);
  uint16_t raw = hal.mux_read_raw();
  s_.mux_raw[c.battery_channel] = raw;
  s_.last_channel = c.battery_channel;
  uint16_t mv = hal.raw_to_mv(raw);
  s_.battery_adc_mv = mv;
  float vbat = (float)mv * c.battery_divider;
  battery_filt_ = battery_filt_ <= 0 ? vbat : battery_filt_ + 0.2f * (vbat - battery_filt_);
  s_.battery_mv = (uint16_t)(battery_filt_ + 0.5f);
  s_.battery_pct = battery_percent(s_.battery_mv);
}

}  // namespace openchord
