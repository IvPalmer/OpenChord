// Lógica do instrumento: modos acorde e nota, hold, tom, escala, sons e o que vai para a síntese
// e para o MIDI. Recebe eventos da entrada; não sabe nada de pinos nem de áudio.
//
// Controles (issue #5):
//   7 teclas            graus 1–7 (acorde ou nota, conforme o modo); duas teclas no modo acorde:
//                       a de baixo dá o baixo, a de cima o acorde (slash)
//   joystick            modo acorde: tipo do acorde; modo nota: bend (←→) e vibrato (↑)
//   clique do joystick  STOP: solta o acorde em hold e as notas. Com uma tecla de acorde
//                       apertada: trava nela o tipo do joystick (no centro, destrava)
//   encoder             modo acorde: tom; modo nota: oitava das notas. Com uma tecla de acorde
//                       apertada: inversão dela (apertado + girar: oitava dela)
//   apertar + girar     escala
//   cinza               toque: liga/desliga o HOLD; segurar + girar: volume
//   amarelo             toque: próximo som da camada do modo; segurar + girar: brilho
//   vermelho            toque: alterna ACORDE/NOTA; segurar + girar: oitava do acorde
#pragma once
#include <stdint.h>

#include "config.h"
#include "input.h"
#include "midi.h"
#include "synth.h"
#include "theory.h"

namespace openchord {

enum Mode : uint8_t { kModeChord, kModeNote };

enum Overlay : uint8_t {
  kOvNone, kOvVolume, kOvBright, kOvSound, kOvScale, kOvKey, kOvOctave, kOvChordOctave,
  kOvMode, kOvHold, kOvStop, kOvJack, kOvInversion, kOvKeyOctave, kOvLock, kOvLocksCleared,
};

// Baixo do acorde: nenhum, a fundamental, ou a nota de baixo da inversão (C/E).
enum BassMode : uint8_t { kBassOff, kBassRoot, kBassInversion, kBassCount };

// Menu do encoder: clique abre e entra; girar navega ou muda; segurar 0,5 s volta um nível.
enum MenuItemId : uint8_t { kMiLead, kMiBass, kMiTwoKeys, kMiClearLocks };
struct MenuPage {
  const char* name;
  uint8_t n;
  uint8_t items[8];
};
constexpr int kNumMenuPages = 1;
extern const MenuPage kMenuPages[kNumMenuPages];
const char* menu_item_name(int id);
bool menu_item_is_action(int id);

constexpr int kMaxChordNotes = kMaxChordTones + 1;  // + baixo

struct EngineState {
  Mode mode = kModeChord;
  bool hold = false;
  int8_t key = 0;           // 0..11, 0 = dó
  int8_t scale = 0;         // índice em kScales
  int8_t note_octave = 0;   // -2..+2
  int8_t chord_octave = 0;  // -2..+2
  uint8_t volume = 80;      // 0..100
  uint8_t bright[kNumLayers] = {60, 60};
  uint8_t sound[kNumLayers] = {0, 3};  // PAD no acorde, LEAD nas notas
  JoyDir joy = kDirCenter;

  // Acorde.
  bool chord_on = false;       // há acorde soando (segurado ou em hold)
  bool chord_latched = false;  // soando só por causa do hold
  int8_t chord_key = -1;       // tecla que segura o acorde (-1 = nenhuma)
  int8_t chord_src = -1;       // tecla de onde veio o acorde que soa (continua no hold)
  JoyDir chord_dir = kDirCenter;
  bool chord_locked = false;   // o tipo veio da trava da tecla
  int8_t chord_pos = 0;        // posição das vozes (ver voice_position)
  int8_t slash_key = -1;       // tecla que dá o baixo, com duas teclas
  Chord chord{};
  uint8_t chord_notes[kMaxChordNotes] = {};
  uint8_t chord_n = 0;
  char chord_name[20] = "";
  char chord_roman[8] = "";

