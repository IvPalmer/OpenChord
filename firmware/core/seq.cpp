#include "seq.h"

#include "theory.h"
#include "util.h"

namespace openchord {

const SeqDiv kSeqDivs[kNumSeqDivs] = {{"1/16", 24}, {"1/8", 48}, {"1/4", 96}};

void seq_locate(const Pattern& p, uint64_t u, uint32_t& count, uint32_t& phase, uint32_t& len) {
  uint32_t pair = 2u * kSeqDivs[p.div < kNumSeqDivs ? p.div : 0].pulses * kSeqPulseUnits;
  uint32_t first = (uint32_t)((uint64_t)pair * clampi(p.swing, kSeqSwingMin, kSeqSwingMax) / 100);
  uint32_t in = (uint32_t)(u % pair);
  count = (uint32_t)(u / pair) * 2u;
  if (in < first) {
    phase = in;
    len = first;
  } else {
    count++;
    phase = in - first;
    len = pair - first;
  }
}

bool seq_has_chords(const Pattern& p) {
  for (int i = 0; i < p.length && i < kSeqSteps; i++)
    if (p.step[i].kind == kStepChord) return true;
  return false;
}

int seq_slots(const Pattern& p) {
  int len = p.length < 1 ? 1 : p.length > kSeqSteps ? kSeqSteps : p.length;
  return len < kSeqSteps ? len + 1 : kSeqSteps;
}

int seq_trimmed(const Pattern& p) {
  int n = p.length < 1 ? 1 : p.length > kSeqSteps ? kSeqSteps : p.length;
  while (n > 1 && p.step[n - 1].kind == kStepRest) n--;
  return n;
}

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

static void put_step(uint8_t* p, const Step& s) {
  p[0] = (uint8_t)((s.kind & 3) | ((s.degree & 7) << 2) | ((s.inv & 7) << 5));
  p[1] = (uint8_t)s.octave;
  p[2] = (uint8_t)((s.dir & 0x0F) | (s.map << 4));
  p[3] = (uint8_t)(s.bass >= 0 ? s.bass + 1 : 0);
}

// Lê um passo de nb bytes (os que faltam ficam no padrão) e põe na faixa.
static Step get_step(const uint8_t* p, int nb) {
  uint8_t b[kSeqStepBytes] = {0, 0, 0, 0};
  for (int i = 0; i < nb && i < kSeqStepBytes; i++) b[i] = p[i];
  Step s;
  int kind = b[0] & 3, degree = (b[0] >> 2) & 7;
  if (kind > kStepChord || (kind == kStepChord && degree > 6)) return s;  // pausa
  s.kind = (uint8_t)kind;
  if (kind != kStepChord) return s;
  s.degree = (uint8_t)degree;
  s.inv = (uint8_t)clampi(b[0] >> 5, 0, kMaxChordTones - 1);
  s.octave = (int8_t)clampi((int8_t)b[1], -3, 3);
  int dir = b[2] & 0x0F, map = b[2] >> 4;
  bool ok = dir > kDirCenter && dir < kDirCount && map < kNumJoyMaps && joy_map_types(map);
  s.dir = ok ? (uint8_t)dir : (uint8_t)kDirCenter;
  s.map = ok ? (uint8_t)map : (uint8_t)kMapDefault;
  s.bass = b[3] >= 1 && b[3] <= 7 ? (int8_t)(b[3] - 1) : (int8_t)-1;
  return s;
}

int seq_encode(const SeqBank& b, uint8_t* out, int max) {
  int len = kSeqStoreSize;
  if (!out || max < len) return 0;
  uint8_t* p = out + kSeqHeader;
  *p++ = kSeqPatterns;
  *p++ = kSeqSteps;
  *p++ = kSeqStepBytes;
  *p++ = kSeqFields;
  *p++ = b.active;
  *p++ = 0;
  *p++ = 0;
  *p++ = 0;
  for (const Pattern& pt : b.pat) {
    *p++ = pt.length;
    *p++ = pt.div;
    *p++ = pt.swing;
    *p++ = pt.gate;
    for (const Step& s : pt.step) {
      put_step(p, s);
      p += kSeqStepBytes;
    }
  }
  put32(out, kSeqMagic);
  put16(out + 4, kSeqVersion);
  put16(out + 6, len - kSeqHeader);
  put32(out + 8, fnv1a(out + kSeqHeader, len - kSeqHeader));
  return len;
}

bool seq_decode(const uint8_t* in, int n, SeqBank& b) {
  if (!in || n < kSeqHeader + 8) return false;
  uint16_t version = (uint16_t)get16(in + 4);
  if (get32(in) != kSeqMagic || version < 1 || version > kSeqVersion) return false;
  int len = (uint16_t)get16(in + 6);
  if (len != n - kSeqHeader || fnv1a(in + kSeqHeader, len) != get32(in + 8)) return false;
  const uint8_t* p = in + kSeqHeader;
  int pats = p[0], steps = p[1], sb = p[2], fields = p[3];
  if (pats < 1 || steps < 1 || sb < 1 || fields < 1) return false;
  if (8 + pats * (fields + steps * sb) != len) return false;
  // Daqui em diante a leitura não falha (tamanho e soma conferidos).
  b.active = p[4] < kSeqPatterns ? p[4] : 0;
  p += 8;
  for (int i = 0; i < kSeqPatterns; i++) {
    Pattern& pt = b.pat[i];
    pt = Pattern{};
    if (i >= pats) continue;
    uint8_t f[kSeqFields] = {pt.length, pt.div, pt.swing, pt.gate};
    for (int k = 0; k < fields; k++, p++)
      if (k < kSeqFields) f[k] = *p;
    pt.length = (uint8_t)clampi(f[0], 1, kSeqSteps);
    pt.div = (uint8_t)clampi(f[1], 0, kNumSeqDivs - 1);
    pt.swing = (uint8_t)clampi(f[2], kSeqSwingMin, kSeqSwingMax);
    pt.gate = (uint8_t)clampi(f[3], kSeqGateMin, kSeqGateMax);
    for (int s = 0; s < steps; s++, p += sb)
      if (s < kSeqSteps) pt.step[s] = get_step(p, sb);
  }
  return true;
}

}  // namespace openchord
