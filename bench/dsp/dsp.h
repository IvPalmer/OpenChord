// Módulos de DSP próprios para o benchmark de carga do HiChord (issue #1).
// Código escrito do zero: não vem do firmware original, dos clones nem do DaisySP.
// Sem libm e sem alocação, para compilar igual no Mac, no Cortex-M7 e no RISC-V.
#pragma once
#include <stdint.h>

namespace dsp {

constexpr float kSR = 48000.f;
constexpr int kBlock = 48;  // 1 ms a 48 kHz

// ---------------------------------------------------------------- matemática
inline float fabs_(float x) { return __builtin_fabsf(x); }

// Centraliza p em [-0,5; 0,5), para p > -64.
inline float wrap_center(float p) {
  float q = p + 64.5f;
  return q - (float)(int)q - 0.5f;
}

// sin(2*pi*p) para qualquer p > -64: dobra para [-0,25; 0,25] e usa Taylor de 7ª ordem.
inline float sin2pi(float p) {
  float x = wrap_center(p);
  x = x > 0.25f ? 0.5f - x : x;
  x = x < -0.25f ? -0.5f - x : x;
  float x2 = x * x;
  return x * (6.2831853f + x2 * (-41.341702f + x2 * (81.605249f + x2 * -76.705860f)));
}

// tanh aproximado (Padé), saturando em |x| >= 3.
inline float tanh_(float x) {
  x = x > 3.f ? 3.f : (x < -3.f ? -3.f : x);
  float x2 = x * x;
  return x * (27.f + x2) / (27.f + 9.f * x2);
}

// tan(pi*f/fs) para o coeficiente do filtro: calculado uma vez por bloco.
inline float tan_pi(float fn) {  // fn = f/fs, em (0; 0,49)
  float s = sin2pi(fn * 0.5f), c = sin2pi(fn * 0.5f + 0.25f);
  return s / c;
}

struct Rng {  // LCG de 32 bits
  uint32_t s = 22222;
  inline float next() {  // [-1, 1)
    s = s * 1664525u + 1013904223u;
    return (float)(int32_t)s * 4.656612873e-10f;
  }
};

// ---------------------------------------------------------------- envelope
struct Adsr {
  float level = 0, a = 0.01f, d = 0.0005f, s = 0.7f, r = 0.0002f;
  int stage = 0;  // 0 attack, 1 decay, 2 sustain, 3 release
  inline float tick() {
    switch (stage) {
      case 0: level += (1.2f - level) * a; if (level >= 1.f) { level = 1.f; stage = 1; } break;
      case 1: level += (s - level) * d; if (level - s < 1e-4f) stage = 2; break;
      case 2: level = s; break;
      default: level += (0.f - level) * r; break;
    }
    return level;
  }
};

// ---------------------------------------------------------------- vozes
enum Engine { kSaw = 0, kFm = 1, kSample = 2 };

struct Voice {
  float phase = 0, inc = 0.005f, mphase = 0, minc = 0.005f, index = 1.5f;
  float gl = 0.5f, gr = 0.5f;
  Adsr env;
  int engine = kSaw;
  const int16_t* smp = nullptr;
  uint32_t smp_len = 1;
  float spos = 0, sinc = 1;

