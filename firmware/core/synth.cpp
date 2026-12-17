#include "synth.h"

#include <math.h>
#include <string.h>

#include "util.h"

namespace openchord {

using dsp::kSR;

static constexpr int kWaveLen = 2048;
static int16_t g_organ[kWaveLen];
static bool g_tables = false;

// Onda em loop: 4 harmônicos somados (órgão).
static void init_tables() {
  if (g_tables) return;
  for (int i = 0; i < kWaveLen; i++) {
    float ph = (float)i / kWaveLen;
    float s = 0.55f * dsp::sin2pi(ph) + 0.3f * dsp::sin2pi(2 * ph) + 0.18f * dsp::sin2pi(3 * ph) +
              0.1f * dsp::sin2pi(4 * ph);
    g_organ[i] = (int16_t)(s * 28000.f);
  }
  g_tables = true;
}

// As linhas de atraso não se zeram sozinhas (o objeto pode estar na pilha ou na BSS).
template <int N>
static void zero(dsp::DelayLine<N>& d) {
  memset(d.buf, 0, sizeof d.buf);
  d.w = 0;
}

// Coeficiente por amostra de uma aproximação exponencial com constante de tempo tau (s).
static float coef(float tau) {
  if (tau < 1e-5f) return 1.f;
  return 1.f - expf(-1.f / (tau * kSR));
}

// ------------------------------------------------------------------ osciladores
// Resíduo do PolyBLEP de um degrau de +2 na fase 0 (t e dt em ciclos, inv = 1/dt).
static inline float blep(float t, float dt, float inv) {
  if (t < dt) { float x = t * inv; return x + x - x * x - 1.f; }
  if (t > 1.f - dt) { float x = (t - 1.f) * inv; return x * x + x + x + 1.f; }
  return 0.f;
}

// Resíduo do PolyBLAMP (a integral do BLEP) de uma quina na fase 0, por unidade de mudança de
// inclinação por amostra: arredonda as pontas do triângulo.
static inline float blamp(float t, float dt, float inv) {
  if (t < dt) { float x = 1.f - t * inv; return x * x * x * (1.f / 6.f); }
  if (t > 1.f - dt) { float x = (t - 1.f) * inv + 1.f; return x * x * x * (1.f / 6.f); }
  return 0.f;
}

// n amostras da onda w em out, sem envelope. dt é o incremento de fase por amostra (no máximo 0,45).
static void wave_block(int w, float& phase, float& mphase, float dt, float pw, float fm_ratio,
                       float fm_index, float* out, int n) {
  float t = phase;
  float inv = 1.f / dt;
  switch (w) {
    case kWaveSaw:
      for (int i = 0; i < n; i++) {
        out[i] = 2.f * t - 1.f - blep(t, dt, inv);
        t += dt; if (t >= 1.f) t -= 1.f;
      }
      break;
    case kWavePulse: {  // +1 até pw, -1 depois; sem a componente contínua (2pw - 1)
      float dc = 2.f * pw - 1.f;
      for (int i = 0; i < n; i++) {
        float t2 = t - pw; if (t2 < 0.f) t2 += 1.f;
        out[i] = (t < pw ? 1.f : -1.f) + blep(t, dt, inv) - blep(t2, dt, inv) - dc;
        t += dt; if (t >= 1.f) t -= 1.f;
      }
      break;
    }
    case kWaveTri: {  // -1 na fase 0, +1 na 0,5; as quinas mudam a inclinação em ±8 por ciclo
      float k = 8.f * dt;
      for (int i = 0; i < n; i++) {
        float t2 = t >= 0.5f ? t - 0.5f : t + 0.5f;
        float s = t < 0.5f ? 4.f * t - 1.f : 3.f - 4.f * t;
        out[i] = s + k * (blamp(t, dt, inv) - blamp(t2, dt, inv));
        t += dt; if (t >= 1.f) t -= 1.f;
      }
      break;
    }
    case kWaveSine:
      for (int i = 0; i < n; i++) {
        out[i] = dsp::sin2pi(t);
        t += dt; if (t >= 1.f) t -= 1.f;
      }
      break;
    case kWaveFm: {  // FM de 2 operadores: o modulador soma ciclos à fase da portadora
      float m = mphase, dm = dt * fm_ratio;
      for (int i = 0; i < n; i++) {
        out[i] = dsp::sin2pi(t + fm_index * dsp::sin2pi(m));
        t += dt; if (t >= 1.f) t -= 1.f;
        m += dm; if (m >= 1.f) m -= 1.f;
      }
      mphase = m;
      break;
    }
    default: {  // onda em loop, com interpolação linear
      for (int i = 0; i < n; i++) {
        float pos = t * (float)kWaveLen;
        int k = (int)pos;
        float f = pos - (float)k;
        k &= kWaveLen - 1;
        int k1 = (k + 1) & (kWaveLen - 1);
        out[i] = ((float)g_organ[k] + f * (float)(g_organ[k1] - g_organ[k])) * (1.f / 32768.f);
        t += dt; if (t >= 1.f) t -= 1.f;
      }
      break;
    }
  }
  phase = t;
}

static inline float clamp_dt(float dt) { return dt > 0.45f ? 0.45f : (dt < 1e-7f ? 1e-7f : dt); }

void render_wave(int wave, float freq_hz, float pw, float* out, int n) {
  init_tables();
  float phase = 0, mphase = 0, dt = clamp_dt(freq_hz / kSR);
  for (int i = 0; i < n; i += kMaxBlock) {
    int k = n - i < kMaxBlock ? n - i : kMaxBlock;
    wave_block(wave, phase, mphase, dt, pw, 1.f, 1.f, out + i, k);
  }
}

// ------------------------------------------------------------------ som
void Synth::cook(Layer& ly) {
  Sound& s = ly.snd;
  sound_clamp(s);
  const int16_t* v = s.v;
  Cooked& c = ly.c;
  float det = (float)v[kSpDetune] * 0.5f;
  for (int o = 0; o < 2; o++) {
    int base = o ? kSpWave2 : kSpWave1;  // onda, semitons, cents, nível
    c.wave[o] = (uint8_t)v[base];
    float cents = 100.f * (float)v[base + 1] + (float)v[base + 2] + (o ? det : -det);
    c.ratio[o] = powf(2.f, cents / 1200.f);
    c.level[o] = (float)v[base + 3] / 100.f;
  }
  c.pw = (float)v[kSpPw] / 100.f;
  c.fm_ratio = (float)v[kSpFmRatio] / 100.f;
  c.fm_index = (float)v[kSpFmIndex] / 40.f;
  c.a = coef((float)v[kSpAttack] / 1000.f / 1.79f);  // sobe para 1,2 e para em 1,0: ~1,79 constantes
  c.d = coef((float)v[kSpDecay] / 1000.f / 6.9f);    // -60 dB em ~6,9 constantes de tempo
  c.s = (float)v[kSpSustain] / 100.f;
  c.r = coef((float)v[kSpRelease] / 1000.f / 6.9f);
  c.cutoff = (float)v[kSpCutoff];
  c.q = 0.5f * powf(16.f, (float)v[kSpReso] / 100.f);  // 0,5 a 8
  c.lfo_inc = (float)v[kSpLfoRate] / 10.f / kSR;
  c.lfo_depth = (float)v[kSpLfoDepth] / 100.f;
  c.lfo_dest = (uint8_t)v[kSpLfoDest];
  c.glide = (float)v[kSpGlide] * kSR / 1000.f;
  c.width = (float)v[kSpWidth] / 100.f;
  c.chorus = (float)v[kSpChorus] / 100.f;
  c.gain = (float)v[kSpLevel] / 80.f;
  c.send = (float)v[kSpDelay] / 100.f;
  c.tails = v[kSpChorus] > 0 || v[kSpTape] > 0 || v[kSpFlanger] > 0;
  ly.drive.set(v[kSpDrive]);
  ly.tape.set(v[kSpTape]);
  ly.flanger.set(v[kSpFlgRate], v[kSpFlgDepth], v[kSpFlgFb], v[kSpFlanger]);
  if (c.glide <= 0.f) ly.stack_n = 0;  // saiu do lead mono
  for (auto& nv : ly.v)
    if (nv.active) gains(ly, nv);
  ly.dirty = false;
}

// Pan e nível de cada oscilador da voz. O estéreo abre o par (o 1 à esquerda, o 2 à direita) e
// espalha as notas pela altura, com ganho de potência constante. Só vale no fone: no alto-falante a
// saída é a soma mono.
void Synth::gains(const Layer& ly, NoteVoice& v) {
  const Cooked& c = ly.c;
  float w = c.width;
  bool both = c.level[0] > 0.f && c.level[1] > 0.f;
  float pv = w * 0.35f * clampf((v.target - 60.f) / 24.f, -1.f, 1.f);
  for (int o = 0; o < 2; o++) {
    float p = clampf(pv + (both ? (o ? 0.65f : -0.65f) * w : 0.f), -1.f, 1.f);
    float x = (p + 1.f) * 0.125f;  // ângulo de 0 a 90°, em ciclos
    float amp = v.amp * c.level[o] * c.gain;
    v.g[2 * o] = amp * dsp::sin2pi(x + 0.25f);
    v.g[2 * o + 1] = amp * dsp::sin2pi(x);
  }
}

bool Synth::post_sound(uint8_t layer, const Sound& s) {
  bool ok = true;
  for (int p = 0; p < kNumSoundParams; p++) ok = post(SynthCmd{kCmdParam, layer, (uint8_t)p, s.v[p]}) && ok;
  return ok;
}

Synth::VoiceView Synth::voice(int layer, int i) const {
  const NoteVoice& v = layers_[layer].v[i];
  return VoiceView{v.active, v.gate, v.note, v.pitch, v.env.level, v.inc};
}

void Synth::init() {
  init_tables();
  for (int l = 0; l < kNumLayers; l++) {
    Layer& ly = layers_[l];
    for (auto& v : ly.v) v = NoteVoice();
    ly.snd = kFactory[l == kLayerChord ? 0 : 5];
    ly.dirty = true;
    ly.mono_ok = l == kLayerNote;
    ly.stack_n = 0;
    ly.filt = dsp::Svf();
    ly.bright = 0.6f;
    ly.bend = 1.f;
    ly.vib_depth = 0;
    ly.jph = ly.lph = 0;
    for (auto& d : ly.chorus.d) zero(d);
    ly.drive.reset();
    ly.tape.reset();
    ly.flanger.reset();
    ly.chorus_ramp = FxRamp();
    ly.chorus_amt = 0;
    ly.send = 0;
    cook(ly);
    active_[l].store(0);
  }
  for (auto& d : reverb_.d) zero(d);
  memset(reverb_.y, 0, sizeof reverb_.y);
  memset(reverb_.lpz, 0, sizeof reverb_.lpz);
  reverb_.init();
  reverb_.fb = 0.82f;
  // Ajustes gerais dos efeitos: os mesmos de EngineState, que a lógica manda de novo no init.
  fx_on_ = true;
  fx_ramp_.g = 1.f;
  rev_mix_ = 0.25f;
  reverb_.mix = rev_mix_;
  bpm_ = 120;
  dly_div_ = kDelayDivDefault;
  dly_fb_ = 40;
  dly_tone_ = 60;
  delay_.alloc();  // a linha do delay: alocada uma vez, nunca no áudio
  delay_.set(dly_fb_, dly_tone_);
  delay_.set_time(delay_samples(bpm_, dly_div_));
  delay_.clear();
  dly_peak_.store(0);
  looper_.reset();  // a memória fica (loop_alloc), o loop e o mixer voltam ao começo
  volume_ = 0.8f;
  stereo_ = false;
  peak_[0].store(0);
  peak_[1].store(0);
}

// ------------------------------------------------------------------ notas
// Liga a voz v na nota. slide: desliza da altura em que a voz está (glide); senão começa na nota.
void Synth::start(Layer& ly, NoteVoice& v, uint8_t note, float amp, bool slide) {
  bool fresh = !v.active;
  v.target = note;
  if (slide && v.pitched && ly.c.glide > 0.f) {
    v.step = fabsf((float)note - v.pitch) / ly.c.glide;
  } else {
    v.pitch = note;
    v.step = 0;
  }
  if (fresh) {  // fase "aleatória" por nota, para o par não somar em fase
    for (int o = 0; o < 2; o++) {
      v.osc[o].phase = 0.37f * (float)((note * 7 + o * 3) % 11) / 11.f;
      v.osc[o].mphase = 0;
    }
    v.env.level = 0;
  }
  v.env.stage = 0;  // redisparo parte do nível atual: sem clique
  v.note = note;
  v.gate = v.active = v.pitched = true;
  v.amp = amp;
  v.age = ++clock_;
  gains(ly, v);
}

void Synth::glide_to(Layer& ly, NoteVoice& v, uint8_t note) {
  v.note = note;
  v.target = note;
  v.step = ly.c.glide > 0.f ? fabsf((float)note - v.pitch) / ly.c.glide : 0.f;
  if (v.step == 0.f) v.pitch = note;
  gains(ly, v);
}

// Lead mono (camada de notas com glide): uma voz só, que desliza de nota em nota. Tocar com a nota
// anterior ainda segurada é legato (o envelope não redispara); soltar volta à nota segurada antes.
void Synth::mono_on(Layer& ly, uint8_t note, float amp) {
  int w = 0;
  for (int i = 0; i < ly.stack_n; i++)
    if (ly.stack[i] != note) ly.stack[w++] = ly.stack[i];
  ly.stack_n = w;
  if (ly.stack_n == kVoicesPerLayer) {  // cheia: esquece a mais antiga
    for (int i = 1; i < ly.stack_n; i++) ly.stack[i - 1] = ly.stack[i];
    ly.stack_n--;
  }
  ly.stack[ly.stack_n++] = note;
  NoteVoice& v = ly.v[0];
  bool legato = v.active && v.gate;
  for (int i = 1; i < kVoicesPerLayer; i++)  // o que sobrou do modo polifônico solta
    if (ly.v[i].active && ly.v[i].gate) { ly.v[i].gate = false; ly.v[i].env.stage = 3; }
  uint8_t stage = v.env.stage;
  start(ly, v, note, amp, true);
  if (legato) v.env.stage = stage;
}

void Synth::note_on(Layer& ly, uint8_t note, int vel) {
  if (ly.dirty) cook(ly);
  float amp = 0.13f * (float)vel / 127.f;
  bool glide = ly.c.glide > 0.f;
  if (glide && ly.mono_ok) {
    mono_on(ly, note, amp);
    return;
  }
  NoteVoice* pick = nullptr;
  bool slide = false;
  // 1) a mesma nota já soando: redispara (e continua o glide até ela, se houver).
  for (auto& v : ly.v)
    if (v.active && v.note == note) { pick = &v; slide = glide; break; }
  // 2) glide: a voz soltando que está mais perto da nota nova desliza até ela. Numa troca de acorde
  //    as notas que saem viram as que entram, cada uma indo para a mais próxima (condução de vozes).
  if (!pick && glide) {
    float best = 1e9f;
    for (auto& v : ly.v)
      if (v.active && !v.gate && fabsf(v.pitch - (float)note) < best) { best = fabsf(v.pitch - (float)note); pick = &v; }
    slide = pick != nullptr;
  }
  // 3) voz livre; 4) a que solta mais baixo; 5) a mais antiga segurada.
  if (!pick)
    for (auto& v : ly.v)
      if (!v.active) { pick = &v; break; }
  if (!pick) {
    float lowest = 2.f;
    for (auto& v : ly.v)
      if (!v.gate && v.env.level < lowest) { lowest = v.env.level; pick = &v; }
  }
  if (!pick) {
    uint32_t oldest = 0xFFFFFFFFu;
    for (auto& v : ly.v)
      if (v.age < oldest) { oldest = v.age; pick = &v; }
  }
  start(ly, *pick, note, amp, slide);
}

void Synth::note_off(Layer& ly, uint8_t note) {
  bool was_top = ly.stack_n > 0 && ly.stack[ly.stack_n - 1] == note;
  int w = 0;
  for (int i = 0; i < ly.stack_n; i++)
    if (ly.stack[i] != note) ly.stack[w++] = ly.stack[i];
  ly.stack_n = w;
  NoteVoice& m = ly.v[0];
  if (ly.mono_ok && ly.c.glide > 0.f && m.gate && m.note == note && was_top && ly.stack_n > 0) {
    glide_to(ly, m, ly.stack[ly.stack_n - 1]);  // lead mono: volta à nota ainda segurada
    return;
  }
  for (auto& v : ly.v)
    if (v.active && v.gate && v.note == note) {
      v.gate = false;
      v.env.stage = 3;
    }
}

void Synth::set_fx(int p, int v) {
  switch (p) {
    case kFxOn: fx_on_ = v != 0; break;
    case kFxDelayDiv:
      dly_div_ = clampi(v, 0, kNumDelayDivs - 1);
      delay_.set_time(delay_samples(bpm_, dly_div_));
      break;
    case kFxDelayFb: dly_fb_ = v; delay_.set(dly_fb_, dly_tone_); break;
    case kFxDelayTone: dly_tone_ = v; delay_.set(dly_fb_, dly_tone_); break;
    case kFxReverb: rev_mix_ = (float)clampi(v, 0, 100) / 100.f; break;
    default: break;
  }
}

void Synth::apply(const SynthCmd& c) {
  if (c.type == kCmdVolume) { volume_ = (float)c.value / 100.f; return; }
  if (c.type == kCmdJack) { stereo_ = c.value != 0; return; }
  if (c.type == kCmdTempo) {
    bpm_ = clampi(c.value, kDelayBpmMin, kDelayBpmMax);
    delay_.set_time(delay_samples(bpm_, dly_div_));
    looper_.set_bpm(bpm_);
    return;
  }
  if (c.type == kCmdFx) { set_fx(c.note, c.value); return; }
  if (c.type == kCmdLoop) { looper_.command(c.note, c.layer, c.value); return; }
  if (c.layer >= kNumLayers) return;
  Layer& ly = layers_[c.layer];
  switch (c.type) {
    case kCmdNoteOn: note_on(ly, c.note, c.value); break;
    case kCmdNoteOff: note_off(ly, c.note); break;
    case kCmdAllOff:
      ly.stack_n = 0;
      for (auto& v : ly.v)
        if (v.active) { v.gate = false; v.env.stage = 3; }
      break;
    case kCmdParam:
      if (c.note < kNumSoundParams) {
        ly.snd.v[c.note] = c.value;
        ly.dirty = true;
      }
      break;
    case kCmdBright: ly.bright = (float)c.value / 100.f; break;
    case kCmdBend: ly.bend = exp2_fast((float)c.value / 8192.f * 2.f / 12.f); break;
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

// ------------------------------------------------------------------ áudio
// Uma voz num bloco: glide e frequência uma vez por bloco, envelope e osciladores por amostra.
void Synth::render_voice(Layer& ly, NoteVoice& v, float mod, float pw, float* bl, float* br, int n) {
  const Cooked& c = ly.c;
  if (v.pitch != v.target) {
    float d = v.step * (float)n;
    if (v.pitch < v.target) { v.pitch += d; if (v.pitch > v.target) v.pitch = v.target; }
    else { v.pitch -= d; if (v.pitch < v.target) v.pitch = v.target; }
  }
  float base = exp2_fast((v.pitch - 69.f) * (1.f / 12.f)) * (440.f / kSR) * mod;
  Env& e = v.env;
  for (int i = 0; i < n; i++) {
    switch (e.stage) {
      case 0: e.level += (1.2f - e.level) * c.a; if (e.level >= 1.f) { e.level = 1.f; e.stage = 1; } break;
      case 1: e.level += (c.s - e.level) * c.d; if (e.level - c.s < 1e-4f) e.stage = 2; break;
      case 2: e.level = c.s; break;
      default: e.level -= e.level * c.r; break;
    }
    env_[i] = e.level;
  }
  bool on[2] = {c.level[0] > 0.f, c.level[1] > 0.f};
  for (int o = 0; o < 2; o++)
    if (on[o])
      wave_block(c.wave[o], v.osc[o].phase, v.osc[o].mphase, clamp_dt(base * c.ratio[o]), pw, c.fm_ratio,
                 c.fm_index, osc_buf_[o], n);
  v.inc = base * c.ratio[0];
  const float* a = osc_buf_[0];
  const float* b = osc_buf_[1];
  if (on[0] && on[1]) {
    float g0l = v.g[0], g0r = v.g[1], g1l = v.g[2], g1r = v.g[3];
    for (int i = 0; i < n; i++) {
      float x = a[i] * env_[i], y = b[i] * env_[i];
      bl[i] += x * g0l + y * g1l;
      br[i] += x * g0r + y * g1r;
    }
  } else if (on[0] || on[1]) {
    const float* s = on[0] ? a : b;
    float gl = on[0] ? v.g[0] : v.g[2], gr = on[0] ? v.g[1] : v.g[3];
    for (int i = 0; i < n; i++) {
      float x = s[i] * env_[i];
      bl[i] += x * gl;
      br[i] += x * gr;
    }
  }
}

// Os inserts da camada, na ordem drive → flanger → chorus → tape, e o envio dela ao delay. Cada efeito
// liga e desliga numa rampa de 5 ms; o envio anda em linha reta dentro do bloco.
void Synth::render_fx(Layer& ly, float* bl, float* br, int n, bool& sent, float g1) {
  const Cooked& c = ly.c;
  ly.drive.process(bl, br, n, fx_on_);
  ly.flanger.process(bl, br, n, fx_on_);
  float cg0, cg1;
  if (c.chorus > 0.f) ly.chorus_amt = c.chorus;
  if (ly.chorus_ramp.run(c.chorus > 0.f && fx_on_, n, cg0, cg1)) {
    ly.chorus.mix = ly.chorus_amt * cg1;
    ly.chorus.process(bl, br, n);
    if (cg1 == 0.f)  // parou: a linha não guarda o que tocou para a próxima vez que ligar
      for (auto& d : ly.chorus.d) zero(d);
  }
  ly.tape.process(bl, br, n, fx_on_);
  float s0 = ly.send, s1 = c.send * g1;
  ly.send = s1;
  if (s0 <= 0.f && s1 <= 0.f) return;
  if (!sent) {
    for (int i = 0; i < n; i++) { bus_[0][i] = 0; bus_[1][i] = 0; }
    sent = true;
  }
  float ds = (s1 - s0) / (float)n, s = s0;
  for (int i = 0; i < n; i++) {
    s += ds;
    bus_[0][i] += s * bl[i];
    bus_[1][i] += s * br[i];
  }
}

void Synth::render_block(float* L, float* R, int n) {
  for (int i = 0; i < n; i++) { L[i] = 0; R[i] = 0; }
  // Liga e desliga geral dos efeitos (EFEITOS > efeitos): o retorno do delay, os envios e o reverb
  // seguem esta rampa; cada insert tem a sua.
  float g0, g1;
  fx_ramp_.run(fx_on_, n, g0, g1);
  bool sent = false;
  for (int l = 0; l < kNumLayers; l++) {
    Layer& ly = layers_[l];
    if (ly.dirty) cook(ly);
    const Cooked& c = ly.c;
    // LFO do som e vibrato do joystick: uma vez por bloco, para todas as vozes da camada.
    float mod = ly.bend;
    if (ly.vib_depth > 0.f) mod *= 1.f + 0.012f * ly.vib_depth * dsp::sin2pi(ly.jph);
    ly.jph += 5.5f * (float)n / kSR;
    if (ly.jph >= 1.f) ly.jph -= 1.f;
    float pw = c.pw, cut = c.cutoff;
    if (c.lfo_depth > 0.f) {
      float s = c.lfo_depth * dsp::sin2pi(ly.lph);
      if (c.lfo_dest == kLfoPitch) mod *= exp2_fast(s * (1.f / 12.f));  // ±1 semitom
      else if (c.lfo_dest == kLfoFilter) cut *= exp2_fast(2.f * s);    // ±2 oitavas
      else pw = clampf(pw + 0.45f * s, 0.05f, 0.95f);
    }
    ly.lph += c.lfo_inc * (float)n;
    if (ly.lph >= 1.f) ly.lph -= 1.f;
    float* bl = ly.buf[0];
    float* br = ly.buf[1];
    for (int i = 0; i < n; i++) { bl[i] = 0; br[i] = 0; }
    int active = 0;
    for (auto& v : ly.v) {
      if (!v.active) continue;
      render_voice(ly, v, mod, pw, bl, br, n);
      if (!v.gate && v.env.stage == 3 && v.env.level < 1e-3f) v.active = false;  // -60 dB
      else active++;
    }
    active_[l].store(active, std::memory_order_relaxed);
    // Camada muda e sem cauda de efeito (chorus, tape ou flanger ainda soando): pula.
    if (!active && !c.tails && !ly.tape.running() && !ly.flanger.running() && ly.chorus_ramp.g == 0.f) continue;
    cut *= 0.25f + 1.5f * ly.bright;
    ly.filt.cutoff = clampf(cut, 20.f, 12000.f);
    ly.filt.q = c.q;
    ly.filt.process(bl, br, n);
    for (int ch = 0; ch < 2; ch++) {  // estado do filtro em silêncio: zero, não subnormal
      if (fabsf(ly.filt.ic1[ch]) < 1e-15f) ly.filt.ic1[ch] = 0.f;
      if (fabsf(ly.filt.ic2[ch]) < 1e-15f) ly.filt.ic2[ch] = 0.f;
    }
    render_fx(ly, bl, br, n, sent, g1);
    for (int i = 0; i < n; i++) { L[i] += bl[i]; R[i] += br[i]; }
  }
  // O delay soma os ecos à mistura; o reverb vem depois, por cima dos dois.
  delay_.process(sent ? bus_[0] : nullptr, sent ? bus_[1] : nullptr, L, R, n, g0, g1);
  dly_peak_.store(delay_.peak(), std::memory_order_relaxed);
  // O looper grava a mistura com os ecos e soma as trilhas antes do reverb (a sala vale uma vez
  // para o que se toca e para o loop).
  looper_.process(L, R, n, stereo_);
  reverb_.mix = rev_mix_ * g1;
  reverb_.process(L, R, n);
  // Alto-falante (sem fone): a soma mono, pela metade, para não passar do que cada canal teria.
  if (!stereo_)
    for (int i = 0; i < n; i++) { float m = 0.5f * (L[i] + R[i]); L[i] = m; R[i] = m; }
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

int Synth::subnormals() const {
  auto sub = [](float x) { return x != 0.f && fabsf(x) < 1.17549435e-38f ? 1 : 0; };
  int k = delay_.subnormals();
  for (const auto& d : reverb_.d)
    for (float x : d.buf) k += sub(x);
  for (int i = 0; i < dsp::Reverb::kLines; i++) k += sub(reverb_.y[i]) + sub(reverb_.lpz[i]);
  for (const auto& ly : layers_) {
    k += ly.tape.subnormals() + ly.flanger.subnormals();
    for (const auto& d : ly.chorus.d)
      for (float x : d.buf) k += sub(x);
    for (int c = 0; c < 2; c++) k += sub(ly.filt.ic1[c]) + sub(ly.filt.ic2[c]);
  }
  return k;
}

}  // namespace openchord
