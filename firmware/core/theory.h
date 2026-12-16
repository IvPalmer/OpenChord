// Teoria: escalas, acordes por grau, modificação pelo joystick, posição das vozes e nomes.
#pragma once
#include <stdint.h>

namespace openchord {

constexpr int kNumScales = 11;

struct Scale {
  const char* name;       // ASCII, cabe no OLED
  uint8_t n;              // notas por oitava: 7, ou 5 e 6 nas pentatônicas e no blues
  uint8_t steps[7];       // semitons de cada nota a partir da tônica (valem as n primeiras)
  uint8_t parent_offset;  // semitons até a tônica da escala maior "mãe" (escolhe ♯ ou ♭)
  int8_t harmony;         // escala de 7 notas que dá os acordes (-1 = a própria)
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
  uint8_t degree;             // 0..6 (a tecla)
  uint8_t root_off;           // semitons da tônica até a fundamental (passa de 11 nas teclas de cima
                              // das escalas de 5 e 6 notas)
  uint8_t n;                  // número de notas (com a fundamental)
  uint8_t iv[kMaxChordTones]; // intervalos em semitons a partir da fundamental, crescentes, iv[0] = 0
  uint8_t roman;              // grau na escala dos acordes, para o algarismo romano
  int8_t roman_acc;           // -1: um semitom abaixo desse grau (a ♭5 do blues)
};

// Semitons do grau (0..6) a partir da tônica. Nas escalas de 5 e 6 notas as teclas que passam do
// fim da escala continuam na oitava de cima.
int degree_offset(int scale, int degree);

// Acorde do grau (0..6) no tom (0..11) e escala, modificado pela direção do joystick.
Chord build_chord(int key, int scale, int degree, JoyDir dir);

// Notas MIDI do acorde. A fundamental fica em base + tom + grau (sobe com o grau); com bass,
// a fundamental é dobrada uma oitava abaixo. Devolve quantas notas escreveu.
int voice_chord(const Chord& c, int key, int scale, int base_note, bool bass, uint8_t* out, int max);

// Notas do acorde a partir da fundamental root_note, numa posição: 0 = fundamental, 1 = 1ª
// inversão (a nota de baixo sobe uma oitava), 2 = 2ª...; negativa = as notas de cima descem uma
// oitava; n = tudo uma oitava acima. Saem em ordem crescente. Devolve quantas escreveu.
int voice_position(const Chord& c, int root_note, int pos, uint8_t* out, int max);

// Condução de vozes: a posição (de -n a n) cujas notas ficam mais perto de prev, sem que a média
// se afaste mais de 7 semitons da posição fundamental.
int lead_position(const Chord& c, int root_note, const uint8_t* prev, int prev_n);

// Nota MIDI de um grau da escala: base + 12 × oitava + tom + passo do grau.
int scale_note(int key, int scale, int degree, int octave, int base_note);

bool key_uses_flats(int key, int scale);
const char* pc_name(int pc, bool flats);           // "C", "C#", "Db"...
void note_name(int midi, bool flats, char* out, int max);  // "C#4"
void chord_name(const Chord& c, bool flats, char* out, int max);  // "Am7", "Bbmaj9", "Bdim"
void roman_name(const Chord& c, char* out, int max);  // "ii", "V", "viio", "bVo"

}  // namespace openchord
