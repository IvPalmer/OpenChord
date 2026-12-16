// Looper (issue #8): 4 trilhas estéreo do mesmo comprimento, com mixer. Grava a saída da síntese
// depois dos inserts e do delay e antes do reverb, e soma as trilhas no mesmo ponto: o que se grava
// não inclui as trilhas, e elas não voltam ao delay. Roda no áudio, dentro da Synth: a lógica manda
// os comandos pela fila (kCmdLoop) e lê o estado publicado. O desenho está em
// docs/plans/2026-12-16-firmware.md, "Looper".
//
// Memória: uma alocação só, no init (como a linha do delay; na placa vai para a PSRAM): 4 trilhas e
// um buffer de desfazer, em int16 estéreo com ±2,0 no fundo de escala. Nada é zerado na alocação: um
// mapa de pedaços de 1024 quadros diz o que cada trilha já gravou; um pedaço fora do mapa lê silêncio
// e é zerado na primeira escrita.
#pragma once
#include <stdint.h>

#include <atomic>

namespace openchord {

constexpr int kLoopTracks = 4;
constexpr int kLoopChunk = 1024;  // quadros por pedaço do mapa
constexpr int kLoopSecondsMin = 6, kLoopSecondsMax = 30;  // 6 s: um compasso a 40 BPM
constexpr int kLoopMaxChunks = (kLoopSecondsMax * 48000 + kLoopChunk - 1) / kLoopChunk;
constexpr int kLoopMapWords = (kLoopMaxChunks + 31) / 32;
constexpr int kLoopPanMax = 50;  // pan de E50 a D50
constexpr int kLoopBlock = 64;   // maior bloco de process (o kMaxBlock da Synth)

// Quadros de n compassos de 4/4 no bpm, arredondados: n × 11 520 000 / bpm (96 000 a 120 BPM).
uint32_t loop_bar_frames(int bars, int bpm);
// Compassos inteiros mais perto de frames, no mínimo 1.
int loop_bars_near(uint32_t frames, int bpm);
// Compassos inteiros que cabem em frames.
int loop_bars_fit(uint32_t frames, int bpm);

// Estados do transporte. A ESPERA (armado, esperando a primeira nota) só existe na lógica.
enum LoopState : uint8_t { kLoopEmpty, kLoopArmed, kLoopRec, kLoopPlay, kLoopDub, kLoopStopped };

// Comandos (SynthCmd: note = LoopOp, layer = trilha, value = argumento).
enum LoopOp : uint8_t {
  kLoopOpRec,       // primeira gravação, na trilha, do quadro 0; value = compassos (0: livre)
  kLoopOpClose,     // fecha a primeira gravação no compasso mais perto; value = 1: e para
  kLoopOpDub,       // soma na trilha, a partir de onde toca, até o kLoopOpPunchOut
  kLoopOpPunchOut,  // para de somar e continua tocando
  kLoopOpPlay,      // toca do começo (do PARADO)
  kLoopOpStop,      // para, com 5 ms de saída; o play seguinte começa do quadro 0
  kLoopOpClear,     // apaga a trilha (e tira o mudo dela)
  kLoopOpClearAll,  // apaga o loop inteiro (e tira todos os mudos)
  kLoopOpUndo,      // desfaz a última gravação (um nível)
  kLoopOpLevel,     // value 0..100 (100: como foi gravado)
  kLoopOpMute,      // value 0 ou 1
  kLoopOpPan,       // value -50..50 (balanço, só no fone)
  kLoopOpMaster,    // value 0..100, todas as trilhas
};

class Looper {
 public:
  Looper() = default;
  ~Looper();
  Looper(const Looper&) = delete;
  Looper& operator=(const Looper&) = delete;

  // Aloca uma vez: 4 trilhas e o desfazer, seconds cada (6 a 30; 0 desliga). false: sem memória, e o
  // looper fica desligado.
  bool alloc(int seconds);
  void reset();  // apaga o loop e volta o mixer ao padrão
  bool ok() const { return mem_ != nullptr; }
  const void* memory() const { return mem_; }
  uint32_t capacity() const { return cap_; }  // quadros por trilha
  void set_bpm(int bpm) { bpm_ = bpm; }
  void command(uint8_t op, uint8_t track, int value);
  // Grava L e R (o que a síntese fez) na trilha que grava, depois soma as trilhas em L e R. stereo:
  // no fone, onde o pan vale; no alto-falante o pan é ignorado (a soma mono vem depois).
  void process(float* L, float* R, int n, bool stereo);

