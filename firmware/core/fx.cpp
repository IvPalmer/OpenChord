#include "fx.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "dsp.h"
#include "util.h"

namespace openchord {

using dsp::kSR;

const DelayDiv kDelayDivs[kNumDelayDivs] = {
    {"1/4", 96}, {"1/8.", 72}, {"1/4t", 64}, {"1/8", 48}, {"1/8t", 32}, {"1/16", 24}, {"1/16t", 16},
};

int delay_samples(int bpm, int div) {
  bpm = clampi(bpm, kDelayBpmMin, kDelayBpmMax);
  int pulses = kDelayDivs[clampi(div, 0, kNumDelayDivs - 1)].pulses;
  return (30000 * pulses + bpm / 2) / bpm;
}

// Coeficiente de um passa-baixa de um polo com corte em fc (Hz).
static float one_pole(float fc) { return 1.f - expf(-6.2831853f * fc / kSR); }

static bool subnormal(float x) { return x != 0.f && fabsf(x) < 1.17549435e-38f; }

template <int N>
static int count_subnormals(const float (&b)[N]) {
  int k = 0;
  for (int i = 0; i < N; i++) k += subnormal(b[i]);
  return k;
}

// ------------------------------------------------------------------ drive
void Drive::reset() {
  ramp_.g = 0;
  z_[0] = z_[1] = 0;
  cpre_ = pre_;
  cpost_ = post_;
}

void Drive::set(int amount) {
  float a = (float)clampi(amount, 0, 100) / 100.f;
  on_ = amount > 0;
  pre_ = powf(25.f, a);
  const float r = 0.25f;  // pico de referência
  post_ = r / soft_clip(pre_ * r);
  lpa_ = one_pole(14000.f * powf(5000.f / 14000.f, a));
}

void Drive::process(float* L, float* R, int n, bool fx_on) {
  float g0, g1;
  if (!ramp_.run(on_ && fx_on, n, g0, g1)) {
    cpre_ = pre_;
    cpost_ = post_;
    return;
  }
  float inv = 1.f / (float)n;
  float dp = (pre_ - cpre_) * inv, dq = (post_ - cpost_) * inv, dg = (g1 - g0) * inv;
  float* ch[2] = {L, R};
  for (int c = 0; c < 2; c++) {
    float* x = ch[c];
    float z = z_[c], p = cpre_, q = cpost_, g = g0;
    for (int i = 0; i < n; i++) {
      p += dp;
      q += dq;
      g += dg;
      z = flush(z + (soft_clip(x[i] * p) * q - z) * lpa_);
      x[i] += g * (z - x[i]);
    }
    z_[c] = z;
  }
  cpre_ = pre_;
  cpost_ = post_;
  if (g1 == 0.f) reset();
}

// ------------------------------------------------------------------ fita
void Tape::reset() {
  memset(buf_, 0, sizeof buf_);
  w_ = 0;
  ramp_.g = 0;
  camt_ = amt_;
  d_ = kBase;
  drift_ = drift_to_ = 0;
  drift_left_ = 0;
  z_[0] = z_[1] = 0;
}

void Tape::set(int amount) {
  on_ = amount > 0;
  amt_ = (float)clampi(amount, 0, 100) / 100.f;
  drive_ = 1.f + 1.5f * amt_;
  inv_ = 1.f / drive_;
  lpa_ = one_pole(15000.f * powf(0.4f, amt_));
}

void Tape::process(float* L, float* R, int n, bool fx_on) {
  float g0, g1;
  if (!ramp_.run(on_ && fx_on, n, g0, g1)) return;
  // O LFO anda uma vez por bloco; dentro dele o atraso vai em linha reta até o valor novo.
  camt_ += (amt_ - camt_) * 0.1f;
  wph_ += 0.6f * (float)n / kSR;
  if (wph_ >= 1.f) wph_ -= 1.f;
  fph_ += 7.f * (float)n / kSR;
  if (fph_ >= 1.f) fph_ -= 1.f;
  if ((drift_left_ -= n) <= 0) {  // desvio lento: um alvo aleatório novo a cada 120 ms
    drift_left_ = 5760;
    rng_ = rng_ * 1664525u + 1013904223u;
    drift_to_ = (float)(int32_t)rng_ * 4.656612873e-10f;
  }
  drift_ += (drift_to_ - drift_) * 0.01f;
  float d1 = kBase + camt_ * (kWow * dsp::sin2pi(wph_) + kFlutter * dsp::sin2pi(fph_) + kDrift * drift_);
  float inv = 1.f / (float)n;
  float dd = (d1 - d_) * inv, dg = (g1 - g0) * inv;
  float d = d_, g = g0;
  float z0 = z_[0], z1 = z_[1];
  uint32_t w = w_;
  const uint32_t mask = kLen - 1;
  for (int i = 0; i < n; i++) {
    d += dd;
    g += dg;
    int k = (int)d;
    float f = d - (float)k;
    uint32_t i0 = (w - (uint32_t)k) & mask, i1 = (w - (uint32_t)k - 1) & mask;
    float xl = L[i], xr = R[i];
    buf_[0][w & mask] = xl;
    buf_[1][w & mask] = xr;
    float yl = buf_[0][i0] + f * (buf_[0][i1] - buf_[0][i0]);
    float yr = buf_[1][i0] + f * (buf_[1][i1] - buf_[1][i0]);
    z0 = flush(z0 + (soft_clip(yl * drive_) * inv_ - z0) * lpa_);
    z1 = flush(z1 + (soft_clip(yr * drive_) * inv_ - z1) * lpa_);
    L[i] = xl + g * (z0 - xl);
    R[i] = xr + g * (z1 - xr);
    w++;
  }
  w_ = w;
  d_ = d1;
  z_[0] = z0;
  z_[1] = z1;
  if (g1 == 0.f) reset();
}

int Tape::subnormals() const {
  return count_subnormals(buf_[0]) + count_subnormals(buf_[1]) + subnormal(z_[0]) + subnormal(z_[1]);
}

// ------------------------------------------------------------------ flanger
void Flanger::reset() {
  memset(buf_, 0, sizeof buf_);
  w_ = 0;
  ramp_.g = 0;
  cmix_ = mix_;
  y_[0] = y_[1] = 0;
}

void Flanger::set(int rate, int depth, int fb, int mix) {
  on_ = mix > 0;
  inc_ = (float)clampi(rate, 1, 200) / 10.f / kSR;
  depth_ = (float)clampi(depth, 0, 100) / 100.f;
  fb_ = (float)clampi(fb, 0, 90) / 100.f;
  mix_ = (float)clampi(mix, 0, 100) / 100.f;
}

// Triângulo de -1 a 1: 1 na fase 0, -1 na 0,5.
static inline float tri(float p) {
  float t = p - 0.5f;
  return 4.f * (t < 0.f ? -t : t) - 1.f;
}

void Flanger::process(float* L, float* R, int n, bool fx_on) {
  float g0, g1;
  if (!ramp_.run(on_ && fx_on, n, g0, g1)) return;
  float m = cmix_ * g0, m1 = mix_ * g1;
  float dm = (m1 - m) / (float)n;
  cmix_ = mix_;
  float span = 0.5f * depth_ * kSpan, wet = 1.f - 0.5f * fb_, fb = fb_;
  float y0 = y_[0], y1 = y_[1], ph = ph_;
  uint32_t w = w_;
  const uint32_t mask = kLen - 1;
  for (int i = 0; i < n; i++) {
    ph += inc_;
    if (ph >= 1.f) ph -= 1.f;
    float pr = ph + 0.25f;
    if (pr >= 1.f) pr -= 1.f;
    float dl = kMin + span * (1.f + tri(ph)), dr = kMin + span * (1.f + tri(pr));
    m += dm;
    // Lê antes de escrever: o laço da realimentação tem exatamente o atraso d.
    int kl = (int)dl, kr = (int)dr;
    float fl = dl - (float)kl, fr = dr - (float)kr;
    float al = buf_[0][(w - (uint32_t)kl) & mask], bl = buf_[0][(w - (uint32_t)kl - 1) & mask];
    float ar = buf_[1][(w - (uint32_t)kr) & mask], br = buf_[1][(w - (uint32_t)kr - 1) & mask];
    y0 = al + fl * (bl - al);
    y1 = ar + fr * (br - ar);
    float xl = L[i], xr = R[i];
    buf_[0][w & mask] = flush(xl + fb * y0);
    buf_[1][w & mask] = flush(xr + fb * y1);
    L[i] = xl + 0.5f * m * (wet * y0 - xl);
    R[i] = xr + 0.5f * m * (wet * y1 - xr);
    w++;
  }
  w_ = w;
  ph_ = ph;
  y_[0] = y0;
  y_[1] = y1;
  if (g1 == 0.f) reset();
}

int Flanger::subnormals() const {
  return count_subnormals(buf_[0]) + count_subnormals(buf_[1]) + subnormal(y_[0]) + subnormal(y_[1]);
}

// ------------------------------------------------------------------ delay
Delay::~Delay() { free(buf_); }

bool Delay::alloc() {
  if (!buf_) buf_ = (float*)malloc(sizeof(float) * 2 * kDelayLen);
  return buf_ != nullptr;
}

void Delay::clear() {
  if (buf_) memset(buf_, 0, sizeof(float) * 2 * kDelayLen);
  w_ = 0;
  t_ = to_ = target_;
  fade_ = 0;
  fading_ = false;
  sleeping_ = true;
  quiet_ = 0;
  lp_[0] = lp_[1] = hp_[0] = hp_[1] = 0;
  peak_ = 0;
}

void Delay::set_time(int samples) { target_ = clampi(samples, 1, kDelayMax); }

void Delay::set(int fb, int tone) {
  fb_ = (float)clampi(fb, 0, 90) / 100.f;
  lpa_ = one_pole(1000.f * powf(16.f, (float)clampi(tone, 0, 100) / 100.f));
  hpa_ = one_pole(100.f);
}

void Delay::process(const float* inL, const float* inR, float* L, float* R, int n, float ret0, float ret1) {
  peak_ = 0;
  if (!buf_) return;
  if (sleeping_) {
    // Dormindo, a linha está toda abaixo de -120 dB: acorda com o primeiro envio audível, já no
    // tempo pedido (não há eco para atravessar com crossfade).
    bool in = false;
    for (int i = 0; inL && i < n && !in; i++) in = fabsf(inL[i]) > 1e-6f || fabsf(inR[i]) > 1e-6f;
    if (!in) return;
    sleeping_ = false;
    quiet_ = 0;
    t_ = to_ = target_;
    fading_ = false;
  }
  if (!fading_ && target_ != t_) {
    to_ = target_;
    fading_ = true;
    fade_ = 0;
  }
  float* A = buf_;
  float* B = buf_ + kDelayLen;
  float lpA = lp_[0], lpB = lp_[1], hpA = hp_[0], hpB = hp_[1];
  float r = ret0, dr = (ret1 - ret0) / (float)n;
  float pk = 0, inpk = 0;
  int w = w_;
  for (int i = 0; i < n; i++) {
    int ia = w - t_;
    if (ia < 0) ia += kDelayLen;
    float ya = A[ia], yb = B[ia];
    if (fading_) {
      int ib = w - to_;
      if (ib < 0) ib += kDelayLen;
      float f = (float)fade_ * (1.f / kDelayFade);
      ya += f * (A[ib] - ya);
      yb += f * (B[ib] - yb);
      if (++fade_ >= kDelayFade) {
        t_ = to_;
        fading_ = target_ != t_;  // pediram outro tempo no meio: começa o próximo crossfade
        to_ = target_;
        fade_ = 0;
      }
    }
    float m = inL ? 0.5f * (inL[i] + inR[i]) : 0.f;
    // A esquerda recebe o envio e o que volta da direita; a direita, o que sai da esquerda.
    lpA = flush(lpA + (m + fb_ * yb - lpA) * lpa_);
    lpB = flush(lpB + (fb_ * ya - lpB) * lpa_);
    hpA = flush(hpA + (lpA - hpA) * hpa_);
    hpB = flush(hpB + (lpB - hpB) * hpa_);
    A[w] = flush(2.f * soft_clip(0.5f * (lpA - hpA)));
    B[w] = flush(2.f * soft_clip(0.5f * (lpB - hpB)));
    if (++w == kDelayLen) w = 0;
    r += dr;
    L[i] += r * (ya + kDelayCross * yb);
    R[i] += r * (yb + kDelayCross * ya);
    float a = fabsf(ya) > fabsf(yb) ? fabsf(ya) : fabsf(yb);
    if (a > pk) pk = a;
    if (fabsf(m) > inpk) inpk = fabsf(m);
  }
  w_ = w;
  lp_[0] = lpA;
  lp_[1] = lpB;
  hp_[0] = hpA;
  hp_[1] = hpB;
  peak_ = pk * (ret0 > ret1 ? ret0 : ret1);
  // Uma linha inteira sem nada audível entrando nem saindo: tudo o que ela guarda está abaixo de
  // -120 dB, e o delay dorme até o próximo envio.
  if (pk > 1e-6f || inpk > 1e-6f) quiet_ = 0;
  else quiet_ += n;
  if (quiet_ >= kDelayLen) sleeping_ = true;
}

int Delay::subnormals() const {
  int k = 0;
  for (int i = 0; buf_ && i < 2 * kDelayLen; i++) k += subnormal(buf_[i]);
  for (int c = 0; c < 2; c++) k += subnormal(lp_[c]) + subnormal(hp_[c]);
  return k;
}

}  // namespace openchord
