#include "engine.h"

#include "util.h"

namespace openchord {

static constexpr uint32_t kOverlayMs = 1500;
static constexpr uint32_t kMenuIdleMs = 8000;
static constexpr uint32_t kEncLongMs = 500;

const MenuPage kMenuPages[kNumMenuPages] = {
    {"ACORDE", 4, {kMiLead, kMiBass, kMiTwoKeys, kMiClearLocks}},
};

const char* menu_item_name(int id) {
  switch (id) {
    case kMiLead: return "conducao";
    case kMiBass: return "baixo";
    case kMiTwoKeys: return "2 teclas";
    case kMiClearLocks: return "limpar travas";
    default: return "";
  }
}

bool menu_item_is_action(int id) { return id == kMiClearLocks; }

void Engine::menu_value(const EngineState& e, int id, char* out, int max) {
  StrBuf b(out, max);
  switch (id) {
    case kMiLead: b.add(e.lead ? "ligada" : "deslig"); break;
    case kMiBass: b.add(e.bass == kBassOff ? "nenhum" : e.bass == kBassRoot ? "fundamental" : "inversao"); break;
    case kMiTwoKeys: b.add(e.two_key_slash ? "slash" : "troca"); break;
    default: break;
  }
}

void Engine::init(const Config& cfg, Synth* synth, MidiOut* midi) {
  cfg_ = &cfg;
  synth_ = synth;
  midi_ = midi;
  s_ = EngineState();
  s_.bass = cfg.chord_bass ? kBassRoot : kBassOff;
  stack_n_ = 0;
  pending_ = kPendNone;
  upper_n_ = 0;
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
static constexpr uint32_t kReleaseGraceMs = 80;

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
    case kEvEncDown:
      enc_down_ = true;
      enc_used_ = enc_long_ = false;
      enc_down_at_ = now_ms;
      break;
    case kEvEncUp:
      enc_down_ = false;
      if (!enc_used_ && !enc_long_) enc_click();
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
    case kEvJoyClickDown:
      if (s_.mode == kModeChord && s_.chord_key >= 0) {
        // Tecla apertada + direção + clique: trava esse tipo na tecla; no centro, destrava.
        s_.key_lock[s_.chord_key] = s_.joy;
        s_.edit_key = s_.chord_key;
        s_.chord_locked = s_.joy != kDirCenter;
        show(kOvLock);
        break;
      }
      stop_all();
      show(kOvStop);
      break;
    case kEvJack: s_.jack = ev.a != 0; show(kOvJack); break;
    default: break;
  }
}

void Engine::key_down(int k) {
  if (k < 0 || k >= cfg_->num_keys) return;
  key_mode_[k] = s_.mode;
  if (s_.mode == kModeChord) {
    pending_ = kPendNone;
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
    if (stack_n_ == 0) {
      // Soltou tudo: o acorde que soava (com o slash) fica no hold ou para.
      pending_ = kPendNone;
      if (!s_.chord_on || s_.chord_latched) return;
      if (s_.hold) {
        s_.chord_key = -1;
        s_.chord_latched = true;  // o acorde continua até o próximo ou o STOP
      } else {
        release_chord();
      }
    } else if (s_.chord_key == k) {
      pending_ = kPendReturn;  // volta para a tecla ainda apertada, se ela não soltar logo
      pending_at_ = now_ + kReleaseGraceMs;
    } else if (s_.slash_key == k) {
      pending_ = kPendUnslash;  // tira o baixo da tecla solta, se a outra não soltar logo
      pending_at_ = now_ + kReleaseGraceMs;
    }
  } else if (s_.note_down[k]) {
    s_.note_down[k] = false;
    send(kCmdNoteOff, kLayerNote, s_.note_of_key[k], 0);
    midi_->note_off(midi_ch(kLayerNote), s_.note_of_key[k]);
  }
}

// Tecla que dá o baixo quando k é a de cima de duas apertadas (-1 se não houver).
int Engine::slash_below(int k) const {
  if (!s_.two_key_slash || stack_n_ < 2 || stack_[stack_n_ - 1] != k) return -1;
  return stack_[stack_n_ - 2];
}

