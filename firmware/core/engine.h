// Lógica do instrumento: modos acorde e nota, hold, tom, escala, sons e o que vai para a síntese
// e para o MIDI. Recebe eventos da entrada; não sabe nada de pinos nem de áudio.
//
// Controles (issue #5):
//   7 teclas            graus 1–7 (acorde ou nota, conforme o modo)
//   joystick            modo acorde: tipo do acorde; modo nota: bend (←→) e vibrato (↑)
//   clique do joystick  STOP: solta o acorde em hold e as notas
//   encoder             modo acorde: tom; modo nota: oitava das notas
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
  kOvMode, kOvHold, kOvStop, kOvJack,
};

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
  JoyDir chord_dir = kDirCenter;
  int8_t chord_key_octave = 0;
  Chord chord{};
  uint8_t chord_notes[kMaxChordNotes] = {};
  uint8_t chord_n = 0;
  char chord_name[16] = "";
  char chord_roman[8] = "";

  // Notas.
  bool note_down[kMaxKeys] = {};
  uint8_t note_of_key[kMaxKeys] = {};
  int16_t last_note = -1;
  int16_t bend = 0;        // -8192..8191
  uint8_t vibrato = 0;     // 0..100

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
  const EngineState& state() const { return s_; }
  bool flats() const { return key_uses_flats(s_.key, s_.scale); }
  int active_layer() const { return s_.mode == kModeChord ? kLayerChord : kLayerNote; }

 private:
  void key_down(int k);
  void key_up(int k);
  void fn_tap(int f);
  void enc_turn(int d);
  void play_chord(int k, bool retrigger);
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
  bool enc_down_ = false, enc_used_ = false;
  // Volta do joystick ao centro com a tecla apertada: espera um pouco, porque soltar a tecla e o
  // joystick juntos não pode desfazer o acorde escolhido.
  bool center_pending_ = false;
  uint32_t center_at_ = 0;
  uint32_t now_ = 0;
  int16_t bend_sent_ = 0;
  uint8_t vib_sent_ = 0;
  uint32_t last_mod_ms_ = 0;
};

}  // namespace openchord
