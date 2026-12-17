#include "usb_desc.h"

namespace openchord {
namespace usb {

const char* const kStrings[kNumStrings] = {
    "\x09\x04",  // inglês (EUA), 0x0409: o padrão que todo sistema aceita
    "OpenChord",
    "OpenChord",
    nullptr,  // número de série: o MAC do eFuse (esp_tinyusb)
    "OpenChord serial",
    "OpenChord audio",
    "OpenChord MIDI",
};

// Dispositivo composto com IAD: classe 0xEF/0x02/0x01 e USB 2.0 (o IAD é da errata da 2.0). Só
// Full-Speed: o pedido de "device qualifier" recebe STALL (o esp_tinyusb não tem um no OTG FS).
const uint8_t kDeviceDescriptor[18] = {
    18, 0x01,                                    // bLength, DEVICE
    0x00, 0x02,                                  // bcdUSB 2.00
    0xEF, 0x02, 0x01,                            // Misc / Common / IAD
    64,                                          // bMaxPacketSize0
    kVid & 0xFF, kVid >> 8,                      //
    kPid & 0xFF, kPid >> 8,                      //
    kBcdDevice & 0xFF, kBcdDevice >> 8,          //
    kStrManufacturer, kStrProduct, kStrSerial,   //
    1,                                           // bNumConfigurations
};

namespace {

// Escreve em sequência, sem passar do fim; ok() diz se tudo coube.
struct Writer {
  uint8_t* p;
  int n = 0, max;
  Writer(uint8_t* out, int m) : p(out), max(m) {}
  void u8(uint8_t v) {
    if (n < max) p[n] = v;
    n++;
  }
  void u16(uint16_t v) { u8(v & 0xFF); u8(v >> 8); }
  void u32(uint32_t v) { u16(v & 0xFFFF); u16(v >> 16); }
  bool ok() const { return n <= max; }
};

enum : uint8_t {
  kDescConfig = 0x02, kDescInterface = 0x04, kDescEndpoint = 0x05, kDescIad = 0x0B,
  kDescCsInterface = 0x24, kDescCsEndpoint = 0x25,
};
enum : uint8_t { kXferIso = 0x01, kXferBulk = 0x02, kXferInterrupt = 0x03 };
enum : uint8_t { kClassAudio = 0x01, kClassCdc = 0x02, kClassCdcData = 0x0A };
enum : uint8_t { kAudioSubControl = 0x01, kAudioSubStreaming = 0x02, kAudioSubMidi = 0x03 };
constexpr uint8_t kUac2Protocol = 0x20;

void iad(Writer& w, uint8_t first, uint8_t count, uint8_t cls, uint8_t sub, uint8_t proto, uint8_t str) {
  w.u8(8); w.u8(kDescIad); w.u8(first); w.u8(count); w.u8(cls); w.u8(sub); w.u8(proto); w.u8(str);
}

void interface(Writer& w, uint8_t num, uint8_t alt, uint8_t eps, uint8_t cls, uint8_t sub, uint8_t proto,
               uint8_t str) {
  w.u8(9); w.u8(kDescInterface); w.u8(num); w.u8(alt); w.u8(eps); w.u8(cls); w.u8(sub); w.u8(proto); w.u8(str);
}

void endpoint(Writer& w, uint8_t addr, uint8_t attr, uint16_t size, uint8_t interval) {
  w.u8(7); w.u8(kDescEndpoint); w.u8(addr); w.u8(attr); w.u16(size); w.u8(interval);
}

// CDC-ACM, como o TUD_CDC_DESCRIPTOR do TinyUSB: comunicação (com a notificação) + dados.
void cdc(Writer& w) {
  iad(w, kItfCdcComm, 2, kClassCdc, 0x02, 0x00, 0);
  interface(w, kItfCdcComm, 0, 1, kClassCdc, 0x02 /* ACM */, 0x00, kStrCdc);
  w.u8(5); w.u8(kDescCsInterface); w.u8(0x00); w.u16(0x0120);               // header, CDC 1.20
  w.u8(5); w.u8(kDescCsInterface); w.u8(0x01); w.u8(0); w.u8(kItfCdcData);   // call management
  w.u8(4); w.u8(kDescCsInterface); w.u8(0x02); w.u8(0x06);                   // ACM: line coding, break
  w.u8(5); w.u8(kDescCsInterface); w.u8(0x06); w.u8(kItfCdcComm); w.u8(kItfCdcData);  // union
  endpoint(w, kEpCdcNotif, kXferInterrupt, kCdcNotifSize, 16);
  interface(w, kItfCdcData, 0, 2, kClassCdcData, 0x00, 0x00, 0);
  endpoint(w, kEpCdcOut, kXferBulk, kBulkSize, 0);
  endpoint(w, kEpCdcIn, kXferBulk, kBulkSize, 0);
}

// UAC2, só a direção aparelho → computador: relógio interno fixo de 48 kHz → Input Terminal
// "sintetizador" (2 canais, L e R) → Output Terminal USB streaming → AS alt 1 com o endpoint.
void audio(Writer& w) {
  iad(w, kItfAudioControl, 2, kClassAudio, 0x00, kUac2Protocol, kStrAudio);
  interface(w, kItfAudioControl, 0, 0, kClassAudio, kAudioSubControl, kUac2Protocol, kStrAudio);
  // AC header: bcdADC 2.00, categoria "instrumento musical" (0x09), tamanho das partes de classe.
  w.u8(9); w.u8(kDescCsInterface); w.u8(0x01); w.u16(0x0200); w.u8(0x09); w.u16(kLenAudioCsAc); w.u8(0x00);
  // Clock Source: interno fixo (0b01), sem SOF; frequência e validade só leitura (0b0101).
  w.u8(8); w.u8(kDescCsInterface); w.u8(0x0A); w.u8(kAudioIdClock); w.u8(0x01); w.u8(0x05); w.u8(0); w.u8(0);
  // Input Terminal: sintetizador (0x0713), 2 canais FL+FR.
  w.u8(17); w.u8(kDescCsInterface); w.u8(0x02); w.u8(kAudioIdInput); w.u16(0x0713); w.u8(0);
  w.u8(kAudioIdClock); w.u8(kAudioChannels); w.u32(0x00000003); w.u8(0); w.u16(0x0000); w.u8(0);
  // Output Terminal: USB streaming (0x0101), lê do Input Terminal.
  w.u8(12); w.u8(kDescCsInterface); w.u8(0x03); w.u8(kAudioIdOutput); w.u16(0x0101); w.u8(0);
  w.u8(kAudioIdInput); w.u8(kAudioIdClock); w.u16(0x0000); w.u8(0);
  // AS: alt 0 sem banda; alt 1 com o endpoint.
  interface(w, kItfAudioStream, 0, 0, kClassAudio, kAudioSubStreaming, kUac2Protocol, 0);
  interface(w, kItfAudioStream, 1, 1, kClassAudio, kAudioSubStreaming, kUac2Protocol, 0);
  // AS general: liga ao Output Terminal, formato tipo I, PCM, 2 canais.
  w.u8(16); w.u8(kDescCsInterface); w.u8(0x01); w.u8(kAudioIdOutput); w.u8(0x00); w.u8(0x01);
  w.u32(0x00000001); w.u8(kAudioChannels); w.u32(0x00000003); w.u8(0);
  // Formato tipo I: 2 bytes por amostra, 16 bits.
  w.u8(6); w.u8(kDescCsInterface); w.u8(0x02); w.u8(0x01); w.u8(kAudioBytes); w.u8(kAudioBytes * 8);
  // Isócrono (0b01), assíncrono (0b01 << 2), dados; a cada 1 ms.
  endpoint(w, kEpAudioIn, (uint8_t)(kXferIso | (0x01 << 2)), kAudioEpSize, 1);
  // Endpoint de classe: sem controles, sem lock delay.
  w.u8(8); w.u8(kDescCsEndpoint); w.u8(0x01); w.u8(0x00); w.u8(0x00); w.u8(0x00); w.u16(0x0000);
}

// MIDI 1.0 com um cabo, como o TUD_MIDI_DESCRIPTOR do TinyUSB, mais o IAD (a AudioControl da MIDI é a
// da UAC1: sem ela agrupada, o Windows podia juntar a MIDI ao áudio UAC2).
void midi(Writer& w) {
  iad(w, kItfMidiControl, 2, kClassAudio, kAudioSubControl, 0x00, kStrMidi);
  interface(w, kItfMidiControl, 0, 0, kClassAudio, kAudioSubControl, 0x00, kStrMidi);
  w.u8(9); w.u8(kDescCsInterface); w.u8(0x01); w.u16(0x0100); w.u16(0x0009); w.u8(1); w.u8(kItfMidiStream);
  interface(w, kItfMidiStream, 0, 2, kClassAudio, kAudioSubMidi, 0x00, 0);
  w.u8(7); w.u8(kDescCsInterface); w.u8(0x01); w.u16(0x0100); w.u16(kLenMidiCsMs);
  w.u8(6); w.u8(kDescCsInterface); w.u8(0x02); w.u8(0x01); w.u8(kJackInEmbedded); w.u8(0);
  w.u8(6); w.u8(kDescCsInterface); w.u8(0x02); w.u8(0x02); w.u8(kJackInExternal); w.u8(0);
  w.u8(9); w.u8(kDescCsInterface); w.u8(0x03); w.u8(0x01); w.u8(kJackOutEmbedded); w.u8(1);
  w.u8(kJackInExternal); w.u8(1); w.u8(0);
  w.u8(9); w.u8(kDescCsInterface); w.u8(0x03); w.u8(0x02); w.u8(kJackOutExternal); w.u8(1);
  w.u8(kJackInEmbedded); w.u8(1); w.u8(0);
  // Endpoints da MIDI 1.0 têm 9 bytes (bRefresh, bSynchAddress).
  w.u8(9); w.u8(kDescEndpoint); w.u8(kEpMidiOut); w.u8(kXferBulk); w.u16(kBulkSize); w.u8(0); w.u8(0); w.u8(0);
  w.u8(5); w.u8(kDescCsEndpoint); w.u8(0x01); w.u8(1); w.u8(kJackInEmbedded);
  w.u8(9); w.u8(kDescEndpoint); w.u8(kEpMidiIn); w.u8(kXferBulk); w.u16(kBulkSize); w.u8(0); w.u8(0); w.u8(0);
  w.u8(5); w.u8(kDescCsEndpoint); w.u8(0x01); w.u8(1); w.u8(kJackOutEmbedded);
}

}  // namespace

int build_config(uint8_t* out, int max) {
  Writer w(out, max);
  // Alimentado pela USB (o VBUS da HW-189 carrega a bateria pelo MH-CD42): 500 mA.
  w.u8(9); w.u8(kDescConfig); w.u16(kLenTotal); w.u8(kNumInterfaces); w.u8(1); w.u8(0); w.u8(0x80); w.u8(250);
  cdc(w);
  audio(w);
  midi(w);
  return w.ok() && w.n == kLenTotal ? w.n : 0;
}

// Como o dfifo_alloc do dcd_dwc2: com DMA, 2 palavras por endpoint para os endereços; RX compartilhada
// de 13 + 1 + 2·(maior OUT/4 + 1) + 2·endpoints; cada IN, o pacote máximo arredondado para palavras.
int usb_fifo_words() {
  auto words = [](int bytes) { return (bytes + 3) / 4; };
  int dma = 2 * kOtgFsEndpoints;
  int rx = 13 + 1 + 2 * (kBulkSize / 4 + 1) + 2 * kOtgFsEndpoints;
  int tx = words(64) + words(kCdcNotifSize) + words(kBulkSize) + words(kAudioEpSize) + words(kBulkSize);
  return dma + rx + tx;
}

int audio_clock_get(uint8_t entity, uint8_t selector, uint8_t request, uint8_t* out, int max) {
  if (entity != kAudioIdClock) return -1;
  Writer w(out, max);
  if (selector == kUacCsSamFreq && request == kUacReqCur) {
    w.u32(kAudioRate);
  } else if (selector == kUacCsSamFreq && request == kUacReqRange) {
    w.u16(1);  // uma faixa: 48000..48000, passo 0
    w.u32(kAudioRate); w.u32(kAudioRate); w.u32(0);
  } else if (selector == kUacCsClockValid && request == kUacReqCur) {
    w.u8(1);
  } else {
    return -1;
  }
  return w.ok() ? w.n : -1;
}

bool audio_clock_set(uint8_t entity, uint8_t selector, const uint8_t* data, int len) {
  if (entity != kAudioIdClock || selector != kUacCsSamFreq || len < 4) return false;
  uint32_t hz = (uint32_t)data[0] | (uint32_t)data[1] << 8 | (uint32_t)data[2] << 16 | (uint32_t)data[3] << 24;
  return hz == kAudioRate;
}

}  // namespace usb
}  // namespace openchord