// Posição das vozes da tecla k: a inversão dela, ou a condução, ou a fundamental.
int Engine::choose_pos(int k) {
  if (s_.key_inv[k] > 0) return s_.key_inv[k] < s_.chord.n ? s_.key_inv[k] : s_.chord.n - 1;
  if (s_.lead) {
    const KeyDef& kd = cfg_->keys[k];
    int root = cfg_->chord_base_note + 12 * (kd.octave + s_.key_oct[k] + s_.chord_octave) +
               wrap12(s_.key) + s_.chord.root_off;
    return lead_position(s_.chord, root, upper_, upper_n_);
  }
  return 0;
}

void Engine::play_chord(int k, bool retrigger) {
  s_.chord_key = (int8_t)k;
  s_.chord_src = (int8_t)k;
  // Joystick fora do centro manda; no centro vale a trava da tecla.
  s_.chord_dir = s_.joy != kDirCenter ? s_.joy : s_.key_lock[k];
  s_.chord_locked = s_.joy == kDirCenter && s_.key_lock[k] != kDirCenter;
  s_.slash_key = (int8_t)slash_below(k);
  s_.chord = build_chord(s_.key, s_.scale, cfg_->keys[k].degree, s_.chord_dir);
  s_.chord_pos = (int8_t)choose_pos(k);
  voice_current(retrigger);
  s_.chord_on = true;
  s_.chord_latched = false;
}

// Monta as notas do acorde que soa (tecla, tipo, posição, baixo) e manda só o que mudou.
void Engine::voice_current(bool retrigger) {
  int k = s_.chord_src;
  if (k < 0) return;
  const KeyDef& kd = cfg_->keys[k];
  s_.chord = build_chord(s_.key, s_.scale, kd.degree, s_.chord_dir);
  int root = cfg_->chord_base_note + 12 * (kd.octave + s_.key_oct[k] + s_.chord_octave) +
             wrap12(s_.key) + s_.chord.root_off;
  int pos = clampi(s_.chord_pos, -s_.chord.n, s_.chord.n);
  uint8_t up[kMaxChordTones];
  int un = voice_position(s_.chord, root, pos, up, kMaxChordTones);
  // Baixo: a tecla de baixo do slash; senão, conforme o modo do baixo.
  int bass_pc = -1;
  if (s_.slash_key >= 0)
    bass_pc = build_chord(s_.key, s_.scale, cfg_->keys[s_.slash_key].degree, kDirCenter).root_pc;
  else if (s_.bass == kBassRoot) bass_pc = s_.chord.root_pc;
  else if (s_.bass == kBassInversion && un > 0) bass_pc = up[0] % 12;
  uint8_t notes[kMaxChordNotes] = {};
  int n = 0;
  if (bass_pc >= 0) {
    int bass = root - 12 + wrap12(bass_pc - s_.chord.root_pc);  // até uma oitava abaixo da fundamental
    while (un > 0 && bass >= up[0]) bass -= 12;
    if (bass >= 0) notes[n++] = (uint8_t)bass;
  }
  for (int i = 0; i < un && n < kMaxChordNotes; i++) notes[n++] = up[i];
  for (int i = 0; i < un; i++) upper_[i] = up[i];
  upper_n_ = un;
  set_chord_notes(notes, n, retrigger);
  // Nome: com a nota mais grave fora da fundamental, vira barra (C/E, F/A).
  int low_pc = bass_pc >= 0 ? bass_pc : (un > 0 ? up[0] % 12 : s_.chord.root_pc);
  StrBuf b(s_.chord_name, sizeof s_.chord_name);
  char base_name[16];
  chord_name(s_.chord, flats(), base_name, sizeof base_name);
  b.add(base_name);
  if (low_pc != s_.chord.root_pc) b.add("/").add(pc_name(low_pc, flats()));
  roman_name(s_.chord, s_.chord_roman, sizeof(s_.chord_roman));
}

