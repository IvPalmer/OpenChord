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
  input_.init(cfg_, *hal_);
  engine_.init(cfg_, &synth_, &midi_);
  engine_.set_jack(input_.state().jack_inserted);
  engine_.load_store(store_buf_, hal_->storage_read(store_buf_, (int)sizeof store_buf_));
  draw_ui(display_, engine_.state(), input_.state(), engine_.flats());
}

void Device::control_tick() {
  events_.n = 0;
  input_.tick(*hal_, events_);
  for (int i = 0; i < events_.n; i++) engine_.handle(events_.ev[i], ms_);
  engine_.tick(input_.state(), ms_);
  // Slots e favoritos mudaram: grava, mas não a cada clique do encoder num favorito (nível 3).
  if (engine_.store_dirty() && engine_.state().menu_level != 3) {
    int n = engine_.save_store(store_buf_, (int)sizeof store_buf_);
    if (n > 0) hal_->storage_write(store_buf_, n);
    engine_.store_saved();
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
