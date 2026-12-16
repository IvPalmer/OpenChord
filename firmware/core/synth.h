// Síntese: duas camadas (acorde e notas), cada uma com o seu som, filtro e chorus, e um reverb
// na mistura. Os osciladores, o filtro, o chorus e o reverb são os do benchmark (bench/dsp/dsp.h).
// A lógica manda comandos por uma fila sem trava; o áudio os aplica no início de cada bloco.
#pragma once
#include <stdint.h>

#include <atomic>

#include "dsp.h"

namespace openchord {

enum LayerId : uint8_t { kLayerChord = 0, kLayerNote = 1, kNumLayers = 2 };

// Orçamento de vozes: cada voz são 2 osciladores (par estéreo desafinado). O benchmark mediu 12
// osciladores FM num núcleo do P4; aqui o pior caso são 2 × 8 vozes = 32 osciladores.
constexpr int kVoicesPerLayer = 8;
constexpr int kMaxBlock = 64;

struct Preset {
  const char* name;
  uint8_t engine;       // dsp::kSaw, dsp::kFm, dsp::kSample
  float detune_cents;   // ± entre os dois osciladores
  float attack, decay, sustain, release;  // segundos (decay e release até -60 dB)
  float cutoff, q;      // filtro passa-baixa da camada
  float fm_ratio, fm_index;
  bool chorus;
  float gain;
};
extern const Preset kPresets[];
extern const int kNumPresets;

enum CmdType : uint8_t {
  kCmdNoteOn,   // note, value = velocidade
  kCmdNoteOff,  // note
  kCmdAllOff,
  kCmdPreset,   // value = índice
  kCmdBright,   // value = 0..100
  kCmdVolume,   // value = 0..100 (layer ignorado)
  kCmdBend,     // value = -8192..8191 (±2 semitons)
  kCmdVibrato,  // value = 0..100
};

struct SynthCmd {
  uint8_t type;
  uint8_t layer;
  uint8_t note;
  int16_t value;
};

// Fila de um produtor (controle) e um consumidor (áudio), sem trava.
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
  static constexpr uint32_t kSize = 256;
  SynthCmd buf_[kSize];
  std::atomic<uint32_t> head_{0}, tail_{0};
};

class Synth {
 public:
  void init();
  bool post(const SynthCmd& c) { return queue_.push(c); }
  // Gera n amostras (qualquer n) em L e R, em float de -1 a 1.
  void render(float* L, float* R, int n);

  // Estatísticas escritas pelo áudio e lidas pela tela e pela depuração.
  int active_voices(int layer) const { return active_[layer].load(std::memory_order_relaxed); }
  float peak(int ch) const { return peak_[ch].load(std::memory_order_relaxed); }
  uint32_t clipped_samples() const { return clipped_.load(std::memory_order_relaxed); }

 private:
  struct NoteVoice {
    dsp::Voice osc[2];
    uint8_t note = 0;
    bool gate = false, active = false;
    uint32_t age = 0;
  };
  struct Layer {
    NoteVoice v[kVoicesPerLayer];
    dsp::Svf filt;
    dsp::Chorus chorus;
    uint8_t preset = 0;
    float bright = 0.6f;
    float bend = 1.f;      // fator de frequência
    float vib_depth = 0;   // 0..1
    float lfo = 0;
    float buf[2][kMaxBlock];
  };

  void apply(const SynthCmd& c);
  void note_on(Layer& ly, uint8_t note, int vel);
  void render_block(float* L, float* R, int n);
  static void set_env(dsp::Adsr& e, const Preset& p);

  CmdQueue queue_;
  Layer layers_[kNumLayers];
  dsp::Reverb reverb_;
  float volume_ = 0.8f;
  uint32_t clock_ = 0;
  std::atomic<int> active_[kNumLayers] = {};
  std::atomic<float> peak_[2] = {};
  std::atomic<uint32_t> clipped_{0};
};

}  // namespace openchord