// Refaz o acorde que está soando depois de mudar tom, escala, oitava ou baixo, sem redisparar.
void Engine::revoice() {
  if (!s_.chord_on) return;
  voice_current(false);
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
}

void Engine::clear_locks() {
  for (auto& l : s_.key_lock) l = kDirCenter;
  show(kOvLocksCleared);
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
  s_.chord_src = -1;
  s_.slash_key = -1;
  pending_ = kPendNone;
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
  if (s_.mode == kModeChord && s_.chord_key >= 0) {
    // Tecla de acorde apertada: o encoder ajusta só ela (mesmo com o menu aberto).
    int k = s_.chord_key;
    s_.edit_key = (int8_t)k;
    if (enc_down_) {
      enc_used_ = true;
      s_.key_oct[k] = (int8_t)clampi(s_.key_oct[k] + d, -2, 2);
      show(kOvKeyOctave);
    } else {
      s_.key_inv[k] = (int8_t)clampi(s_.key_inv[k] + d, 0, s_.chord.n - 1);
      s_.chord_pos = (int8_t)choose_pos(k);
      show(kOvInversion);
    }
    voice_current(false);
    return;
  }
  if (s_.menu_level) {
    if (enc_down_) enc_used_ = true;
    menu_turn(d);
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

// Clique curto do encoder: abre o menu, entra na página, entra no item ou confirma o valor.
void Engine::enc_click() {
  s_.overlay = kOvNone;
  s_.menu_until = now_ + kMenuIdleMs;
  switch (s_.menu_level) {
    case 0: s_.menu_level = 1; break;
    case 1: s_.menu_level = 2; s_.menu_item = 0; break;
    case 2: {
      int id = kMenuPages[s_.menu_page].items[s_.menu_item];
      if (menu_item_is_action(id)) {
        if (id == kMiClearLocks) clear_locks();
      } else {
        s_.menu_level = 3;
      }
      break;
    }
    default: s_.menu_level = 2; break;
  }
}

void Engine::menu_turn(int d) {
  s_.menu_until = now_ + kMenuIdleMs;
  const MenuPage& p = kMenuPages[s_.menu_page];
  if (s_.menu_level == 1) {
    s_.menu_page = (uint8_t)(((s_.menu_page + d) % kNumMenuPages + kNumMenuPages) % kNumMenuPages);
  } else if (s_.menu_level == 2) {
    s_.menu_item = (uint8_t)(((s_.menu_item + d) % p.n + p.n) % p.n);
  } else {
    switch (p.items[s_.menu_item]) {
      case kMiLead: s_.lead = !s_.lead; break;
      case kMiBass: set_bass(((s_.bass + d) % kBassCount + kBassCount) % kBassCount); break;
      case kMiTwoKeys: s_.two_key_slash = !s_.two_key_slash; break;
      default: break;
    }
  }
}

void Engine::menu_back() {
  if (s_.menu_level == 0) return;
  s_.menu_level--;
  s_.menu_until = now_ + kMenuIdleMs;
}

void Engine::tick(const InputState& in, uint32_t now_ms) {
  if (enc_down_ && !enc_used_ && !enc_long_ && now_ms - enc_down_at_ >= kEncLongMs) {
    enc_long_ = true;  // segurar parado: volta um nível do menu; o soltar não conta como clique
    now_ = now_ms;
    menu_back();
  }
  if (s_.menu_level && (int32_t)(now_ms - s_.menu_until) >= 0) s_.menu_level = 0;
  if (pending_ != kPendNone && (int32_t)(now_ms - pending_at_) >= 0) {
    Pending p = pending_;
    pending_ = kPendNone;
    now_ = now_ms;
    if (s_.mode == kModeChord && stack_n_ > 0) {
      int top = stack_[stack_n_ - 1];
      if (p == kPendReturn) {
        play_chord(top, true);  // volta para a tecla que ficou apertada
      } else if (s_.chord_key == top) {
        s_.slash_key = (int8_t)slash_below(top);
        voice_current(false);
      }
    }
  }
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
