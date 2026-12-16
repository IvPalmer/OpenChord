#include "power.h"

#include "util.h"

namespace openchord {

const uint16_t kDimTimes[kNumDimTimes] = {10, 30, 60, 120, 300, 0};
const uint16_t kSleepTimes[kNumSleepTimes] = {60, 120, 300, 600, 1800, 0};

void time_text(int seconds, char* out, int max) {
  StrBuf b(out, max);
  if (seconds <= 0) b.add("nunca");
  else if (seconds < 60) b.add_int(seconds).add(" s");
  else b.add_int(seconds / 60).add(" min");
}

void battery_text(int mv, int pct, char* out, int max) {
  StrBuf b(out, max);
  int cv = mv % 1000 / 10;
  b.add_int(mv / 1000).put('.');
  if (cv < 10) b.put('0');
  b.add_int(cv).add("V ").add_int(pct).add("%");
}

static bool before(uint32_t now, uint32_t until) { return (int32_t)(now - until) < 0; }

void Power::init(uint32_t now_ms) {
  *this = Power();
  last_input_ = quiet_since_ = now_ms;
}

static bool is_press(const Event& ev) {
  switch (ev.type) {
    case kEvKeyDown:
    case kEvFnDown:
    case kEvEncDown:
    case kEvEncTurn:
    case kEvJoyClickDown: return true;
    case kEvJoyDir: return ev.a != kDirCenter;
    default: return false;
  }
}

// Guarda o que esta entrada apertou, para engolir o resto do gesto.
void Power::mark(const Event& ev, uint32_t now_ms) {
  switch (ev.type) {
    case kEvKeyDown: if (ev.a >= 0 && ev.a < 16) keys_ = (uint16_t)(keys_ | (1u << ev.a)); break;
    case kEvFnDown: if (ev.a >= 0 && ev.a < 8) fn_ = (uint8_t)(fn_ | (1u << ev.a)); break;
    case kEvEncDown: enc_ = true; break;
    case kEvEncTurn: enc_quiet_until_ = now_ms + kEncQuietMs; break;
    case kEvJoyClickDown: joy_click_ = true; break;
    case kEvJoyDir: if (ev.a != kDirCenter) swallow_joy_ = true; break;
    default: break;
  }
}

bool Power::accept(const Event& ev, uint32_t now_ms) {
  if (state_ >= kPowerShutdown) return ev.type == kEvJack;
  if (state_ == kPowerSleep) {
    // Acorda. A entrada não vale; o jack e o joystick voltando ao centro passam, porque só mudam o
    // estado (nada está soando no repouso) e a Engine precisa saber deles.
    state_ = kPowerAwake;
    last_input_ = quiet_since_ = now_ms;
    wake_until_ = now_ms + kWakeGraceMs;
    mark(ev, now_ms);
    return ev.type == kEvJack || (ev.type == kEvJoyDir && ev.a == kDirCenter);
  }
  bool swallow = false;
  if (before(now_ms, wake_until_) && is_press(ev)) {
    mark(ev, now_ms);  // outra tecla ou botão junto com a que acordou
    swallow = true;
  } else {
    switch (ev.type) {
      case kEvKeyUp:
        if (ev.a >= 0 && ev.a < 16 && (keys_ >> ev.a) & 1u) {
          keys_ = (uint16_t)(keys_ & ~(1u << ev.a));
          swallow = true;
        }
        break;
      case kEvFnUp:
        if (ev.a >= 0 && ev.a < 8 && (fn_ >> ev.a) & 1u) {
          fn_ = (uint8_t)(fn_ & ~(1u << ev.a));
          swallow = true;
        }
        break;
      case kEvEncUp:
        swallow = enc_;
        enc_ = false;
        break;
      case kEvEncTurn:
        // O giro que acordou continua até parar; com o encoder apertado desde o acordar, também.
        if (enc_ || before(now_ms, enc_quiet_until_)) {
          enc_quiet_until_ = now_ms + kEncQuietMs;
          swallow = true;
        }
        break;
      case kEvJoyClickUp:
        swallow = joy_click_;
        joy_click_ = false;
        break;
      case kEvJoyDir:
        // Até voltar ao centro; a volta passa (só acerta o estado).
        if (swallow_joy_) {
          if (ev.a == kDirCenter) swallow_joy_ = false;
          else swallow = true;
        }
        break;
      default: break;
    }
  }
  if (swallow) return false;
  last_input_ = now_ms;
  if (state_ == kPowerDim) state_ = kPowerAwake;
  return true;
}

void Power::tick(uint32_t now_ms, uint8_t blocks, uint16_t battery_mv, uint32_t dim_ms, uint32_t sleep_ms) {
  entered_low_ = entered_shutdown_ = false;
  if (state_ == kPowerShutdown) {
    if (!before(now_ms, shutdown_at_ + kShutdownMs)) state_ = kPowerOff;
    return;
  }
  if (state_ == kPowerOff) return;
  // Bateria. Ao ligar, o limiar do crítico é o de ligar de novo: sem carga a tensão sobe, e sem isso
  // o aparelho ligaria e desligaria sem parar.
  if (battery_mv > 0) {
    if (battery_mv >= kBatCriticalClearMv) started_ = true;
    uint16_t crit = started_ ? kBatCriticalMv : kBatCriticalClearMv;
    if (battery_mv <= crit) {
      if (!crit_pending_) { crit_pending_ = true; crit_since_ = now_ms; }
    } else {
      crit_pending_ = false;
    }
    if (battery_ == kBatteryOk && battery_mv <= kBatLowMv) {
      if (!low_pending_) { low_pending_ = true; low_since_ = now_ms; }
      if (now_ms - low_since_ >= kBatLowMs) {
        battery_ = kBatteryLow;
        entered_low_ = true;
      }
    } else {
      low_pending_ = false;
      if (battery_ == kBatteryLow && battery_mv >= kBatLowClearMv) battery_ = kBatteryOk;
    }
    if (crit_pending_ && now_ms - crit_since_ >= kBatCriticalMs) {
      battery_ = kBatteryCritical;
      state_ = kPowerShutdown;
      shutdown_at_ = now_ms;
      entered_shutdown_ = true;
      return;
    }
  }
  // Tela e repouso. Escurecer conta desde a última entrada; dormir, desde a última entrada ou desde
  // quando algo ainda impedia (a USB desligada não faz dormir na hora).
  blocks_ = blocks;
  if (blocks) quiet_since_ = now_ms;
  if (before(quiet_since_, last_input_)) quiet_since_ = last_input_;
  if (state_ == kPowerAwake && dim_ms && now_ms - last_input_ >= dim_ms) state_ = kPowerDim;
  if (state_ != kPowerSleep && sleep_ms && can_sleep(blocks) && now_ms - quiet_since_ >= sleep_ms) state_ = kPowerSleep;
}

}  // namespace openchord
