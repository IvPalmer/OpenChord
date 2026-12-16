#include "engine.h"

#include "util.h"

namespace openchord {

static constexpr uint32_t kOverlayMs = 1500;

void Engine::init(const Config& cfg, Synth* synth, MidiOut* midi) {
  cfg_ = &cfg;
  synth_ = synth;
  midi_ = midi;
  s_ = EngineState();
  stack_n_ = 0;
  for (auto& f : fn_down_) f = false;
  enc_down_ = enc_used_ = false;
  bend_sent_ = 0;
  vib_sent_ = 0;
  send(kCmdVolume, 0, 0, s_.volume);
  for (int l = 0; l < kNumLayers; l++) {
    send(kCmdPreset, (uint8_t)l, 0, s_.sound[l]);
    send(kCmdBright, (uint8_t)l, 0, s_.bright[l]);
  }
}

void Engine::send(uint8_t type, uint8_t layer, uint8_t note, int value) {
  if (synth_) synth_->post(SynthCmd{type, layer, note, (int16_t)value});
}

uint8_t Engine::midi_ch(int layer) const {
  return layer == kLayerChord ? cfg_->midi_chord_channel : cfg_->midi_note_channel;
}

void Engine::show(Overlay o) {
  s_.overlay = o;
  s_.overlay_until = now_ + kOverlayMs;
}

static constexpr uint32_t kCenterGraceMs = 80;

void Engine::handle(const Event& ev, uint32_t now_ms) {
  now_ = now_ms;
  switch (ev.type) {
    case kEvKeyDown: key_down(ev.a); break;
    case kEvKeyUp: key_up(ev.a); break;
    case kEvFnDown:
      if (ev.a >= 0 && ev.a < kNumFn) { fn_down_[ev.a] = true; fn_used_[ev.a] = false; }
      break;
    case kEvFnUp:
      if (ev.a >= 0 && ev.a < kNumFn) {
        fn_down_[ev.a] = false;
        if (!fn_used_[ev.a]) fn_tap(ev.a);
      }
      break;
    case kEvEncTurn: enc_turn(ev.a); break;
    case kEvEncDown: enc_down_ = true; enc_used_ = false; break;
    case kEvEncUp:
      enc_down_ = false;
      if (!enc_used_) s_.overlay = kOvNone;  // clique curto fecha o aviso da tela
      break;
    case kEvJoyDir:
      s_.joy = (JoyDir)ev.a;
      if (s_.mode != kModeChord) break;
      center_pending_ = false;
      if (s_.chord_key >= 0 && s_.joy == kDirCenter && s_.chord_dir != kDirCenter) {
        // Volta ao centro com a tecla apertada: a tríade volta daqui a kCenterGraceMs, se a tecla
        // continuar apertada. Soltar tecla e joystick juntos mantém o tipo escolhido.
        center_pending_ = true;
        center_at_ = now_ms + kCenterGraceMs;
      } else if (s_.chord_key >= 0) {
        // Com a tecla do acorde apertada, o joystick troca o tipo na hora (sem redisparar).
        play_chord(s_.chord_key, false);
      } else if (s_.chord_latched && s_.joy != kDirCenter && s_.joy != s_.chord_dir) {
        // Acorde em hold: uma direção nova troca o tipo e fica. A volta da mola ao centro não
        // desfaz, senão soltar a tecla e o joystick juntos perderia o acorde escolhido.
        s_.chord_dir = s_.joy;
        revoice();
      }
      break;
    case kEvJoyClickDown: stop_all(); show(kOvStop); break;
    case kEvJack: s_.jack = ev.a != 0; show(kOvJack); break;
    default: break;
  }
}

void Engine::key_down(int k) {
  if (k < 0 || k >= cfg_->num_keys) return;
  key_mode_[k] = s_.mode;
  if (s_.mode == kModeChord) {
    int w = 0;  // tira k da pilha, se estiver, e põe no topo
    for (int i = 0; i < stack_n_; i++)
      if (stack_[i] != k) stack_[w++] = stack_[i];
    stack_n_ = w;
    stack_[stack_n_++] = (int8_t)k;
    play_chord(k, true);
  } else {
    if (s_.note_down[k]) return;
    const KeyDef& kd = cfg_->keys[k];
    int note = scale_note(s_.key, s_.scale, kd.degree, s_.note_octave + kd.octave, cfg_->note_base_note);
    s_.note_down[k] = true;
    s_.note_of_key[k] = (uint8_t)note;
    s_.last_note = (int16_t)note;
    send(kCmdNoteOn, kLayerNote, (uint8_t)note, cfg_->midi_velocity);
    midi_->note_on(midi_ch(kLayerNote), (uint8_t)note, cfg_->midi_velocity);
  }
}

void Engine::key_up(int k) {
  if (k < 0 || k >= cfg_->num_keys) return;
  if (key_mode_[k] == kModeChord) {
    int w = 0;
    for (int i = 0; i < stack_n_; i++)
      if (stack_[i] != k) stack_[w++] = stack_[i];
    stack_n_ = w;
    if (s_.chord_key != k) return;
    if (stack_n_ > 0) {
      play_chord(stack_[stack_n_ - 1], true);  // volta para a tecla ainda apertada
    } else if (s_.hold) {
      s_.chord_key = -1;
      s_.chord_latched = true;  // o acorde continua até o próximo ou o STOP
    } else {
      release_chord();
    }
  } else if (s_.note_down[k]) {
    s_.note_down[k] = false;
    send(kCmdNoteOff, kLayerNote, s_.note_of_key[k], 0);
    midi_->note_off(midi_ch(kLayerNote), s_.note_of_key[k]);
  }
}

void Engine::play_chord(int k, bool retrigger) {
  const KeyDef& kd = cfg_->keys[k];
  s_.chord_key = (int8_t)k;
  s_.chord_dir = s_.joy;
  s_.chord_key_octave = kd.octave;
  s_.chord = build_chord(s_.key, s_.scale, kd.degree, s_.joy);
  uint8_t notes[kMaxChordNotes];
  int base = cfg_->chord_base_note + 12 * (kd.octave + s_.chord_octave);
  int n = voice_chord(s_.chord, s_.key, s_.scale, base, cfg_->chord_bass, notes, kMaxChordNotes);
  set_chord_notes(notes, n, retrigger);
  s_.chord_on = true;
  s_.chord_latched = false;
}

// Refaz o acorde que está soando depois de mudar tom, escala ou oitava, sem redisparar.
void Engine::revoice() {
  if (!s_.chord_on) return;
  s_.chord = build_chord(s_.key, s_.scale, s_.chord.degree, s_.chord_dir);
  uint8_t notes[kMaxChordNotes];
  int base = cfg_->chord_base_note + 12 * (s_.chord_key_octave + s_.chord_octave);
  int n = voice_chord(s_.chord, s_.key, s_.scale, base, cfg_->chord_bass, notes, kMaxChordNotes);
  set_chord_notes(notes, n, false);
}

static bool contains(const uint8_t* a, int n, uint8_t v) {
  for (int i = 0; i < n; i++)
    if (a[i] == v) return true;
  return false;
}

void Engine::set_chord_notes(const uint8_t* notes, int n, bool retrigger) {
  uint8_t ch = midi_ch(kLayerChord);
  for (int i = 0; i < s_.chord_n; i++) {
    uint8_t old = s_.chord_notes[i];
    if (retrigger || !contains(notes, n, old)) {
      send(kCmdNoteOff, kLayerChord, old, 0);
      midi_->note_off(ch, old);
    }
  }
  for (int i = 0; i < n; i++) {
    if (retrigger || !contains(s_.chord_notes, s_.chord_n, notes[i])) {
      send(kCmdNoteOn, kLayerChord, notes[i], cfg_->midi_velocity);
      midi_->note_on(ch, notes[i], cfg_->midi_velocity);
    }
  }
  for (int i = 0; i < n; i++) s_.chord_notes[i] = notes[i];
  s_.chord_n = (uint8_t)n;
  chord_name(s_.chord, flats(), s_.chord_name, sizeof(s_.chord_name));
  roman_name(s_.chord, s_.chord_roman, sizeof(s_.chord_roman));
}

void Engine::release_chord() {
  uint8_t ch = midi_ch(kLayerChord);
  for (int i = 0; i < s_.chord_n; i++) {
    send(kCmdNoteOff, kLayerChord, s_.chord_notes[i], 0);
    midi_->note_off(ch, s_.chord_notes[i]);
  }
  s_.chord_n = 0;
  s_.chord_on = false;
  s_.chord_latched = false;
  s_.chord_key = -1;
}

void Engine::stop_all() {
  release_chord();
  stack_n_ = 0;
  for (int k = 0; k < kMaxKeys; k++) {
    if (!s_.note_down[k]) continue;
    s_.note_down[k] = false;
    midi_->note_off(midi_ch(kLayerNote), s_.note_of_key[k]);
  }
  send(kCmdAllOff, kLayerChord, 0, 0);
  send(kCmdAllOff, kLayerNote, 0, 0);
}

void Engine::fn_tap(int f) {
  switch (f) {
    case 0:  // cinza: HOLD
      s_.hold = !s_.hold;
      if (!s_.hold && s_.chord_latched) release_chord();
      show(kOvHold);
      break;
    case 1: {  // amarelo: próximo som da camada do modo
      int l = active_layer();
      s_.sound[l] = (uint8_t)((s_.sound[l] + 1) % kNumPresets);
      send(kCmdPreset, (uint8_t)l, 0, s_.sound[l]);
      show(kOvSound);
      break;
    }
    case 2:  // vermelho: ACORDE <-> NOTA. O acorde em hold continua.
      s_.mode = s_.mode == kModeChord ? kModeNote : kModeChord;
      if (s_.mode == kModeChord && (s_.bend || s_.vibrato)) {
        s_.bend = 0;
        s_.vibrato = 0;
      }
      show(kOvMode);
      break;
    default: break;
  }
}

void Engine::enc_turn(int d) {
  for (int f = 0; f < kNumFn; f++) {
    if (!fn_down_[f]) continue;
    fn_used_[f] = true;
    if (f == 0) {
      s_.volume = (uint8_t)clampi(s_.volume + 5 * d, 0, 100);
      send(kCmdVolume, 0, 0, s_.volume);
      show(kOvVolume);
    } else if (f == 1) {
      int l = active_layer();
      s_.bright[l] = (uint8_t)clampi(s_.bright[l] + 5 * d, 0, 100);
      send(kCmdBright, (uint8_t)l, 0, s_.bright[l]);
      show(kOvBright);
    } else {
      s_.chord_octave = (int8_t)clampi(s_.chord_octave + d, -2, 2);
      revoice();
      show(kOvChordOctave);
    }
    return;
  }
  if (enc_down_) {
    enc_used_ = true;
    s_.scale = (int8_t)(((s_.scale + d) % kNumScales + kNumScales) % kNumScales);
    revoice();
    show(kOvScale);
    return;
  }
  if (s_.mode == kModeChord) {
    s_.key = (int8_t)wrap12(s_.key + d);
    revoice();
    show(kOvKey);
  } else {
    s_.note_octave = (int8_t)clampi(s_.note_octave + d, -2, 2);
    show(kOvOctave);
  }
}

void Engine::tick(const InputState& in, uint32_t now_ms) {
  if (center_pending_ && (int32_t)(now_ms - center_at_) >= 0) {
    center_pending_ = false;
    if (s_.mode == kModeChord && s_.chord_key >= 0 && s_.joy == kDirCenter) play_chord(s_.chord_key, false);
  }
  now_ = now_ms;
  if (s_.overlay != kOvNone && (int32_t)(now_ms - s_.overlay_until) >= 0) s_.overlay = kOvNone;
  // Modo nota: o joystick vira bend (eixo X, ±2 semitons) e vibrato (para cima).
  int16_t bend = 0;
  uint8_t vib = 0;
  if (s_.mode == kModeNote) {
    float x = in.joy_x, y = in.joy_y;
    if (x > 0.08f || x < -0.08f) bend = (int16_t)clampi((int)(x * 8191.f), -8192, 8191);
    if (y > 0.15f) vib = (uint8_t)clampi((int)((y - 0.15f) / 0.85f * 100.f), 0, 100);
  }
  s_.bend = bend;
  s_.vibrato = vib;
  bool changed = (bend - bend_sent_ > 80 || bend_sent_ - bend > 80) || (bend == 0) != (bend_sent_ == 0) ||
                 (vib - vib_sent_ > 1 || vib_sent_ - vib > 1) || (vib == 0) != (vib_sent_ == 0);
  if (changed && now_ms - last_mod_ms_ >= 5) {
    last_mod_ms_ = now_ms;
    send(kCmdBend, kLayerNote, 0, bend);
    send(kCmdVibrato, kLayerNote, 0, vib);
    if (bend != bend_sent_) midi_->pitch_bend(midi_ch(kLayerNote), bend);
    if (vib != vib_sent_) midi_->control(midi_ch(kLayerNote), 1, (uint8_t)(vib * 127 / 100));
    bend_sent_ = bend;
    vib_sent_ = vib;
  }
}

}  // namespace openchord
