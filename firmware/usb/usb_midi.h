// USB-MIDI 1.0: cada mensagem vira um pacote de 4 bytes (cabo << 4 | CIN, e até 3 bytes da mensagem,
// com zeros no resto). A fila do núcleo só tem mensagens inteiras de canal (2 ou 3 bytes) e de tempo
// real (1 byte), então não há SysEx nem running status para tratar.
#pragma once
#include <stdint.h>

#include "midi.h"

namespace openchord {
namespace usb {

// CIN (Code Index Number) pelo byte de status: o nibble alto nas de canal (0x8..0xE), 0xF no byte
// único de tempo real. Devolve 0 para o que não é status (não acontece com a fila do núcleo).
inline uint8_t midi_cin(uint8_t status) {
  if (status >= 0xF8) return 0x0F;
  if (status >= 0x80 && status < 0xF0) return status >> 4;
  return 0;
}

// Empacota bytes (mensagens inteiras) em pacotes de 4 bytes no cabo 0. Devolve quantos pacotes cabem
// em out (max pacotes); uma mensagem que não cabe fica de fora inteira.
inline int midi_pack(const uint8_t* bytes, int n, uint8_t (*out)[4], int max) {
  int k = 0;
  for (int i = 0; i < n && k < max;) {
    uint8_t s = bytes[i];
    int len = midi_msg_len(s);
    uint8_t cin = midi_cin(s);
    if (!cin || i + len > n) break;  // lixo ou mensagem cortada: para (a fila não manda isso)
    out[k][0] = cin;
    out[k][1] = s;
    out[k][2] = len > 1 ? bytes[i + 1] : 0;
    out[k][3] = len > 2 ? bytes[i + 2] : 0;
    k++;
    i += len;
  }
  return k;
}

}  // namespace usb
}  // namespace openchord
