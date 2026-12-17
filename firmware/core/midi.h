// Saída MIDI: monta as mensagens e guarda os bytes numa fila para a UART (placa) ou o Web MIDI
// (simulador). Um produtor e um consumidor na mesma tarefa de controle.
//
// A fila só guarda mensagens inteiras: as de canal têm 3 bytes, as de tempo real (clock, start,
// stop) têm 1. pop() também só devolve mensagens inteiras, então quem lê pode andar pela saída
// com midi_msg_len() sem cortar nenhuma.
#pragma once
#include <stdint.h>

namespace openchord {

enum : uint8_t { kMidiClock = 0xF8, kMidiStart = 0xFA, kMidiStop = 0xFC };

// Tamanho da mensagem pelo byte de status: 1 no tempo real, 2 em program change e aftertouch de
// canal, 3 nas outras de canal.
inline int midi_msg_len(uint8_t status) {
  if (status >= 0xF8) return 1;
  uint8_t t = status & 0xF0;
  return t == 0xC0 || t == 0xD0 ? 2 : 3;
}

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
  // Tempo real, 1 byte: kMidiClock (24 por semínima), kMidiStart, kMidiStop.
  void realtime(uint8_t status) {
    if (free_space() < 1) return;
    put(status);
    count_++;
  }

  // Tira até max bytes da fila, só em mensagens inteiras. Devolve quantos.
  int pop(uint8_t* out, int max) {
    int n = 0;
    while (tail_ != head_) {
      int len = midi_msg_len(buf_[tail_]);
      if (n + len > max) break;
      for (int i = 0; i < len; i++) {
        out[n++] = buf_[tail_];
        tail_ = (uint16_t)((tail_ + 1) % kSize);
      }
    }
    return n;
  }
  uint32_t sent_messages() const { return count_; }
  void clear() { head_ = tail_ = 0; }

 private:
  static constexpr int kSize = 512;
  int free_space() const { return (tail_ - head_ - 1 + kSize) % kSize; }
  void put(uint8_t b) {
    buf_[head_] = b;
    head_ = (uint16_t)((head_ + 1) % kSize);
  }
  // Cheia: descarta a mensagem inteira (o consumidor drena a cada 1 ms).
  void msg3(uint8_t s, uint8_t a, uint8_t b) {
    if (free_space() < 3) return;
    put(s); put(a); put(b);
    count_++;
  }

  uint8_t buf_[kSize];
  uint16_t head_ = 0, tail_ = 0;
  uint32_t count_ = 0;
};

// Uma porta de saída MIDI da placa: o jack TRS (UART) ou a USB-MIDI (issue #7). Recebe só mensagens
// inteiras, as mesmas que a fila entrega.
struct MidiSink {
  virtual void midi_write(const uint8_t* bytes, int n) = 0;

 protected:
  ~MidiSink() = default;
};

// Esvazia a fila de src (quem tem midi_pop, a Device ou um teste) e manda os mesmos bytes, na mesma
// ordem, para cada porta. A lógica do MIDI fica uma só, na Engine; as portas só copiam. Devolve quantos
// bytes saíram da fila.
template <class Source>
int midi_fanout(Source& src, MidiSink* const* sinks, int num_sinks) {
  uint8_t buf[64];
  int total = 0, n;
  while ((n = src.midi_pop(buf, (int)sizeof buf)) > 0) {
    for (int i = 0; i < num_sinks; i++) sinks[i]->midi_write(buf, n);
    total += n;
  }
  return total;
}

}  // namespace openchord
