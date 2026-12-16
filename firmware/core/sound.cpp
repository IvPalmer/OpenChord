#include "sound.h"

#include "util.h"

namespace openchord {

const char* wave_name(int w) {
  static const char* const kNames[kNumWaves] = {"serra", "pulso", "triangulo", "seno", "fm", "onda"};
  return w >= 0 && w < kNumWaves ? kNames[w] : "";
}

static const char* dest_name(int d) {
  static const char* const kNames[kNumLfoDest] = {"altura", "filtro", "pulso"};
  return d >= 0 && d < kNumLfoDest ? kNames[d] : "";
}

const ParamDef kParams[kNumSoundParams] = {
    {"onda 1", 0, kNumWaves - 1, kWaveSaw, kPkWave},
    {"semitom 1", -24, 24, 0, kPkSemi},
    {"fino 1", -50, 50, 0, kPkCents},
    {"nivel 1", 0, 100, 80, kPkPct},
    {"onda 2", 0, kNumWaves - 1, kWaveSaw, kPkWave},
    {"semitom 2", -24, 24, 0, kPkSemi},
    {"fino 2", -50, 50, 0, kPkCents},
    {"nivel 2", 0, 100, 80, kPkPct},
    {"desafinar", 0, 50, 8, kPkCents},
    {"largura pulso", 5, 95, 50, kPkPct},
    {"fm razao", 50, 800, 100, kPkRatio},
    {"fm indice", 0, 100, 40, kPkPct},
    {"ataque", 1, 5000, 10, kPkTime},
    {"decay", 5, 10000, 500, kPkTime},
    {"sustain", 0, 100, 80, kPkPct},
    {"release", 5, 10000, 300, kPkTime},
    {"corte", 40, 12000, 3000, kPkHz},
    {"ressonancia", 0, 100, 20, kPkPct},
    {"velocidade", 1, 200, 55, kPkRate},
    {"profundidade", 0, 100, 0, kPkPct},
    {"alvo", 0, kNumLfoDest - 1, kLfoPitch, kPkDest},
    {"glide", 0, 2000, 0, kPkTime},
    {"estereo", 0, 100, 50, kPkPct},
    {"chorus", 0, 100, 0, kPkAmount},
    {"nivel", 0, 100, 80, kPkPct},
    {"drive", 0, 100, 0, kPkAmount},
    {"tape", 0, 100, 0, kPkAmount},
    {"flanger", 0, 100, 0, kPkAmount},
    {"flanger veloc", 1, 100, 3, kPkRate},
    {"flanger prof", 0, 100, 50, kPkPct},
    {"flanger retorno", 0, 80, 40, kPkPct},
    {"delay", 0, 100, 0, kPkAmount},
};

// Passos do encoder nos parâmetros de faixa larga: valores redondos, mais densos onde o ouvido
// distingue mais.
static const int16_t kTimes[] = {0,   1,   2,   3,   5,    7,    10,   15,   20,   30,   40,   50,
                                 60,  80,  100, 120, 150,  200,  250,  300,  350,  400,  500,  600,
                                 700, 800, 1000, 1200, 1500, 2000, 2500, 3000, 4000, 5000, 7000, 10000};
static const int16_t kCutoffs[] = {40,   60,   80,   100,  120,  150,  200,  250,  300,  400,  500,
                                   600,  700,  800,  900,  1000, 1200, 1500, 1700, 2000, 2200, 2500,
                                   3000, 3500, 4000, 5000, 6000, 7000, 8000, 10000, 12000};
static const int16_t kRates[] = {1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50, 55, 60, 70, 80, 100, 120, 150, 200};
static const int16_t kRatios[] = {50, 100, 141, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800};

template <int N>
static int table_step(const int16_t (&t)[N], int v, int d, int lo, int hi) {
  for (; d > 0; d--) {  // o primeiro valor da tabela acima de v
    int i = 0;
    while (i < N && t[i] <= v) i++;
    if (i == N || t[i] > hi) break;
    v = t[i];
  }
  for (; d < 0; d++) {  // o último abaixo
    int i = N - 1;
    while (i >= 0 && t[i] >= v) i--;
    if (i < 0 || t[i] < lo) break;
    v = t[i];
  }
  return v;
}

int param_step(int p, int v, int d) {
  if (p < 0 || p >= kNumSoundParams) return v;
  const ParamDef& def = kParams[p];
  int n = def.max - def.min + 1;
  switch (def.kind) {
    case kPkWave:
    case kPkDest: return def.min + (((v - def.min + d) % n) + n) % n;
    case kPkSemi:
    case kPkCents: v += d; break;
    case kPkPct:
    case kPkAmount: v += 5 * d; break;
    case kPkTime: v = table_step(kTimes, v, d, def.min, def.max); break;
    case kPkHz: v = table_step(kCutoffs, v, d, def.min, def.max); break;
    case kPkRate: v = table_step(kRates, v, d, def.min, def.max); break;
    case kPkRatio: v = table_step(kRatios, v, d, def.min, def.max); break;
    default: break;
  }
  return clampi(v, def.min, def.max);
}

// "1.5" a partir de 15 décimos.
static void add_tenths(StrBuf& b, int v) {
  b.add_int(v / 10);
  if (v % 10) b.put('.').add_int(v % 10);
}

void param_text(int p, int v, char* out, int max) {
  StrBuf b(out, max);
  if (p < 0 || p >= kNumSoundParams) return;
  const ParamDef& def = kParams[p];
  switch (def.kind) {
    case kPkWave: b.add(wave_name(v)); break;
    case kPkDest: b.add(dest_name(v)); break;
    case kPkSemi: b.add_signed(v); break;
    case kPkCents:
      if (def.min < 0) b.add_signed(v);
      else b.add_int(v);
      b.add(" ct");
      break;
    case kPkPct: b.add_int(v).add("%"); break;
    case kPkAmount:
      if (v == 0) b.add("deslig");
      else b.add_int(v).add("%");
      break;
    case kPkTime:
      if (v == 0) b.add("deslig");
      else if (v < 1000) b.add_int(v).add(" ms");
      else { add_tenths(b, v / 100); b.add(" s"); }
      break;
    case kPkHz:
      if (v < 1000) b.add_int(v).add(" Hz");
      else { add_tenths(b, v / 100); b.add(" kHz"); }
      break;
    case kPkRate: add_tenths(b, v); b.add(" Hz"); break;
    case kPkRatio:
      b.add_int(v / 100).put('.').put((char)('0' + v / 10 % 10)).put((char)('0' + v % 10));
      break;
    default: break;
  }
}

void sound_clamp(Sound& s) {
  for (int p = 0; p < kNumSoundParams; p++) s.v[p] = (int16_t)clampi(s.v[p], kParams[p].min, kParams[p].max);
  s.name[kSoundName - 1] = 0;
}

// Sons próprios do projeto: nomes, formas e valores nossos (nada vem do HiChord).
// Linha de cima: osc 1 (onda, semitons, cents, nível), osc 2 (idem), desafinar, largura do pulso,
// razão e índice do FM. Linha do meio: ataque, decay, sustain, release (ms, %), corte e
// ressonância, LFO (décimos de Hz, profundidade, alvo), glide, estéreo, chorus e nível. Linha de
// baixo, os efeitos: drive, tape, flanger (mistura, décimos de Hz, profundidade, retorno) e o envio
// ao delay (o tempo, o retorno e a cor do delay e o reverb são da página EFEITOS).
const Sound kFactory[kNumFactory] = {
    // Pad: duas serras abertas, ataque lento e o LFO lento no filtro; ecos para dar espaço.
    {"NUVEM", {kWaveSaw, 0, 0, 80, kWaveSaw, 0, 0, 80, 12, 50, 100, 0,
               400, 900, 85, 1500, 1500, 15, 3, 20, kLfoFilter, 0, 70, 50, 80,
               0, 0, 0, 3, 50, 40, 25}},
    // Teclado de FM, vítreo: razão 1, índice médio, decaimento de piano elétrico; um pouco de delay.
    {"VIDRO", {kWaveFm, 0, 0, 90, kWaveSine, 12, 0, 20, 3, 50, 100, 36,
               3, 1200, 25, 500, 8000, 10, 40, 0, kLfoPitch, 0, 40, 40, 85,
               0, 0, 0, 3, 50, 40, 20}},
    // Pluck: serra e pulso estreito uma oitava acima, sem sustain, com o delay bem presente.
    {"GOTA", {kWaveSaw, 0, 0, 80, kWavePulse, 12, 0, 40, 5, 30, 100, 0,
              2, 400, 0, 300, 2500, 30, 50, 0, kLfoPitch, 0, 50, 0, 90,
              0, 0, 0, 3, 50, 40, 35}},
    // Órgão: senos na fundamental e na 12ª (3º harmônico), vibrato leve, chorus e um pouco de drive.
    {"TUBO", {kWaveSine, 0, 0, 80, kWaveSine, 19, 0, 45, 2, 50, 100, 0,
              5, 100, 100, 80, 8000, 0, 60, 8, kLfoPitch, 0, 60, 60, 80,
              25, 0, 0, 3, 50, 40, 0}},
    // Sino de FM: razão 3,5 e decaimento longo, com ecos.
    {"SINO", {kWaveFm, 0, 0, 90, kWaveSine, 24, 0, 15, 2, 50, 350, 44,
              2, 2500, 0, 2000, 10000, 0, 50, 0, kLfoPitch, 0, 50, 0, 90,
              0, 0, 0, 3, 50, 40, 25}},
    // Lead: serra e pulso, ressonância e vibrato, com drive e delay.
    {"RAIO", {kWaveSaw, 0, 0, 80, kWavePulse, 0, 0, 60, 8, 40, 100, 0,
              5, 300, 85, 200, 3000, 35, 55, 15, kLfoPitch, 0, 40, 0, 80,
              30, 0, 0, 3, 50, 40, 20}},
    // Baixo: serra e seno uma oitava abaixo, filtro fechado e um pouco de drive; no NOTA, glide de
    // lead mono. Sem delay, para o grave não embolar.
    {"GRAVE", {kWaveSaw, -12, 0, 80, kWaveSine, -12, 0, 70, 4, 50, 100, 0,
               2, 350, 60, 120, 900, 40, 55, 0, kLfoPitch, 40, 10, 0, 90,
               20, 0, 0, 3, 50, 40, 0}},
    // Pad de pulso: a largura anda com o LFO (PWM), um triângulo uma oitava acima e o flanger lento.
    {"BRUMA", {kWavePulse, 0, 0, 75, kWaveTri, 12, 0, 40, 6, 50, 100, 0,
               600, 1000, 80, 2000, 2200, 10, 5, 60, kLfoPw, 0, 80, 40, 80,
               0, 0, 45, 2, 70, 50, 0}},
    // Teclado macio: triângulo e seno, decaimento curto, na fita (wow e agudos gastos).
    {"FELTRO", {kWaveTri, 0, 0, 80, kWaveSine, 12, 0, 30, 3, 50, 100, 0,
                3, 1000, 30, 350, 3000, 5, 55, 0, kLfoPitch, 0, 40, 30, 90,
                0, 45, 0, 3, 50, 40, 15}},
    // Harmônio: a onda em loop duas vezes, desafinada, como palhetas, com um pouco de fita.
    {"FOLE", {kWaveLoop, 0, 0, 75, kWaveLoop, 0, 0, 75, 8, 50, 100, 0,
              60, 200, 90, 150, 3500, 10, 50, 6, kLfoPitch, 0, 50, 30, 80,
              0, 20, 0, 3, 50, 40, 0}},
    // Apito: seno com vibrato e glide; no NOTA é um lead mono, com ecos.
    {"APITO", {kWaveSine, 0, 0, 80, kWaveTri, 12, 0, 25, 0, 50, 100, 0,
               15, 200, 90, 200, 6000, 0, 55, 20, kLfoPitch, 80, 20, 0, 85,
               0, 0, 0, 3, 50, 40, 30}},
};

// ------------------------------------------------------------------ formato gravado
static uint32_t fnv1a(const uint8_t* p, int n) {
  uint32_t h = 2166136261u;
  for (int i = 0; i < n; i++) h = (h ^ p[i]) * 16777619u;
  return h;
}

static void put16(uint8_t* p, int v) { p[0] = (uint8_t)(v & 0xFF); p[1] = (uint8_t)((v >> 8) & 0xFF); }
static int get16(const uint8_t* p) { return (int16_t)(uint16_t)(p[0] | (p[1] << 8)); }
static void put32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (8 * i)); }
static uint32_t get32(const uint8_t* p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int store_encode(const UserBank& b, uint8_t* out, int max) {
  int slot_len = 1 + kSoundName + 2 * kNumSoundParams;
  int len = kStoreHeader + 4 + kStoreFavs + kNumUserSlots * slot_len;
  if (!out || max < len) return 0;
  uint8_t* p = out + kStoreHeader;
  *p++ = kNumUserSlots;
  *p++ = kNumSoundParams;
  *p++ = kStoreFavs;
  *p++ = 0;
  for (int i = 0; i < kStoreFavs; i++) *p++ = b.fav[i];
  for (int s = 0; s < kNumUserSlots; s++) {
    const Sound& snd = b.slot[s];
    *p++ = snd.name[0] ? 1 : 0;
    for (int i = 0; i < kSoundName; i++) *p++ = (uint8_t)(i < kSoundName - 1 ? snd.name[i] : 0);
    for (int k = 0; k < kNumSoundParams; k++, p += 2) put16(p, snd.v[k]);
  }
  put32(out, kStoreMagic);
  put16(out + 4, kStoreVersion);
  put16(out + 6, len - kStoreHeader);
  put32(out + 8, fnv1a(out + kStoreHeader, len - kStoreHeader));
  return len;
}

bool store_decode(const uint8_t* in, int n, UserBank& b) {
  if (!in || n < kStoreHeader + 4) return false;
  uint16_t version = (uint16_t)get16(in + 4);
  if (get32(in) != kStoreMagic || version < kStoreVersionMin || version > kStoreVersion) return false;
  int len = (uint16_t)get16(in + 6);
  if (len != n - kStoreHeader || fnv1a(in + kStoreHeader, len) != get32(in + 8)) return false;
  const uint8_t* p = in + kStoreHeader;
  const uint8_t* end = p + len;
  int slots = p[0], params = p[1], favs = p[2];
  p += 4;
  int slot_len = 1 + kSoundName + 2 * params;
  if (slots > kNumUserSlots || params > kNumSoundParams || favs > kStoreFavs) return false;
  if (version == 1 && params > kNumSoundParamsV1) return false;  // a versão 1 não tinha efeitos
  if (p + favs + slots * slot_len != end) return false;
  UserBank r = b;  // só muda b se tudo foi lido
  for (int i = 0; i < favs; i++) r.fav[i] = *p++;
  for (int s = 0; s < kNumUserSlots; s++) {
    Sound& snd = r.slot[s];
    snd.name[0] = 0;
    for (int k = 0; k < kNumSoundParams; k++) snd.v[k] = kParams[k].def;
    if (s >= slots) continue;
    bool used = *p++ != 0;
    for (int i = 0; i < kSoundName; i++) snd.name[i] = (char)*p++;
    for (int k = 0; k < params; k++, p += 2) snd.v[k] = (int16_t)get16(p);
    snd.name[kSoundName - 1] = 0;
    for (int i = 0; snd.name[i]; i++)  // só ASCII visível no nome
      if (snd.name[i] < 32 || snd.name[i] > 126) snd.name[i] = '?';
    if (!used) snd.name[0] = 0;
    else if (!snd.name[0]) snd.name[0] = '?';
    sound_clamp(snd);
  }
  b = r;
  return true;
}

}  // namespace openchord
