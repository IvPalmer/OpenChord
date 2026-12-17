#include "engine.h"

#include <string.h>

#include "util.h"

namespace openchord {

static constexpr uint32_t kOverlayMs = 1500;
static constexpr uint32_t kMenuIdleMs = 8000;
static constexpr uint32_t kEncLongMs = 500;
static constexpr uint32_t kTapResetMs = 2000;
static constexpr uint32_t kFnLongMs = 500;       // pressão longa de um botão: consome o toque
static constexpr uint32_t kHoldShowMs = 150;     // o progresso do HOLD aparece depois disso
static constexpr uint32_t kCoincideMs = 30;      // tecla e botão juntos: vale tocar

// O estado de quando liga (memória estática: o EngineState inteiro não cabe bem na pilha da placa).
static const EngineState kDefaults;

#define P(sp) (kMiParam1 + (int)(sp))
const MenuPage kMenuPages[kNumMenuPages] = {
    {"TOCAR", 7, {kMiKey, kMiScale, kMiMode, kMiHold, kMiVolume, kMiChordOct, kMiNoteOct}, kNoParent},
    {"ACORDE", 8, {kMiLead, kMiBass, kMiTwoKeys, kMiEditKey, kMiKeyOct, kMiKeyInv, kMiKeyLock, kMiClearLocks}, kNoParent},
    {"MODO", 7, {kMiStrumMs, kMiStrumDir, kMiArpPattern, kMiArpDiv, kMiRepDiv, kMiRepGate, kMiSubSeq}, kNoParent},
    {"LOOP", 11, {kMiLoopTransport, kMiLoopStop, kMiLoopTrack, kMiLoopLevel, kMiLoopMute, kMiLoopPan, kMiLoopMaster,
                  kMiLoopBars, kMiLoopUndo, kMiLoopClear, kMiLoopClearAll}, kNoParent},
    {"TEMPO", 3, {kMiBpm, kMiTap, kMiClockOut}, kNoParent},
    {"SOM", 13, {kMiSoundChord, kMiSoundNote, kMiBrightChord, kMiBrightNote, kMiEditLayer, kMiSubOsc, kMiSubEnv,
                 kMiSubFilter, kMiSubLfo, kMiSubVoice, kMiSubFx, kMiSave, kMiSubFavs}, kNoParent},
    {"EFEITOS", 5, {kMiFxOn, kMiDlyDiv, kMiDlyFb, kMiDlyTone, kMiReverb}, kNoParent},
    {"JOYSTICK", 1, {kMiJoyMap}, kNoParent},
    {"PRESET", 2, {kMiPresetLoad, kMiPresetSave}, kNoParent},
    {"SISTEMA", 4, {kMiDimTime, kMiSleepTime, kMiBattery, kMiUsb}, kNoParent},
    // Subpáginas da SOM, na ordem de kMiSubOsc..kMiSubFavs.
    {"OSC", 12, {P(kSpWave1), P(kSpSemi1), P(kSpFine1), P(kSpLevel1), P(kSpWave2), P(kSpSemi2), P(kSpFine2),
                 P(kSpLevel2), P(kSpDetune), P(kSpPw), P(kSpFmRatio), P(kSpFmIndex)}, kPageSound},
    {"ENVELOPE", 4, {P(kSpAttack), P(kSpDecay), P(kSpSustain), P(kSpRelease)}, kPageSound},
    {"FILTRO", 2, {P(kSpCutoff), P(kSpReso)}, kPageSound},
    {"LFO", 3, {P(kSpLfoRate), P(kSpLfoDepth), P(kSpLfoDest)}, kPageSound},
    {"VOZ", 3, {P(kSpGlide), P(kSpWidth), P(kSpLevel)}, kPageSound},
    // Os efeitos do som: os inserts da camada (o chorus veio da VOZ) e o envio ao delay.
    {"EFEITOS", 8, {P(kSpDrive), P(kSpTape), P(kSpFlanger), P(kSpFlgRate), P(kSpFlgDepth), P(kSpFlgFb),
                    P(kSpChorus), P(kSpDelay)}, kPageSound},
    {"FAVORITOS", 7, {kMiFav1, kMiFav1 + 1, kMiFav1 + 2, kMiFav1 + 3, kMiFav1 + 4, kMiFav1 + 5, kMiFav1 + 6}, kPageSound},
    // Subpágina da MODO: o sequenciador.
    {"SEQ", 16, {kMiSeqTransport, kMiSeqStop, kMiSeqStepRec, kMiSeqCursor, kMiSeqLock, kMiSeqRest, kMiSeqTie,
                 kMiSeqCopy, kMiSeqLength, kMiSeqTrim, kMiSeqDiv, kMiSeqSwing, kMiSeqGate, kMiSeqPattern, kMiSeqClear,
                 kMiSeqClearAll}, kPageMode},
};
#undef P

const Division kDivisions[kNumDivisions] = {
    {"1/4", 96}, {"1/8", 48}, {"1/8t", 32}, {"1/16", 24}, {"1/16t", 16}, {"1/32", 12},
};

const char* mode_name(int m) {
  static const char* const kNames[kNumModes] = {"ACORDE", "NOTA", "STRUM", "ARP", "REPEAT", "SEQ", "LOOP"};
  return m >= 0 && m < kNumModes ? kNames[m] : "";
}

bool mode_ready(int m) { return m >= 0 && m < kNumModes; }  // todos existem (o LOOP sem memória, não)

const char* loop_state_name(int st) {
  static const char* const kNames[] = {"VAZIO", "ESPERA", "GRAVANDO", "TOCANDO", "SOMANDO", "PARADO"};
  return st >= 0 && st <= kLoopStopped ? kNames[st] : "";
}

const char* seq_state_name(int st) {
  static const char* const kNames[] = {"PARADO", "PASSO", "ESPERA", "TOCANDO", "GRAVANDO"};
  return st >= 0 && st <= kSqRec ? kNames[st] : "";
}

const char* control_hint(int control, int m) {
  if (m < 0 || m >= kNumModes) return "";
  if (control == kHintJoyClick) {
    if (m == kModeLoop) return "clique (ao soltar): arma, fecha o loop, soma na trilha, toca; segurar 0,5 s: para";
    if (m == kModeSeq)
      return "clique (ao soltar): toca e para; segurar 0,5 s: tocando, grava ao vivo e volta a só tocar "
             "(parado: passo a passo); HOLD + clique: liga; SOM + clique: pausa (segurar 0,5 s: apaga o padrão); "
             "no passo a passo, segurar ← →: o cursor";
    return "clique: STOP; com tecla: trava o acorde";
  }
  if (control == kHintModo) {
    if (m == kModeLoop) return "toque: próximo modo; + girar: trilha do loop (T1–T4)";
    if (m == kModeSeq) return "toque: próximo modo; + girar: passo do SEQ (o cursor, até o passo novo)";
    return "toque: próximo modo; + girar: parâmetro do modo";
  }
  return "";
}

const char* arp_pattern_name(int p) {
  static const char* const kNames[kNumArpPatterns] = {"sobe", "desce", "vaivem", "aleatorio", "+acorde"};
  return p >= 0 && p < kNumArpPatterns ? kNames[p] : "";
}

const char* menu_item_name(int id) {
  static const char* const kFavNames[kNumFavs] = {"fav 1", "fav 2", "fav 3", "fav 4", "fav 5", "fav 6", "fav 7"};
  if (id >= kMiFav1 && id <= kMiFavLast) return kFavNames[id - kMiFav1];
  if (id >= kMiParam1 && id <= kMiParamLast) return kParams[id - kMiParam1].name;
  switch (id) {
    case kMiKey: return "tom";
    case kMiScale: return "escala";
    case kMiMode: return "modo";
    case kMiHold: return "hold";
    case kMiVolume: return "volume";
    case kMiChordOct: return "oitava acorde";
    case kMiNoteOct: return "oitava notas";
    case kMiLead: return "conducao";
    case kMiBass: return "baixo";
    case kMiTwoKeys: return "2 teclas";
    case kMiEditKey: return "tecla";
    case kMiKeyOct: return "tecla oitava";
    case kMiKeyInv: return "tecla inversao";
    case kMiKeyLock: return "tecla trava";
    case kMiClearLocks: return "limpar travas";
    case kMiSoundChord: return "som acorde";
    case kMiSoundNote: return "som notas";
    case kMiBrightChord: return "brilho acorde";
    case kMiBrightNote: return "brilho notas";
    case kMiBpm: return "bpm";
    case kMiTap: return "tap";
    case kMiClockOut: return "clock out";
    case kMiStrumMs: return "strum veloc";
    case kMiStrumDir: return "strum direcao";
    case kMiArpPattern: return "arp padrao";
    case kMiArpDiv: return "arp divisao";
    case kMiRepDiv: return "repeat divisao";
    case kMiRepGate: return "repeat pulso";
    case kMiLoopTransport: return "transporte";
    case kMiLoopStop: return "parar";
    case kMiLoopTrack: return "trilha";
    case kMiLoopLevel: return "nivel";
    case kMiLoopMute: return "mudo";
    case kMiLoopPan: return "pan";
    case kMiLoopMaster: return "nivel loop";
    case kMiLoopBars: return "compassos";
    case kMiLoopUndo: return "desfazer";
    case kMiLoopClear: return "apagar trilha";
    case kMiLoopClearAll: return "apagar tudo";
    case kMiEditLayer: return "editar";
    case kMiSave: return "gravar em";
    case kMiSubOsc: return "osciladores";
    case kMiSubEnv: return "envelope";
    case kMiSubFilter: return "filtro";
    case kMiSubLfo: return "lfo";
    case kMiSubVoice: return "voz";
    case kMiSubFx: return "efeitos";
    case kMiSubFavs: return "favoritos";
    case kMiSubSeq: return "seq";
    case kMiSeqTransport: return "transporte";
    case kMiSeqStop: return "parar";
    case kMiSeqStepRec: return "gravar passo";
    case kMiSeqCursor: return "passo";
    case kMiSeqLock: return "passo trava";
    case kMiSeqRest: return "pausa";
    case kMiSeqTie: return "liga";
    case kMiSeqCopy: return "copiar passo";
    case kMiSeqLength: return "comprimento";
    case kMiSeqTrim: return "aparar";
    case kMiSeqDiv: return "divisao";
    case kMiSeqSwing: return "swing";
    case kMiSeqGate: return "gate";
    case kMiSeqPattern: return "padrao";
    case kMiSeqClear: return "apagar passo";
    case kMiSeqClearAll: return "apagar padrao";
    case kMiFxOn: return "efeitos";
    case kMiDlyDiv: return "delay divisao";
    case kMiDlyFb: return "delay retorno";
    case kMiDlyTone: return "delay cor";
    case kMiReverb: return "reverb";
    case kMiJoyMap: return "modo";
    case kMiPresetLoad: return "carregar";
    case kMiPresetSave: return "gravar";
    case kMiDimTime: return "escurecer";
    case kMiSleepTime: return "dormir";
    case kMiBattery: return "bateria";
    case kMiUsb: return "usb";
    default: return "";
  }
}

// A bateria e a USB só mostram: o clique não faz nada.
bool menu_item_is_action(int id) {
  return id == kMiClearLocks || id == kMiTap || id == kMiBattery || id == kMiUsb || menu_submenu(id) >= 0 ||
         id == kMiLoopTransport || id == kMiLoopStop || id == kMiLoopUndo || id == kMiLoopClear ||
         id == kMiLoopClearAll || id == kMiSeqTransport || id == kMiSeqStop || id == kMiSeqStepRec ||
         id == kMiSeqRest || id == kMiSeqTie || id == kMiSeqCopy || id == kMiSeqClear || id == kMiSeqClearAll ||
         id == kMiSeqTrim;
}

int menu_submenu(int id) { return id >= kMiSubOsc && id <= kMiSubSeq ? kNumRootPages + (id - kMiSubOsc) : -1; }

// ------------------------------------------------------------------ sons por id
bool sound_valid(const EngineState& e, int id) {
  if (id >= 0 && id < kNumFactory) return true;
  return is_user_sound(id) && e.user[id - kSoundUser].name[0] != 0;
}

const Sound& sound_of(const EngineState& e, int id) {
  if (!sound_valid(e, id)) return kFactory[0];
  return id < kNumFactory ? kFactory[id] : e.user[id - kSoundUser];
}

const char* sound_name(const EngineState& e, int id) { return sound_of(e, id).name; }

int next_sound(const EngineState& e, int id, int d) {
  uint8_t list[kNumFactory + kNumUserSlots];
  int n = 0, at = 0;
  for (int i = 0; i < kNumFactory; i++) list[n++] = (uint8_t)i;
  for (int i = 0; i < kNumUserSlots; i++)
    if (e.user[i].name[0]) list[n++] = (uint8_t)(kSoundUser + i);
  for (int i = 0; i < n; i++)
    if (list[i] == id) at = i;
  return list[((at + d) % n + n) % n];
}

void sound_label(const EngineState& e, int layer, char* out, int max) {
  StrBuf b(out, max);
  b.add(e.edit[layer].name);
  if (e.edited[layer]) b.add("*");
}

void slot_text(const EngineState& e, int slot, char* out, int max) {
  StrBuf b(out, max);
  slot = clampi(slot, 0, kNumUserSlots - 1);
  if (e.user[slot].name[0]) b.add(e.user[slot].name);
  else b.add("U").add_int(slot + 1).add(" vazio");
}

void preset_text(const EngineState& e, int p, char* out, int max) {
  StrBuf b(out, max);
  p = clampi(p, 0, kNumPresets - 1);
  const Preset& r = e.preset[p];
  b.add("P").add_int(p + 1).add(" ");
  if (!r.used) b.add("vazio");
  else b.add(r.sound[r.mode == kModeNote ? kLayerNote : kLayerChord].name);
}

void seq_step_text(const EngineState& e, int i, char* out, int max) {
  StrBuf b(out, max);
  const Pattern& p = e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)];
  const Step& st = p.step[clampi(i, 0, kSeqSteps - 1)];
  if (i >= p.length) {  // o passo novo, depois do último
    b.add("novo");
    return;
  }
  if (st.kind != kStepChord) {
    b.add(st.kind == kStepTie ? "liga" : "pausa");
    return;
  }
  // Como a tela das teclas: a grafia do acorde (um empréstimo tem a dele) e o baixo do slash na do tom.
  // A inversão não entra: com a condução, só se sabe tocando.
  Chord c = build_chord(e.key, e.scale, st.degree, (JoyDir)st.dir, st.map);
  bool fl = key_uses_flats(e.key, e.scale);
  char name[16];
  chord_name(c, chord_flats(c, fl), name, sizeof name);
  b.add(name);
  if (st.bass >= 0) {
    int pc = build_chord(e.key, e.scale, st.bass, kDirCenter).root_pc;
    if (pc != c.root_pc) b.add("/").add(pc_name(pc, fl));
  }
}

