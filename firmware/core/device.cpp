#include "device.h"

namespace openchord {

static constexpr uint32_t kFrameMs = 40;  // 25 quadros por segundo

void Device::init(Hal* hal, const Config& cfg) {
  cfg_ = cfg;
  hal_ = hal;
  ms_ = 0;
  frame_id_ = 0;
  frame_hash_ = 0;
  midi_.clear();
  synth_.init();
  synth_.loop_alloc(cfg_.loop_seconds);  // uma vez; sem memória, o looper fica desligado
  input_.init(cfg_, *hal_);
  engine_.init(cfg_, &synth_, &midi_);
  engine_.set_jack(input_.state().jack_inserted);
  // Os sons primeiro: os presets conferem se o som de cada camada ainda é o do slot.
  engine_.load_store(store_buf_, hal_->storage_read(kStoreSounds, store_buf_, (int)sizeof store_buf_));
  engine_.load_presets(store_buf_, hal_->storage_read(kStorePresets, store_buf_, (int)sizeof store_buf_));
  engine_.load_seq(store_buf_, hal_->storage_read(kStoreSeq, store_buf_, (int)sizeof store_buf_));
  power_.init(ms_);
  sync_power();
  draw_ui(display_, engine_.state(), input_.state(), engine_.flats());
}

void Device::sync_power() {
  const InputState& in = input_.state();
  engine_.set_power(power_.state(), power_.battery(), in.battery_mv, in.battery_pct, in.usb_host, power_.blink(ms_));
}

void Device::control_tick() {
  events_.n = 0;
  input_.tick(*hal_, events_);
  const InputState& in = input_.state();
  // No repouso, a entrada que acorda (e o resto do gesto) não chega à lógica.
  for (int i = 0; i < events_.n; i++)
    if (power_.accept(events_.ev[i], ms_)) engine_.handle(events_.ev[i], ms_);
  if (power_.swallow_joy()) {  // o joystick que acordou não vira bend nem vibrato
    InputState still = in;
    still.joy_x = still.joy_y = 0;
    engine_.tick(still, ms_);
  } else {
    engine_.tick(in, ms_);
  }
  uint8_t blocks = engine_.sleep_blocks();
  if (synth_.active_voices(kLayerChord) || synth_.active_voices(kLayerNote)) blocks |= kBlockSound;
  if (in.usb_host) blocks |= kBlockUsb;
  power_.tick(ms_, blocks, in.battery_mv, engine_.dim_ms(), engine_.sleep_ms());
  if (power_.entered_low()) engine_.battery_low();
  if (power_.entered_shutdown()) engine_.shutdown();
  sync_power();
  // Slots, favoritos, presets, tempos e padrões do SEQ mudaram: grava, mas não a cada clique do encoder
  // num valor (nível 3), nem com o SEQ tocando (seq_dirty espera). Desligando pela bateria, grava na
  // hora (o SEQ já parou).
  bool now = engine_.state().menu_level != 3 || power_.state() >= kPowerShutdown;
  if (engine_.store_dirty() && now) {
    int n = engine_.save_store(store_buf_, (int)sizeof store_buf_);
    if (n > 0) hal_->storage_write(kStoreSounds, store_buf_, n);
    engine_.store_saved();
  }
  if (engine_.presets_dirty() && now) {
    int n = engine_.save_presets(store_buf_, (int)sizeof store_buf_);
    if (n > 0) hal_->storage_write(kStorePresets, store_buf_, n);
    engine_.presets_saved();
  }
  if (engine_.seq_dirty() && now) {
    int n = engine_.save_seq(store_buf_, (int)sizeof store_buf_);
    if (n > 0) hal_->storage_write(kStoreSeq, store_buf_, n);
    engine_.seq_saved();
  }
  if (ms_ % kFrameMs == 0) {
    draw_ui(display_, engine_.state(), input_.state(), engine_.flats());
    uint32_t h = 2166136261u;  // FNV-1a: só avisa a plataforma quando a tela mudou
    const uint8_t* fb = display_.buffer();
    for (int i = 0; i < Display::kBytes; i++) h = (h ^ fb[i]) * 16777619u;
    if (h != frame_hash_) { frame_hash_ = h; frame_id_++; }
  }
  ms_++;
}

}  // namespace openchord
