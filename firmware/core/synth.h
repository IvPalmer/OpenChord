// Síntese: duas camadas (acorde e notas), cada uma com o seu som (sound.h), filtro, LFO e chorus, e um
// reverb na mistura. Cada voz tem dois osciladores, um envelope e o glide; o filtro, o chorus e o
// reverb são os do benchmark (bench/dsp/dsp.h).
// A lógica manda comandos por uma fila sem trava; o áudio os aplica no início de cada bloco.
#pragma once
#include <stdint.h>
#include <string.h>

#include <atomic>

#include "dsp.h"
#include "sound.h"

namespace openchord {

enum LayerId : uint8_t { kLayerChord = 0, kLayerNote = 1, kNumLayers = 2 };

// Orçamento de vozes: cada voz são 2 osciladores. O pior caso são 2 camadas × 8 vozes = 32
// osciladores (test_render_cost).
constexpr int kVoicesPerLayer = 8;
constexpr int kMaxBlock = 64;

enum CmdType : uint8_t {
  kCmdNoteOn,   // note, value = velocidade
  kCmdNoteOff,  // note
  kCmdAllOff,
  kCmdParam,    // note = SoundParam, value = valor na unidade de kParams
  kCmdBright,   // value = 0..100
  kCmdVolume,   // value = 0..100 (layer ignorado)
  kCmdBend,     // value = -8192..8191 (±2 semitons)
  kCmdVibrato,  // value = 0..100 (o vibrato do joystick, além do LFO do som)
  kCmdJack,     // value = 1: fone, estéreo; 0: alto-falante, soma mono (layer ignorado)
};

struct SynthCmd {
  uint8_t type;
  uint8_t layer;
  uint8_t note;
  int16_t value;
};

// Fila de um produtor (controle) e um consumidor (áudio), sem trava. Trocar de som são 25 comandos
// por camada, daí o tamanho.
class CmdQueue {
 public:
  bool push(const SynthCmd& c) {
    uint32_t h = head_.load(std::memory_order_relaxed);
    uint32_t next = (h + 1) % kSize;
    if (next == tail_.load(std::memory_order_acquire)) return false;
    buf_[h] = c;
    head_.store(next, std::memory_order_release);
    return true;
  }
  bool pop(SynthCmd& c) {
    uint32_t t = tail_.load(std::memory_order_relaxed);
    if (t == head_.load(std::memory_order_acquire)) return false;
    c = buf_[t];
    tail_.store((t + 1) % kSize, std::memory_order_release);
    return true;
  }

 private:
  static constexpr uint32_t kSize = 512;
  SynthCmd buf_[kSize];
  std::atomic<uint32_t> head_{0}, tail_{0};
};

// 2^x para |x| < 100, sem libm: a parte inteira vai para o expoente e a fracionária passa por um
// polinômio de grau 5 (erro abaixo de 0,3 cent). Usado por bloco, nunca por amostra.
inline float exp2_fast(float x) {
  int i = (int)x;
  if ((float)i > x) i--;
  float f = x - (float)i;
  float p = 1.f + f * (0.69314718f + f * (0.24022651f + f * (0.05550411f + f * (0.00961813f + f * 0.00133336f))));
  uint32_t u;
  memcpy(&u, &p, 4);
  u += (uint32_t)i << 23;
  memcpy(&p, &u, 4);
  return p;
}

// n amostras de uma forma de onda sozinha (sem envelope nem filtro), com o mesmo código das vozes.
// Para os testes das formas de onda.
void render_wave(int wave, float freq_hz, float pw, float* out, int n);

class Synth {
 public:
  void init();
  bool post(const SynthCmd& c) { return queue_.push(c); }
  // Um kCmdParam por parâmetro: o som inteiro numa camada.
  bool post_sound(uint8_t layer, const Sound& s);
  // Gera n amostras (qualquer n) em L e R, em float de -1 a 1. No alto-falante, L == R.
  void render(float* L, float* R, int n);