void Engine::menu_value(const EngineState& e, int id, char* out, int max) {
  StrBuf b(out, max);
  int k = clampi(e.edit_key, 0, kMaxKeys - 1);
  int lt = clampi(e.loop_track, 0, kLoopTracks - 1);
  const Pattern& sp = e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)];
  int cur = clampi(e.seq_cursor, 0, kSeqSteps - 1);
  if (id >= kMiFav1 && id <= kMiFavLast) {
    b.add(sound_name(e, e.fav[id - kMiFav1]));
    return;
  }
  if (id >= kMiParam1 && id <= kMiParamLast) {
    int sp = id - kMiParam1;
    param_text(sp, e.edit[clampi(e.edit_layer, 0, kNumLayers - 1)].v[sp], out, max);
    return;
  }
  if (menu_submenu(id) >= 0) {
    b.add(">");
    return;
  }
  switch (id) {
    case kMiKey: b.add(pc_name(e.key, key_uses_flats(e.key, e.scale))); break;
    case kMiScale: b.add(kScales[e.scale].name); break;
    case kMiMode: b.add(mode_name(e.mode)); break;
    case kMiHold: b.add(e.hold ? "ligado" : "deslig"); break;
    case kMiVolume: b.add_int(e.volume).add("%"); break;
    case kMiChordOct: b.add_signed(e.chord_octave); break;
    case kMiNoteOct: b.add_signed(e.note_octave); break;
    case kMiLead: b.add(e.lead ? "ligada" : "deslig"); break;
    case kMiBass: b.add(e.bass == kBassOff ? "nenhum" : e.bass == kBassRoot ? "fundamental" : "inversao"); break;
    case kMiTwoKeys: b.add(e.two_key_slash ? "slash" : "troca"); break;
    case kMiEditKey: b.add_int(k + 1); break;
    case kMiKeyOct: b.add_signed(e.key_oct[k]); break;
    case kMiKeyInv:
      if (e.key_inv[k] == 0) b.add(e.lead ? "auto" : "fund");
      else b.add_int(e.key_inv[k]).add("a");
      break;
    case kMiKeyLock: b.add(e.key_lock[k] == kDirCenter ? "solta" : joy_label(e.key_lock_map[k], e.key_lock[k])); break;
    case kMiSoundChord: sound_label(e, kLayerChord, out, max); break;
    case kMiSoundNote: sound_label(e, kLayerNote, out, max); break;
    case kMiEditLayer: b.add(e.edit_layer == kLayerChord ? "acorde" : "notas"); break;
    case kMiSave: slot_text(e, e.save_slot, out, max); break;
    case kMiBrightChord: b.add_int(e.bright[kLayerChord]).add("%"); break;
    case kMiBrightNote: b.add_int(e.bright[kLayerNote]).add("%"); break;
    case kMiBpm: b.add_int(e.bpm); break;
    case kMiClockOut: b.add(e.clock_out ? "ligado" : "deslig"); break;
    case kMiStrumMs: b.add_int(e.strum_ms).add(" ms"); break;
    case kMiStrumDir: b.add(e.strum_down ? "desce" : "sobe"); break;
    case kMiArpPattern: b.add(arp_pattern_name(e.arp_pattern)); break;
    case kMiArpDiv: b.add(kDivisions[e.arp_div].name); break;
    case kMiRepDiv: b.add(kDivisions[e.rep_div].name); break;
    case kMiRepGate: b.add_int(e.rep_gate).add("%"); break;
    case kMiLoopTransport: {
      static const char* const kLower[] = {"vazio", "espera", "gravando", "tocando", "somando", "parado"};
      b.add(!e.loop_ok ? "desligado" : e.loop_cue ? "espera" : e.loop <= kLoopStopped ? kLower[e.loop] : "");
      break;
    }
    case kMiLoopTrack:
      b.add("T").add_int(lt + 1);
      if (!((e.loop_content >> lt) & 1u)) b.add(" vazia");
      break;
    case kMiLoopLevel: b.add_int(e.loop_level[lt]).add("%"); break;
    case kMiLoopMute: b.add(e.loop_mute[lt] ? "sim" : "nao"); break;
    case kMiLoopPan:
      if (e.loop_pan[lt] == 0) b.add("C");
      else b.add(e.loop_pan[lt] < 0 ? "E" : "D").add_int(e.loop_pan[lt] < 0 ? -e.loop_pan[lt] : e.loop_pan[lt]);
      break;
    case kMiLoopMaster: b.add_int(e.loop_master).add("%"); break;
    case kMiLoopBars:
      if (e.loop_bars) b.add_int(e.loop_bars);
      else b.add("livre");
      break;
    case kMiLoopUndo:
      if (e.loop_undo) b.add("T").add_int(e.loop_rec + 1);
      else b.add("nada");
      break;
    case kMiLoopClear: b.add("T").add_int(lt + 1); break;
    case kMiFxOn: b.add(e.fx_on ? "ligados" : "deslig"); break;
    case kMiDlyDiv: b.add(kDelayDivs[clampi(e.dly_div, 0, kNumDelayDivs - 1)].name); break;
    case kMiDlyFb: b.add_int(e.dly_fb).add("%"); break;
    case kMiDlyTone: b.add_int(e.dly_tone).add("%"); break;
    case kMiReverb: b.add_int(e.reverb).add("%"); break;
    case kMiJoyMap: b.add(joy_map_name(e.joy_map)); break;
    case kMiPresetLoad:
    case kMiPresetSave: preset_text(e, e.preset_sel, out, max); break;
    case kMiDimTime: time_text(kDimTimes[clampi(e.dim_time, 0, kNumDimTimes - 1)], out, max); break;
    case kMiSleepTime: time_text(kSleepTimes[clampi(e.sleep_time, 0, kNumSleepTimes - 1)], out, max); break;
    case kMiBattery: battery_text(e.battery_mv, e.battery_pct, out, max); break;  // "3.85V 62%"
    case kMiUsb: b.add(e.usb ? "conectado" : "nao"); break;
    case kMiSeqTransport: {
      static const char* const kLower[] = {"parado", "passo", "espera", "tocando", "gravando"};
      b.add(e.seq <= kSqRec ? kLower[e.seq] : "");
      break;
    }
    case kMiSeqStepRec: b.add(e.seq == kSqStep ? "ligado" : "deslig"); break;
    case kMiSeqCursor: {
      // O número e o acorde; sem espaço para o baixo do slash (a linha tem 15 colunas para o valor),
      // fica só o acorde, que cabe (a tela do SEQ e o apagar mostram o nome inteiro).
      char t[24];
      seq_step_text(e, cur, t, sizeof t);
      b.add_int(cur + 1).add(" ");
      char* slash = strchr(t, '/');
      if (slash && b.len() + (int)strlen(t) > 15) *slash = 0;
      b.add(t);
      break;
    }
    case kMiSeqLock: {
      const Step& st = sp.step[cur];
      if (cur >= sp.length) b.add("novo");
      else if (st.kind != kStepChord) b.add(st.kind == kStepTie ? "liga" : "pausa");
      else b.add(st.dir == kDirCenter ? "solta" : joy_label(st.map, (JoyDir)st.dir));
      break;
    }
    case kMiSeqRest:
    case kMiSeqTie:
    case kMiSeqClear: b.add_int(cur + 1); break;
    case kMiSeqCopy: b.add_int(cur + 1).add(">").add_int((cur + 1) % clampi(sp.length, 1, kSeqSteps) + 1); break;
    case kMiSeqLength: b.add_int(sp.length); break;
    case kMiSeqTrim: {  // o comprimento e, com pausas no fim, o que fica: "8>4"
      int n = seq_trimmed(sp);
      b.add_int(sp.length);
      if (n != sp.length) b.add(">").add_int(n);
      break;
    }
    case kMiSeqDiv: b.add(kSeqDivs[clampi(sp.div, 0, kNumSeqDivs - 1)].name); break;
    case kMiSeqSwing:
      if (sp.swing <= kSeqSwingMin) b.add("reto");
      else b.add_int(sp.swing).add("%");
      break;
    case kMiSeqGate: b.add_int(sp.gate).add("%"); break;
    case kMiSeqPattern:
      b.put((char)('A' + clampi(e.seq_bank.active, 0, kSeqPatterns - 1)));
      if (!seq_has_chords(sp)) b.add(" vazio");
      break;
    case kMiSeqClearAll: b.put((char)('A' + clampi(e.seq_bank.active, 0, kSeqPatterns - 1))); break;
    default: break;
  }
}

void Engine::init(const Config& cfg, Synth* synth, MidiOut* midi) {
  cfg_ = &cfg;
  synth_ = synth;
  midi_ = midi;
  s_ = kDefaults;
  s_.bass = cfg.chord_bass ? kBassRoot : kBassOff;
  stack_n_ = 0;
  pending_ = kPendNone;
  upper_n_ = 0;
  for (int f = 0; f < kNumFn; f++) {
    fn_down_[f] = fn_used_[f] = fn_first_[f] = false;
    fn_key_[f] = -1;
  }
  for (auto& k : key_shift_) k = false;
  keys_down_ = 0;
  enc_down_ = enc_used_ = false;
  chord_bass_ = false;
  held_n_ = 0;
  arp_note_ = -1;
  strum_i_ = 0;
  seq_ms_ = seq_pos_ = seq_idx_ = 0;
  seq_gate_on_ = false;
  seq_last_ = -1;
  clk_ms_ = clk_acc_ = 0;
  tap_n_ = 0;
  mod_layer_ = kLayerNote;
  bend_sent_ = 0;
  vib_sent_ = dark_sent_ = 0;
  store_dirty_ = false;
  presets_dirty_ = false;
  resume_ = Preset{};
  fading_ = false;
  fade_sent_ = -1;
  clk_loop_ = clk_wait_ = false;
  clk_next_ = clk_cycle_ = 0;
  joy_down_ = joy_long_ = joy_rest_ = false;
  clk_seq_ = clk_seq_wait_ = false;
  sq_units_ = sq_wait_bar_ = 0;
  sq_off_ = 0;
  sq_lock_ = sq_gate_ = seq_owns_ = seq_dirty_ = false;
  sq_ms_ = sq_count_ = sq_phase_ = 0;
  sq_len_ = 1;
  sq_edit_ = -1;
  sq_dir_ = 0;
  s_.loop_ok = synth_ && synth_->looper().ok();
  loop_sent_ = synth_ ? synth_->looper().applied() : 0;
  loop_limits_ = synth_ ? synth_->looper().limits() : 0;
  loop_played_ = 0;
  loop_synced_ = true;
  send(kCmdVolume, 0, 0, s_.volume);
  send(kCmdTempo, 0, 0, s_.bpm);
  set_fx(kFxOn, s_.fx_on);
  set_fx(kFxDelayDiv, s_.dly_div);
  set_fx(kFxDelayFb, s_.dly_fb);
  set_fx(kFxDelayTone, s_.dly_tone);
  set_fx(kFxReverb, s_.reverb);
  for (int l = 0; l < kNumLayers; l++) {
    set_sound(l, s_.sound[l]);
    send(kCmdBright, (uint8_t)l, 0, s_.bright[l]);
  }
}

void Engine::set_jack(bool inserted) {
  s_.jack = inserted;
  send(kCmdJack, 0, 0, inserted ? 1 : 0);
}

void Engine::send(uint8_t type, uint8_t layer, uint8_t note, int value) {
  // Looper armado: a primeira nota que sai começa a gravação, no mesmo bloco de áudio que ela. Com o SEQ
  // tocando, não: ela começa na barra do SEQ (seq_bar).
  if (type == kCmdNoteOn && s_.loop == kLoopArmed && !seq_playing()) loop_begin();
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
      if (ev.a >= 0 && ev.a < kNumFn) fn_down(ev.a);
      break;
    case kEvFnUp:
      if (ev.a >= 0 && ev.a < kNumFn) fn_up(ev.a);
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
      // No passo a passo, sem tecla, ← e → segurados andam com o cursor (seq_dir_tick), e o joystick
      // não mexe no acorde (nem no que ficou em hold).
      if (s_.mode == kModeSeq && s_.seq == kSqStep && stack_n_ == 0) {
        seq_dir_start();
        break;
      }
      // No NOTA e no EXPRESSAO o joystick é contínuo (modulate): não mexe no acorde.
      if (s_.mode == kModeNote || !joy_map_types(s_.joy_map)) break;
      center_pending_ = false;
      if (s_.chord_key >= 0 && s_.joy == kDirCenter && s_.chord_dir != kDirCenter) {
        // Volta ao centro com a tecla apertada: a tríade volta daqui a kCenterGraceMs, se a tecla
        // continuar apertada. Soltar tecla e joystick juntos mantém o tipo escolhido.
        center_pending_ = true;
        center_at_ = now_ms + kCenterGraceMs;
      } else if (s_.chord_key >= 0) {
        // Com a tecla do acorde apertada, o joystick troca o tipo na hora (sem redisparar).
        play_chord(s_.chord_key, false);
      } else if (s_.chord_latched && s_.joy != kDirCenter &&
                 (s_.joy != s_.chord_dir || s_.chord_map != s_.joy_map)) {
        // Acorde em hold: uma direção nova troca o tipo e fica. A volta da mola ao centro não
        // desfaz, senão soltar a tecla e o joystick juntos perderia o acorde escolhido.
        s_.chord_dir = s_.joy;
        s_.chord_map = s_.joy_map;
        revoice();
      }
      break;
    case kEvJoyClickDown:
      // Combinação: o botão segurado não dispara o toque ao soltar.
      for (int f = 0; f < kNumFn; f++)
        if (fn_down_[f]) fn_used_[f] = true;
      if (fn_down_[2]) {
        tap();  // vermelho apertado: o clique é um toque do tap tempo
        break;
      }
      if (s_.mode == kModeSeq && fn_down_[0]) {
        seq_mark(kStepTie);  // HOLD + clique: liga, no aperto
        break;
      }
      if (s_.mode == kModeLoop || s_.mode == kModeSeq) {
        // No LOOP e no SEQ o clique é o transporte e vale ao soltar; segurar 0,5 s (joy_hold) para. A
        // trava fica no menu ACORDE (a do passo, em SEQ > passo trava). SOM + clique no SEQ também vale
        // ao soltar (pausa), para que segurar 0,5 s apague o padrão sem gravar a pausa antes.
        joy_down_ = true;
        joy_long_ = false;
        joy_at_ = now_ms;
        joy_mode_ = s_.mode;
        joy_rest_ = s_.mode == kModeSeq && fn_down_[1];
        break;
      }
      if (s_.mode != kModeNote && s_.chord_key >= 0) {
        // Tecla apertada + direção + clique: trava na tecla o que o modo do joystick produz ali (o
        // modo vai junto); no centro, destrava. No EXPRESSAO, que não escolhe acorde, destrava.
        JoyDir d = type_dir();
        s_.key_lock[s_.chord_key] = d;
        s_.key_lock_map[s_.chord_key] = d != kDirCenter ? s_.joy_map : (uint8_t)kMapDefault;
        s_.edit_key = s_.chord_key;
        s_.chord_locked = d != kDirCenter;
        show(kOvLock);
        break;
      }
      stop_all();
      show(kOvStop);
      break;
    case kEvJoyClickUp:
      if (!joy_down_) break;
      joy_down_ = false;
      if (s_.overlay == kOvLoop && s_.loop_msg == kLmHoldStop) s_.overlay = kOvNone;
      if (s_.overlay == kOvSeq && (s_.seq_msg == kSmHold || s_.seq_msg == kSmHoldClear)) s_.overlay = kOvNone;
      if (!joy_long_) {
        if (joy_rest_) seq_mark(kStepRest);  // SOM + clique: pausa
        else if (joy_mode_ == kModeSeq) seq_click();
        else loop_click();
      }
      break;
    case kEvJack: set_jack(ev.a != 0); show(kOvJack); break;
    default: break;
  }
}

