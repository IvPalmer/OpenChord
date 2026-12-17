// USB composta no OTG Full-Speed (GPIO26 D−, GPIO27 D+; issue #7): serial CDC (logs e atualização),
// áudio UAC2 (48 kHz estéreo para o computador) e USB-MIDI. As peças que não dependem do ESP-IDF
// (descritores, pacotes de áudio, protocolo de atualização) estão em firmware/usb e têm testes no host.
//
// Tarefas, todas no núcleo 0 (o áudio fica sozinho no 1):
//   tinyusb    configMAX_PRIORITIES - 4, abaixo da de controle (-3): o tud_task (pedidos de controle,
//              CDC, MIDI). A interrupção da USB também cai no núcleo 0 e enche cada pacote isócrono.
//   usb        prioridade 3: lê a CDC (o protocolo de atualização, que grava na flash), manda os logs e
//              descarta o MIDI que chega do computador.
#pragma once
#include <stdint.h>

#include "midi.h"

// Liga a pilha. Chamar antes de criar as tarefas de áudio e de controle.
void usb_init();
// Montada pelo computador e não suspensa (EspHal::usb_host_connected).
bool usb_host_connected();
// A saída MIDI pela USB, ao lado da UART (midi_fanout na tarefa de controle).
openchord::MidiSink& usb_midi_sink();
// Da tarefa de áudio, depois de cada bloco: só copia quando o computador abriu o stream.
void usb_audio_push(const float* L, const float* R, int n);
