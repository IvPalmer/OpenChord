#include "theory.h"

#include "util.h"

namespace openchord {

// As novas (issue #8) entram no fim, para não mudar o índice das outras. Nas de 5 e 6 notas os
// acordes vêm de uma escala de 7: maior na pentatônica maior, menor na menor, dórico no blues.
const Scale kScales[kNumScales] = {
    {"maior", 7, {0, 2, 4, 5, 7, 9, 11}, 0, -1},
    {"menor", 7, {0, 2, 3, 5, 7, 8, 10}, 3, -1},
    {"menor harm", 7, {0, 2, 3, 5, 7, 8, 11}, 3, -1},
    {"dorico", 7, {0, 2, 3, 5, 7, 9, 10}, 10, -1},
    {"mixolidio", 7, {0, 2, 4, 5, 7, 9, 10}, 5, -1},
    {"lidio", 7, {0, 2, 4, 6, 7, 9, 11}, 7, -1},
    {"frigio", 7, {0, 1, 3, 5, 7, 8, 10}, 8, -1},
    {"menor mel", 7, {0, 2, 3, 5, 7, 9, 11}, 3, -1},
    {"penta maior", 5, {0, 2, 4, 7, 9}, 0, 0},
    {"penta menor", 5, {0, 3, 5, 7, 10}, 3, 1},
    {"blues", 6, {0, 3, 5, 6, 7, 10}, 3, 3},
};

int degree_offset(int scale, int degree) {
  const Scale& s = kScales[clampi(scale, 0, kNumScales - 1)];
  int d = clampi(degree, 0, 6);
  return s.steps[d % s.n] + 12 * (d / s.n);
}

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
    "M/m",    // ← troca maior e menor (paralelo)
    "sus2",   // ↖ 1-2-5
};

const char* dir_label(JoyDir d) { return d < kDirCount ? kDirLabels[d] : ""; }

// EMPRESTIMO: de onde vem o acorde em cada direção. As escalas, do mais claro ao mais escuro pela
// direita; as funções à esquerda. O paralelo depende da escala atual (kSrcParallel).
static const char* const kBorrowLabels[kDirCount] = {
    "",          // centro: a tríade da escala
    "paralelo",  // ↑ menor natural num tom de 3ª maior, maior num de 3ª menor
    "lidio",     // ↗
    "mixo",      // →
    "dorico",    // ↘
    "frigio",    // ↓
    "m harm",    // ↙ menor harmônica
    "V/x",       // ← dominante secundária do grau
    "subV",      // ↖ substituto de trítono dela
};
static constexpr uint8_t kSrcParallel = kNumSrc;
static const uint8_t kBorrowDir[kDirCount] = {
    kSrcNone, kSrcParallel, kSrcLydian, kSrcMixo, kSrcDorian, kSrcPhrygian, kSrcHarm, kSrcSecDom, kSrcSubV,
};
// Escala de cada origem (índice em kScales) e o nome que a tela mostra.
static const int8_t kSrcScale[kNumSrc] = {-1, 0, 1, 5, 4, 3, 6, 2, -1, -1};
static const char* const kSrcNames[kNumSrc] = {
    "", "maior", "menor", "lidio", "mixo", "dorico", "frigio", "m harm", "dom sec", "tritono",
};

// TENSOES: cores fixas na fundamental do grau, como o dom7 e os sus do padrão. Até 5 notas: o 13 e o
// m11 ficam sem a 5ª.
static const char* const kTensionLabels[kDirCount] = {
    "", "13", "#11", "6/9", "m9", "m11", "7b9", "7#9", "9sus4",
};
struct Tension {
  uint8_t n;
  uint8_t iv[kMaxChordTones];
  const char* suffix;  // nome depois da fundamental
};
static const Tension kTensions[kDirCount] = {
    {0, {}, nullptr},                     // centro: a tríade
    {5, {0, 4, 10, 14, 21}, "13"},        // ↑ 1-3-b7-9-13
    {5, {0, 4, 7, 11, 18}, "maj7(#11)"},  // ↗ lídio
    {5, {0, 4, 7, 9, 14}, "6/9"},         // →
    {5, {0, 3, 7, 10, 14}, "m9"},         // ↘
    {5, {0, 3, 10, 14, 17}, "m11"},       // ↓ 1-b3-b7-9-11
    {5, {0, 4, 7, 10, 13}, "7(b9)"},      // ↙
    {5, {0, 4, 7, 10, 15}, "7(#9)"},      // ←
    {5, {0, 5, 7, 10, 14}, "9sus4"},      // ↖
};

// EXPRESSAO: o joystick é contínuo e não escolhe o acorde (diagonais sem rótulo).
static const char* const kExprLabels[kDirCount] = {
    "", "vibrato", "", "bend +", "", "filtro", "", "bend -", "",
};