void Engine::key_down(int k) {
  if (k < 0 || k >= cfg_->num_keys) return;
  keys_down_ = (uint16_t)(keys_down_ | (1u << k));
  key_at_ = now_;
  // Um botão segurado vira combinação: o toque dele não dispara ao soltar. Se ele veio primeiro (sem
  // tecla nenhuma) há mais de 30 ms, a tecla é uma escolha numerada e não toca. Mais perto que
  // isso, vale tocar: a tecla soa na hora e o atalho não vale.
  int pick = -1;
  for (int f = 0; f < kNumFn; f++) {
    if (!fn_down_[f]) continue;
    fn_used_[f] = true;
    if (!fn_first_[f]) continue;
    if (now_ - fn_at_[f] <= kCoincideMs) fn_first_[f] = false;  // juntos: o gesto todo é tocar
    else if (pick < 0) pick = f;
  }
  if (pick >= 0) {
    key_shift_[k] = true;
    shortcut(pick, cfg_->keys[k].degree);
    return;
  }
  key_mode_[k] = s_.mode;
  if (s_.mode != kModeNote) {
    pending_ = kPendNone;
    if (stack_n_ == 0) seq_key_start();  // gravando no SEQ: a primeira tecla escolhe o passo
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
  keys_down_ = (uint16_t)(keys_down_ & ~(1u << k));
  if (key_shift_[k]) {
    key_shift_[k] = false;
    return;
  }
  if (key_mode_[k] != kModeNote) {
    int w = 0;
    for (int i = 0; i < stack_n_; i++)
      if (stack_[i] != k) stack_[w++] = stack_[i];
    stack_n_ = w;
    if (stack_n_ == 0) {
      // Soltou tudo: o acorde que soava (com o slash) fica no hold ou para; o passo gravado fica.
      pending_ = kPendNone;
      sq_edit_ = -1;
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

// Posição das vozes: a inversão (da tecla ou do passo), ou a condução, ou a fundamental. oct: a oitava
// da tecla com o ajuste dela.
int Engine::pos_for(int inv, int oct) {
  if (inv > 0) return inv < s_.chord.n ? inv : s_.chord.n - 1;
  if (s_.lead) {
    int root = cfg_->chord_base_note + 12 * (oct + s_.chord_octave) + wrap12(s_.key) + s_.chord.root_off;
    return lead_position(s_.chord, root, upper_, upper_n_);
  }
  return 0;
}

int Engine::choose_pos(int k) { return pos_for(s_.key_inv[k], cfg_->keys[k].octave + s_.key_oct[k]); }

void Engine::play_chord(int k, bool retrigger) {
  seq_owns_ = false;
  s_.chord_key = (int8_t)k;
  s_.chord_src = (int8_t)k;
  // Joystick fora do centro manda (no modo ativo); no centro vale a trava da tecla (no modo dela).
  JoyDir d = type_dir();
  s_.chord_dir = d != kDirCenter ? d : s_.key_lock[k];
  s_.chord_map = d != kDirCenter ? s_.joy_map : s_.key_lock_map[k];
  s_.chord_locked = d == kDirCenter && s_.key_lock[k] != kDirCenter;
  s_.slash_key = (int8_t)slash_below(k);
  s_.chord = build_chord(s_.key, s_.scale, cfg_->keys[k].degree, s_.chord_dir, s_.chord_map);
  s_.chord_pos = (int8_t)choose_pos(k);
  voice_current(retrigger);
  s_.chord_on = true;
  s_.chord_latched = false;
}

// Monta as notas do acorde que soa (a tecla ou o passo do SEQ, tipo, posição, baixo) e manda só o que
// mudou. Gravando no SEQ, o acorde de uma tecla também vai para o passo dela.
void Engine::voice_current(bool retrigger) {
  int degree, oct, slash = -1;  // slash: grau da tecla que dá o baixo
  if (seq_owns_) {
    degree = sq_cur_.degree;
    oct = sq_cur_.octave;
    slash = sq_cur_.bass;
  } else {
    int k = s_.chord_src;
    if (k < 0) return;
    degree = cfg_->keys[k].degree;
    oct = cfg_->keys[k].octave + s_.key_oct[k];
    if (s_.slash_key >= 0) slash = cfg_->keys[s_.slash_key].degree;
  }
  s_.chord = build_chord(s_.key, s_.scale, degree, s_.chord_dir, s_.chord_map);
  int root = cfg_->chord_base_note + 12 * (oct + s_.chord_octave) + wrap12(s_.key) + s_.chord.root_off;
  int pos = clampi(s_.chord_pos, -s_.chord.n, s_.chord.n);
  uint8_t up[kMaxChordTones];
  int un = voice_position(s_.chord, root, pos, up, kMaxChordTones);
  // Baixo: a tecla de baixo do slash; senão, conforme o modo do baixo.
  int bass_pc = -1;
  if (slash >= 0)
    bass_pc = build_chord(s_.key, s_.scale, slash, kDirCenter).root_pc;
  else if (s_.bass == kBassRoot) bass_pc = s_.chord.root_pc;
  else if (s_.bass == kBassInversion && un > 0) bass_pc = up[0] % 12;
  uint8_t notes[kMaxChordNotes] = {};
  int n = 0;
  chord_bass_ = false;
  if (bass_pc >= 0) {
    int bass = root - 12 + wrap12(bass_pc - s_.chord.root_pc);  // até uma oitava abaixo da fundamental
    while (un > 0 && bass >= up[0]) bass -= 12;
    if (bass >= 0) {
      notes[n++] = (uint8_t)bass;
      chord_bass_ = true;
    }
  }
  for (int i = 0; i < un && n < kMaxChordNotes; i++) notes[n++] = up[i];
  for (int i = 0; i < un; i++) upper_[i] = up[i];
  upper_n_ = un;
  set_chord_notes(notes, n, retrigger);
  // Nome: com a nota mais grave fora da fundamental, vira barra (C/E, F/A). Um empréstimo tem a grafia
  // dele (Ab em dó maior, não G#); o baixo de outra tecla, a do tom.
  int low_pc = bass_pc >= 0 ? bass_pc : (un > 0 ? up[0] % 12 : s_.chord.root_pc);
  bool cf = chord_flats(s_.chord, flats());
  StrBuf b(s_.chord_name, sizeof s_.chord_name);
  char base_name[16];
  chord_name(s_.chord, cf, base_name, sizeof base_name);
  b.add(base_name);
  if (low_pc != s_.chord.root_pc) b.add("/").add(pc_name(low_pc, slash >= 0 ? flats() : cf));
  roman_name(s_.chord, s_.chord_roman, sizeof(s_.chord_roman));
  seq_capture();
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

// Guarda as notas do acorde e decide o que soa, conforme o estilo (o modo de acorde em uso).
void Engine::set_chord_notes(const uint8_t* notes, int n, bool retrigger) {
  bool was_on = s_.chord_on && s_.chord_n > 0;
  if (strum_i_ >= s_.chord_n) strum_i_ = n;  // strum acabado: o acorde novo soa inteiro
  for (int i = 0; i < n; i++) s_.chord_notes[i] = notes[i];
  s_.chord_n = (uint8_t)n;
  if (retrigger || !was_on) start_output(true);
  else update_output();
}

// Começa a tocar o acorde no estilo atual. retrigger: tecla nova, redispara tudo. Sem retrigger
// (troca de modo com o acorde soando), as notas sustentadas que continuam não são redisparadas.
void Engine::start_output(bool retrigger) {
  arp_off();
  seq_gate_on_ = false;
  switch (s_.style) {
    case kModeStrum:
      if (retrigger) {
        held_set(nullptr, 0, false);
        strum_i_ = 0;
        strum_at_ = now_;
        strum_run();
      } else {
        strum_i_ = s_.chord_n;
        held_set(s_.chord_notes, s_.chord_n, false);
      }
      break;
    case kModeArp:
      held_set(s_.chord_notes, s_.arp_pattern == kArpChord ? s_.chord_n : 0, retrigger);
      seq_start();
      break;
    case kModeRepeat:
      held_set(nullptr, 0, false);
      seq_start();
      break;
    default:
      held_set(s_.chord_notes, s_.chord_n, retrigger);
      break;
  }
}

// O acorde mudou sem redisparar (joystick, tom, inversão, baixo): o que soa acompanha.
void Engine::update_output() {
  switch (s_.style) {
    case kModeStrum: {
      // As notas que o strum já tocou viram as do acorde novo, nas mesmas posições.
      uint8_t notes[kMaxChordNotes] = {};
      int n = strum_i_ < s_.chord_n ? strum_i_ : s_.chord_n;
      for (int i = 0; i < n; i++) notes[i] = s_.chord_notes[strum_index(i)];
      held_set(notes, n, false);
      break;
    }
    case kModeArp:  // a nota do arpejo acaba no fim do passo; o próximo já usa o acorde novo
      if (s_.arp_pattern == kArpChord) held_set(s_.chord_notes, s_.chord_n, false);
      break;
    case kModeRepeat:
      if (seq_gate_on_) held_set(s_.chord_notes, s_.chord_n, false);
      break;
    default:
      held_set(s_.chord_notes, s_.chord_n, false);
      break;
  }
}

// Notas sustentadas da camada do acorde: desliga as que saem e liga as que entram. retrigger:
// desliga e liga tudo de novo.
void Engine::held_set(const uint8_t* notes, int n, bool retrigger) {
  uint8_t ch = midi_ch(kLayerChord);
  int w = 0;
  for (int i = 0; i < held_n_; i++) {
    uint8_t old = held_[i];
    if (retrigger || !contains(notes, n, old)) {
      send(kCmdNoteOff, kLayerChord, old, 0);
      midi_->note_off(ch, old);
    } else {
      held_[w++] = old;
    }
  }
  held_n_ = w;
  for (int i = 0; i < n; i++) held_on(notes[i]);
}

void Engine::held_on(uint8_t note) {
  if (contains(held_, held_n_, note) || held_n_ >= kMaxChordNotes) return;
  held_[held_n_++] = note;
  if (arp_note_ == note) {  // já soa como nota do arpejo: fica, agora sustentada
    arp_note_ = -1;
    return;
  }
  send(kCmdNoteOn, kLayerChord, note, cfg_->midi_velocity);
  midi_->note_on(midi_ch(kLayerChord), note, cfg_->midi_velocity);
}

void Engine::arp_on(uint8_t note) {
  if (contains(held_, held_n_, note)) return;  // já soa no acorde por baixo
  arp_note_ = note;
  send(kCmdNoteOn, kLayerChord, note, cfg_->midi_velocity);
  midi_->note_on(midi_ch(kLayerChord), note, cfg_->midi_velocity);
}

void Engine::arp_off() {
  if (arp_note_ < 0) return;
  send(kCmdNoteOff, kLayerChord, (uint8_t)arp_note_, 0);
  midi_->note_off(midi_ch(kLayerChord), (uint8_t)arp_note_);
  arp_note_ = -1;
}

// Ordem do strum: o baixo primeiro, depois as vozes de cima subindo ou descendo.
int Engine::strum_index(int i) const {
  if (!s_.strum_down) return i;
  int first = chord_bass_ ? 1 : 0;
  return i < first ? i : s_.chord_n - 1 - (i - first);
}

void Engine::strum_run() {
  while (strum_i_ < s_.chord_n && (int32_t)(now_ - strum_at_) >= 0) {
    held_on(s_.chord_notes[strum_index(strum_i_)]);
    strum_i_++;
    strum_at_ += s_.strum_ms;
  }
}

// Arpejo e repeat: o primeiro passo sai na hora; os outros, a cada divisão do BPM.
void Engine::seq_start() {
  seq_ms_ = now_;
  seq_pos_ = 0;
  seq_idx_ = 0;
  seq_last_ = -1;
  seq_step();
}

// Duração do passo, em pulsos × 60 000 (a unidade do acumulador: bpm × kPpq por ms).
uint32_t Engine::seq_len() const {
  return kDivisions[s_.style == kModeRepeat ? s_.rep_div : s_.arp_div].pulses * 60000u;
}

// Duração da nota: metade do passo no arpejo, o pulso do menu (10 a 90%) no repeat.
uint32_t Engine::seq_gate() const {
  uint32_t len = seq_len();
  return s_.style == kModeRepeat ? len / 100 * s_.rep_gate : len / 2;
}

// Um passo: no repeat, o acorde inteiro de novo; no arpejo, a próxima nota do padrão.
void Engine::seq_step() {
  seq_gate_on_ = true;
  if (s_.style == kModeRepeat) {
    held_set(s_.chord_notes, s_.chord_n, true);
    return;
  }
  arp_off();
  // O arpejo anda pelo acorde inteiro, de baixo para cima. No "+acorde", pelas vozes de cima uma
  // oitava acima, por cima do acorde que fica soando.
  bool over = s_.arp_pattern == kArpChord;
  int first = over && chord_bass_ ? 1 : 0;
  int m = s_.chord_n - first;
  if (m <= 0) return;
  uint32_t k = seq_idx_;
  int i;
  switch (s_.arp_pattern) {
    case kArpDown: i = m - 1 - (int)(k % (uint32_t)m); break;
    case kArpUpDown: {  // sem repetir as pontas: 0 1 2 3 2 1 0 1...
      int p = m > 1 ? 2 * m - 2 : 1;
      int j = (int)(k % (uint32_t)p);
      i = j < m ? j : p - j;
      break;
    }
    case kArpRandom:  // xorshift; nunca a mesma nota duas vezes seguidas
      rng_ ^= rng_ << 13;
      rng_ ^= rng_ >> 17;
      rng_ ^= rng_ << 5;
      i = (int)(rng_ % (uint32_t)m);
      if (m > 1 && i == seq_last_) i = (i + 1 + (int)((rng_ >> 8) % (uint32_t)(m - 1))) % m;
      break;
    default: i = (int)(k % (uint32_t)m); break;
  }
  seq_last_ = i;
  int note = s_.chord_notes[first + i] + (over ? 12 : 0);
  if (note > 127) note -= 12;
  arp_on((uint8_t)note);
}

void Engine::seq_gate_off() {
  seq_gate_on_ = false;
  if (s_.style == kModeRepeat) held_set(nullptr, 0, false);
  else arp_off();
}

// Relógio: SEQ, MIDI clock, strum e passos do arpejo e do repeat, a cada 1 ms. Os acumuladores são
// inteiros (bpm × pulsos por minuto contra 60 000 ms), então o tempo não escorrega; cada evento
// sai no primeiro ms depois da hora exata.
void Engine::run_tempo(uint32_t now_ms) {
  uint32_t dt = now_ms - clk_ms_;
  clk_ms_ = now_ms;
  seq_run(now_ms);  // antes do clock: o começo e as barras do SEQ decidem de onde vêm os pulsos
  if (s_.clock_out && clk_seq_) {
    // Com o SEQ andando, os pulsos seguem a posição dele (presa à do loop, se os dois andam).
    uint32_t target = (uint32_t)(sq_units_ / kSeqMidiUnits);
    while (clk_next_ <= target) {
      midi_->realtime(kMidiClock);
      clk_next_++;
    }
  } else if (s_.clock_out && (clk_loop_ || clk_wait_)) {
    // Com o loop andando, os pulsos seguem a posição dele: 96 por compasso a cada volta, e o start
    // no começo do loop (ou, ligando o clock com o loop tocando, no começo da próxima volta).
    if (loop_synced_ && loop_running()) {
      if (clk_wait_ && s_.loop_len) {
        uint32_t cycle = loop_played_ / s_.loop_len;
        if (cycle > clk_cycle_) loop_clock_start(cycle * 96u * (uint32_t)loop_bars_near(s_.loop_len, s_.bpm));
      }
      if (clk_loop_) {
        uint32_t target = loop_pulse();
        while (clk_next_ <= target) {
          midi_->realtime(kMidiClock);
          clk_next_++;
        }
      }
    }
  } else if (s_.clock_out && !clk_seq_wait_) {
    clk_acc_ += (uint32_t)s_.bpm * 24 * dt;
    while (clk_acc_ >= 60000) {
      clk_acc_ -= 60000;
      midi_->realtime(kMidiClock);
    }
  }
  uint32_t sdt = now_ms - seq_ms_;
  seq_ms_ = now_ms;
  if (!s_.chord_on) return;
  if (s_.style == kModeStrum) {
    strum_run();
    return;
  }
  if (s_.style != kModeArp && s_.style != kModeRepeat) return;
  seq_pos_ += (uint32_t)s_.bpm * kPpq * sdt;
  for (;;) {
    if (seq_gate_on_ && seq_pos_ >= seq_gate()) seq_gate_off();
    uint32_t len = seq_len();
    if (seq_pos_ < len) break;
    seq_pos_ = (seq_pos_ - len) % len;  // depois de trocar para uma divisão menor, um passo só
    seq_idx_++;
    seq_step();
  }
}

// Tap tempo: dois toques já valem, e o BPM é a média dos últimos intervalos. Uma pausa de mais de
// 2 s começa a contagem de novo.
void Engine::tap() {
  if (tempo_locked()) {
    loop_notice(kLmTempoLocked);
    return;
  }
  uint32_t dt = now_ - tap_last_;
  if (tap_n_ > 0 && dt > kTapResetMs) tap_n_ = 0;
  if (tap_n_ > 0) {
    for (int i = kTapIntervals - 1; i > 0; i--) tap_iv_[i] = tap_iv_[i - 1];
    tap_iv_[0] = (uint16_t)dt;
  }
  tap_last_ = now_;
  if (tap_n_ < 100) tap_n_++;
  int m = tap_n_ - 1 < kTapIntervals ? tap_n_ - 1 : kTapIntervals;
  uint32_t sum = 0;
  for (int i = 0; i < m; i++) sum += tap_iv_[i];
  if (m == 0 || sum == 0) {
    show(kOvTap);
    return;
  }
  set_bpm((int)((60000u * (uint32_t)m + sum / 2) / sum));
  show(kOvBpm);
}

void Engine::set_mode(int m) {
  if (m < 0 || m >= kNumModes) return;
  if (!mode_ready(m)) {
    soon(kSoonMode, m);
    return;
  }
  if (m == kModeLoop && !s_.loop_ok) {
    loop_notice(kLmNoMemory);
    return;
  }
  s_.mode = (Mode)m;
  // Sair do SEQ termina a gravação: o passo a passo para, e o ao vivo continua tocando.
  if (m != kModeSeq) {
    if (s_.seq == kSqStep) s_.seq = kSqStopped;
    else if (s_.seq == kSqRec) s_.seq = kSqPlay;
    sq_edit_ = -1;
  }
  if (s_.mode != kModeNote) {
    s_.bend = 0;
    s_.vibrato = 0;
    // O SEQ e o LOOP tocam no último estilo de acorde: o estilo só muda nos modos de acorde.
    if (s_.mode != kModeLoop && s_.mode != kModeSeq && s_.style != s_.mode) {
      // O acorde que soa (em hold) passa a sair no estilo novo, sem ser cortado.
      s_.style = s_.mode;
      if (s_.chord_on) start_output(false);
    }
  }
  show(kOvMode);
}

// O delay segue o tempo: a síntese recebe cada BPM novo (encoder, tap) e troca o tempo dos ecos com
// um crossfade.
// Com loop, o BPM fica travado: o comprimento é um número inteiro de compassos dele, e os ecos
// gravados estão nele.
void Engine::set_bpm(int bpm) {
  bpm = clampi(bpm, kBpmMin, kBpmMax);
  if (tempo_locked()) {
    if (bpm != s_.bpm) loop_notice(kLmTempoLocked);
    return;
  }
  s_.bpm = (uint16_t)bpm;
  send(kCmdTempo, 0, 0, s_.bpm);
}

void Engine::set_fx(int p, int v) {
  switch (p) {
    case kFxOn: s_.fx_on = v != 0; v = s_.fx_on; break;
    case kFxDelayDiv: v = s_.dly_div = (uint8_t)clampi(v, 0, kNumDelayDivs - 1); break;
    case kFxDelayFb: v = s_.dly_fb = (uint8_t)clampi(v, 0, 90); break;
    case kFxDelayTone: v = s_.dly_tone = (uint8_t)clampi(v, 0, 100); break;
    case kFxReverb: v = s_.reverb = (uint8_t)clampi(v, 0, 100); break;
    default: return;
  }
  send(kCmdFx, 0, (uint8_t)p, v);
}

void Engine::set_clock_out(bool on) {
  if (on == s_.clock_out) return;
  s_.clock_out = on;
  if (on) {
    clock_resume();
  } else {
    midi_->realtime(kMidiStop);
    clk_loop_ = clk_wait_ = clk_seq_ = clk_seq_wait_ = false;
  }
}

// O clock ligou (ou o SEQ parou antes de o start sair): com o SEQ tocando, o start sai na próxima barra
// dele; com o loop andando, no começo da próxima volta; sem nada andando, agora.
void Engine::clock_resume() {
  if (seq_playing()) {
    clk_seq_wait_ = true;
    clk_loop_ = clk_wait_ = false;
  } else if (loop_running()) {
    clk_wait_ = true;
    clk_loop_ = false;
    clk_cycle_ = s_.loop_len ? loop_played_ / s_.loop_len : 0;
  } else {
    midi_->realtime(kMidiStart);
    midi_->realtime(kMidiClock);  // o primeiro pulso sai junto com o start: é o tempo 1
    clk_ms_ = now_;
    clk_acc_ = 0;
  }
}

void Engine::set_strum(int ms, bool down) {
  s_.strum_ms = (uint8_t)clampi(ms, kStrumMsMin, kStrumMsMax);
  s_.strum_down = down;
}

void Engine::set_arp(int pattern, int div) {
  bool was_over = s_.arp_pattern == kArpChord;
  s_.arp_pattern = (uint8_t)(pattern < 0 || pattern >= kNumArpPatterns ? kArpUp : pattern);
  s_.arp_div = (uint8_t)clampi(div, 0, kNumDivisions - 1);
  bool over = s_.arp_pattern == kArpChord;
  // Entrar ou sair do "+acorde" com o arpejo tocando liga ou desliga o acorde por baixo.
  if (s_.chord_on && s_.style == kModeArp && over != was_over)
    held_set(s_.chord_notes, over ? s_.chord_n : 0, false);
}

void Engine::set_repeat(int div, int gate) {
  s_.rep_div = (uint8_t)clampi(div, 0, kNumDivisions - 1);
  s_.rep_gate = (uint8_t)clampi(gate, 10, 90);
}

// Vermelho + encoder: o parâmetro do modo.
void Engine::mode_param(int d) {
  switch (s_.mode) {
    case kModeNote:
      s_.note_octave = (int8_t)clampi(s_.note_octave + d, -2, 2);
      show(kOvOctave);
      break;
    case kModeStrum:
      set_strum(s_.strum_ms + 5 * d, s_.strum_down);
      show(kOvModeParam);
      break;
    case kModeArp:
      set_arp(s_.arp_pattern, s_.arp_div + d);
      show(kOvModeParam);
      break;
    case kModeRepeat:
      set_repeat(s_.rep_div + d, s_.rep_gate);
      show(kOvModeParam);
      break;
    case kModeSeq:  // o cursor
      seq_move(d);
      seq_notice(kSmCursor, s_.seq_cursor);
      break;
    case kModeLoop: loop_select(d); break;  // trilha
    default:
      s_.chord_octave = (int8_t)clampi(s_.chord_octave + d, -2, 2);
      revoice();
      show(kOvChordOctave);
      break;
  }
}

void Engine::clear_locks() {
  for (auto& l : s_.key_lock) l = kDirCenter;
  for (auto& m : s_.key_lock_map) m = kMapDefault;
  show(kOvLocksCleared);
}

void Engine::set_joy_map(int m) {
  s_.joy_map = (uint8_t)(m < 0 || m >= kNumJoyMaps ? kMapDefault : m);
}

void Engine::release_chord() {
  seq_owns_ = false;
  arp_off();
  held_set(nullptr, 0, false);
  seq_gate_on_ = false;
  strum_i_ = 0;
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

// Botão apertado: o gesto depende do que já estava apertado.
//   tecla apertada há menos de 30 ms: tocar; o botão não faz atalho nem ajuste (só + girar);
//   tecla de acorde segurada antes: o toque ajusta aquela tecla (com duas, a de cima);
//   nenhuma tecla: a próxima tecla é uma escolha numerada.
void Engine::fn_down(int f) {
  fn_down_[f] = true;
  fn_used_[f] = false;
  fn_first_[f] = false;
  fn_key_[f] = -1;
  fn_at_[f] = now_;
  if (!keys_down_) fn_first_[f] = true;
  else if (now_ - key_at_ <= kCoincideMs) fn_used_[f] = true;
  else if (s_.mode != kModeNote && s_.chord_key >= 0) fn_key_[f] = s_.chord_key;
}

// Botão solto: o toque dispara aqui, se nada o consumiu e se não foi uma pressão longa.
void Engine::fn_up(int f) {
  fn_down_[f] = false;
  if (fn_used_[f] || now_ - fn_at_[f] >= kFnLongMs) return;
  if (fn_key_[f] >= 0) key_edit(f, fn_key_[f]);
  else fn_tap(f);
}

// Pressão longa do cinza com uma tecla de acorde segurada: o progresso aparece na tela e, em 0,5 s,
// o HOLD liga ou desliga (sem mexer na oitava). Os outros botões só perdem o toque.
void Engine::fn_long(uint32_t now_ms) {
  if (!fn_down_[0] || fn_used_[0] || fn_key_[0] < 0) {
    if (s_.overlay == kOvHoldPress) s_.overlay = kOvNone;  // soltou, girou ou virou combinação
    return;
  }
  uint32_t t = now_ms - fn_at_[0];
  if (t >= kFnLongMs) {
    fn_used_[0] = true;
    set_hold(!s_.hold);
  } else if (t >= kHoldShowMs) {
    s_.hold_press = (uint8_t)(t * 100 / kFnLongMs);
    show(kOvHoldPress);
  }
}

// Tecla primeiro, botão depois: cinza e vermelho mudam a oitava da tecla, amarelo a inversão.
void Engine::key_edit(int f, int k) {
  if (f == 1) key_inversion(k, 1);
  else key_octave(k, f == 0 ? -1 : 1);
}

// Botão primeiro, tecla depois: a tecla (grau 0..6) escolhe uma opção numerada.
void Engine::shortcut(int f, int degree) {
  switch (f) {
    case 0:  // cinza + 1–4: preset
      if (degree < 4) load_preset(degree);
      break;
    case 1:  // SOM + 1–7: favorito na camada do modo
      if (degree < kNumFavs) {
        set_sound(active_layer(), s_.fav[degree]);
        s_.ov_arg = (int8_t)degree;
        show(kOvFav);
      }
      break;
    default:  // vermelho + 1–7: modo
      set_mode(degree);
      break;
  }
}

void Engine::key_octave(int k, int d) {
  s_.key_oct[k] = (int8_t)clampi(s_.key_oct[k] + d, -2, 2);
  s_.edit_key = (int8_t)k;
  revoice_key(k);
  show(kOvKeyOctave);
}

// Próxima inversão, em ciclo, contando a fundamental (0). O número de posições vem do acorde da
// tecla: o que soa, ou o que ela tocaria agora (com a trava dela).
void Engine::key_inversion(int k, int d) {
  int n = key_chord_n(k);
  s_.key_inv[k] = (int8_t)(((s_.key_inv[k] + d) % n + n) % n);
  s_.edit_key = (int8_t)k;
  revoice_key(k);
  show(kOvInversion);
}

int Engine::key_chord_n(int k) const {
  if (s_.chord_on && s_.chord_src == k) return s_.chord.n;
  return build_chord(s_.key, s_.scale, cfg_->keys[k].degree, s_.key_lock[k], s_.key_lock_map[k]).n;
}

void Engine::set_key_lock(int k, JoyDir dir, int map) {
  if (map < 0 || map >= kNumJoyMaps || !joy_map_types(map)) dir = kDirCenter;
  s_.key_lock[k] = dir;
  s_.key_lock_map[k] = dir != kDirCenter ? (uint8_t)map : (uint8_t)kMapDefault;
  s_.edit_key = (int8_t)k;
  // O acorde dessa tecla soando com o joystick no centro segue a trava nova.
  if (s_.chord_on && s_.chord_src == k && type_dir() == kDirCenter) {
    s_.chord_dir = dir;
    s_.chord_map = s_.key_lock_map[k];
    s_.chord_locked = dir != kDirCenter;
    s_.chord_pos = (int8_t)choose_pos(k);
    voice_current(false);
  }
}

// O acorde que soa vem da tecla k: refaz com a oitava e a inversão novas, sem redisparar.
void Engine::revoice_key(int k) {
  if (!s_.chord_on || s_.chord_src != k) return;
  s_.chord_pos = (int8_t)choose_pos(k);
  voice_current(false);
}

void Engine::set_hold(bool on) {
  s_.hold = on;
  if (!on && s_.chord_latched) release_chord();
  show(kOvHold);
}

void Engine::set_volume(int v) {
  s_.volume = (uint8_t)clampi(v, 0, 100);
  send(kCmdVolume, 0, 0, s_.volume);
}

// Põe o som id na camada (o que estava sendo editado nela é descartado) e manda todos os parâmetros.
void Engine::set_sound(int layer, int id) {
  if (layer < 0 || layer >= kNumLayers) return;
  if (!sound_valid(s_, id)) id = 0;
  s_.sound[layer] = (uint8_t)id;
  s_.edit[layer] = sound_of(s_, id);
  s_.edited[layer] = false;
  if (synth_) synth_->post_sound((uint8_t)layer, s_.edit[layer]);
  if (layer == s_.edit_layer) default_save_slot();
}

// Um parâmetro do som da camada, ouvido na hora.
void Engine::set_param(int layer, int p, int v) {
  if (layer < 0 || layer >= kNumLayers || p < 0 || p >= kNumSoundParams) return;
  v = clampi(v, kParams[p].min, kParams[p].max);
  Sound& snd = s_.edit[layer];
  if (snd.v[p] == v) return;
  snd.v[p] = (int16_t)v;
  s_.edited[layer] = true;
  send(kCmdParam, (uint8_t)layer, (uint8_t)p, v);
}

// Slot que o item "gravar em" sugere: o do som da camada, se for do usuário; senão o primeiro livre.
void Engine::default_save_slot() {
  int id = s_.sound[s_.edit_layer];
  if (is_user_sound(id)) { s_.save_slot = (uint8_t)(id - kSoundUser); return; }
  for (int i = 0; i < kNumUserSlots; i++)
    if (!s_.user[i].name[0]) { s_.save_slot = (uint8_t)i; return; }
  s_.save_slot = 0;
}

// Grava o som da camada do editor no slot: o nome vira "U3 " + o nome de origem (sem o "Un " de um
// slot), e a camada passa a usar o slot.
void Engine::save_user(int slot) {
  if (slot < 0 || slot >= kNumUserSlots) return;
  int layer = s_.edit_layer;
  Sound snd = s_.edit[layer];
  const char* base = snd.name;
  if (base[0] == 'U' && base[1] >= '1' && base[1] <= '9' && base[2] == ' ') base += 3;
  char name[kSoundName];
  StrBuf b(name, sizeof name);
  b.add("U").add_int(slot + 1).add(" ").add(base);
  for (int i = 0; i < kSoundName; i++) snd.name[i] = name[i];
  s_.user[slot] = snd;
  s_.edit[layer] = snd;
  s_.sound[layer] = (uint8_t)(kSoundUser + slot);
  s_.edited[layer] = false;
  store_dirty_ = true;
  s_.ov_arg = (int8_t)slot;
  show(kOvSaved);
}

int Engine::save_store(uint8_t* out, int max) {
  for (int i = 0; i < kNumUserSlots; i++) io_.slot[i] = s_.user[i];
  for (int i = 0; i < kNumFavs; i++) io_.fav[i] = s_.fav[i];
  return store_encode(io_, out, max);
}

// Lê os slots e os favoritos gravados. Dados ausentes, corrompidos ou de outra versão: fica tudo
// como no init (slots vazios, favoritos de fábrica). Favorito que aponta para um slot vazio volta ao
// de fábrica daquela posição.
void Engine::load_store(const uint8_t* in, int n) {
  for (int i = 0; i < kNumUserSlots; i++) io_.slot[i] = s_.user[i];
  for (int i = 0; i < kNumFavs; i++) io_.fav[i] = s_.fav[i];
  if (!store_decode(in, n, io_)) return;
  for (int i = 0; i < kNumUserSlots; i++) s_.user[i] = io_.slot[i];
  for (int i = 0; i < kNumFavs; i++) s_.fav[i] = sound_valid(s_, io_.fav[i]) ? io_.fav[i] : kDefaults.fav[i];
  default_save_slot();
}

void Engine::set_bright(int layer, int v) {
  s_.bright[layer] = (uint8_t)clampi(v, 0, 100);
  send_bright(layer);
}

// O brilho que a síntese recebe: o escolhido, menos o filtro fechando do EXPRESSAO na camada do acorde.
void Engine::send_bright(int layer) {
  int v = s_.bright[layer];
  if (layer == kLayerChord) v = v * (100 - s_.darken) / 100;
  send(kCmdBright, (uint8_t)layer, 0, v);
}

// Próximo modo pronto na direção d (o LOOP sem memória fica de fora). O acorde em hold continua.
void Engine::step_mode(int d) {
  int m = s_.mode;
  do m = ((m + d) % kNumModes + kNumModes) % kNumModes;
  while (!mode_ready(m) || (m == kModeLoop && !s_.loop_ok));
  set_mode(m);
}

// ------------------------------------------------------------------ presets
// Tudo o que o preset guarda, do estado de agora (preset.h).
void Engine::capture(Preset& p) const {
  p = Preset{};
  p.used = true;
  p.key = s_.key;
  p.scale = s_.scale;
  p.mode = s_.mode;
  p.style = s_.style;
  p.bpm = s_.bpm;
  p.strum_ms = s_.strum_ms;
  p.strum_down = s_.strum_down;
  p.arp_pattern = s_.arp_pattern;
  p.arp_div = s_.arp_div;
  p.rep_div = s_.rep_div;
  p.rep_gate = s_.rep_gate;
  p.chord_octave = s_.chord_octave;
  p.note_octave = s_.note_octave;
  p.lead = s_.lead;
  p.bass = s_.bass;
  p.two_key_slash = s_.two_key_slash;
  p.fx_on = s_.fx_on;
  p.dly_div = s_.dly_div;
  p.dly_fb = s_.dly_fb;
  p.dly_tone = s_.dly_tone;
  p.reverb = s_.reverb;
  p.joy_map = s_.joy_map;
  for (int k = 0; k < kMaxKeys; k++) {
    p.key_oct[k] = s_.key_oct[k];
    p.key_inv[k] = s_.key_inv[k];
    p.key_lock[k] = s_.key_lock[k];
    p.key_lock_map[k] = s_.key_lock_map[k];
  }
  for (int l = 0; l < kNumLayers; l++) {
    p.bright[l] = s_.bright[l];
    p.sound_id[l] = s_.sound[l];
    p.sound[l] = s_.edit[l];
  }
}

static bool same_sound(const Sound& a, const Sound& b) {
  for (int i = 0; i < kSoundName; i++) {
    if (a.name[i] != b.name[i]) return false;
    if (!a.name[i]) break;
  }
  for (int k = 0; k < kNumSoundParams; k++)
    if (a.v[k] != b.v[k]) return false;
  return true;
}

// Põe o preset em tudo, pelas mesmas funções do menu (a síntese recebe cada ajuste). O acorde em hold
// continua, no tom, nas oitavas e no estilo novos, como quando o SOM ou o MODO mudam com ele soando.
void Engine::apply(const Preset& p) {
  s_.key = (int8_t)wrap12(p.key);
  s_.scale = (int8_t)clampi(p.scale, 0, kNumScales - 1);
  // Os parâmetros dos modos antes do estilo: trocar de estilo recomeça a saída com eles.
  set_strum(p.strum_ms, p.strum_down);
  set_arp(p.arp_pattern, p.arp_div);
  set_repeat(p.rep_div, p.rep_gate);
  // Um modo que não existe (ou o LOOP sem memória) cai no ACORDE. O estilo (o acorde por baixo do NOTA,
  // do SEQ e do LOOP) é sempre um modo de acorde.
  Mode m = p.mode < kNumModes && mode_ready(p.mode) && (p.mode != kModeLoop || s_.loop_ok) ? (Mode)p.mode : kModeChord;
  Mode st = p.style < kNumModes && mode_ready(p.style) && p.style != kModeNote && p.style != kModeLoop &&
                    p.style != kModeSeq
                ? (Mode)p.style : kModeChord;
  if (m != kModeSeq) {
    if (s_.seq == kSqStep) s_.seq = kSqStopped;
    else if (s_.seq == kSqRec) s_.seq = kSqPlay;
  }
  if (m != kModeNote) {
    if (m != kModeLoop && m != kModeSeq) st = m;
    s_.bend = 0;
    s_.vibrato = 0;
  }
  s_.mode = m;
  if (s_.style != st) {
    s_.style = st;
    if (s_.chord_on) start_output(false);
  }
  if (!tempo_locked()) set_bpm(p.bpm);  // com loop, o BPM fica
  s_.chord_octave = (int8_t)clampi(p.chord_octave, -2, 2);
  s_.note_octave = (int8_t)clampi(p.note_octave, -2, 2);
  s_.lead = p.lead;
  s_.bass = p.bass < kBassCount ? p.bass : (uint8_t)kBassRoot;
  s_.two_key_slash = p.two_key_slash;
  set_fx(kFxOn, p.fx_on);
  set_fx(kFxDelayDiv, p.dly_div);
  set_fx(kFxDelayFb, p.dly_fb);
  set_fx(kFxDelayTone, p.dly_tone);
  set_fx(kFxReverb, p.reverb);
  set_joy_map(p.joy_map);
  for (int k = 0; k < kMaxKeys; k++) {
    s_.key_oct[k] = (int8_t)clampi(p.key_oct[k], -2, 2);
    s_.key_inv[k] = (int8_t)clampi(p.key_inv[k], 0, kMaxChordTones - 1);
    // Trava fora da faixa, ou num modo que não escolhe acorde: sem trava.
    bool ok = p.key_lock[k] < kDirCount && p.key_lock_map[k] < kNumJoyMaps && joy_map_types(p.key_lock_map[k]);
    s_.key_lock[k] = ok ? (JoyDir)p.key_lock[k] : kDirCenter;
    s_.key_lock_map[k] = ok && s_.key_lock[k] != kDirCenter ? p.key_lock_map[k] : (uint8_t)kMapDefault;
  }
  // Sons por valor. Se o som do id não for mais o gravado (slot regravado ou apagado), a camada fica
  // com o gravado e o "*" de editado.
  for (int l = 0; l < kNumLayers; l++) {
    int id = p.sound_id[l];
    if (id >= kNumFactory && !is_user_sound(id)) id = 0;
    s_.sound[l] = (uint8_t)id;
    s_.edit[l] = p.sound[l];
    sound_clamp(s_.edit[l]);
    s_.edited[l] = !sound_valid(s_, id) || !same_sound(sound_of(s_, id), s_.edit[l]);
    if (synth_) synth_->post_sound((uint8_t)l, s_.edit[l]);
    set_bright(l, p.bright[l]);
  }
  default_save_slot();
  if (s_.chord_on && s_.chord_src >= 0) {
    s_.chord_pos = (int8_t)choose_pos(s_.chord_src);
    voice_current(false);
  }
}

// HOLD + 1–4 e o item "carregar". Um preset vazio só avisa: nada muda.
void Engine::load_preset(int p) {
  if (p < 0 || p >= kNumPresets) return;
  s_.ov_arg = (int8_t)p;
  if (!s_.preset[p].used) {
    show(kOvPresetEmpty);
    return;
  }
  apply(s_.preset[p]);
  s_.preset_sel = (uint8_t)p;
  show(kOvPreset);
}

void Engine::save_preset(int p) {
  if (p < 0 || p >= kNumPresets) return;
  capture(s_.preset[p]);
  s_.preset_sel = (uint8_t)p;
  presets_dirty_ = true;
  s_.ov_arg = (int8_t)p;
  show(kOvPresetSaved);
}

int Engine::save_presets(uint8_t* out, int max) {
  for (int i = 0; i < kNumPresets; i++) pio_.preset[i] = s_.preset[i];
  pio_.resume = resume_;
  pio_.dim_time = s_.dim_time;
  pio_.sleep_time = s_.sleep_time;
  return preset_encode(pio_, out, max);
}

// Lê P1–P4, a sessão e os tempos do SISTEMA. Ausente, corrompido ou de versão mais nova: presets
// vazios e os tempos de fábrica, sem mexer nos sons do usuário (que estão no outro bloco). Uma sessão
// salva na bateria crítica volta agora e sai do bloco: só uma vez.
void Engine::load_presets(const uint8_t* in, int n) {
  static const PresetBank kNone = {};
  pio_ = kNone;
  if (!preset_decode(in, n, pio_)) return;
  for (int i = 0; i < kNumPresets; i++) s_.preset[i] = pio_.preset[i];
  set_times(pio_.dim_time, pio_.sleep_time);
  resume_ = pio_.resume;
  if (resume_.used) {
    apply(resume_);
    resume_.used = false;
    presets_dirty_ = true;
    show(kOvResumed);
  }
}

// ------------------------------------------------------------------ energia
uint8_t Engine::sleep_blocks() const {
  uint8_t b = 0;
  bool notes = false;
  for (int k = 0; k < kMaxKeys; k++) notes = notes || s_.note_down[k];
  if (s_.chord_on || notes || held_n_ > 0 || arp_note_ >= 0) b |= kBlockSound;
  if (s_.chord_on && (s_.style == kModeArp || s_.style == kModeRepeat ||
                      (s_.style == kModeStrum && strum_i_ < s_.chord_n)))
    b |= kBlockRunning;
  if (transport_active()) b |= kBlockTransport;
  if (s_.clock_out) b |= kBlockClock;
  return b;
}

void Engine::set_times(int dim, int sleep) {
  s_.dim_time = (uint8_t)clampi(dim, 0, kNumDimTimes - 1);
  s_.sleep_time = (uint8_t)clampi(sleep, 0, kNumSleepTimes - 1);
}

void Engine::set_power(uint8_t state, uint8_t battery, uint16_t mv, uint8_t pct, bool usb, bool blink) {
  s_.power = state;
  s_.battery = battery;
  s_.battery_mv = mv;
  s_.battery_pct = pct;
  s_.usb = usb;
  s_.blink = blink;
}

void Engine::battery_low() { show(kOvBattery); }

static constexpr uint32_t kFadeMs = 300;

void Engine::shutdown() {
  capture(resume_);
  presets_dirty_ = true;
  s_.menu_level = 0;
  s_.confirm = false;
  s_.overlay = kOvNone;
  set_clock_out(false);
  seq_stop();   // o padrão já está na flash (o que mudou grava agora, parado)
  loop_stop();  // o loop para; o deep sleep apaga a PSRAM, então ele se perde
  stop_all();
  fading_ = true;
  fade_at_ = now_;
  fade_sent_ = -1;
}

// ------------------------------------------------------------------ looper
void Engine::loop_cmd(uint8_t op, uint8_t track, int value) {
  if (synth_ && synth_->post(SynthCmd{kCmdLoop, track, op, (int16_t)value})) {
    loop_sent_++;
    loop_synced_ = false;
  }
}

void Engine::loop_notice(LoopMsg m, int arg) {
  s_.loop_msg = m;
  s_.ov_arg = (int8_t)arg;
  show(kOvLoop);
}

// O clique do joystick no LOOP (e LOOP > transporte): VAZIO → ESPERA → (primeira nota) GRAVANDO →
// TOCANDO ⇄ SOMANDO; PARADO → TOCANDO do começo. Na ESPERA, o clique desarma.
void Engine::loop_click() {
  if (!s_.loop_ok) {
    loop_notice(kLmNoMemory);
    return;
  }
  switch (s_.loop) {
    case kLoopEmpty: s_.loop = kLoopArmed; break;
    case kLoopArmed: s_.loop = kLoopEmpty; break;
    case kLoopRec: loop_cmd(kLoopOpClose, 0, 0); break;  // o áudio fecha no compasso mais perto
    case kLoopPlay:
      s_.loop_rec = s_.loop_track;
      loop_cmd(kLoopOpDub, s_.loop_track, 0);
      s_.loop = kLoopDub;
      break;
    case kLoopDub:
      loop_cmd(kLoopOpPunchOut, 0, 0);
      s_.loop = kLoopPlay;
      break;
    case kLoopStopped:
      // Com o SEQ tocando, o loop começa do quadro 0 na próxima barra dele (seq_bar).
      if (seq_playing()) s_.loop_cue = true;
      else loop_play_now();
      break;
    default: break;
  }
  if (s_.menu_level) loop_notice(kLmState);
}

void Engine::loop_play_now() {
  loop_cmd(kLoopOpPlay, 0, 0);
  s_.loop = kLoopPlay;
  if (s_.clock_out) loop_clock_start(0);
}

// Segurar o clique 0,5 s (e LOOP > parar): para. Na ESPERA, desarma; na primeira gravação, fecha no
// compasso mais perto e para. Esperando a barra do SEQ para tocar, desiste.
void Engine::loop_stop() {
  if (s_.loop_cue) {
    s_.loop_cue = false;
    if (s_.menu_level) loop_notice(kLmState);
    return;
  }
  switch (s_.loop) {
    case kLoopArmed: s_.loop = kLoopEmpty; break;
    case kLoopRec:
    case kLoopPlay:
    case kLoopDub:
      loop_cmd(kLoopOpStop, 0, 0);
      s_.loop = kLoopStopped;
      loop_clock_stop();
      break;
    default: return;
  }
  if (s_.menu_level) loop_notice(kLmState);
}

// A primeira nota com o looper armado: a gravação começa nela (quadro 0, tempo 1 do compasso 1).
void Engine::loop_begin() {
  s_.loop = kLoopRec;
  s_.loop_rec = s_.loop_track;
  loop_cmd(kLoopOpRec, s_.loop_track, s_.loop_bars);
  if (s_.clock_out) loop_clock_start(0);
}

// MODO + girar e LOOP > trilha. Gravando, a trilha não muda (o aviso diz em qual está gravando).
void Engine::loop_select(int d) {
  if (s_.loop == kLoopRec || s_.loop == kLoopDub) {
    loop_notice(kLmRecTrack, s_.loop_rec);
    return;
  }
  s_.loop_track = (uint8_t)clampi(s_.loop_track + d, 0, kLoopTracks - 1);
  loop_notice(kLmTrack, s_.loop_track);
}

void Engine::loop_set(int op, int t, int v) {
  t = clampi(t, 0, kLoopTracks - 1);
  switch (op) {
    case kLoopOpLevel: v = s_.loop_level[t] = (uint8_t)clampi(v, 0, 100); break;
    case kLoopOpMute: s_.loop_mute[t] = v != 0; v = s_.loop_mute[t]; break;
    case kLoopOpPan: v = s_.loop_pan[t] = (int8_t)clampi(v, -kLoopPanMax, kLoopPanMax); break;
    case kLoopOpMaster: v = s_.loop_master = (uint8_t)clampi(v, 0, 100); break;
    default: return;
  }
  loop_cmd((uint8_t)op, (uint8_t)t, v);
}

void Engine::loop_clear(int t) {
  t = clampi(t, 0, kLoopTracks - 1);
  if (!((s_.loop_content >> t) & 1u)) {
    loop_notice(kLmEmptyTrack, t);
    return;
  }
  loop_cmd(kLoopOpClear, (uint8_t)t, 0);
  s_.loop_mute[t] = false;
  s_.loop_content = (uint8_t)(s_.loop_content & ~(1u << t));
  if (s_.loop == kLoopRec || !s_.loop_content) {
    s_.loop = kLoopEmpty;
    loop_clock_stop();
  } else if (s_.loop == kLoopDub && s_.loop_rec == t) {
    s_.loop = kLoopPlay;
  }
  loop_notice(kLmCleared, t);
}

void Engine::loop_clear_all() {
  if (!s_.loop_content && s_.loop != kLoopRec) {
    if (s_.loop == kLoopArmed) s_.loop = kLoopEmpty;
    loop_notice(kLmEmptyTrack, -1);
    return;
  }
  loop_cmd(kLoopOpClearAll, 0, 0);
  for (auto& m : s_.loop_mute) m = false;
  s_.loop_content = 0;
  s_.loop = kLoopEmpty;
  loop_clock_stop();
  loop_notice(kLmCleared, -1);
}

// LOOP > desfazer: a trilha da última gravação volta ao que era antes dela. Gravando, para e descarta.
void Engine::loop_undo() {
  if (!s_.loop_undo && s_.loop != kLoopRec) {
    loop_notice(kLmNothing);
    return;
  }
  loop_cmd(kLoopOpUndo, 0, 0);
  if (s_.loop == kLoopRec) {
    s_.loop = kLoopEmpty;
    loop_clock_stop();
  } else if (s_.loop == kLoopDub) {
    s_.loop = kLoopPlay;
  }
  s_.loop_undo = false;
  loop_notice(kLmUndo, s_.loop_rec);
}

// Pulso do MIDI clock na posição do loop, contado desde o começo dele: exatamente 96 por compasso a
// cada volta. Na primeira gravação aberta, no BPM desde a primeira nota.
uint32_t Engine::loop_pulse() const {
  uint32_t len = s_.loop_len;
  if (!len) return (uint32_t)((uint64_t)loop_played_ * s_.bpm / 120000u);
  uint32_t c = 96u * (uint32_t)loop_bars_near(len, s_.bpm);
  uint32_t cycle = loop_played_ / len, pos = loop_played_ % len;
  return cycle * c + (uint32_t)((uint64_t)pos * c / len);
}

void Engine::loop_clock_start(uint32_t pulse) {
  if (clk_seq_) return;  // o SEQ andando manda no clock: o loop começa numa barra dele, sem start
  midi_->realtime(kMidiStart);
  midi_->realtime(kMidiClock);
  clk_next_ = pulse + 1;
  clk_loop_ = true;
  clk_wait_ = false;
}

// O loop parou (ou se apagou): o clock manda o stop e volta a correr livre no BPM.
void Engine::loop_clock_stop() {
  if (clk_loop_ && s_.clock_out) midi_->realtime(kMidiStop);
  clk_loop_ = clk_wait_ = false;
  clk_ms_ = now_;
  clk_acc_ = 0;
}

// Lê o que o áudio publicou. O estado só vale quando ele já aplicou o último comando mandado; até
// lá fica o que a lógica previu. A ESPERA só existe aqui.
void Engine::loop_sync() {
  if (!synth_ || !s_.loop_ok) return;
  const Looper& lp = synth_->looper();
  loop_synced_ = lp.applied() == loop_sent_;
  if (!loop_synced_) return;
  bool was = loop_running();
  uint8_t st = lp.state();
  if (!(st == kLoopEmpty && s_.loop == kLoopArmed)) s_.loop = st;
  s_.loop_rec = lp.rec_track();
  s_.loop_content = lp.content();
  s_.loop_undo = lp.can_undo();
  s_.loop_len = lp.length();
  loop_played_ = lp.played();
  s_.loop_pos = s_.loop_len ? loop_played_ % s_.loop_len : loop_played_;
  if (was && !loop_running()) loop_clock_stop();
  if (!loop_running() && s_.loop != kLoopStopped) s_.loop_cue = false;
  uint32_t lim = lp.limits();
  if (lim != loop_limits_) {
    loop_limits_ = lim;
    loop_notice(kLmLimit, loop_bars_near(s_.loop_len, s_.bpm));
  }
}

// O clique do joystick segurado no LOOP e no SEQ: o progresso a partir de 150 ms e, em 0,5 s, o
// segurar (no LOOP, para; no SEQ, seq_hold: grava ao vivo ou volta a só tocar, e parado, entra no
// passo a passo ou sai dele; com SOM, apaga o padrão, como SEQ > apagar padrao, sem a confirmação).
void Engine::joy_hold(uint32_t now_ms) {
  if (!joy_down_ || joy_long_) return;
  uint32_t t = now_ms - joy_at_;
  bool seq = joy_mode_ == kModeSeq;
  bool shown = seq || s_.loop == kLoopArmed || loop_running();
  if (t >= kFnLongMs) {
    joy_long_ = true;
    if (s_.overlay == kOvLoop && s_.loop_msg == kLmHoldStop) s_.overlay = kOvNone;
    if (s_.overlay == kOvSeq && (s_.seq_msg == kSmHold || s_.seq_msg == kSmHoldClear)) s_.overlay = kOvNone;
    if (joy_rest_) seq_clear_all();
    else if (seq) seq_hold();
    else loop_stop();
  } else if (t >= kHoldShowMs && shown) {
    s_.hold_press = (uint8_t)(t * 100 / kFnLongMs);
    if (seq) seq_notice(joy_rest_ ? kSmHoldClear : kSmHold);
    else loop_notice(kLmHoldStop);
  }
}

// ------------------------------------------------------------------ sequenciador
void Engine::seq_notice(SeqMsg m, int arg) {
  s_.seq_msg = m;
  s_.ov_arg = (int8_t)arg;
  show(kOvSeq);
}

// O clique do joystick no SEQ (e SEQ > transporte) toca e para: PARADO e PASSO → TOCANDO do passo 1
// (com o padrão vazio, do PARADO entra no PASSO, e do PASSO volta ao PARADO); TOCANDO, GRAVANDO ou
// ESPERA → para.
void Engine::seq_click() {
  bool any = seq_has_chords(pat());
  switch (s_.seq) {
    case kSqStopped:
      if (any) seq_begin();
      else seq_enter_step();
      break;
    case kSqStep:
      if (any) seq_begin();
      else s_.seq = kSqStopped;
      break;
    default: seq_stop(); break;
  }
  if (s_.menu_level) seq_notice(kSmState);
}

// Segurar o clique 0,5 s: tocando, a gravação ao vivo liga ou desliga (TOCANDO ⇄ GRAVANDO); parado,
// entra no passo a passo ou sai dele; na ESPERA, desiste (para).
void Engine::seq_hold() {
  switch (s_.seq) {
    case kSqStopped: seq_enter_step(); break;
    case kSqStep: s_.seq = kSqStopped; break;
    case kSqPlay: s_.seq = kSqRec; break;
    case kSqRec: s_.seq = kSqPlay; break;
    default: seq_stop(); break;
  }
  sq_edit_ = -1;
  if (s_.menu_level) seq_notice(kSmState);
}

// Entra no passo a passo. Um padrão sem acordes começa do zero: comprimento 1 e o cursor no 1; cada
// passo gravado no fim acrescenta um (seq_cursor_take).
void Engine::seq_enter_step() {
  s_.seq = kSqStep;
  bool any = false;
  for (const Step& st : pat().step) any = any || st.kind == kStepChord;
  if (any) return;
  pat().length = 1;
  s_.seq_cursor = 0;
  seq_dirty_ = true;
}

// Toca do passo 1: já, ou, com o loop andando, na próxima barra dele (ESPERA).
void Engine::seq_begin() {
  sq_edit_ = -1;
  if (loop_running()) {
    s_.seq = kSqWait;
    sq_wait_bar_ = (loop_units() + kSeqBarUnits - 1) / kSeqBarUnits * kSeqBarUnits;
    return;
  }
  seq_start(false, 0);
}

// Começa no passo 1. lock: andando junto com o loop, a posição é a dele + off.
void Engine::seq_start(bool lock, int64_t off) {
  s_.seq = kSqPlay;
  sq_ms_ = now_;
  sq_lock_ = lock;
  sq_off_ = off;
  int64_t u = lock ? (int64_t)loop_units() + off : 0;
  sq_units_ = u > 0 ? (uint64_t)u : 0;
  // Clock: o start e o primeiro pulso saem agora; se ele já seguia o loop, só passa a seguir o SEQ.
  if (s_.clock_out) {
    if (clk_loop_) {
      clk_loop_ = false;
      clk_seq_ = true;
      clk_next_ = (uint32_t)(sq_units_ / kSeqMidiUnits);
    } else {
      seq_clock_start((uint32_t)(sq_units_ / kSeqMidiUnits));
    }
  }
  seq_bar(sq_units_ / kSeqBarUnits * kSeqBarUnits);
  uint32_t c, ph, len;
  seq_locate(pat(), sq_units_, c, ph, len);
  sq_phase_ = ph;
  sq_len_ = len;
  seq_fire(c);
}

void Engine::seq_clock_start(uint32_t pulse) {
  midi_->realtime(kMidiStart);
  midi_->realtime(kMidiClock);
  clk_next_ = pulse + 1;
  clk_seq_ = true;
  clk_loop_ = clk_wait_ = clk_seq_wait_ = false;
}

// Para (segurar o clique, SEQ > parar, apagar o padrão, a bateria crítica). O acorde do SEQ solta. O
// clock manda o stop, ou, com o loop andando junto, passa a segui-lo sem parar (os pulsos são os
// mesmos: a diferença é de barras inteiras).
void Engine::seq_stop() {
  s_.seq = kSqStopped;
  s_.seq_play = -1;
  sq_edit_ = -1;
  if (seq_owns_) release_chord();
  if (clk_seq_wait_) {
    clk_seq_wait_ = false;
    clock_resume();
  } else if (clk_seq_) {
    clk_seq_ = false;
    if (loop_running() && sq_lock_) {
      clk_loop_ = true;
      clk_next_ = (uint32_t)((int64_t)clk_next_ - sq_off_ / (int64_t)kSeqMidiUnits);
    } else {
      midi_->realtime(kMidiStop);
      clk_ms_ = now_;
      clk_acc_ = 0;
    }
  }
  sq_lock_ = false;
  if (s_.loop_cue) {  // o loop esperava a barra do SEQ para tocar: toca já
    s_.loop_cue = false;
    if (s_.loop == kLoopStopped) loop_play_now();
  }
}

// Uma barra do SEQ (o passo 1 também). O clock ligado com o SEQ tocando começa aqui; o loop armado começa
// a gravar, e o loop parado (tocar com o SEQ andando) começa do quadro 0, os dois presos a esta barra.
void Engine::seq_bar(uint64_t bar) {
  if (clk_seq_wait_ && s_.clock_out) seq_clock_start((uint32_t)(bar / kSeqMidiUnits));
  bool lock = false;
  if (s_.loop == kLoopArmed) {
    loop_begin();
    lock = true;
  } else if (s_.loop_cue) {
    s_.loop_cue = false;
    if (s_.loop == kLoopStopped) {
      loop_play_now();
      lock = true;
    }
  }
  if (lock) {
    sq_lock_ = true;
    sq_off_ = (int64_t)bar;
  }
}

// A posição do loop na unidade do SEQ, desde o começo dele: um compasso do BPM a cada compasso do loop,
// volta após volta (como o MIDI clock, não escorrega). Na primeira gravação aberta, no BPM.
uint64_t Engine::loop_units() const {
  uint32_t len = s_.loop_len;
  if (!len) return (uint64_t)loop_played_ * 2u * s_.bpm;
  uint64_t u = kSeqBarUnits * (uint32_t)loop_bars_near(len, s_.bpm);
  return (uint64_t)(loop_played_ / len) * u + (uint64_t)(loop_played_ % len) * u / len;
}

// A cada 1 ms: a ESPERA, a posição (no relógio do SEQ, ou na do loop andando junto), as barras, os
// passos e o gate.
void Engine::seq_run(uint32_t now_ms) {
  uint32_t dt = now_ms - sq_ms_;
  sq_ms_ = now_ms;
  if (s_.seq == kSqWait) {
    if (!loop_running()) seq_start(false, 0);  // o loop parou: começa já
    else if (loop_synced_ && loop_units() >= sq_wait_bar_) seq_start(true, -(int64_t)sq_wait_bar_);
    return;
  }
  if (!seq_playing()) return;
  if (sq_lock_ && !loop_running()) sq_lock_ = false;  // o loop parou: o SEQ segue no relógio dele
  uint64_t prev = sq_units_;
  if (sq_lock_ && loop_synced_) {
    int64_t u = (int64_t)loop_units() + sq_off_;
    sq_units_ = u > 0 ? (uint64_t)u : 0;
  } else {
    sq_units_ += (uint64_t)s_.bpm * kPpq * dt;
  }
  if (sq_units_ / kSeqBarUnits > prev / kSeqBarUnits) seq_bar(sq_units_ / kSeqBarUnits * kSeqBarUnits);
  uint32_t c, ph, len;
  seq_locate(pat(), sq_units_, c, ph, len);
  if (c < sq_count_) return;  // a posição voltou um pouco (o loop assumiu): espera, sem redisparar
  sq_phase_ = ph;
  sq_len_ = len;
  if (c > sq_count_) seq_fire(c);
  else if (sq_gate_ && seq_owns_ && (uint64_t)ph * 100 >= (uint64_t)len * pat().gate) release_chord();
}

// Um passo novo: o acorde dele (pela máquina das teclas, no estilo do último modo de acorde), a pausa
// solta, a liga continua. O gate vale se o seguinte não for liga. Uma tecla segurada manda: o SEQ não
// toca por cima dela e, gravando ao vivo, ela escreve uma liga em cada passo que atravessa.
void Engine::seq_fire(uint32_t count) {
  sq_count_ = count;
  Pattern& p = pat();
  uint32_t len = (uint32_t)clampi(p.length, 1, kSeqSteps);
  int i = (int)(count % len);
  s_.seq_play = (int8_t)i;
  sq_gate_ = p.gate < kSeqGateMax && p.step[(count + 1) % len].kind != kStepTie;
  if (stack_n_ > 0) {
    if (s_.seq == kSqRec && sq_edit_ >= 0 && count > sq_edit_count_) {
      Step tie;
      tie.kind = kStepTie;
      seq_write(i, tie);
    }
    return;
  }
  const Step& st = p.step[i];
  if (st.kind == kStepChord) play_step(st);
  else if (st.kind == kStepRest && s_.chord_on) release_chord();
}

// O acorde de um passo, como se fosse uma tecla com a trava dele, sem tecla apertada.
void Engine::play_step(const Step& st) {
  seq_owns_ = true;
  sq_cur_ = st;
  pending_ = kPendNone;
  s_.chord_key = -1;
  s_.chord_src = -1;
  s_.slash_key = -1;
  s_.chord_dir = (JoyDir)st.dir;
  s_.chord_map = st.map;
  s_.chord_locked = false;
  s_.chord = build_chord(s_.key, s_.scale, st.degree, s_.chord_dir, s_.chord_map);
  s_.chord_pos = (int8_t)pos_for(st.inv, st.octave);
  voice_current(true);
  s_.chord_on = true;
  s_.chord_latched = false;
}

// A primeira tecla de acorde gravando no SEQ escolhe o passo que ela escreve: no passo a passo, o do
// cursor (e o cursor avança); ao vivo, o mais perto (na primeira metade do passo que toca, ele; na
// segunda, o seguinte).
void Engine::seq_key_start() {
  sq_edit_ = -1;
  if (s_.mode != kModeSeq) return;
  int len = clampi(pat().length, 1, kSeqSteps);
  if (s_.seq == kSqStep) {
    sq_edit_ = seq_cursor_take();
  } else if (s_.seq == kSqRec) {
    sq_edit_count_ = seq_nearest();
    sq_edit_ = (int)(sq_edit_count_ % (uint32_t)len);
  }
}

uint32_t Engine::seq_nearest() const { return (uint64_t)sq_phase_ * 2 < sq_len_ ? sq_count_ : sq_count_ + 1; }

// Gravando, o acorde da tecla que soa vai para o passo dela. A segunda tecla (slash), o joystick e a
// oitava ou a inversão pelos botões, com a tecla segurada, mudam o mesmo passo.
void Engine::seq_capture() {
  if (seq_owns_ || sq_edit_ < 0 || s_.chord_key < 0 || s_.chord_src < 0) return;
  if (s_.seq != kSqStep && s_.seq != kSqRec) return;
  int k = s_.chord_src;
  const KeyDef& kd = cfg_->keys[k];
  Step st;
  st.kind = kStepChord;
  st.degree = kd.degree;
  st.octave = (int8_t)clampi(kd.octave + s_.key_oct[k], -3, 3);
  st.inv = (uint8_t)clampi(s_.key_inv[k], 0, kMaxChordTones - 1);
  st.dir = s_.chord_dir;
  st.map = s_.chord_dir != kDirCenter ? s_.chord_map : (uint8_t)kMapDefault;
  st.bass = s_.slash_key >= 0 ? (int8_t)cfg_->keys[s_.slash_key].degree : (int8_t)-1;
  seq_write(sq_edit_, st);
}

void Engine::seq_write(int i, const Step& st) {
  pat().step[clampi(i, 0, kSeqSteps - 1)] = st;
  seq_dirty_ = true;
}

// Grava no cursor e avança (SEQ > pausa, liga; HOLD e SOM + clique no passo a passo).
void Engine::seq_cursor_write(const Step& st) { seq_write(seq_cursor_take(), st); }

// O passo que o passo a passo grava: o do cursor. No passo novo (depois do último), o comprimento cresce
// e ele começa como pausa. O cursor avança: do último passo, para o passo novo; com 16, volta ao 1.
int Engine::seq_cursor_take() {
  Pattern& p = pat();
  int i = clampi(s_.seq_cursor, 0, seq_slots(p) - 1);
  if (i >= p.length) {
    p.length = (uint8_t)(i + 1);
    seq_write(i, Step{});
  }
  s_.seq_cursor = (uint8_t)((i + 1) % seq_slots(p));
  return i;
}

// HOLD + clique (liga) e SOM + clique (pausa) no SEQ: no passo a passo, no cursor, que avança; ao vivo,
// no passo mais perto (uma pausa no passo que toca já solta o acorde dele). Fora da gravação, só avisa.
void Engine::seq_mark(uint8_t kind) {
  Step st;
  st.kind = kind;
  if (s_.seq == kSqStep) {
    seq_cursor_write(st);
  } else if (s_.seq == kSqRec) {
    uint32_t c = seq_nearest();
    seq_write((int)(c % (uint32_t)clampi(pat().length, 1, kSeqSteps)), st);
    if (kind == kStepRest && c == sq_count_ && seq_owns_) release_chord();
  } else {
    seq_notice(kSmRecOnly);
  }
}

// ← ou → no passo a passo, sem tecla: a direção, com o tempo contado do começo dela. As outras (as
// diagonais também, que escolhem o tipo antes da tecla) e o centro cancelam.
void Engine::seq_dir_start() {
  int d = s_.joy == kDirRight ? 1 : s_.joy == kDirLeft ? -1 : 0;
  if (d == sq_dir_) return;
  if (s_.overlay == kOvSeq && s_.seq_msg == kSmMove) s_.overlay = kOvNone;
  sq_dir_ = (int8_t)d;
  sq_dir_at_ = now_;
}

// Para onde o cursor vai: ← e → em ciclo pelos passos e o passo novo; → no passo novo (-1) acrescenta
// uma pausa ao padrão, até 16.
int Engine::seq_dir_target() const {
  const Pattern& p = s_.seq_bank.pat[s_.seq_bank.active];
  int n = seq_slots(p), c = s_.seq_cursor;
  if (sq_dir_ > 0 && c >= p.length) return -1;
  return ((c + sq_dir_) % n + n) % n;
}

// ← ou → segurado: o progresso a partir de 150 ms e, em 0,5 s, o passo; segurando, mais um a cada
// 0,5 s. Toque rápido não faz nada. Uma tecla, sair do PASSO ou do SEQ cancelam.
void Engine::seq_dir_tick(uint32_t now_ms) {
  if (!sq_dir_) return;
  if (s_.mode != kModeSeq || s_.seq != kSqStep || stack_n_ > 0) {
    sq_dir_ = 0;
    if (s_.overlay == kOvSeq && s_.seq_msg == kSmMove) s_.overlay = kOvNone;
    return;
  }
  uint32_t t = now_ms - sq_dir_at_;
  if (t >= kFnLongMs) {
    sq_dir_at_ = now_ms;
    if (seq_dir_target() < 0) seq_cursor_write(Step{});
    else seq_move(sq_dir_);
    seq_notice(kSmCursor, s_.seq_cursor);
  } else if (t >= kHoldShowMs) {
    s_.hold_press = (uint8_t)(t * 100 / kFnLongMs);
    seq_notice(kSmMove, seq_dir_target());
  }
}

// MODO + girar e SEQ > passo: o cursor, em ciclo pelos passos do comprimento e o passo novo.
void Engine::seq_move(int d) {
  int n = seq_slots(pat());
  s_.seq_cursor = (uint8_t)(((s_.seq_cursor + d) % n + n) % n);
}

// SEQ > copiar passo: o passo do cursor vai para o seguinte, e o cursor vai junto (clicar de novo copia
// adiante).
void Engine::seq_copy() {
  int len = clampi(pat().length, 1, kSeqSteps);
  int i = clampi(s_.seq_cursor, 0, len - 1), j = (i + 1) % len;
  seq_write(j, pat().step[i]);
  s_.seq_cursor = (uint8_t)j;
  seq_notice(kSmCopied, j);
}

// SEQ > apagar passo: o passo vira pausa. Uma pausa (ou o passo novo) só avisa.
void Engine::seq_clear(int i) {
  if (i >= pat().length || pat().step[i].kind == kStepRest) {
    seq_notice(kSmEmpty, i);
    return;
  }
  seq_write(i, Step{});
  seq_notice(kSmCleared, i);
}

// SEQ > apagar padrão: os 16 passos viram pausa (comprimento, divisão, swing e gate ficam) e o SEQ para.
void Engine::seq_clear_all() {
  bool any = false;
  for (const Step& st : pat().step) any = any || st.kind != kStepRest;
  if (!any) {
    seq_notice(kSmEmpty, -1);
    return;
  }
  seq_stop();
  for (Step& st : pat().step) st = Step{};
  seq_dirty_ = true;
  seq_notice(kSmCleared, -1);
}

// Os ajustes do padrão (SEQ > comprimento, aparar, divisão, swing, gate, padrão). Tocando, valem já: a
// posição não muda, e o passo que toca passa a ser o dela no padrão novo, sem redisparar. Aparar corta
// as pausas do fim (as ligas ficam), até 1 passo; sem pausas no fim, só avisa.
void Engine::seq_set(int item, int d) {
  SeqBank& sb = s_.seq_bank;
  Pattern& p = pat();
  switch (item) {
    case kMiSeqLength: p.length = (uint8_t)clampi(p.length + d, 1, kSeqSteps); break;
    case kMiSeqTrim:
      if (seq_trimmed(p) == p.length) {
        seq_notice(kSmTrimmed, -1);
        return;
      }
      p.length = (uint8_t)seq_trimmed(p);
      seq_notice(kSmTrimmed, p.length);
      break;
    case kMiSeqDiv: p.div = (uint8_t)clampi(p.div + d, 0, kNumSeqDivs - 1); break;
    case kMiSeqSwing: p.swing = (uint8_t)clampi(p.swing + d, kSeqSwingMin, kSeqSwingMax); break;
    case kMiSeqGate: p.gate = (uint8_t)clampi(p.gate + 5 * d, kSeqGateMin, kSeqGateMax); break;
    case kMiSeqPattern: sb.active = (uint8_t)(((sb.active + d) % kSeqPatterns + kSeqPatterns) % kSeqPatterns); break;
    default: return;
  }
  seq_dirty_ = true;
  Pattern& np = pat();
  s_.seq_cursor = (uint8_t)clampi(s_.seq_cursor, 0, seq_slots(np) - 1);
  if (seq_playing()) {
    uint32_t c, ph, len;
    seq_locate(np, sq_units_, c, ph, len);
    sq_count_ = c;
    sq_phase_ = ph;
    sq_len_ = len;
    s_.seq_play = (int8_t)(c % (uint32_t)clampi(np.length, 1, kSeqSteps));
  }
}

// Lê os padrões. Ausente, corrompido ou de versão mais nova: os 4 padrões vazios, como no init.
void Engine::load_seq(const uint8_t* in, int n) {
  seq_decode(in, n, s_.seq_bank);
  s_.seq_cursor = 0;
}

void Engine::soon(Soon what, int arg) {
  s_.soon = what;
  s_.ov_arg = (int8_t)arg;
  show(kOvSoon);
}

// Toque sozinho (sem tecla segurada antes).
void Engine::fn_tap(int f) {
  switch (f) {
    case 0: set_hold(!s_.hold); break;  // cinza: HOLD
    case 1:                             // SOM: próximo som da camada do modo
      set_sound(active_layer(), next_sound(s_, s_.sound[active_layer()], 1));
      show(kOvSound);
      break;
    case 2: step_mode(1); break;  // vermelho: próximo modo
    default: break;
  }
}

// Botão + girar vale primeiro; depois o menu aberto; depois o encoder sozinho, que é sempre tom
// (girar) e escala (apertado), com ou sem tecla e em qualquer modo.
void Engine::enc_turn(int d) {
  for (int f = 0; f < kNumFn; f++) {
    if (!fn_down_[f]) continue;
    fn_used_[f] = true;
    if (f == 0) {
      set_volume(s_.volume + 5 * d);
      show(kOvVolume);
    } else if (f == 1) {
      set_bright(active_layer(), s_.bright[active_layer()] + 5 * d);
      show(kOvBright);
    } else {
      mode_param(d);
    }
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
  s_.key = (int8_t)wrap12(s_.key + d);
  revoice();
  show(kOvKey);
}

// Clique curto do encoder: abre o menu, entra na página, entra no item ou confirma o valor.
void Engine::enc_click() {
  s_.overlay = kOvNone;
  s_.menu_until = now_ + kMenuIdleMs;
  switch (s_.menu_level) {
    case 0:
      s_.menu_level = 1;
      if (kMenuPages[s_.menu_page].parent != kNoParent) s_.menu_page = kMenuPages[s_.menu_page].parent;
      s_.edit_layer = (uint8_t)active_layer();  // o editor começa na camada do modo
      default_save_slot();
      break;
    case 1: s_.menu_level = 2; s_.menu_item = 0; break;
    case 2: {
      int id = kMenuPages[s_.menu_page].items[s_.menu_item];
      if (menu_submenu(id) >= 0) {
        s_.menu_page = (uint8_t)menu_submenu(id);
        s_.menu_item = 0;
      } else if (menu_item_is_action(id)) {
        if (id == kMiClearLocks) clear_locks();
        else if (id == kMiTap) tap();
        else if (id == kMiLoopTransport) loop_click();
        else if (id == kMiSeqTransport) seq_click();
        else if (id == kMiSeqStop) {
          // Parado: só avisa. No passo a passo, sai dele; andando, para (como o clique).
          if (s_.seq == kSqStopped) seq_notice(kSmState);
          else if (s_.seq == kSqStep) seq_hold();
          else seq_click();
        } else if (id == kMiSeqStepRec) {
          if (s_.seq != kSqStopped && s_.seq != kSqStep) seq_stop();
          seq_hold();
        } else if (id == kMiSeqRest || id == kMiSeqTie) {
          Step st;
          st.kind = id == kMiSeqTie ? kStepTie : kStepRest;
          seq_cursor_write(st);
        } else if (id == kMiSeqCopy) {
          seq_copy();
        } else if (id == kMiSeqTrim) {
          seq_set(id, 0);
        } else if (id == kMiSeqClear || id == kMiSeqClearAll) {
          // Como no LOOP: o segundo clique apaga (girar cancela); sem nada a apagar, só avisa.
          int cur = clampi(s_.seq_cursor, 0, kSeqSteps - 1);
          bool has = false;
          for (int i = 0; i < kSeqSteps; i++)
            if ((id == kMiSeqClearAll || (i == cur && i < pat().length)) && pat().step[i].kind != kStepRest) has = true;
          if (!s_.confirm && has) {
            s_.confirm = true;
          } else {
            s_.confirm = false;
            if (id == kMiSeqClear) seq_clear(cur);
            else seq_clear_all();
          }
        }
        else if (id == kMiLoopStop) loop_stop();
        else if (id == kMiLoopUndo) loop_undo();
        else if (id == kMiLoopClear || id == kMiLoopClearAll) {
          // Apagar pede o segundo clique (girar cancela); sem nada a apagar, só avisa.
          bool has = id == kMiLoopClear ? ((s_.loop_content >> s_.loop_track) & 1u) != 0 : s_.loop_content != 0;
          if (!s_.confirm && has) {
            s_.confirm = true;
          } else {
            s_.confirm = false;
            if (id == kMiLoopClear) loop_clear(s_.loop_track);
            else loop_clear_all();
          }
        }
      } else {
        s_.menu_level = 3;
      }
      break;
    }
    default: menu_confirm(); break;
  }
}

// Clique no nível 3: confirma o valor. No "gravar em", grava; num slot ocupado, o primeiro clique só
// pergunta, e o segundo grava por cima.
void Engine::menu_confirm() {
  int id = kMenuPages[s_.menu_page].items[s_.menu_item];
  if (id == kMiSave) {
    if (!s_.confirm && s_.user[s_.save_slot].name[0]) {
      s_.confirm = true;
      return;
    }
    s_.confirm = false;
    save_user(s_.save_slot);
  } else if (id == kMiPresetSave) {
    if (!s_.confirm && s_.preset[s_.preset_sel].used) {
      s_.confirm = true;
      return;
    }
    s_.confirm = false;
    save_preset(s_.preset_sel);
  } else if (id == kMiPresetLoad) {
    load_preset(s_.preset_sel);
  }
  s_.menu_level = 2;
}

void Engine::menu_turn(int d) {
  s_.menu_until = now_ + kMenuIdleMs;
  const MenuPage& p = kMenuPages[s_.menu_page];
  if (s_.menu_level == 1) {
    s_.menu_page = (uint8_t)(((s_.menu_page + d) % kNumRootPages + kNumRootPages) % kNumRootPages);
  } else if (s_.menu_level == 2) {
    if (s_.confirm) {
      s_.confirm = false;  // girar cancela o apagar
      return;
    }
    s_.menu_item = (uint8_t)(((s_.menu_item + d) % p.n + p.n) % p.n);
  } else if (s_.confirm) {
    s_.confirm = false;  // girar cancela a gravação por cima
  } else {
    int id = p.items[s_.menu_item];
    int k = clampi(s_.edit_key, 0, cfg_->num_keys - 1);
    if (id >= kMiFav1 && id <= kMiFavLast) {
      uint8_t& fav = s_.fav[id - kMiFav1];
      fav = (uint8_t)next_sound(s_, fav, d);
      store_dirty_ = true;
    }
    if (id >= kMiParam1 && id <= kMiParamLast) {
      int sp = id - kMiParam1;
      set_param(s_.edit_layer, sp, param_step(sp, s_.edit[s_.edit_layer].v[sp], d));
    }
    switch (id) {
      case kMiKey: s_.key = (int8_t)wrap12(s_.key + d); revoice(); break;
      case kMiScale:
        s_.scale = (int8_t)(((s_.scale + d) % kNumScales + kNumScales) % kNumScales);
        revoice();
        break;
      case kMiMode: step_mode(d); break;
      case kMiHold: set_hold(!s_.hold); break;
      case kMiVolume: set_volume(s_.volume + 5 * d); break;
      case kMiChordOct:
        s_.chord_octave = (int8_t)clampi(s_.chord_octave + d, -2, 2);
        revoice();
        break;
      case kMiNoteOct: s_.note_octave = (int8_t)clampi(s_.note_octave + d, -2, 2); break;
      case kMiLead: s_.lead = !s_.lead; break;
      case kMiBass: set_bass(((s_.bass + d) % kBassCount + kBassCount) % kBassCount); break;
      case kMiTwoKeys: s_.two_key_slash = !s_.two_key_slash; break;
      case kMiEditKey: s_.edit_key = (int8_t)clampi(k + d, 0, cfg_->num_keys - 1); break;
      case kMiKeyOct: key_octave(k, d); break;
      case kMiKeyInv: key_inversion(k, d); break;
      case kMiKeyLock:  // as direções do modo ativo (no EXPRESSAO, só "solta")
        set_key_lock(k, (JoyDir)(((s_.key_lock[k] + d) % kDirCount + kDirCount) % kDirCount), s_.joy_map);
        break;
      case kMiJoyMap: set_joy_map(((s_.joy_map + d) % kNumJoyMaps + kNumJoyMaps) % kNumJoyMaps); break;
      case kMiSoundChord: set_sound(kLayerChord, next_sound(s_, s_.sound[kLayerChord], d)); break;
      case kMiSoundNote: set_sound(kLayerNote, next_sound(s_, s_.sound[kLayerNote], d)); break;
      case kMiEditLayer:
        s_.edit_layer = (uint8_t)(s_.edit_layer == kLayerChord ? kLayerNote : kLayerChord);
        default_save_slot();
        break;
      case kMiSave: s_.save_slot = (uint8_t)(((s_.save_slot + d) % kNumUserSlots + kNumUserSlots) % kNumUserSlots); break;
      case kMiBrightChord: set_bright(kLayerChord, s_.bright[kLayerChord] + 5 * d); break;
      case kMiBrightNote: set_bright(kLayerNote, s_.bright[kLayerNote] + 5 * d); break;
      case kMiBpm: set_bpm(s_.bpm + d); break;
      case kMiClockOut: set_clock_out(!s_.clock_out); break;
      case kMiStrumMs: set_strum(s_.strum_ms + 5 * d, s_.strum_down); break;
      case kMiStrumDir: set_strum(s_.strum_ms, !s_.strum_down); break;
      case kMiArpPattern:
        set_arp(((s_.arp_pattern + d) % kNumArpPatterns + kNumArpPatterns) % kNumArpPatterns, s_.arp_div);
        break;
      case kMiArpDiv: set_arp(s_.arp_pattern, s_.arp_div + d); break;
      case kMiRepDiv: set_repeat(s_.rep_div + d, s_.rep_gate); break;
      case kMiRepGate: set_repeat(s_.rep_div, s_.rep_gate + 10 * d); break;
      case kMiFxOn: set_fx(kFxOn, !s_.fx_on); break;
      case kMiDlyDiv: set_fx(kFxDelayDiv, s_.dly_div + d); break;
      case kMiDlyFb: set_fx(kFxDelayFb, s_.dly_fb + 5 * d); break;
      case kMiDlyTone: set_fx(kFxDelayTone, s_.dly_tone + 5 * d); break;
      case kMiReverb: set_fx(kFxReverb, s_.reverb + 5 * d); break;
      case kMiPresetLoad:
      case kMiPresetSave: s_.preset_sel = (uint8_t)(((s_.preset_sel + d) % kNumPresets + kNumPresets) % kNumPresets); break;
      case kMiLoopTrack: loop_select(d); break;
      case kMiLoopLevel: loop_set(kLoopOpLevel, s_.loop_track, s_.loop_level[s_.loop_track] + 5 * d); break;
      case kMiLoopMute: loop_set(kLoopOpMute, s_.loop_track, !s_.loop_mute[s_.loop_track]); break;
      case kMiLoopPan: loop_set(kLoopOpPan, s_.loop_track, s_.loop_pan[s_.loop_track] + 5 * d); break;
      case kMiLoopMaster: loop_set(kLoopOpMaster, 0, s_.loop_master + 5 * d); break;
      case kMiLoopBars: s_.loop_bars = (uint8_t)clampi(s_.loop_bars + d, 0, 8); break;
      case kMiSeqCursor: seq_move(d); break;
      case kMiSeqLock: {  // as direções do modo do joystick ativo (no EXPRESSAO, só "solta")
        Step& st = pat().step[clampi(s_.seq_cursor, 0, kSeqSteps - 1)];
        if (st.kind != kStepChord || s_.seq_cursor >= pat().length) break;
        int dir = joy_map_types(s_.joy_map) ? ((st.dir + d) % kDirCount + kDirCount) % kDirCount : kDirCenter;
        st.dir = (uint8_t)dir;
        st.map = dir != kDirCenter ? s_.joy_map : (uint8_t)kMapDefault;
        seq_dirty_ = true;
        break;
      }
      case kMiSeqLength:
      case kMiSeqDiv:
      case kMiSeqSwing:
      case kMiSeqGate:
      case kMiSeqPattern: seq_set(id, d); break;
      case kMiDimTime: set_times(s_.dim_time + d, s_.sleep_time); presets_dirty_ = true; break;
      case kMiSleepTime: set_times(s_.dim_time, s_.sleep_time + d); presets_dirty_ = true; break;
      default: break;
    }
    // O valor novo já aparece na linha do item; o aviso das funções usadas acima (modo, HOLD,
    // oitava da tecla) cobriria o menu. Fica só o aviso de quando o valor não muda: o BPM travado
    // pelo loop e a trilha durante a gravação.
    if (s_.overlay != kOvLoop || (s_.loop_msg != kLmTempoLocked && s_.loop_msg != kLmRecTrack)) s_.overlay = kOvNone;
  }
}

// Segurar o encoder: volta um nível. Numa subpágina, volta para a página de cima, no item que a abriu.
void Engine::menu_back() {
  if (s_.menu_level == 0) return;
  s_.menu_until = now_ + kMenuIdleMs;
  s_.confirm = false;
  int parent = kMenuPages[s_.menu_page].parent;
  if (s_.menu_level == 2 && parent != kNoParent) {
    const MenuPage& pp = kMenuPages[parent];
    int at = 0;
    for (int i = 0; i < pp.n; i++)
      if (menu_submenu(pp.items[i]) == s_.menu_page) at = i;
    s_.menu_page = (uint8_t)parent;
    s_.menu_item = (uint8_t)at;
    return;
  }
  s_.menu_level--;
}

static bool moved(int a, int b, int step) { return a - b > step || b - a > step || (a == 0) != (b == 0); }

// Joystick contínuo. No NOTA, nas notas: bend (eixo X, ±2 semitons) e vibrato (para cima). No
// EXPRESSAO, o mesmo no acorde e, para baixo, o filtro fechando (o brilho do acorde até 0). Manda no
// máximo a cada 5 ms e só o que mudou; fora dos dois, volta tudo a zero na última camada modulada.
void Engine::modulate(const InputState& in, uint32_t now_ms) {
  // No passo a passo sem tecla, o joystick é o cursor: não modula.
  bool cursor = s_.mode == kModeSeq && s_.seq == kSqStep && stack_n_ == 0;
  int layer = s_.mode == kModeNote ? kLayerNote : (s_.joy_map == kMapExpr && !cursor ? kLayerChord : -1);
  int16_t bend = 0;
  uint8_t vib = 0, dark = 0;
  if (layer >= 0) {
    float x = in.joy_x, y = in.joy_y;
    if (x > 0.08f || x < -0.08f) bend = (int16_t)clampi((int)(x * 8191.f), -8192, 8191);
    if (y > 0.15f) vib = (uint8_t)clampi((int)((y - 0.15f) / 0.85f * 100.f), 0, 100);
    if (layer == kLayerChord && y < -0.15f) dark = (uint8_t)clampi((int)((-y - 0.15f) / 0.85f * 100.f), 0, 100);
    if (layer != mod_layer_) {
      // Trocou de camada (NOTA ↔ EXPRESSAO): a antiga volta ao normal na hora.
      uint8_t ch = midi_ch(mod_layer_);
      if (bend_sent_) { send(kCmdBend, (uint8_t)mod_layer_, 0, 0); midi_->pitch_bend(ch, 0); }
      if (vib_sent_) { send(kCmdVibrato, (uint8_t)mod_layer_, 0, 0); midi_->control(ch, 1, 0); }
      if (dark_sent_) { s_.darken = 0; send_bright(kLayerChord); midi_->control(ch, 74, 64); }
      bend_sent_ = 0;
      vib_sent_ = dark_sent_ = 0;
      mod_layer_ = (int8_t)layer;
    }
  }
  s_.bend = bend;
  s_.vibrato = vib;
  s_.darken = dark;
  bool changed = moved(bend, bend_sent_, 80) || moved(vib, vib_sent_, 1) || moved(dark, dark_sent_, 1);
  if (!changed || now_ms - last_mod_ms_ < 5) return;
  last_mod_ms_ = now_ms;
  uint8_t l = (uint8_t)mod_layer_, ch = midi_ch(l);
  send(kCmdBend, l, 0, bend);
  send(kCmdVibrato, l, 0, vib);
  if (dark != dark_sent_) send_bright(kLayerChord);
  if (bend != bend_sent_) midi_->pitch_bend(ch, bend);
  if (vib != vib_sent_) midi_->control(ch, 1, (uint8_t)(vib * 127 / 100));
  if (dark != dark_sent_) midi_->control(ch, 74, (uint8_t)(64 * (100 - dark) / 100));
  bend_sent_ = bend;
  vib_sent_ = vib;
  dark_sent_ = dark;
}

void Engine::tick(const InputState& in, uint32_t now_ms) {
  if (enc_down_ && !enc_used_ && !enc_long_ && now_ms - enc_down_at_ >= kEncLongMs) {
    enc_long_ = true;  // segurar parado: volta um nível do menu; o soltar não conta como clique
    now_ = now_ms;
    menu_back();
  }
  now_ = now_ms;
  fn_long(now_ms);
  loop_sync();
  joy_hold(now_ms);
  seq_dir_tick(now_ms);
  if (s_.menu_level && (int32_t)(now_ms - s_.menu_until) >= 0) {
    s_.menu_level = 0;
    s_.confirm = false;
  }
  if (pending_ != kPendNone && (int32_t)(now_ms - pending_at_) >= 0) {
    Pending p = pending_;
    pending_ = kPendNone;
    now_ = now_ms;
    if (s_.mode != kModeNote && stack_n_ > 0) {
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
    if (s_.mode != kModeNote && s_.chord_key >= 0 && s_.joy == kDirCenter) play_chord(s_.chord_key, false);
  }
  now_ = now_ms;
  if (s_.overlay != kOvNone && (int32_t)(now_ms - s_.overlay_until) >= 0) s_.overlay = kOvNone;
  modulate(in, now_ms);
  run_tempo(now_ms);
  if (fading_) {  // shutdown(): o volume desce a cada 1 ms, sem degrau
    uint32_t t = now_ms - fade_at_;
    int v = t >= kFadeMs ? 0 : (int)(s_.volume * (kFadeMs - t) / kFadeMs);
    if (v != fade_sent_) {
      send(kCmdVolume, 0, 0, v);
      fade_sent_ = v;
    }
  }
}

}  // namespace openchord
