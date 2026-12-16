// Efeitos do som (issue #8, PR 3b): drive, tape e flanger em cada camada (inserts) e o delay no BPM
// num bus só, alimentado pelas duas camadas (envio por som). O chorus e o reverb são os do benchmark
// (bench/dsp/dsp.h). Desenho nosso: nada vem do HiChord nem dos clones.
//
// Sem funções transcendentais por amostra: a saturação é um polinômio, o LFO do flanger é um
// triângulo e o da fita é calculado uma vez por bloco. Os coeficientes (expf, powf) só mudam quando
// um parâmetro muda.
#pragma once
#include <stdint.h>

namespace openchord {

// Divisões do delay, da mais lenta à mais rápida, em pulsos de 96 por semínima (o relógio da lógica).
struct DelayDiv {
  const char* name;  // "1/4", "1/8."...
  uint8_t pulses;
};
constexpr int kNumDelayDivs = 7;
extern const DelayDiv kDelayDivs[kNumDelayDivs];
constexpr int kDelayDivDefault = 1;  // 1/8 pontuada
constexpr int kDelayBpmMin = 40, kDelayBpmMax = 300;
// Amostras de um eco no BPM: 60/bpm s por semínima × pulsos/96 × 48 000 = 30 000 × pulsos / bpm.
int delay_samples(int bpm, int div);
// O eco mais longo é 1/4 a 40 BPM: 1,5 s. Cada canal da linha guarda isso e uma folga.
constexpr int kDelayMax = 30000 * 96 / kDelayBpmMin;  // 72 000
constexpr int kDelayLen = kDelayMax + 16;
constexpr int kDelayFade = 2048;  // crossfade de uma troca de tempo: ~43 ms
constexpr float kDelayCross = 0.3f;  // quanto do eco de um lado vai para o outro

// Zera o que está abaixo de ~1e-25 sem mudar o resto (somar e tirar 1e-18 não altera um valor de
// áudio). Uma realimentação em silêncio desce até os subnormais, que deixam o float lento em alguns
// processadores; com isso ela chega a zero antes.
inline float flush(float x) {
  x += 1e-18f;
  return x - 1e-18f;
}

// Saturação suave, polinômio de 3º grau: inclinação 1 no zero, chega a ±1 em ±1,5 sem quina e fica
// em ±1 depois.
inline float soft_clip(float x) {
  x = x > 1.5f ? 1.5f : (x < -1.5f ? -1.5f : x);
  return x - (4.f / 27.f) * x * x * x;
}

// Liga e desliga um efeito sem clique: o ganho do efeito anda até 1 (ligado) ou 0 em 5 ms, e o
// efeito mistura o sinal seco e o processado por ele. Desligado e parado, o efeito nem roda (a
// saída é o sinal seco, igual bit a bit).
struct FxRamp {
  float g = 0;
  // Ganho no começo (g0) e no fim (g1) de um bloco de n amostras. false: desligado e parado.
  bool run(bool on, int n, float& g0, float& g1) {
    g0 = g;
    float step = (float)n * (1.f / 240.f);
    if (on) g = g + step > 1.f ? 1.f : g + step;
    else g = g - step < 0.f ? 0.f : g - step;
    g1 = g;
    return g0 > 0.f || g1 > 0.f;
  }
};

// Drive: ganho de 1× a 25× (0 a +28 dB) antes da saturação, compensado na saída para um sinal de pico
// 0,25 (o nível típico de uma camada) sair com o mesmo pico, e um passa-baixa de um polo depois
// (14 kHz a 5 kHz) para amansar os harmônicos altos.
class Drive {
 public:
  void reset();
  void set(int amount);  // 0..100; 0 = desligado
  void process(float* L, float* R, int n, bool fx_on);
  bool running() const { return ramp_.g > 0.f; }

 private:
  FxRamp ramp_;
  bool on_ = false;
  float pre_ = 1, post_ = 1, lpa_ = 1;  // alvos
  float cpre_ = 1, cpost_ = 1;          // onde o último bloco terminou (o ganho anda sem degrau)
  float z_[2] = {0, 0};
};

// Fita: wow (0,6 Hz) e flutter (7 Hz), com um desvio lento aleatório, num atraso curto modulado
// (2 ms ± 1,8 ms), seguido de saturação suave e de um corte de agudos (15 kHz a 6 kHz). Em 100%,
// ±8 cents de wow, ±1,6 de flutter e até ±15 do desvio; juntos, 33 cents de pico a pico (medido em
// test_tape; 7 cents em 25%).
class Tape {
 public:
  void reset();
  void set(int amount);  // 0..100; 0 = desligado
  void process(float* L, float* R, int n, bool fx_on);
  bool running() const { return ramp_.g > 0.f; }
  int subnormals() const;