  // Estado publicado pelo áudio, lido pela lógica (outra thread). length: quadros do loop (na
  // primeira gravação, onde ela vai fechar; 0 aberta). played: quadros desde o começo do loop (a
  // primeira nota ou o play), contando as voltas; a posição é played % length. applied: comandos
  // aplicados, para a lógica saber se o estado já inclui o último que mandou. limits: quantas vezes
  // a primeira gravação fechou no fim da memória.
  uint8_t state() const { return pub_state_.load(std::memory_order_relaxed); }
  uint8_t rec_track() const { return pub_rec_.load(std::memory_order_relaxed); }
  uint8_t content() const { return pub_content_.load(std::memory_order_relaxed); }
  bool can_undo() const { return pub_undo_.load(std::memory_order_relaxed); }
  uint32_t length() const { return pub_len_.load(std::memory_order_relaxed); }
  uint32_t played() const { return pub_played_.load(std::memory_order_relaxed); }
  uint32_t applied() const { return pub_applied_.load(std::memory_order_acquire); }
  uint32_t limits() const { return pub_limits_.load(std::memory_order_relaxed); }
  float limiter() const { return pub_lim_.load(std::memory_order_relaxed); }  // ganho, 1 = sem redução
  // Testes (mesma thread do áudio): uma amostra da trilha, como float.
  float sample(int track, uint32_t frame, int ch) const;

 private:
  int16_t* track_ptr(int t) const { return mem_ + (uint32_t)t * cap_ * 2; }
  int16_t* undo_ptr() const { return mem_ + (uint32_t)kLoopTracks * cap_ * 2; }
  uint32_t chunk_frames(uint32_t c) const;
  void begin_take(int t, bool first);
  void touch(int t, uint32_t c);
  void write(int t, uint32_t pos, const float* L, const float* R, uint32_t m);
  void close(uint32_t len, bool stop);
  void close_near(bool stop);
  void clear_all();
  void clear_track(int t);
  void undo();
  void step_fold();
  void step_restore();
  void mix_targets(bool stereo, float (*gt)[2]) const;
  void publish();

  int16_t* mem_ = nullptr;
  uint32_t cap_ = 0, chunks_ = 0;
  int bpm_ = 120;
  uint8_t state_ = kLoopEmpty;  // kLoopEmpty, kLoopRec, kLoopPlay, kLoopDub ou kLoopStopped
  uint8_t rec_ = 0;             // trilha da gravação
  uint32_t len_ = 0;            // comprimento do loop; 0 na primeira gravação ainda aberta
  uint32_t target_ = 0;         // primeira gravação: fecha aqui (0: aberta)
  uint32_t pos_ = 0, played_ = 0;
  uint32_t valid_[kLoopTracks][kLoopMapWords] = {};
  uint8_t content_ = 0;
  // Desfazer: a trilha da última gravação (-1: nada), os pedaços que ela escreveu e o mapa de antes.
  int8_t undo_track_ = -1;
  bool undo_first_ = false;     // a última gravação foi a primeira do loop: desfazer esvazia
  bool take_wait_ = false;      // uma sobreposição esperando a cópia do desfazer acabar
  uint32_t touched_[kLoopMapWords] = {}, saved_[kLoopMapWords] = {};
  int8_t restore_track_ = -1;   // copiando de volta do buffer de desfazer (-1: nada)
  uint32_t restore_[kLoopMapWords] = {};
  uint32_t restore_word_ = 0;
  // O que passou da barra ao fechar para baixo, somado aos poucos no começo do loop.
  uint32_t fold_n_ = 0, fold_i_ = 0;
  uint8_t fold_track_ = 0;
  // Mixer.
  float level_[kLoopTracks] = {1, 1, 1, 1}, pan_[kLoopTracks] = {};
  bool mute_[kLoopTracks] = {};
  float master_ = 1.f;
  float g_[kLoopTracks][2] = {};  // ganhos de agora (andam em rampa até o alvo)
  float out_ = 0.f;               // saída: 1 tocando; desce em 5 ms ao parar
  float lim_ = 1.f;               // ganho do limitador
  uint32_t applied_ = 0, limits_ = 0;
  float mix_[2][kLoopBlock];
  std::atomic<uint8_t> pub_state_{kLoopEmpty}, pub_rec_{0}, pub_content_{0};
  std::atomic<bool> pub_undo_{false};
  std::atomic<uint32_t> pub_len_{0}, pub_played_{0}, pub_applied_{0}, pub_limits_{0};
  std::atomic<float> pub_lim_{1.f};
};

}  // namespace openchord