struct JoyMapDef {
  const char* name;
  const char* tag;
  const char* const* labels;
};
static const JoyMapDef kJoyMaps[kNumJoyMaps] = {
    {"padrao", "", kDirLabels},
    {"emprestimo", "EMP", kBorrowLabels},
    {"tensoes", "TEN", kTensionLabels},
    {"expressao", "EXP", kExprLabels},
};

const char* joy_map_name(int map) { return map >= 0 && map < kNumJoyMaps ? kJoyMaps[map].name : ""; }
const char* joy_map_tag(int map) { return map >= 0 && map < kNumJoyMaps ? kJoyMaps[map].tag : ""; }
const char* joy_label(int map, JoyDir d) {
  return map >= 0 && map < kNumJoyMaps && d < kDirCount ? kJoyMaps[map].labels[d] : "";
}
bool joy_map_types(int map) { return map != kMapExpr; }
const char* borrow_source(const Chord& c) { return c.source < kNumSrc ? kSrcNames[c.source] : ""; }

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

// EMPRESTIMO no grau hd (da escala dos acordes h) da tecla, que está off semitons acima da tônica.
static void borrow(Chord& c, int key, int h, int hd, int off, int src) {
  if (src == kSrcParallel) src = kScales[h].steps[2] == 3 ? kSrcMajor : kSrcMinor;
  c.source = (uint8_t)src;
  if (src == kSrcSecDom || src == kSrcSubV) {
    // Dominante com 7ª: V/x uma 5ª acima do grau (soa uma 4ª abaixo; nos graus a menos de uma 4ª da
    // tônica, uma 5ª acima); subV/x meio tom acima do grau.
    int r = src == kSrcSubV ? off + 1 : (off >= 5 ? off - 5 : off + 7);
    c.root_off = (uint8_t)r;
    c.n = 4;
    c.iv[0] = 0, c.iv[1] = 4, c.iv[2] = 7, c.iv[3] = 10;
    c.func = src == kSrcSecDom ? kFuncSecDom : kFuncSubV;
    c.target_minor = stack(h, hd, 2) == 3;
  } else {
    // A tríade do mesmo grau na escala de origem; a tecla fica na oitava dela.
    int s = kSrcScale[src];
    int r = off - kScales[h].steps[hd] + kScales[s].steps[hd];
    c.root_off = (uint8_t)r;
    c.n = 3;
    c.iv[0] = 0, c.iv[1] = (uint8_t)stack(s, hd, 2), c.iv[2] = (uint8_t)stack(s, hd, 4);
    c.roman_acc = (int8_t)(kScales[s].steps[hd] - kScales[h].steps[hd]);
  }
  c.root_pc = (uint8_t)wrap12(key + c.root_off);
}

Chord build_chord(int key, int scale, int degree, JoyDir dir, int map) {
  scale = clampi(scale, 0, kNumScales - 1);
  degree = clampi(degree, 0, 6);
  key = wrap12(key);
  if (dir >= kDirCount || !joy_map_types(map) || map < 0 || map >= kNumJoyMaps) dir = kDirCenter;
  Chord c{};
  int off = degree_offset(scale, degree);
  c.degree = (uint8_t)degree;
  c.root_off = (uint8_t)off;
  c.root_pc = (uint8_t)wrap12(key + off);
  // Grau da fundamental na escala dos acordes.
  int h = kScales[scale].harmony < 0 ? scale : kScales[scale].harmony;
  int hd = -1;
  for (int i = 0; i < 7; i++)
    if (kScales[h].steps[i] == off % 12) hd = i;
  int third, fifth, seventh, ninth;
  if (hd >= 0) {
    third = stack(h, hd, 2), fifth = stack(h, hd, 4);
    seventh = stack(h, hd, 6), ninth = stack(h, hd, 8);
    c.roman = (uint8_t)hd;
  } else {
    // Nota fora da escala dos acordes (a ♭5 do blues): diminuto de passagem para o grau de cima.
    third = 3, fifth = 6, seventh = 9, ninth = 14;
    for (int i = 0; i < 7; i++)
      if (kScales[h].steps[i] == (off + 1) % 12) c.roman = (uint8_t)i;
    c.roman_acc = -1;
  }
  auto set = [&c](std::initializer_list<int> ivs) {
    c.n = 0;
    for (int v : ivs) c.iv[c.n++] = (uint8_t)v;
  };
  if (map == kMapBorrow && dir != kDirCenter && hd >= 0) {
    // Sem grau (a ♭5 do blues), não há o que emprestar: fica o acorde de passagem, abaixo.
    borrow(c, key, h, hd, off, kBorrowDir[dir]);
    return c;
  }
  if (map == kMapTension && dir != kDirCenter) {
    const Tension& t = kTensions[dir];
    c.n = t.n;
    for (int i = 0; i < t.n; i++) c.iv[i] = t.iv[i];
    c.suffix = t.suffix;
    return c;
  }
  if (map != kMapDefault) dir = kDirCenter;  // EMPRESTIMO sem grau: a tríade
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
  (void)scale;
  int root = base_note + wrap12(key) + c.root_off;
  int n = 0;
  if (bass && n < max && root - 12 >= 0) out[n++] = (uint8_t)(root - 12);
  for (int i = 0; i < c.n && n < max; i++) {
    int note = root + c.iv[i];
    if (note <= 127) out[n++] = (uint8_t)note;
  }
  return n;
}

