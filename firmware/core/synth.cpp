#include "synth.h"

#include <math.h>
#include <string.h>

namespace openchord {

using dsp::kSR;

// Sons próprios do projeto (não são os presets do HiChord).
const Preset kPresets[] = {
    // nome     motor        detune atk     dec    sus    rel    cutoff  q     fm_r  fm_i  chorus gain
    {"PAD",     dsp::kSaw,    9.f,  0.35f,  0.8f,  0.85f, 1.6f,  1700.f, 0.8f, 0.f,  0.f,  true,  1.0f},
    {"ORGAO",   dsp::kSample, 3.f,  0.008f, 0.1f,  1.0f,  0.08f, 6000.f, 0.7f, 0.f,  0.f,  true,  0.8f},
    {"SINO",    dsp::kFm,     2.f,  0.002f, 1.8f,  0.0f,  1.5f,  9000.f, 0.7f, 3.5f, 1.1f, false, 1.1f},
    {"LEAD",    dsp::kSaw,    4.f,  0.006f, 0.3f,  0.85f, 0.18f, 3200.f, 1.2f, 0.f,  0.f,  false, 0.9f},
    {"PLUCK",   dsp::kSaw,    5.f,  0.002f, 0.45f, 0.0f,  0.35f, 2600.f, 1.0f, 0.f,  0.f,  false, 1.0f},
    {"FM EP",   dsp::kFm,     3.f,  0.003f, 1.2f,  0.25f, 0.5f,  7000.f, 0.7f, 1.0f, 0.9f, true,  1.0f},
};
const int kNumPresets = sizeof(kPresets) / sizeof(kPresets[0]);

static constexpr int kWaveLen = 2048;
static int16_t g_organ[kWaveLen];

// Coeficiente por amostra de uma aproximação exponencial com constante de tempo tau (s).
// As linhas de atraso não se zeram sozinhas (o objeto pode estar na pilha ou na BSS).
template <int N>
static void zero(dsp::DelayLine<N>& d) {
  memset(d.buf, 0, sizeof d.buf);
  d.w = 0;
}

static float coef(float tau) {
  if (tau < 1e-5f) return 1.f;
  return 1.f - expf(-1.f / (tau * kSR));
}

void Synth::set_env(dsp::Adsr& e, const Preset& p) {
  e.a = coef(p.attack / 1.79f);   // sobe para 1,2 e para em 1,0: ~1,79 constantes de tempo
  e.d = coef(p.decay / 6.9f);     // -60 dB em ~6,9 constantes de tempo
  e.s = p.sustain;
  e.r = coef(p.release / 6.9f);
}

void Synth::init() {
  for (int i = 0; i < kWaveLen; i++) {  // órgão: 4 harmônicos somados
    float ph = (float)i / kWaveLen;
    float s = 0.55f * dsp::sin2pi(ph) + 0.3f * dsp::sin2pi(2 * ph) + 0.18f * dsp::sin2pi(3 * ph) +
              0.1f * dsp::sin2pi(4 * ph);
    g_organ[i] = (int16_t)(s * 28000.f);
  }
  for (int l = 0; l < kNumLayers; l++) {
    Layer& ly = layers_[l];
    for (auto& v : ly.v) v = NoteVoice();
    ly.filt = dsp::Svf();
    ly.preset = l == kLayerChord ? 0 : 3;
    ly.bright = 0.6f;
    ly.bend = 1.f;
    ly.vib_depth = 0;
    for (auto& d : ly.chorus.d) zero(d);
    ly.chorus.mix = 0.45f;
    active_[l].store(0);
  }
  for (auto& d : reverb_.d) zero(d);
  memset(reverb_.y, 0, sizeof reverb_.y);
  memset(reverb_.lpz, 0, sizeof reverb_.lpz);
  reverb_.init();
  reverb_.mix = 0.25f;
  reverb_.fb = 0.82f;
  volume_ = 0.8f;
  peak_[0].store(0);
  peak_[1].store(0);
}

void Synth::note_on(Layer& ly, uint8_t note, int vel) {
  const Preset& p = kPresets[ly.preset];
  NoteVoice* pick = nullptr;
  // 1) a mesma nota já soando: redispara; 2) voz livre; 3) a que solta mais baixo;
  // 4) a mais antiga segurada.
  for (auto& v : ly.v)
    if (v.active && v.note == note) { pick = &v; break; }
  if (!pick)
    for (auto& v : ly.v)
      if (!v.active) { pick = &v; break; }
  if (!pick) {
    float lowest = 2.f;
    for (auto& v : ly.v)
      if (!v.gate && v.osc[0].env.level < lowest) { lowest = v.osc[0].env.level; pick = &v; }
  }
  if (!pick) {
    uint32_t oldest = 0xFFFFFFFFu;
    for (auto& v : ly.v)
      if (v.age < oldest) { oldest = v.age; pick = &v; }
  }
  NoteVoice& v = *pick;
  float f = 440.f * powf(2.f, ((float)note - 69.f) / 12.f);
  float det = powf(2.f, p.detune_cents / 1200.f);
  float amp = 0.13f * p.gain * (float)vel / 127.f;
  bool fresh = !v.active;
  for (int o = 0; o < 2; o++) {
    dsp::Voice& osc = v.osc[o];
    float fo = o ? f * det : f / det;
    osc.engine = p.engine;
    osc.inc = fo / kSR;
    osc.minc = p.fm_ratio * osc.inc;
    osc.index = p.fm_index;
    osc.smp = g_organ;
    osc.smp_len = kWaveLen;
    osc.sinc = fo * (float)kWaveLen / kSR;
    osc.gl = amp * (o ? 0.35f : 0.8f);
    osc.gr = amp * (o ? 0.8f : 0.35f);
    if (fresh) {  // fase "aleatória" por nota, para o par não somar em fase
      osc.phase = 0.37f * (float)((note * 7 + o * 3) % 11) / 11.f;
      osc.mphase = 0;
      osc.spos = osc.phase * (float)kWaveLen;
      osc.env.level = 0;
    }
    set_env(osc.env, p);
    osc.env.stage = 0;  // redisparo parte do nível atual: sem clique
  }
  v.note = note;
  v.gate = true;
  v.active = true;
  v.age = ++clock_;
}

void Synth::apply(const SynthCmd& c) {
  if (c.type == kCmdVolume) { volume_ = (float)c.value / 100.f; return; }
  if (c.layer >= kNumLayers) return;
  Layer& ly = layers_[c.layer];
  switch (c.type) {
    case kCmdNoteOn: note_on(ly, c.note, c.value); break;
    case kCmdNoteOff:
      for (auto& v : ly.v)
        if (v.active && v.gate && v.note == c.note) {
          v.gate = false;
          v.osc[0].env.stage = v.osc[1].env.stage = 3;
        }
      break;
    case kCmdAllOff:
      for (auto& v : ly.v)
        if (v.active) { v.gate = false; v.osc[0].env.stage = v.osc[1].env.stage = 3; }
      break;
    case kCmdPreset:
      if (c.value >= 0 && c.value < kNumPresets) ly.preset = (uint8_t)c.value;
      break;
    case kCmdBright: ly.bright = (float)c.value / 100.f; break;
    case kCmdBend: ly.bend = powf(2.f, (float)c.value / 8192.f * 2.f / 12.f); break;
    case kCmdVibrato: ly.vib_depth = (float)c.value / 100.f; break;
    default: break;
  }
}

void Synth::render(float* L, float* R, int n) {
  SynthCmd c;
  while (queue_.pop(c)) apply(c);
  while (n > 0) {
    int k = n < kMaxBlock ? n : kMaxBlock;
    render_block(L, R, k);
    L += k; R += k; n -= k;
  }
}

void Synth::render_block(float* L, float* R, int n) {
  for (int i = 0; i < n; i++) { L[i] = 0; R[i] = 0; }
  for (int l = 0; l < kNumLayers; l++) {
    Layer& ly = layers_[l];
    const Preset& p = kPresets[ly.preset];
    float* bl = ly.buf[0];
    float* br = ly.buf[1];
    for (int i = 0; i < n; i++) { bl[i] = 0; br[i] = 0; }
    float vib = ly.bend * (1.f + 0.012f * ly.vib_depth * dsp::sin2pi(ly.lfo));
    ly.lfo += 5.5f * (float)n / kSR;
    if (ly.lfo >= 1.f) ly.lfo -= 1.f;
    int active = 0;
    for (auto& v : ly.v) {
      if (!v.active) continue;
      v.osc[0].process(vib, bl, br, n);
      v.osc[1].process(vib, bl, br, n);
      if (!v.gate && v.osc[0].env.stage == 3 && v.osc[0].env.level < 1e-3f) v.active = false;  // -60 dB
      else active++;
    }
    active_[l].store(active, std::memory_order_relaxed);
    if (!active && p.chorus == false) continue;  // camada muda e sem cauda de chorus
    float cut = p.cutoff * (0.25f + 1.5f * ly.bright);
    ly.filt.cutoff = cut > 12000.f ? 12000.f : cut;
    ly.filt.q = p.q;
    ly.filt.process(bl, br, n);
    if (p.chorus) ly.chorus.process(bl, br, n);
    for (int i = 0; i < n; i++) { L[i] += bl[i]; R[i] += br[i]; }
  }
  reverb_.process(L, R, n);
  float g = volume_ * volume_;
  float pk[2] = {0, 0};
  uint32_t clipped = 0;
  for (int i = 0; i < n; i++) {
    float s[2] = {L[i] * g, R[i] * g};
    for (int c = 0; c < 2; c++) {
      float x = s[c];
      if (x > 1.f || x < -1.f) clipped++;
      x = x > 1.f ? 1.f : (x < -1.f ? -1.f : x);
      x = 1.5f * x - 0.5f * x * x * x;  // limitador suave, como o output() do benchmark
      float a = x < 0 ? -x : x;
      if (a > pk[c]) pk[c] = a;
      s[c] = x;
    }
    L[i] = s[0];
    R[i] = s[1];
  }
  for (int c = 0; c < 2; c++) {
    float old = peak_[c].load(std::memory_order_relaxed) * 0.97f;
    peak_[c].store(pk[c] > old ? pk[c] : old, std::memory_order_relaxed);
  }
  if (clipped) clipped_.fetch_add(clipped, std::memory_order_relaxed);
}

}  // namespace openchord
