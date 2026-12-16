// Saída MIDI: monta as mensagens e guarda os bytes numa fila para a UART (placa) ou o Web MIDI
// (simulador). Um produtor e um consumidor na mesma tarefa de controle.
#pragma once
#include <stdint.h>

namespace openchord {

class MidiOut {
 public:
  void note_on(uint8_t ch, uint8_t note, uint8_t vel) { msg3(0x90 | (ch & 15), note & 127, vel & 127); }
  void note_off(uint8_t ch, uint8_t note) { msg3(0x80 | (ch & 15), note & 127, 0); }
  void control(uint8_t ch, uint8_t cc, uint8_t v) { msg3(0xB0 | (ch & 15), cc & 127, v & 127); }
  void pitch_bend(uint8_t ch, int value) {  // -8192..8191
    int v = value + 8192;
    v = v < 0 ? 0 : (v > 16383 ? 16383 : v);
    msg3(0xE0 | (ch & 15), (uint8_t)(v & 127), (uint8_t)(v >> 7));
  }

  // Tira até max bytes da fila. Devolve quantos.
  int pop(uint8_t* out, int max) {
    int n = 0;
    while (n < max && tail_ != head_) {
      out[n++] = buf_[tail_];
      tail_ = (uint16_t)((tail_ + 1) % kSize);
    }
    return n;
  }
  uint32_t sent_messages() const { return count_; }
  void clear() { head_ = tail_ = 0; }

 private:
  static constexpr int kSize = 512;
  void put(uint8_t b) {
    uint16_t next = (uint16_t)((head_ + 1) % kSize);
    if (next == tail_) return;  // cheia: descarta (o consumidor drena a cada 1 ms)
    buf_[head_] = b;
    head_ = next;
  }
  void msg3(uint8_t s, uint8_t a, uint8_t b) { put(s); put(a); put(b); count_++; }

  uint8_t buf_[kSize];
  uint16_t head_ = 0, tail_ = 0;
  uint32_t count_ = 0;
};

}  // namespace openchord