int voice_position(const Chord& c, int root_note, int pos, uint8_t* out, int max) {
  int n = c.n, w = 0;
  if (n <= 0) return 0;
  for (int j = 0; j < n && w < max; j++) {
    int t = j + pos;
    int oct = t >= 0 ? t / n : -((-t + n - 1) / n);  // divisão arredondando para baixo
    int note = root_note + c.iv[t - oct * n] + 12 * oct;
    if (note >= 0 && note <= 127) out[w++] = (uint8_t)note;
  }
  return w;
}

static int mean_x4(const uint8_t* a, int n) {  // média × 4, sem ponto flutuante
  int s = 0;
  for (int i = 0; i < n; i++) s += a[i];
  return n ? 4 * s / n : 0;
}

static int nearest(const uint8_t* a, int n, int v) {
  int best = 127;
  for (int i = 0; i < n; i++) {
    int d = a[i] > v ? a[i] - v : v - a[i];
    if (d < best) best = d;
  }
  return best;
}

int lead_position(const Chord& c, int root_note, const uint8_t* prev, int prev_n) {
  if (prev_n <= 0) return 0;
  uint8_t home[kMaxChordTones], cand[kMaxChordTones];
  int hn = voice_position(c, root_note, 0, home, kMaxChordTones);
  int home_mean = mean_x4(home, hn);
  int best = 0, best_cost = 1 << 30;
  for (int p = -c.n; p <= c.n; p++) {
    int n = voice_position(c, root_note, p, cand, kMaxChordTones);
    int drift = mean_x4(cand, n) - home_mean;
    if (drift < 0) drift = -drift;
    if (n == 0 || drift > 4 * 7) continue;
    // Distância de cada nota nova à anterior mais perto, e de cada anterior à nova mais perto.
    int cost = 0;
    for (int i = 0; i < n; i++) cost += nearest(prev, prev_n, cand[i]);
    for (int i = 0; i < prev_n; i++) cost += nearest(cand, n, prev[i]);
    cost = cost * 8 + drift;  // no empate, a mais perto da posição fundamental
    if (cost < best_cost) { best_cost = cost; best = p; }
  }
  return best;
}

int scale_note(int key, int scale, int degree, int octave, int base_note) {
  scale = clampi(scale, 0, kNumScales - 1);
  int n = kScales[scale].n;
  int d = ((degree % n) + n) % n;
  int note = base_note + 12 * (octave + (degree - d) / n) + wrap12(key) + kScales[scale].steps[d];
  return clampi(note, 0, 127);
}

bool key_uses_flats(int key, int scale) {
  int parent = wrap12(key + kScales[clampi(scale, 0, kNumScales - 1)].parent_offset);
  return parent == 5 || parent == 10 || parent == 3 || parent == 8 || parent == 1 || parent == 6;
}

bool chord_flats(const Chord& c, bool key_flats) {
  if (c.source == kSrcNone) return key_flats;
  if (c.func == kFuncSubV || c.roman_acc < 0) return true;
  return c.roman_acc > 0 ? false : key_flats;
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
  if (c.suffix) {
    b.add(c.suffix);
    return;
  }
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
  if (c.func != kFuncNone) {  // "V/ii", "subV/vi": o grau alvo, minúsculo se ele é menor
    b.add(c.func == kFuncSubV ? "subV/" : "V/");
    b.add(c.target_minor ? kLower[c.roman % 7] : kUpper[c.roman % 7]);
    return;
  }
  bool minor = false, dim = false, aug = false;
  for (int i = 1; i < c.n; i++) {
    if (c.iv[i] == 3) minor = true;
    if (c.iv[i] == 6) dim = true;
    if (c.iv[i] == 8) aug = true;
  }
  if (c.roman_acc < 0) b.add("b");
  if (c.roman_acc > 0) b.add("#");
  b.add(minor ? kLower[c.roman % 7] : kUpper[c.roman % 7]);
  if (minor && dim) b.add("o");
  else if (aug && !minor) b.add("+");
}

}  // namespace openchord
