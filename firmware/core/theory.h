// Teoria: escalas de 7 notas, acordes diatônicos por grau, modificação pelo joystick e nomes.
#pragma once
#include <stdint.h>

namespace openchord {

constexpr int kNumScales = 7;

struct Scale {
  const char* name;       // ASCII, cabe no OLED
  uint8_t steps[7];       // semitons de cada grau a partir da tônica
  uint8_t parent_offset;  // semitons até a tônica da escala maior "mãe" (escolhe ♯ ou ♭)
};
extern const Scale kScales[kNumScales];

// Direções do joystick, no sentido horário a partir de cima.
enum JoyDir : uint8_t {
  kDirCenter, kDirUp, kDirUpRight, kDirRight, kDirDownRight,
  kDirDown, kDirDownLeft, kDirLeft, kDirUpLeft, kDirCount
};

// Rótulo curto do que cada direção faz com o acorde (para a tela e a ajuda).
const char* dir_label(JoyDir d);

constexpr int kMaxChordTones = 5;

struct Chord {
  uint8_t root_pc;            // classe da fundamental, 0 = dó
  uint8_t degree;             // 0..6
  uint8_t n;                  // número de notas (com a fundamental)
  uint8_t iv[kMaxChordTones]; // intervalos em semitons a partir da fundamental, crescentes, iv[0] = 0
};

// Acorde do grau (0..6) no tom (0..11) e escala, modificado pela direção do joystick.
Chord build_chord(int key, int scale, int degree, JoyDir dir);

// Notas MIDI do acorde. A fundamental fica em base + tom + grau (sobe com o grau); com bass,
// a fundamental é dobrada uma oitava abaixo. Devolve quantas notas escreveu.
int voice_chord(const Chord& c, int key, int scale, int base_note, bool bass, uint8_t* out, int max);

// Nota MIDI de um grau da escala: base + 12 × oitava + tom + passo do grau.
int scale_note(int key, int scale, int degree, int octave, int base_note);

bool key_uses_flats(int key, int scale);
const char* pc_name(int pc, bool flats);           // "C", "C#", "Db"...
void note_name(int midi, bool flats, char* out, int max);  // "C#4"
void chord_name(const Chord& c, bool flats, char* out, int max);  // "Am7", "Bbmaj9", "Bdim"
void roman_name(const Chord& c, char* out, int max);  // "ii", "V", "viio"

}  // namespace openchord
