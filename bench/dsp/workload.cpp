#include "workload.h"

#include "dsp.h"

namespace wl {
using namespace dsp;

const char* const kModuleNames[M_COUNT] = {
    "base (copia a entrada)", "12 osciladores: serra", "12 osciladores: FM 2-op",
    "12 osciladores: sample", "delay", "filtro", "tremolo", "vocoder 16 bandas", "chorus",
    "flanger", "trance gate", "drive", "tape", "reverb", "bateria (6 pecas)",
    "looper (6 tocando + 1 gravando)", "saida"};

const char* const kScenarioNames[S_COUNT] = {
    "A: maximo que o HiChord aceita", "B: tudo ligado (o HiChord recusa)",
    "C: com vocoder"};

constexpr int kVoices = 12;
constexpr int kDrumLen = 24000;
constexpr int kWaveLen = 4096;

static Voice voices[kVoices];
static Delay delay;
static Svf filt;
static Tremolo trem;
static Vocoder voc;
static Chorus chorus;
static Flanger flanger;
static TranceGate gate;
static Drive drive;
static Tape tape;
static Reverb reverb;
static Drums drums;
static Looper looper;

static int16_t loop_mem[Looper::kTracks][Looper::kLen];
static int16_t drum_mem[Drums::kVoices][kDrumLen];
static int16_t wave_mem[kWaveLen];
static float inL[kBlock], inR[kBlock], mic[kBlock], L[kBlock], R[kBlock];
static int32_t out[2 * kBlock];
static float lfo = 0;
static uint32_t acc = 0;
static int scenario_engine = kFm;  // o motor mais pesado medido (ver doc)

void init() {
  // Acorde C maj9 com baixo: 6 notas × 2 camadas desafinadas em ±7 cents.
  const float notes[6] = {261.63f, 329.63f, 392.00f, 65.41f, 493.88f, 587.33f};
  for (int n = 0; n < 6; n++) {
    for (int layer = 0; layer < 2; layer++) {
      Voice& v = voices[n * 2 + layer];
      float f = notes[n] * (layer ? 1.004052f : 0.995965f);
      v.inc = f / kSR; v.minc = 2.f * v.inc; v.index = 1.5f;
      v.phase = 0.13f * (float)(n * 2 + layer); v.phase -= (float)(int)v.phase;
      v.gl = (layer ? 0.2f : 0.8f) / kVoices; v.gr = (layer ? 0.8f : 0.2f) / kVoices;
      v.env = Adsr(); v.env.a = 0.0002f;
      v.smp = wave_mem; v.smp_len = kWaveLen; v.sinc = f * (float)kWaveLen / kSR;
    }
  }
  for (int i = 0; i < kWaveLen; i++) {
    float p = (float)i / kWaveLen;
    float s = 0.6f * sin2pi(p) + 0.25f * sin2pi(2 * p) + 0.12f * sin2pi(3 * p);
    wave_mem[i] = (int16_t)(s * 30000.f);
  }
  Rng rng;
  for (int i = 0; i < kBlock; i++) {
    float t = (float)i / kSR;
    inL[i] = 0.3f * sin2pi(261.63f * t) + 0.2f * sin2pi(392.f * t + 0.1f);
    inR[i] = 0.3f * sin2pi(329.63f * t) + 0.2f * sin2pi(65.41f * t + 0.3f);
    mic[i] = 0.4f * sin2pi(180.f * t) + 0.2f * rng.next();
  }
  reverb.init();
  voc.init();
  const float drum_f[Drums::kVoices] = {55, 180, 900, 120, 3000, 700};
  for (int k = 0; k < Drums::kVoices; k++) {
    float amp = 1.f, ph = 0;
    for (int i = 0; i < kDrumLen; i++) {
      ph += drum_f[k] / kSR; if (ph >= 1.f) ph -= 1.f;
      float s = (k == 2 || k == 4) ? rng.next() : sin2pi(ph);
      drum_mem[k][i] = (int16_t)(s * amp * 28000.f);
      amp *= 0.9997f;
    }
    DrumVoice& d = drums.v[k];
    d.s = drum_mem[k]; d.len = kDrumLen; d.pos = 0; d.on = true;
    d.rate = k & 1 ? 0.9f : 1.f; d.gl = 0.1f + 0.02f * k; d.gr = 0.2f - 0.02f * k;
  }
  for (int t = 0; t < Looper::kTracks; t++) {
    looper.track[t] = loop_mem[t];
    looper.gain[t] = 0.15f; looper.pan[t] = 0.15f * (float)t + 0.1f;
    uint32_t x = 12345u + 7919u * (uint32_t)t;
    for (uint32_t i = 0; i < Looper::kLen; i++) {
      x = x * 1103515245u + 12345u;
      loop_mem[t][i] = (int16_t)(x >> 18) - 8192;
    }
  }
  acc = 0;
}

static inline void copy_in() {
  for (int i = 0; i < kBlock; i++) { L[i] = inL[i]; R[i] = inR[i]; }
}

static inline void synth(int engine) {
  for (int i = 0; i < kBlock; i++) { L[i] = 0; R[i] = 0; }
  float vib = 1.f + 0.003f * sin2pi(lfo);
  lfo += 5.f * kBlock / kSR; if (lfo >= 1.f) lfo -= 1.f;
  for (int v = 0; v < kVoices; v++) { voices[v].engine = engine; voices[v].process(vib, L, R, kBlock); }
}

static inline void fold() {
  union { float f; uint32_t u; } a{L[kBlock - 1]}, b{R[kBlock / 2]};
  acc = acc * 31u + a.u + b.u;
}

void run_module(int m) {
  switch (m) {
    case M_BASE: copy_in(); break;
    case M_OSC_SAW: synth(kSaw); break;
    case M_OSC_FM: synth(kFm); break;
    case M_OSC_SAMPLE: synth(kSample); break;
    case M_DELAY: copy_in(); delay.process(L, R, kBlock); break;
    case M_FILTER: copy_in(); filt.process(L, R, kBlock); break;
    case M_TREMOLO: copy_in(); trem.process(L, R, kBlock); break;
    case M_VOCODER: copy_in(); voc.process(L, R, mic, kBlock); break;
    case M_CHORUS: copy_in(); chorus.process(L, R, kBlock); break;
    case M_FLANGER: copy_in(); flanger.process(L, R, kBlock); break;
    case M_GATE: copy_in(); gate.process(L, R, kBlock); break;
    case M_DRIVE: copy_in(); drive.process(L, R, kBlock); break;
    case M_TAPE: copy_in(); tape.process(L, R, kBlock); break;
    case M_REVERB: copy_in(); reverb.process(L, R, kBlock); break;
    case M_DRUMS: copy_in(); drums.process(L, R, kBlock); break;
    case M_LOOPER: copy_in(); looper.process(L, R, kBlock); break;
    case M_OUTPUT: copy_in(); output(L, R, out, kBlock); break;
  }
  fold();
}

// Cadeia na ordem do manual: vozes → delay → filtro → tremolo → vocoder → chorus → flanger →
// trance gate → drive → tape → bateria → reverb → looper → saída.
void run_scenario(int s) {
  synth(scenario_engine);
  if (s == S_ALL_ON) delay.process(L, R, kBlock);
  filt.process(L, R, kBlock);
  trem.process(L, R, kBlock);
  if (s == S_VOCODER) voc.process(L, R, mic, kBlock);
  if (s != S_VOCODER) chorus.process(L, R, kBlock);
  if (s == S_ALL_ON) flanger.process(L, R, kBlock);
  gate.process(L, R, kBlock);
  drive.process(L, R, kBlock);
  tape.process(L, R, kBlock);
  drums.process(L, R, kBlock);
  reverb.process(L, R, kBlock);
  looper.process(L, R, kBlock);
  output(L, R, out, kBlock);
  fold();
}

uint32_t checksum() { return acc; }
const int32_t* output_block() { return out; }
bool output_finite() {
  for (int i = 0; i < kBlock; i++) {
    float a = L[i] - L[i], b = R[i] - R[i];  // NaN ou infinito geram NaN
    if (a != a || b != b) return false;
  }
  return true;
}

// ---------------------------------------------------------------- calibração
__attribute__((noinline)) void kernel_dotprod(const float* a, const float* b, float* out_, int len) {
  float s = 0;
  for (int i = 0; i < len; i++) s += a[i] * b[i];
  *out_ = s;
}

__attribute__((noinline)) void kernel_biquad(const float* in, float* out_, int len, float* coef, float* w) {
  for (int i = 0; i < len; i++) {
    float d0 = in[i] - coef[3] * w[0] - coef[4] * w[1];
    out_[i] = coef[0] * d0 + coef[1] * w[0] + coef[2] * w[1];
    w[1] = w[0];
    w[0] = d0;
  }
}

__attribute__((noinline)) void kernel_fir(Fir* fir, const float* in, float* out_, int len) {
  for (int i = 0; i < len; i++) {
    float s = 0;
    int c = 0;
    fir->delay[fir->pos] = in[i];
    if (++fir->pos >= fir->N) fir->pos = 0;
    for (int n = fir->pos; n < fir->N; n++) s += fir->coeffs[c++] * fir->delay[n];
    for (int n = 0; n < fir->pos; n++) s += fir->coeffs[c++] * fir->delay[n];
    out_[i] = s;
  }
}

static float ka[1024], kb[1024], kout[1024], kcoef[256], kdelay[256], kw[2], kbq[5];

void run_kernel(int k) {
  static bool ready = false;
  if (!ready) {
    for (int i = 0; i < 1024; i++) { ka[i] = 0.001f * (float)(i % 97); kb[i] = 0.002f * (float)(i % 89); }
    for (int i = 0; i < 256; i++) { kcoef[i] = 0.003f * (float)(i % 13); kdelay[i] = 0; }
    kbq[0] = 0.2f; kbq[1] = 0.4f; kbq[2] = 0.2f; kbq[3] = -0.5f; kbq[4] = 0.25f;
    ready = true;
  }
  if (k == 0) kernel_dotprod(ka, kb, kout, 256);
  if (k == 1) kernel_biquad(ka, kout, 1024, kbq, kw);
  if (k == 2) { static Fir f{kcoef, kdelay, 256, 0}; kernel_fir(&f, ka, kout, 1024); }
}

}  // namespace wl