  static constexpr int kLen = 256;
  static constexpr float kBase = 96.f, kWow = 60.f, kFlutter = 1.f, kDrift = 25.f;  // amostras

 private:
  float buf_[2][kLen];
  uint32_t w_ = 0;
  FxRamp ramp_;
  bool on_ = false;
  float amt_ = 0, camt_ = 0;  // profundidade: alvo e suavizada por bloco
  float wph_ = 0, fph_ = 0, d_ = kBase;
  float drift_ = 0, drift_to_ = 0;
  int drift_left_ = 0;
  uint32_t rng_ = 0x9E3779B9u;
  float drive_ = 1, inv_ = 1, lpa_ = 1;
  float z_[2] = {0, 0};
};

// Flanger: atraso de 0,25 a 5 ms varrido por um LFO triangular (a direita 90° adiante), com
// realimentação. Mistura 100% é metade seco e metade atrasado: os vales do pente ficam fundos.
class Flanger {
 public:
  void reset();
  // rate em décimos de Hz; depth, fb e mix em %.
  void set(int rate, int depth, int fb, int mix);
  void process(float* L, float* R, int n, bool fx_on);
  bool running() const { return ramp_.g > 0.f; }
  int subnormals() const;
  float lfo_phase() const { return ph_; }  // testes: fase do LFO da esquerda, 0..1

  static constexpr int kLen = 256;
  static constexpr float kMin = 12.f, kSpan = 228.f;  // amostras

 private:
  float buf_[2][kLen];
  uint32_t w_ = 0;
  FxRamp ramp_;
  bool on_ = false;
  float inc_ = 0, depth_ = 0, fb_ = 0, mix_ = 0, cmix_ = 0;
  float ph_ = 0;
  float y_[2] = {0, 0};
};

// Delay no BPM, estéreo pingue-pongue: o primeiro eco sai na esquerda, o segundo na direita, e assim
// por diante, cada um com o retorno a mais. Cada lado leva 30% do eco do outro, para um eco sozinho
// (retorno 0) não ficar num ouvido só; no alto-falante, a soma mono é um delay comum. Mudar o
// tempo troca a leitura por um crossfade de ~43 ms: sem clique e sem a "sirene" de esticar a linha.
// Nos ecos, a cor (passa-baixa de um polo, 1 a 16 kHz), um passa-alta fixo em 100 Hz e um limite
// suave em ±2, para o retorno máximo decair sempre.
// A linha (2 × kDelayLen floats, 576 KB) é a única memória que o núcleo aloca: uma vez, no init. Na
// placa, o malloc desse tamanho vai para a PSRAM (CONFIG_SPIRAM_USE_MALLOC); sem memória, o delay
// fica mudo e o resto toca.
class Delay {
 public:
  Delay() = default;
  ~Delay();
  Delay(const Delay&) = delete;
  Delay& operator=(const Delay&) = delete;

  bool alloc();
  void clear();  // apaga a linha e pula para o tempo alvo, sem crossfade
  void set_time(int samples);
  void set(int fb, int tone);  // retorno 0..90%, cor 0..100%
  // Soma ret × os ecos em L e R. inL e inR são o envio (nullptr: nada entra); ret0 e ret1 são o
  // retorno no começo e no fim do bloco.
  void process(const float* inL, const float* inR, float* L, float* R, int n, float ret0, float ret1);

  const float* memory() const { return buf_; }
  int time() const { return target_; }   // tempo pedido, em amostras
  int current() const { return t_; }     // tempo que está soando (o do fim do crossfade, se houver)
  bool idle() const { return sleeping_; }
  float peak() const { return peak_; }   // pico dos ecos no último bloco
  int subnormals() const;

 private:
  float* buf_ = nullptr;  // [0, kDelayLen): esquerda; [kDelayLen, 2 × kDelayLen): direita
  int w_ = 0;
  int t_ = 18000, to_ = 18000, target_ = 18000, fade_ = 0;  // fade_: amostras já andadas do crossfade
  bool fading_ = false, sleeping_ = true;
  int quiet_ = 0;  // amostras seguidas sem nada audível entrando nem saindo
  float fb_ = 0.4f, lpa_ = 1, hpa_ = 0;
  float lp_[2] = {0, 0}, hp_[2] = {0, 0};
  float peak_ = 0;
};

}  // namespace openchord
