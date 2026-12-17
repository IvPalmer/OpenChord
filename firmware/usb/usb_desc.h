// Descritores da USB composta (issue #7): CDC-ACM (logs e atualização), áudio UAC2 (o som para o
// computador) e MIDI 1.0, no USB OTG Full-Speed do ESP32-P4 (GPIO26/27). Não há exemplo oficial dessa
// combinação, então os bytes são montados aqui, em C++ comum, para os testes no host conferirem
// tamanhos, numeração e agrupamento; a placa entrega o resultado ao TinyUSB.
//
// Mapa (Full-Speed, 12 Mbit/s):
//   itf 0  CDC comunicação  EP 0x81 interrupção IN, 8 B   (notificação, exigida pelo ACM)
//   itf 1  CDC dados        EP 0x02 bulk OUT 64 B, EP 0x82 bulk IN 64 B
//   itf 2  UAC2 controle    sem endpoint (relógio 48 kHz fixo → terminal "sintetizador" → USB)
//   itf 3  UAC2 streaming   alt 0 sem endpoint; alt 1: EP 0x83 isócrono IN assíncrono, 196 B
//   itf 4  MIDI controle    (AudioControl da MIDI 1.0, sem endpoint)
//   itf 5  MIDI streaming   EP 0x04 bulk OUT 64 B, EP 0x84 bulk IN 64 B
// Cada função de duas interfaces vem com um IAD. O OTG FS do P4 tem 7 endpoints por direção (0–6) e
// no máximo 5 IN ativos contando o EP0 (dwc2_esp32.h do TinyUSB): aqui são 4 IN além do EP0, todos
// com número abaixo de 5, e 2 OUT. A FIFO de 256 palavras cabe (conta em usb_fifo_words()).
#pragma once
#include <stdint.h>

namespace openchord {
namespace usb {

// Identidade. VID da Espressif com o PID que o esp_tinyusb usa para CDC + MIDI (0x4000 | CDC | MIDI):
// provisório, para o desenvolvimento. Antes de distribuir, pedir um PID próprio (espressif/usb-pids).
constexpr uint16_t kVid = 0x303A;
constexpr uint16_t kPid = 0x4009;
constexpr uint16_t kBcdDevice = 0x0100;

enum Interface : uint8_t {
  kItfCdcComm,
  kItfCdcData,
  kItfAudioControl,
  kItfAudioStream,
  kItfMidiControl,
  kItfMidiStream,
  kNumInterfaces
};

constexpr uint8_t kEpCdcNotif = 0x81;
constexpr uint8_t kEpCdcOut = 0x02, kEpCdcIn = 0x82;
constexpr uint8_t kEpAudioIn = 0x83;
constexpr uint8_t kEpMidiOut = 0x04, kEpMidiIn = 0x84;
constexpr uint16_t kCdcNotifSize = 8, kBulkSize = 64;

// Limites do OTG FS do ESP32-P4.
constexpr int kOtgFsEndpoints = 7;   // EP0–EP6
constexpr int kOtgFsInEndpoints = 5; // IN ativos, contando o EP0
constexpr int kOtgFsFifoWords = 256; // SPRAM das FIFOs, em palavras de 32 bits

// Áudio: a taxa do firmware (48 kHz, audio_out.cpp e o núcleo), estéreo, 16 bits. A cada 1 ms vão 48
// quadros; o endpoint é assíncrono e cabe um a mais (49) para o ajuste da deriva (uac.h).
constexpr uint32_t kAudioRate = 48000;
constexpr int kAudioChannels = 2, kAudioBytes = 2;
constexpr int kAudioFrameBytes = kAudioChannels * kAudioBytes;
constexpr int kAudioNominalFrames = (int)(kAudioRate / 1000);
constexpr int kAudioMaxFrames = kAudioNominalFrames + 1;
constexpr uint16_t kAudioEpSize = kAudioMaxFrames * kAudioFrameBytes;  // 196

// Entidades do UAC2 (únicas dentro da interface de controle).
constexpr uint8_t kAudioIdInput = 1;   // Input Terminal "sintetizador" (0x0713)
constexpr uint8_t kAudioIdOutput = 2;  // Output Terminal USB streaming (0x0101)
constexpr uint8_t kAudioIdClock = 3;   // Clock Source interno, fixo

// Jacks da MIDI 1.0 (mesma numeração dos modelos do TinyUSB).
constexpr uint8_t kJackInEmbedded = 1, kJackInExternal = 2, kJackOutEmbedded = 3, kJackOutExternal = 4;

enum StringIndex : uint8_t {
  kStrLanguage,
  kStrManufacturer,
  kStrProduct,
  kStrSerial,  // vazio aqui: o esp_tinyusb põe o MAC do eFuse
  kStrCdc,
  kStrAudio,
  kStrMidi,
  kNumStrings
};
// Textos ASCII (o esp_tinyusb converte byte a byte para UTF-16). Índice 0: o código do idioma.
extern const char* const kStrings[kNumStrings];

// Tamanhos de cada parte e o total, conferidos pelos testes contra os bytes montados.
constexpr int kLenConfig = 9;
constexpr int kLenCdc = 8 + 9 + 5 + 5 + 4 + 5 + 7 + 9 + 7 + 7;             // 66
constexpr int kLenAudioCsAc = 9 + 8 + 17 + 12;                              // 46
constexpr int kLenAudio = 8 + 9 + kLenAudioCsAc + 9 + 9 + 16 + 6 + 7 + 8;   // 118
constexpr int kLenMidiCsMs = 7 + 6 + 6 + 9 + 9 + (9 + 5) * 2;              // 65
constexpr int kLenMidi = 8 + 9 + 9 + 9 + kLenMidiCsMs;                      // 100
constexpr int kLenTotal = kLenConfig + kLenCdc + kLenAudio + kLenMidi;      // 293

extern const uint8_t kDeviceDescriptor[18];

// Monta o descritor de configuração. Devolve o tamanho (kLenTotal) ou 0 se max não couber.
int build_config(uint8_t* out, int max);

// Palavras da FIFO que o dcd_dwc2 do TinyUSB reserva com esta configuração montada (RX compartilhada,
// uma TX por endpoint IN e as palavras de DMA), para conferir contra kOtgFsFifoWords.
int usb_fifo_words();

// Pedidos de classe do UAC2 ao relógio (GET CUR/RANGE da frequência e CUR da validade). Escreve a
// resposta em out e devolve quantos bytes, ou -1 para recusar (STALL). Só a placa chama; está aqui
// para o teste no host.
int audio_clock_get(uint8_t entity, uint8_t selector, uint8_t request, uint8_t* out, int max);
// SET CUR da frequência: só 48 kHz é aceito (o relógio é fixo).
bool audio_clock_set(uint8_t entity, uint8_t selector, const uint8_t* data, int len);

// Códigos do UAC2 usados acima.
enum : uint8_t { kUacReqCur = 0x01, kUacReqRange = 0x02 };
enum : uint8_t { kUacCsSamFreq = 0x01, kUacCsClockValid = 0x02 };

}  // namespace usb
}  // namespace openchord