  // Estatísticas escritas pelo áudio e lidas pela tela e pela depuração.
  int active_voices(int layer) const { return active_[layer].load(std::memory_order_relaxed); }
  float peak(int ch) const { return peak_[ch].load(std::memory_order_relaxed); }
  uint32_t clipped_samples() const { return clipped_.load(std::memory_order_relaxed); }

  // Estado de uma voz e do som, para os testes (mesma thread do áudio).
  struct VoiceView {
    bool active, gate;
    uint8_t note;
    float pitch;  // altura de agora, em notas MIDI (anda com o glide)
    float env;    // nível do envelope
    float inc;    // incremento de fase do oscilador 1 no último bloco (frequência / 48 kHz)
  };
  VoiceView voice(int layer, int i) const;
  int16_t param(int layer, int p) const { return layers_[layer].snd.v[p]; }
  bool stereo() const { return stereo_; }

 private:
  struct Osc {
    float phase = 0, mphase = 0;
  };
  struct Env {
    float level = 0;
    uint8_t stage = 3;  // 0 ataque, 1 decay, 2 sustain, 3 release
  };
  // O som convertido para o áudio: refeito quando um parâmetro muda.
  struct Cooked {
    uint8_t wave[2];
    float ratio[2];   // frequência do oscilador / frequência da nota
    float level[2];
    float pw, fm_ratio, fm_index;
    float a, d, s, r;  // coeficientes do envelope por amostra
    float cutoff, q;
    float lfo_inc, lfo_depth;
    uint8_t lfo_dest;
    float glide;       // amostras para o glide chegar à nota (0 = sem glide)
    float width, chorus, gain;
  };
  struct NoteVoice {
    Osc osc[2];
    Env env;
    float pitch = 60, target = 60, step = 0;  // notas MIDI; step em notas por amostra
    float amp = 0, inc = 0;
    float g[4] = {0, 0, 0, 0};  // ganho L e R de cada oscilador (pan, nível, ganho do som)
    uint8_t note = 0;
    bool gate = false, active = false, pitched = false;
    uint32_t age = 0;
  };
  struct Layer {
    NoteVoice v[kVoicesPerLayer];
    Sound snd;
    Cooked c;
    bool dirty = true;
    bool mono_ok = false;  // camada de notas: com glide, vira lead mono
    uint8_t stack[kVoicesPerLayer] = {};  // notas seguradas no lead mono, a última no topo
    int stack_n = 0;
    dsp::Svf filt;
    dsp::Chorus chorus;
    float bright = 0.6f;
    float bend = 1.f;      // fator de frequência
    float vib_depth = 0;   // vibrato do joystick, 0..1
    float jph = 0, lph = 0;  // fases do vibrato do joystick e do LFO do som
    float buf[2][kMaxBlock];
  };

  void apply(const SynthCmd& c);
  void cook(Layer& ly);
  void gains(const Layer& ly, NoteVoice& v);
  void note_on(Layer& ly, uint8_t note, int vel);
  void note_off(Layer& ly, uint8_t note);
  void start(Layer& ly, NoteVoice& v, uint8_t note, float amp, bool slide);
  void mono_on(Layer& ly, uint8_t note, float amp);
  void glide_to(Layer& ly, NoteVoice& v, uint8_t note);
  void render_voice(Layer& ly, NoteVoice& v, float mod, float pw, float* bl, float* br, int n);
  void render_block(float* L, float* R, int n);

  CmdQueue queue_;
  Layer layers_[kNumLayers];
  dsp::Reverb reverb_;
  float volume_ = 0.8f;
  bool stereo_ = false;
  uint32_t clock_ = 0;
  float env_[kMaxBlock], osc_buf_[2][kMaxBlock];
  std::atomic<int> active_[kNumLayers] = {};
  std::atomic<float> peak_[2] = {};
  std::atomic<uint32_t> clipped_{0};
};

}  // namespace openchord