  // Expressão do acorde (issue #8).
  bool lead = false;              // condução de vozes
  uint8_t bass = kBassRoot;       // BassMode
  bool two_key_slash = true;      // duas teclas: slash (false: a última manda, sem baixo)
  int8_t key_inv[kMaxKeys] = {};  // inversão por tecla (0 = fundamental, ou a condução decide)
  int8_t key_oct[kMaxKeys] = {};  // oitava por tecla, -2..+2
  JoyDir key_lock[kMaxKeys] = {}; // tipo travado por tecla (centro = sem trava)
  int8_t edit_key = -1;           // tecla do último ajuste de inversão, oitava ou trava (tela)

  // Notas.
  bool note_down[kMaxKeys] = {};
  uint8_t note_of_key[kMaxKeys] = {};
  int16_t last_note = -1;
  int16_t bend = 0;        // -8192..8191
  uint8_t vibrato = 0;     // 0..100

  // Menu do encoder.
  uint8_t menu_level = 0;  // 0 fechado, 1 páginas, 2 itens, 3 mudando o valor do item
  uint8_t menu_page = 0, menu_item = 0;
  uint32_t menu_until = 0;  // fecha sozinho sem uso

  // Tela.
  Overlay overlay = kOvNone;
  uint32_t overlay_until = 0;
  bool jack = false;
};

class Engine {
 public:
  void init(const Config& cfg, Synth* synth, MidiOut* midi);
  void handle(const Event& ev, uint32_t now_ms);
  void tick(const InputState& in, uint32_t now_ms);
  void set_jack(bool inserted) { s_.jack = inserted; }  // estado inicial, sem aviso na tela
  // Ajustes do acorde (menu ACORDE).
  void set_lead(bool on) { s_.lead = on; }
  void set_bass(int mode) { s_.bass = (uint8_t)(mode < 0 || mode >= kBassCount ? kBassRoot : mode); revoice(); }
  void set_two_key_slash(bool on) { s_.two_key_slash = on; }
  void clear_locks();
  static void menu_value(const EngineState& e, int id, char* out, int max);  // "" nas ações
  const EngineState& state() const { return s_; }
  bool flats() const { return key_uses_flats(s_.key, s_.scale); }
  int active_layer() const { return s_.mode == kModeChord ? kLayerChord : kLayerNote; }

 private:
  void key_down(int k);
  void key_up(int k);
  void fn_tap(int f);
  void enc_turn(int d);
  void enc_click();
  void menu_turn(int d);
  void menu_back();
  void play_chord(int k, bool retrigger);
  void voice_current(bool retrigger);
  int choose_pos(int k);
  int slash_below(int k) const;
  void revoice();
  void set_chord_notes(const uint8_t* notes, int n, bool retrigger);
  void release_chord();
  void stop_all();
  void show(Overlay o);
  void send(uint8_t type, uint8_t layer, uint8_t note, int value);
  uint8_t midi_ch(int layer) const;

  const Config* cfg_ = nullptr;
  Synth* synth_ = nullptr;
  MidiOut* midi_ = nullptr;
  EngineState s_;
  int8_t stack_[kMaxKeys] = {};  // teclas de acorde apertadas, a última no topo
  int stack_n_ = 0;
  Mode key_mode_[kMaxKeys] = {};  // modo em que cada tecla foi apertada
  bool fn_down_[kNumFn] = {}, fn_used_[kNumFn] = {};
  bool enc_down_ = false, enc_used_ = false, enc_long_ = false;
  uint32_t enc_down_at_ = 0;
  // Volta do joystick ao centro com a tecla apertada: espera um pouco, porque soltar a tecla e o
  // joystick juntos não pode desfazer o acorde escolhido.
  bool center_pending_ = false;
  uint32_t center_at_ = 0;
  // Soltar uma de duas teclas também espera: soltar as duas juntas mantém o acorde (com o slash)
  // em vez de voltar à tecla que ficou ou de tirar o baixo.
  enum Pending : uint8_t { kPendNone, kPendReturn, kPendUnslash };
  Pending pending_ = kPendNone;
  uint32_t pending_at_ = 0;
  uint8_t upper_[kMaxChordTones] = {};  // vozes de cima do último acorde, para a condução
  int upper_n_ = 0;
  uint32_t now_ = 0;
  int16_t bend_sent_ = 0;
  uint8_t vib_sent_ = 0;
  uint32_t last_mod_ms_ = 0;
};

}  // namespace openchord