  // Soma n amostras em L/R. vib é o fator de vibrato do bloco (1 = sem vibrato).
  void process(float vib, float* L, float* R, int n) {
    if (engine == kSaw) {
      float dt = inc * vib, inv = 1.f / dt;
      for (int i = 0; i < n; i++) {
        float t = phase;
        float s = 2.f * t - 1.f;
        if (t < dt) { float u = t * inv; s -= u + u - u * u - 1.f; }
        else if (t > 1.f - dt) { float u = (t - 1.f) * inv; s -= u * u + u + u + 1.f; }
        phase += dt; if (phase >= 1.f) phase -= 1.f;
        s *= env.tick();
        L[i] += s * gl; R[i] += s * gr;
      }
    } else if (engine == kFm) {
      float dc = inc * vib, dm = minc * vib;
      for (int i = 0; i < n; i++) {
        float m = sin2pi(mphase);
        float s = sin2pi(phase + index * m);
        phase += dc; if (phase >= 1.f) phase -= 1.f;
        mphase += dm; if (mphase >= 1.f) mphase -= 1.f;
        s *= env.tick();
        L[i] += s * gl; R[i] += s * gr;
      }
    } else {
      float d = sinc * vib, len = (float)smp_len;
      for (int i = 0; i < n; i++) {
        int k = (int)spos; float f = spos - (float)k;
        int k1 = (uint32_t)(k + 1) < smp_len ? k + 1 : 0;
        float s = ((float)smp[k] + f * (float)(smp[k1] - smp[k])) * (1.f / 32768.f);
        spos += d; if (spos >= len) spos -= len;
        s *= env.tick();
        L[i] += s * gl; R[i] += s * gr;
      }
    }
  }
};

// ---------------------------------------------------------------- utilitários
struct OnePole {  // passa-baixa de um polo
  float z = 0, a = 0.2f;
  inline float lp(float x) { z += (x - z) * a; return z; }
};

// Linha de atraso com tamanho potência de 2 e leitura fracionária linear.
template <int N>
struct DelayLine {
  static_assert((N & (N - 1)) == 0, "N potência de 2");
  float buf[N];
  uint32_t w = 0;
  inline void write(float x) { buf[w] = x; w = (w + 1) & (N - 1); }
  inline float tap(int d) const { return buf[(w - 1 - d) & (N - 1)]; }
  inline float read_lin(float d) const {  // d em amostras, d >= 1
    int k = (int)d; float f = d - (float)k;
    float a = buf[(w - 1 - k) & (N - 1)], b = buf[(w - 2 - k) & (N - 1)];
    return a + f * (b - a);
  }
  inline float read_cubic(float d) const {
    int k = (int)d; float f = d - (float)k;
    float xm1 = buf[(w - k) & (N - 1)], x0 = buf[(w - 1 - k) & (N - 1)];
    float x1 = buf[(w - 2 - k) & (N - 1)], x2 = buf[(w - 3 - k) & (N - 1)];
    float c1 = 0.5f * (x1 - xm1), c2 = xm1 - 2.5f * x0 + 2.f * x1 - 0.5f * x2;
    float c3 = 0.5f * (x2 - xm1) + 1.5f * (x0 - x1);
    return ((c3 * f + c2) * f + c1) * f + x0;
  }
};

// ---------------------------------------------------------------- efeitos
// Filtro de estado variável (TPT), estéreo, coeficientes por bloco.
struct Svf {
  float ic1[2] = {0, 0}, ic2[2] = {0, 0}, a1 = 0, a2 = 0, a3 = 0;
  float cutoff = 1200.f, q = 0.9f;
  void process(float* L, float* R, int n) {
    float g = tan_pi(cutoff / kSR), k = 1.f / q;
    a1 = 1.f / (1.f + g * (g + k)); a2 = g * a1; a3 = g * a2;
    float* ch[2] = {L, R};
    for (int c = 0; c < 2; c++) {
      float* x = ch[c]; float s1 = ic1[c], s2 = ic2[c];
      for (int i = 0; i < n; i++) {
        float v3 = x[i] - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3;
        s1 = 2.f * v1 - s1; s2 = 2.f * v2 - s2; x[i] = v2;
      }
      ic1[c] = s1; ic2[c] = s2;
    }
  }
};

// Delay estéreo sincronizado ao BPM, com realimentação filtrada e tempo suavizado.
struct Delay {
  DelayLine<65536> d[2];  // 1,36 s por canal
  OnePole damp[2];
  float time = 18000.f, cur = 18000.f, fb = 0.45f, mix = 0.3f;
  void process(float* L, float* R, int n) {
    float* ch[2] = {L, R};
    for (int i = 0; i < n; i++) {
      cur += (time - cur) * 0.0005f;
      for (int c = 0; c < 2; c++) {
        float y = d[c].read_lin(cur);
        d[c].write(ch[c][i] + damp[c].lp(y) * fb);
        ch[c][i] += y * mix;
      }
    }
  }
};

struct Tremolo {
  float ph = 0, inc = 5.f / kSR, depth = 0.5f;
  void process(float* L, float* R, int n) {
    for (int i = 0; i < n; i++) {
      float s = sin2pi(ph); ph += inc; if (ph >= 1.f) ph -= 1.f;
      float gl = 1.f - depth * (0.5f + 0.5f * s), gr = 1.f - depth * (0.5f - 0.5f * s);
      L[i] *= gl; R[i] *= gr;
    }
  }
};

// Chorus estéreo com 2 vozes moduladas por canal (modo LUSH).
struct Chorus {
  DelayLine<4096> d[2];
  float ph[4] = {0, 0.25f, 0.5f, 0.75f}, inc = 0.6f / kSR, base = 720.f, depth = 240.f, mix = 0.5f;
  void process(float* L, float* R, int n) {
    float* ch[2] = {L, R};
    for (int i = 0; i < n; i++) {
      for (int c = 0; c < 2; c++) {
        float x = ch[c][i]; d[c].write(x);
        float y = 0;
        for (int v = 0; v < 2; v++) {
          float& p = ph[c * 2 + v];
          y += d[c].read_lin(base + depth * sin2pi(p));
          p += inc; if (p >= 1.f) p -= 1.f;
        }
        ch[c][i] = x + mix * 0.5f * y;
      }
    }
  }
};

struct Flanger {
  DelayLine<1024> d[2];
  float ph = 0, inc = 0.25f / kSR, fb = 0.6f, mix = 0.5f, last[2] = {0, 0};
  void process(float* L, float* R, int n) {
    float* ch[2] = {L, R};
    for (int i = 0; i < n; i++) {
      float m = sin2pi(ph); ph += inc; if (ph >= 1.f) ph -= 1.f;
      for (int c = 0; c < 2; c++) {
        float dt = 48.f + 40.f * (c ? -m : m);
        float x = ch[c][i];
        d[c].write(x + last[c] * fb);
        last[c] = d[c].read_lin(dt);
        ch[c][i] = x + mix * last[c];
      }
    }
  }
};

struct TranceGate {
  uint16_t pattern = 0xB6D5;
  uint32_t pos = 0, step_len = 3000;
  float g = 0;
  void process(float* L, float* R, int n) {
    for (int i = 0; i < n; i++) {
      uint32_t step = (pos / step_len) & 15;
      float target = (pattern >> step) & 1 ? 1.f : 0.f;
      g += (target - g) * 0.01f;
      if (++pos >= step_len * 16) pos = 0;
      L[i] *= g; R[i] *= g;
    }
  }
};

struct Drive {
  float pre = 4.f, post = 0.4f, hp[2] = {0, 0}, hpx[2] = {0, 0};
  OnePole tone[2];
  void process(float* L, float* R, int n) {
    float* ch[2] = {L, R};
    for (int c = 0; c < 2; c++) {
      float* x = ch[c];
      for (int i = 0; i < n; i++) {
        float in = x[i] * pre;
        float h = in - hpx[c] + 0.995f * hp[c]; hpx[c] = in; hp[c] = h;  // bloqueio de DC
        x[i] = tone[c].lp(tanh_(h)) * post;
      }
    }
  }
};

// Fita: wow e flutter num atraso modulado, saturação, passa-baixa, chiado e lo-fi.
struct Tape {
  DelayLine<2048> d[2];
  OnePole lp[2];
  Rng rng;
  float wph = 0, fph = 0, hiss = 0.002f, hold[2] = {0, 0};
  int dec = 0;
  void process(float* L, float* R, int n) {
    float* ch[2] = {L, R};
    for (int i = 0; i < n; i++) {
      float mod = 300.f + 40.f * sin2pi(wph) + 6.f * sin2pi(fph);
      wph += 0.7f / kSR; if (wph >= 1.f) wph -= 1.f;
      fph += 9.f / kSR; if (fph >= 1.f) fph -= 1.f;
      bool take = ++dec >= 2; if (take) dec = 0;  // reamostra a 24 kHz
      for (int c = 0; c < 2; c++) {
        d[c].write(ch[c][i]);
        float y = d[c].read_lin(mod);
        y = y - 0.15f * y * y * y;  // saturação suave
        y = lp[c].lp(y) + hiss * rng.next();
        if (take) hold[c] = (float)(int)(y * 2048.f) * (1.f / 2048.f);  // 12 bits
        ch[c][i] = hold[c];
      }
    }
  }
};

// Reverb de 8 linhas realimentadas (FDN), com leitura modulada e interpolação cúbica,
// na mesma classe de custo do ReverbSc usado em produtos Daisy.
struct Reverb {
  static constexpr int kLines = 8;
  DelayLine<4096> d[kLines];
  float len[kLines], pos[kLines], dpos[kLines], y[kLines], lpz[kLines];
  float fb = 0.85f, damp = 0.3f, mix = 0.3f;
  Rng rng;
  int tick = 0;
  void init() {
    const float base[kLines] = {2473, 2767, 3217, 3557, 3907, 3613, 3329, 2851};
    for (int i = 0; i < kLines; i++) {
      len[i] = base[i] * (kSR / 48000.f) * 0.9f; pos[i] = len[i]; dpos[i] = 0; y[i] = 0; lpz[i] = 0;
    }
  }
  void process(float* L, float* R, int n) {
    for (int i = 0; i < n; i++) {
      if (++tick >= 32) {  // passeio aleatório da modulação a cada 32 amostras
        tick = 0;
        for (int l = 0; l < kLines; l++) {
          float target = len[l] + 12.f * rng.next();
          dpos[l] = (target - pos[l]) * (1.f / 32.f);
        }
      }
      float sum = 0;
      for (int l = 0; l < kLines; l++) sum += y[l];
      sum *= 0.25f;
      float inL = L[i], inR = R[i], oL = 0, oR = 0;
      for (int l = 0; l < kLines; l++) {
        d[l].write(((l & 1) ? inR : inL) + sum - y[l]);
        pos[l] += dpos[l];
        float v = d[l].read_cubic(pos[l]) * fb;
        // Somar e tirar 1e-18 zera o que desce abaixo de ~1e-25: em silêncio, a realimentação chega a
        // zero em vez de ficar nos subnormais (lentos em alguns processadores).
        float z = v + (lpz[l] - v) * damp + 1e-18f;
        lpz[l] = z - 1e-18f;
        y[l] = lpz[l];
        if (l & 1) oR += y[l]; else oL += y[l];
      }
      L[i] = inL + mix * 0.35f * oL;
      R[i] = inR + mix * 0.35f * oR;
    }
  }
};

// Vocoder de 16 bandas: dois passa-faixa (biquad) e um seguidor de envelope por banda.
struct Vocoder {
  static constexpr int kBands = 16;
  struct Bq { float b0, b2, a1, a2, z1 = 0, z2 = 0;
    inline float run(float x) { float y = b0 * x + z1; z1 = -a1 * y + z2; z2 = b2 * x - a2 * y; return y; } };
  Bq car[kBands], mod[kBands];
  float env[kBands];
  void init() {
    float f = 120.f;  // bandas espaçadas por 1,32×
    for (int b = 0; b < kBands; b++, f *= 1.32f) {
      float w = tan_pi(f / kSR), q = 6.f, k = 1.f / q, norm = 1.f / (1.f + w * k + w * w);
      Bq bq{w * k * norm, -w * k * norm, 2.f * (w * w - 1.f) * norm, (1.f - w * k + w * w) * norm};
      car[b] = bq; mod[b] = bq; env[b] = 0;
    }
  }
  // L/R: sintetizador (portadora); mic: sinal modulador.
  void process(float* L, float* R, const float* mic, int n) {
    for (int i = 0; i < n; i++) {
      float c = 0.5f * (L[i] + R[i]), m = mic[i], out = 0;
      for (int b = 0; b < kBands; b++) {
        float e = fabs_(mod[b].run(m));
        env[b] += (e - env[b]) * (e > env[b] ? 0.05f : 0.002f);
        out += car[b].run(c) * env[b];
      }
      L[i] = out; R[i] = out;
    }
  }
};

// ---------------------------------------------------------------- bateria e looper
struct DrumVoice { const int16_t* s; uint32_t len; float pos, rate, gl, gr; bool on; };

struct Drums {
  static constexpr int kVoices = 6;
  DrumVoice v[kVoices];
  uint32_t clock = 0, step = 6000;
  void process(float* L, float* R, int n) {
    for (int i = 0; i < n; i++) {
      if (++clock >= step) {  // sequenciador: redispara todas as peças a cada passo
        clock = 0;
        for (int k = 0; k < kVoices; k++) { v[k].pos = 0; v[k].on = true; }
      }
    }
    for (int k = 0; k < kVoices; k++) {
      DrumVoice& d = v[k];
      if (!d.on) continue;
      float last = (float)(d.len - 1);
      for (int i = 0; i < n; i++) {
        if (d.pos >= last) { d.on = false; break; }
        int j = (int)d.pos; float f = d.pos - (float)j;
        float s = ((float)d.s[j] + f * (float)(d.s[j + 1] - d.s[j])) * (1.f / 32768.f);
        d.pos += d.rate;
        L[i] += s * d.gl; R[i] += s * d.gr;
      }
    }
  }
};

// Looper: 6 trilhas mono de 20 s em int16 (11,5 MB), 6 tocando e 1 gravando por cima.
struct Looper {
  static constexpr int kTracks = 6;
  static constexpr uint32_t kLen = 20u * 48000u;
  int16_t* track[kTracks];
  float gain[kTracks], pan[kTracks];
  uint32_t pos = 0, len = kLen;
  int rec = 2;
  void process(float* L, float* R, int n) {
    int16_t* r = track[rec];
    for (int i = 0; i < n; i++) {
      float in = 0.5f * (L[i] + R[i]), ol = 0, orr = 0;
      for (int t = 0; t < kTracks; t++) {
        float s = (float)track[t][pos] * (1.f / 32768.f) * gain[t];
        ol += s * (1.f - pan[t]); orr += s * pan[t];
      }
      float o = (float)r[pos] * 0.98f + in * 32767.f;  // overdub
      o = o > 32767.f ? 32767.f : (o < -32768.f ? -32768.f : o);
      r[pos] = (int16_t)o;
      if (++pos >= len) pos = 0;
      L[i] += ol; R[i] += orr;
    }
  }
};

// Saída: limitador suave e conversão para o codec (int32 intercalado).
inline void output(const float* L, const float* R, int32_t* out, int n) {
  for (int i = 0; i < n; i++) {
    float l = L[i], r = R[i];
    l = l > 1.f ? 1.f : (l < -1.f ? -1.f : l);
    r = r > 1.f ? 1.f : (r < -1.f ? -1.f : r);
    l = 1.5f * l - 0.5f * l * l * l; r = 1.5f * r - 0.5f * r * r * r;
    out[2 * i] = (int32_t)(l * 2147483000.f); out[2 * i + 1] = (int32_t)(r * 2147483000.f);
  }
}

}  // namespace dsp
