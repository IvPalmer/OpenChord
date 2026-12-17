// Áudio pela USB (UAC2, aparelho → computador): o anel entre os dois relógios e o tamanho de cada
// pacote.
//
// Dois relógios: a tarefa de áudio produz no ritmo do I2S (o cristal da placa, em rajadas de 48 ou 96
// quadros quando a DMA libera um descritor) e a USB consome a cada SOF (1 ms do relógio do
// computador). Eles diferem em algumas dezenas de ppm. O endpoint é isócrono assíncrono: o aparelho
// decide quantos quadros vão em cada pacote, 48 no nominal, 47 ou 49 para segurar o anel perto do alvo
// (Frmt20, 2.3.1.1: com 48 kHz em Full-Speed os pacotes variam de 47 a 49). Nada de reamostrar.
//
// Quem chama UacPacer::next é a interrupção da USB (tud_audio_tx_done_isr): só inteiros aqui (no
// RISC-V do P4 a FPU não pode ser usada numa ISR).
#pragma once
#include <stdint.h>

#include <atomic>

namespace openchord {
namespace usb {

// Anel de quadros estéreo de 16 bits, um produtor (tarefa de áudio) e um consumidor (ISR da USB), sem
// trava. Índices contam quadros e dão a volta em 2^32; a ocupação é head - tail.
class UacRing {
 public:
  static constexpr int kFrames = 1024;  // ~21 ms

  // Produtor. Devolve quantos quadros entraram (cheio: o resto é descartado e contado).
  int push(const int16_t* lr, int frames) {
    uint32_t h = head_.load(std::memory_order_relaxed);
    uint32_t t = tail_.load(std::memory_order_acquire);
    int room = kFrames - (int)(h - t);
    int n = frames < room ? frames : room;
    for (int i = 0; i < n; i++) {
      uint32_t k = (h + (uint32_t)i) % kFrames;
      buf_[2 * k] = lr[2 * i];
      buf_[2 * k + 1] = lr[2 * i + 1];
    }
    head_.store(h + (uint32_t)n, std::memory_order_release);
    if (n < frames) overruns_.fetch_add(1, std::memory_order_relaxed);
    return n;
  }
  // Consumidor. Devolve quantos quadros saíram.
  int pop(int16_t* lr, int frames) {
    uint32_t t = tail_.load(std::memory_order_relaxed);
    uint32_t h = head_.load(std::memory_order_acquire);
    int have = (int)(h - t);
    int n = frames < have ? frames : have;
    for (int i = 0; i < n; i++) {
      uint32_t k = (t + (uint32_t)i) % kFrames;
      lr[2 * i] = buf_[2 * k];
      lr[2 * i + 1] = buf_[2 * k + 1];
    }
    tail_.store(t + (uint32_t)n, std::memory_order_release);
    return n;
  }
  // Consumidor: joga fora o que está no anel (o computador abriu ou fechou o stream).
  void drain() { tail_.store(head_.load(std::memory_order_acquire), std::memory_order_release); }
  int fill() const {
    return (int)(head_.load(std::memory_order_acquire) - tail_.load(std::memory_order_acquire));
  }
  uint32_t overruns() const { return overruns_.load(std::memory_order_relaxed); }

 private:
  int16_t buf_[2 * kFrames] = {};
  std::atomic<uint32_t> head_{0}, tail_{0}, overruns_{0};
};

struct UacPacket {
  int frames;     // quadros no pacote: 47, 48 ou 49
  int from_ring;  // quantos saem do anel; o resto é silêncio (enchendo ou faltando)
};

// Tamanho de cada pacote. Começa mandando silêncio até o anel chegar ao alvo; depois compara a ocupação
// média (filtro de 1/16 por pacote, em 1/16 de quadro, para as rajadas da DMA não mexerem no tamanho)
// com o alvo: acima da faixa morta vai 49, abaixo vai 47, dentro, 48. Se o anel secar, volta a encher.
class UacPacer {
 public:
  static constexpr int kNominal = 48;
  static constexpr int kTarget = 192;  // 4 ms no anel
  static constexpr int kDeadband = 8;  // quadros

  void reset() {
    primed_ = false;
    avg16_ = 0;
  }
  UacPacket next(int fill) {
    if (!primed_) {
      if (fill < kTarget) return {kNominal, 0};
      primed_ = true;
      avg16_ = fill * 16;
    }
    avg16_ += fill - avg16_ / 16;  // média exponencial, em 1/16 de quadro
    int err = avg16_ / 16 - kTarget;
    int frames = kNominal + (err > kDeadband ? 1 : err < -kDeadband ? -1 : 0);
    int take = fill < frames ? fill : frames;
    if (take < frames) underruns_++;
    if (take == 0) {  // secou: silêncio no tamanho nominal até encher de novo
      primed_ = false;
      return {kNominal, 0};
    }
    return {frames, take};
  }
  bool primed() const { return primed_; }
  uint32_t underruns() const { return underruns_; }

 private:
  bool primed_ = false;
  int avg16_ = 0;
  uint32_t underruns_ = 0;
};

}  // namespace usb
}  // namespace openchord
