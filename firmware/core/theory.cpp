#include "theory.h"

#include "util.h"

namespace openchord {

const Scale kScales[kNumScales] = {
    {"maior", {0, 2, 4, 5, 7, 9, 11}, 0},
    {"menor", {0, 2, 3, 5, 7, 8, 10}, 3},
    {"menor harm", {0, 2, 3, 5, 7, 8, 11}, 3},
    {"dorico", {0, 2, 3, 5, 7, 9, 10}, 10},
    {"mixolidio", {0, 2, 4, 5, 7, 9, 10}, 5},
    {"lidio", {0, 2, 4, 6, 7, 9, 11}, 7},
    {"frigio", {0, 1, 3, 5, 7, 8, 10}, 8},
};

// Mapa próprio do joystick (não é o do HiChord): a parte de cima empilha terças da escala,
// a de baixo troca a cor do acorde.
static const char* const kDirLabels[kDirCount] = {
    "",       // centro: tríade diatônica
    "7",      // ↑ tétrade diatônica
    "9",      // ↗ tétrade + 9ª diatônica
    "add9",   // → tríade + 9ª diatônica
    "6",      // ↘ tríade + 6ª maior
    "sus4",   // ↓ 1-4-5
    "dom7",   // ↙ dominante no grau (1-3-5-♭7)
    "paral",  // ← troca maior/menor (paralelo)
    "sus2",   // ↖ 1-2-5
};

const char* dir_label(JoyDir d) { return d < kDirCount ? kDirLabels[d] : ""; }

// Intervalo, a partir da fundamental do grau, da k-ésima nota da escala acima dele.
static int stack(int scale, int degree, int k) {
  const uint8_t* s = kScales[scale].steps;
  int idx = degree + k;
  return s[idx % 7] + 12 * (idx / 7) - s[degree];
}

static void sort_unique(Chord& c) {
  for (int i = 1; i < c.n; i++)
    for (int j = i; j > 0 && c.iv[j] < c.iv[j - 1]; j--) {
      uint8_t t = c.iv[j]; c.iv[j] = c.iv[j - 1]; c.iv[j - 1] = t;
    }
  int w = 1;
  for (int i = 1; i < c.n; i++)
    if (c.iv[i] != c.iv[w - 1]) c.iv[w++] = c.iv[i];
  c.n = (uint8_t)w;
}

Chord build_chord(int key, int scale, int degree, JoyDir dir) {
  scale = clampi(scale, 0, kNumScales - 1);
  degree = clampi(degree, 0, 6);
  key = wrap12(key);
  Chord c{};
  c.degree = (uint8_t)degree;
  c.root_pc = (uint8_t)wrap12(key + kScales[scale].steps[degree]);
  int third = stack(scale, degree, 2), fifth = stack(scale, degree, 4);
  int seventh = stack(scale, degree, 6), ninth = stack(scale, degree, 8);
  auto set = [&c](std::initializer_list<int> ivs) {
    c.n = 0;
    for (int v : ivs) c.iv[c.n++] = (uint8_t)v;
  };
  switch (dir) {
    case kDirUp: set({0, third, fifth, seventh}); break;
    case kDirUpRight: set({0, third, fifth, seventh, ninth}); break;
    case kDirRight: set({0, third, fifth, ninth}); break;
    case kDirDownRight: set({0, third, fifth, 9}); break;
    case kDirDown: set({0, 5, 7}); break;
    case kDirDownLeft: set({0, 4, 7, 10}); break;
    case kDirLeft:
      // Maior vira menor; menor, diminuto e aumentado viram maior ou menor com 5ª justa.
      set({0, third == 4 && fifth == 7 ? 3 : (third == 3 && fifth == 7 ? 4 : third), 7});
      break;
    case kDirUpLeft: set({0, 2, 7}); break;
    default: set({0, third, fifth}); break;
  }
  sort_unique(c);
  return c;
}

int voice_chord(const Chord& c, int key, int scale, int base_note, bool bass, uint8_t* out, int max) {
  int root = base_note + wrap12(key) + kScales[clampi(scale, 0, kNumScales - 1)].steps[c.degree];
  int n = 0;
  if (bass && n < max && root - 12 >= 0) out[n++] = (uint8_t)(root - 12);
  for (int i = 0; i < c.n && n < max; i++) {
    int note = root + c.iv[i];
    if (note <= 127) out[n++] = (uint8_t)note;
  }
  return n;
}

int scale_note(int key, int scale, int degree, int octave, int base_note) {
  scale = clampi(scale, 0, kNumScales - 1);
  int d = ((degree % 7) + 7) % 7;
  int note = base_note + 12 * (octave + (degree - d) / 7) + wrap12(key) + kScales[scale].steps[d];
  return clampi(note, 0, 127);
}

bool key_uses_flats(int key, int scale) {
  int parent = wrap12(key + kScales[clampi(scale, 0, kNumScales - 1)].parent_offset);
  return parent == 5 || parent == 10 || parent == 3 || parent == 8 || parent == 1 || parent == 6;
}

const char* pc_name(int pc, bool flats) {
  static const char* const kSharp[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
  static const char* const kFlat[12] = {"C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"};
  return (flats ? kFlat : kSharp)[wrap12(pc)];
}

void note_name(int midi, bool flats, char* out, int max) {
  StrBuf b(out, max);
  b.add(pc_name(midi, flats));
  b.add_int(midi / 12 - 1);  // MIDI 60 = C4
}

// Sufixos das bases de 3 e 4 sons, pelos intervalos (sem a 9ª) como máscara de 12 bits.
struct Suffix { uint16_t mask; const char* name; };
static constexpr uint16_t M(std::initializer_list<int> ivs) {
  uint16_t m = 1;  // fundamental
  for (int v : ivs) m |= (uint16_t)(1u << v);
  return m;
}
static const Suffix kSuffixes[] = {
    {M({4, 7}), ""},          {M({3, 7}), "m"},          {M({3, 6}), "dim"},
    {M({4, 8}), "aug"},       {M({2, 7}), "sus2"},       {M({5, 7}), "sus4"},
    {M({4, 7, 11}), "maj7"},  {M({3, 7, 10}), "m7"},     {M({4, 7, 10}), "7"},
    {M({3, 6, 10}), "m7b5"},  {M({3, 6, 9}), "dim7"},    {M({3, 7, 11}), "m(maj7)"},
    {M({4, 8, 11}), "maj7#5"},{M({4, 8, 10}), "7#5"},    {M({4, 7, 9}), "6"},
    {M({3, 7, 9}), "m6"},     {M({4, 8, 9}), "aug6"},    {M({5, 7, 10}), "7sus4"},
    {M({2, 7, 10}), "7sus2"},
};

// Com a 9ª natural, a 7ª vira 9 no nome.
struct NinthName { const char* seventh; const char* ninth; };
static const NinthName kNinths[] = {
    {"maj7", "maj9"}, {"m7", "m9"}, {"7", "9"}, {"m(maj7)", "m(maj9)"},
    {"m7b5", "m9b5"}, {"dim7", "dim9"}, {"maj7#5", "maj9#5"}, {"7#5", "9#5"},
};

static bool streq(const char* a, const char* b) {
  while (*a && *a == *b) { a++; b++; }
  return *a == *b;
}

void chord_name(const Chord& c, bool flats, char* out, int max) {
  StrBuf b(out, max);
  b.add(pc_name(c.root_pc, flats));
  uint16_t mask = 1;
  int ninth = 0;
  for (int i = 1; i < c.n; i++) {
    if (c.iv[i] >= 13) ninth = c.iv[i];
    else mask |= (uint16_t)(1u << (c.iv[i] % 12));
  }
  const char* base = nullptr;
  for (const Suffix& s : kSuffixes)
    if (s.mask == mask) { base = s.name; break; }
  if (!base) { b.add("?"); return; }
  bool has_seventh = (mask & (1u << 10 | 1u << 11)) || streq(base, "dim7");
  if (!ninth) { b.add(base); return; }
  if (has_seventh) {
    if (ninth == 14) {
      for (const NinthName& n : kNinths)
        if (streq(n.seventh, base)) { b.add(n.ninth); return; }
    }
    b.add(base);
    b.add(ninth == 13 ? "(b9)" : ninth == 15 ? "(#9)" : "(9)");
    return;
  }
  // Sem 7ª: add9.
  b.add(base);
  b.add(ninth == 13 ? "(addb9)" : ninth == 15 ? "(add#9)" : (base[0] ? "(add9)" : "add9"));
}

void roman_name(const Chord& c, char* out, int max) {
  static const char* const kUpper[7] = {"I", "II", "III", "IV", "V", "VI", "VII"};
  static const char* const kLower[7] = {"i", "ii", "iii", "iv", "v", "vi", "vii"};
  StrBuf b(out, max);
  bool minor = false, dim = false, aug = false;
  for (int i = 1; i < c.n; i++) {
    if (c.iv[i] == 3) minor = true;
    if (c.iv[i] == 6) dim = true;
    if (c.iv[i] == 8) aug = true;
  }
  b.add(minor ? kLower[c.degree] : kUpper[c.degree]);
  if (minor && dim) b.add("o");
  else if (aug && !minor) b.add("+");
}

}  // namespace openchord
