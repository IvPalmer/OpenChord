// Testes no host da USB composta (issue #7): descritores, MIDI nas duas portas, o tamanho dos pacotes
// de áudio com deriva entre os relógios, o protocolo de atualização e o rollback. O que precisa da
// placa (enumerar no macOS, Windows e Linux, gravar na flash) fica na lista do plano do firmware.
#include <stdio.h>
#include <string.h>

#include <vector>

#include "device.h"
#include "sim_hal.h"
#include "uac.h"
#include "update.h"
#include "usb_desc.h"
#include "usb_midi.h"

using namespace openchord;
using namespace openchord::usb;

static int g_fail = 0, g_checks = 0;
#define CHECK(cond)                                                                       \
  do {                                                                                    \
    g_checks++;                                                                           \
    if (!(cond)) { g_fail++; printf("  FALHOU %s:%d: %s\n", __FILE__, __LINE__, #cond); } \
  } while (0)

static uint16_t rd16(const uint8_t* p) { return (uint16_t)(p[0] | p[1] << 8); }
static uint32_t rd32(const uint8_t* p) { return rd16(p) | (uint32_t)rd16(p + 2) << 16; }

// ------------------------------------------------------------------ descritores
struct Itf { uint8_t num, alt, eps, cls, sub, proto; int at; };
struct Ep { uint8_t addr, attr; uint16_t size; uint8_t interval; int len; };
struct Iad { uint8_t first, count, cls, sub, proto; int at; };

static void test_descriptors() {
  printf("descritores: tamanhos, numeração, IAD e endpoints\n");
  uint8_t cfg[512];
  int total = build_config(cfg, sizeof cfg);
  CHECK(total == kLenTotal && total == 293);
  CHECK(build_config(cfg, kLenTotal - 1) == 0);  // não cabe: não devolve meio descritor
  total = build_config(cfg, sizeof cfg);
  CHECK(cfg[0] == 9 && cfg[1] == 0x02 && rd16(cfg + 2) == total && cfg[4] == kNumInterfaces && cfg[4] == 6);
  CHECK(cfg[5] == 1 && cfg[7] == 0x80 && cfg[8] == 250);

  // Anda pelos descritores: cada bLength fecha exatamente no total.
  std::vector<Itf> itfs;
  std::vector<Ep> eps;
  std::vector<Iad> iads;
  int at = 0, count = 0;
  bool lengths_ok = true;
  while (at < total) {
    int len = cfg[at], type = cfg[at + 1];
    if (len < 2 || at + len > total) { lengths_ok = false; break; }
    if (type == 0x04) {
      CHECK(len == 9);
      itfs.push_back({cfg[at + 2], cfg[at + 3], cfg[at + 4], cfg[at + 5], cfg[at + 6], cfg[at + 7], at});
    } else if (type == 0x05) {
      CHECK(len == 7 || len == 9);
      eps.push_back({cfg[at + 2], cfg[at + 3], rd16(cfg + at + 4), cfg[at + 6], len});
    } else if (type == 0x0B) {
      CHECK(len == 8);
      iads.push_back({cfg[at + 2], cfg[at + 3], cfg[at + 4], cfg[at + 5], cfg[at + 6], at});
    }
    at += len;
    count++;
  }
  CHECK(lengths_ok && at == total && count == 36);

  // Interfaces 0..5, cada uma com alt 0; o streaming de áudio tem também o alt 1 com o endpoint.
  int seen[8] = {};
  for (const Itf& i : itfs) if (i.num < 8) seen[i.num]++;
  for (int n = 0; n < kNumInterfaces; n++) CHECK(seen[n] == (n == kItfAudioStream ? 2 : 1));
  CHECK(itfs.size() == 7);
  int eps_declared = 0;
  for (const Itf& i : itfs) eps_declared += i.eps;
  CHECK(eps_declared == (int)eps.size() && eps.size() == 6);

  // IAD: três funções, cada uma cobrindo as duas interfaces que vêm logo depois, com a classe da função.
  CHECK(iads.size() == 3);
  for (size_t k = 0; k < iads.size(); k++) {
    const Iad& a = iads[k];
    int end = k + 1 < iads.size() ? iads[k + 1].at : total;
    int nums = 0;
    bool inside = true, first = true;
    uint8_t last = 0xFF;
    for (const Itf& i : itfs) {
      if (i.at < a.at || i.at >= end) continue;
      if (first) { CHECK(i.num == a.first); first = false; }
      if (i.num != last) nums++;
      last = i.num;
      inside = inside && i.num >= a.first && i.num < a.first + a.count;
    }
    CHECK(inside && nums == a.count && a.count == 2);
  }
  CHECK(iads[0].first == kItfCdcComm && iads[0].cls == 0x02 && iads[0].sub == 0x02);
  CHECK(iads[1].first == kItfAudioControl && iads[1].cls == 0x01 && iads[1].sub == 0x00 && iads[1].proto == 0x20);
  CHECK(iads[2].first == kItfMidiControl && iads[2].cls == 0x01 && iads[2].sub == 0x01 && iads[2].proto == 0x00);

  // Como o TinyUSB escolhe o driver: a AudioControl da UAC2 (protocolo 0x20) seguida de streaming de
  // áudio (subclasse 2); a da MIDI (protocolo 0) seguida de MIDI streaming (subclasse 3).
  const Itf* ac = nullptr;
  for (const Itf& i : itfs) if (i.num == kItfAudioControl) ac = &i;
  CHECK(ac && ac->cls == 1 && ac->sub == 1 && ac->proto == 0x20 && ac->eps == 0);
  for (const Itf& i : itfs) {
    if (i.num == kItfAudioStream) CHECK(i.cls == 1 && i.sub == 2 && i.proto == 0x20 && i.eps == (i.alt ? 1 : 0));
    if (i.num == kItfMidiControl) CHECK(i.cls == 1 && i.sub == 1 && i.proto == 0 && i.eps == 0);
    if (i.num == kItfMidiStream) CHECK(i.cls == 1 && i.sub == 3 && i.proto == 0 && i.eps == 2);
    if (i.num == kItfCdcComm) CHECK(i.cls == 2 && i.sub == 2 && i.eps == 1);
    if (i.num == kItfCdcData) CHECK(i.cls == 0x0A && i.eps == 2);
  }

  // Endpoints: endereços únicos, números abaixo de 7, no máximo 5 IN com o EP0.
  int in = 1, out = 1;  // o EP0
  bool unique = true, numbers = true;
  for (size_t a = 0; a < eps.size(); a++) {
    for (size_t b = a + 1; b < eps.size(); b++) unique = unique && eps[a].addr != eps[b].addr;
    numbers = numbers && (eps[a].addr & 0x0F) >= 1 && (eps[a].addr & 0x0F) < kOtgFsEndpoints;
    if (eps[a].addr & 0x80) in++; else out++;
  }
  CHECK(unique && numbers && in == 5 && in <= kOtgFsInEndpoints && out == 3);
  for (const Ep& e : eps) {
    if (e.addr == kEpAudioIn) {
      // Isócrono assíncrono de dados, 1 ms, 49 quadros de 4 bytes.
      CHECK(e.attr == 0x05 && e.size == 196 && e.size == kAudioMaxFrames * kAudioFrameBytes && e.interval == 1 && e.len == 7);
    } else if (e.addr == kEpCdcNotif) {
      CHECK(e.attr == 0x03 && e.size == 8);
    } else {
      CHECK(e.attr == 0x02 && e.size == 64);  // bulk de Full-Speed
      if (e.addr == kEpMidiIn || e.addr == kEpMidiOut) CHECK(e.len == 9);  // MIDI 1.0: 9 bytes
    }
  }
  CHECK(usb_fifo_words() == 175 && usb_fifo_words() <= kOtgFsFifoWords);

  // Partes de classe: o wTotalLength do cabeçalho AC do UAC2 e o do MS da MIDI batem com os bytes.
  int ac_hdr = ac->at + 9;
  CHECK(cfg[ac_hdr + 1] == 0x24 && cfg[ac_hdr + 2] == 0x01 && rd16(cfg + ac_hdr + 3) == 0x0200);
  int ac_len = rd16(cfg + ac_hdr + 6), k = ac_hdr;
  while (k < total && cfg[k + 1] == 0x24) k += cfg[k];
  CHECK(ac_len == kLenAudioCsAc && k - ac_hdr == ac_len);
  // Clock, Input Terminal (sintetizador, 2 canais) e Output Terminal (USB), ligados entre si.
  CHECK(cfg[ac_hdr + 9 + 2] == 0x0A && cfg[ac_hdr + 9 + 3] == kAudioIdClock);
  int it = ac_hdr + 9 + 8;
  CHECK(cfg[it + 2] == 0x02 && rd16(cfg + it + 4) == 0x0713 && cfg[it + 7] == kAudioIdClock && cfg[it + 8] == 2);
  int ot = it + 17;
  CHECK(cfg[ot + 2] == 0x03 && rd16(cfg + ot + 4) == 0x0101 && cfg[ot + 7] == kAudioIdInput && cfg[ot + 8] == kAudioIdClock);
  const Itf* ms = nullptr;
  for (const Itf& i : itfs) if (i.num == kItfMidiStream) ms = &i;
  int ms_hdr = ms->at + 9;
  CHECK(cfg[ms_hdr + 2] == 0x01 && rd16(cfg + ms_hdr + 5) == kLenMidiCsMs && total - ms_hdr == kLenMidiCsMs);
  // O AC da MIDI lista o MS como sua coleção.
  const Itf* mc = nullptr;
  for (const Itf& i : itfs) if (i.num == kItfMidiControl) mc = &i;
  CHECK(cfg[mc->at + 9 + 7] == 1 && cfg[mc->at + 9 + 8] == kItfMidiStream);
  // Tamanhos das três funções.
  CHECK(iads[1].at - iads[0].at == kLenCdc && iads[2].at - iads[1].at == kLenAudio && total - iads[2].at == kLenMidi);

  // Dispositivo: composto com IAD, USB 2.0, EP0 de 64.
  const uint8_t* d = kDeviceDescriptor;
  CHECK(d[0] == 18 && d[1] == 1 && rd16(d + 2) == 0x0200 && d[4] == 0xEF && d[5] == 0x02 && d[6] == 0x01);
  CHECK(d[7] == 64 && rd16(d + 8) == kVid && rd16(d + 10) == kPid && d[17] == 1);
  CHECK(d[14] == kStrManufacturer && d[15] == kStrProduct && d[16] == kStrSerial);
  CHECK(kNumStrings <= 8 && kStrings[kStrSerial] == nullptr && kStrings[0][0] == 0x09 && kStrings[0][1] == 0x04);
  // Strings ASCII (o esp_tinyusb converte byte a byte).
  bool ascii = true;
  for (int s = 1; s < kNumStrings; s++)
    for (const char* c = kStrings[s]; c && *c; c++) ascii = ascii && (unsigned char)*c < 0x80;
  CHECK(ascii);
}

static void test_audio_clock_requests() {
  printf("UAC2: pedidos ao relógio de 48 kHz\n");
  uint8_t r[32];
  CHECK(audio_clock_get(kAudioIdClock, kUacCsSamFreq, kUacReqCur, r, sizeof r) == 4 && rd32(r) == 48000);
  CHECK(audio_clock_get(kAudioIdClock, kUacCsSamFreq, kUacReqRange, r, sizeof r) == 14);
  CHECK(rd16(r) == 1 && rd32(r + 2) == 48000 && rd32(r + 6) == 48000 && rd32(r + 10) == 0);
  CHECK(audio_clock_get(kAudioIdClock, kUacCsClockValid, kUacReqCur, r, sizeof r) == 1 && r[0] == 1);
  CHECK(audio_clock_get(kAudioIdInput, kUacCsSamFreq, kUacReqCur, r, sizeof r) == -1);
  CHECK(audio_clock_get(kAudioIdClock, 0x05, kUacReqCur, r, sizeof r) == -1);
  CHECK(audio_clock_get(kAudioIdClock, kUacCsSamFreq, kUacReqRange, r, 10) == -1);  // não cabe
  const uint8_t f48[4] = {0x80, 0xBB, 0x00, 0x00}, f44[4] = {0x44, 0xAC, 0x00, 0x00};
  CHECK(audio_clock_set(kAudioIdClock, kUacCsSamFreq, f48, 4) && !audio_clock_set(kAudioIdClock, kUacCsSamFreq, f44, 4));
  CHECK(!audio_clock_set(kAudioIdClock, kUacCsSamFreq, f48, 3));
}

// ------------------------------------------------------------------ MIDI
static void test_midi_pack() {
  printf("USB-MIDI: pacotes de 4 bytes\n");
  const uint8_t in[] = {0x90, 60, 100, 0x80, 60, 0, 0xB0, 74, 64, 0xE1, 0x00, 0x40, 0xF8, 0xFA, 0xFC, 0xC2, 5, 0xD0, 9};
  uint8_t p[16][4];
  int n = midi_pack(in, sizeof in, p, 16);
  CHECK(n == 9);
  const uint8_t want[9][4] = {{0x09, 0x90, 60, 100}, {0x08, 0x80, 60, 0}, {0x0B, 0xB0, 74, 64},
                              {0x0E, 0xE1, 0x00, 0x40}, {0x0F, 0xF8, 0, 0}, {0x0F, 0xFA, 0, 0},
                              {0x0F, 0xFC, 0, 0}, {0x0C, 0xC2, 5, 0}, {0x0D, 0xD0, 9, 0}};
  CHECK(memcmp(p, want, sizeof want) == 0);
  CHECK(midi_pack(in, sizeof in, p, 2) == 2);  // cheio: mensagens inteiras
  CHECK(midi_pack(in, 2, p, 16) == 0);         // cortada no meio: nada
}

// As duas portas da placa: a UART guarda os bytes como saem; a USB empacota e guarda os pacotes.
struct ByteSink : MidiSink {
  std::vector<uint8_t> bytes;
  void midi_write(const uint8_t* b, int n) override { bytes.insert(bytes.end(), b, b + n); }
};
struct UsbSink : MidiSink {
  std::vector<uint8_t> packets;  // de 4 em 4
  void midi_write(const uint8_t* b, int n) override {
    uint8_t p[64][4];
    int k = midi_pack(b, n, p, 64);
    packets.insert(packets.end(), &p[0][0], &p[0][0] + 4 * k);
  }
};

static void test_midi_fanout() {
  printf("MIDI: a mesma saída no jack TRS e na USB\n");
  Config cfg;
  config_7_keys(cfg);
  SimHal hal;
  hal.configure(cfg);
  Device& dev = *new Device;
  dev.init(&hal, cfg);
  ByteSink uart;
  UsbSink usbm;
  MidiSink* const sinks[] = {&uart, &usbm};
  auto run = [&](int ms) {
    for (int i = 0; i < ms; i++) {
      hal.tick();
      dev.control_tick();
      midi_fanout(dev, sinks, 2);
    }
  };
  run(20);
  // Clock com start, notas do acorde, bend, CC e o stop: tudo o que o jack manda.
  dev.engine_for_test().set_joy_map(kMapExpr);
  dev.engine_for_test().set_clock_out(true);
  run(1100);
  hal.set_key(0, true);
  run(10);
  hal.set_joystick(1, 0);
  run(20);
  hal.set_joystick(0, 1);
  run(20);
  hal.set_joystick(0, 0);
  run(20);
  hal.set_key(0, false);
  run(20);
  dev.engine_for_test().set_clock_out(false);
  run(20);
  uint8_t rest[8];
  CHECK(dev.midi_pop(rest, sizeof rest) == 0);  // a fila ficou vazia: as portas levaram tudo
  CHECK(uart.bytes.size() > 90 && dev.midi().sent_messages() > 70);

  // Os pacotes da USB, desempacotados, são os mesmos bytes do jack, na mesma ordem.
  std::vector<uint8_t> back;
  int clocks = 0, starts = 0, stops = 0, on = 0, off = 0, bends = 0, ccs = 0;
  for (size_t i = 0; i + 3 < usbm.packets.size(); i += 4) {
    const uint8_t* p = &usbm.packets[i];
    int len = midi_msg_len(p[1]);
    CHECK((p[0] & 0xF0) == 0 && (p[0] & 0x0F) == midi_cin(p[1]));  // cabo 0
    for (int j = 0; j < len; j++) back.push_back(p[1 + j]);
    clocks += p[1] == 0xF8; starts += p[1] == 0xFA; stops += p[1] == 0xFC;
    on += (p[1] & 0xF0) == 0x90; off += (p[1] & 0xF0) == 0x80;
    bends += (p[1] & 0xF0) == 0xE0; ccs += (p[1] & 0xF0) == 0xB0;
  }
  CHECK(back == uart.bytes);
  printf("  %d bytes nas duas portas: clock %d, start %d, stop %d, note on %d, off %d, bend %d, CC %d\n",
         (int)uart.bytes.size(), clocks, starts, stops, on, off, bends, ccs);
  CHECK(clocks > 50 && starts == 1 && stops == 1 && on >= 3 && off >= 3 && bends >= 1 && ccs >= 1);
  delete &dev;
}

// ------------------------------------------------------------------ áudio: deriva entre os relógios
struct DriftResult {
  int min_frames = 99, max_frames = 0, n47 = 0, n48 = 0, n49 = 0;
  int min_fill = 1 << 30, max_fill = 0;
  uint32_t underruns = 0, overruns = 0;
  long long produced = 0, consumed = 0;
  bool samples_in_order = true;
};

// O produtor anda no relógio do I2S (48 kHz · (1 + ppm)), em rajadas de 96 quadros (um descritor de
// DMA de 2 ms); o consumidor pede um pacote a cada 1 ms do computador. Os quadros levam um contador,
// para conferir que nada se perde nem se repete depois de encher.
static DriftResult drift(double ppm, int seconds) {
  static UacRing ring;  // grande para a pilha dos testes, e começa vazio
  ring.drain();
  UacPacer pacer;
  pacer.reset();
  DriftResult r;
  const double frames_per_ms = 48.0 * (1.0 + ppm * 1e-6);
  double owed = 0;
  int16_t lr[2 * 128];
  int16_t next_val = 0, want_val = 0;
  bool started = false;
  for (int ms = 0; ms < seconds * 1000; ms++) {
    owed += frames_per_ms;
    while (owed >= 96) {  // a DMA libera um descritor: a tarefa de áudio faz dois blocos de 48
      for (int i = 0; i < 96; i++) { lr[2 * i] = next_val; lr[2 * i + 1] = (int16_t)~next_val; next_val++; }
      int n = ring.push(lr, 96);
      next_val = (int16_t)(next_val - (96 - n));  // o que não coube não existe
      r.produced += n;
      owed -= 96;
    }
    int fill = ring.fill();
    UacPacket p = pacer.next(fill);
    int got = ring.pop(lr, p.from_ring);
    for (int i = 0; i < got; i++) {
      if (!started) { want_val = lr[0]; started = true; }
      if (lr[2 * i] != want_val || lr[2 * i + 1] != (int16_t)~want_val) r.samples_in_order = false;
      want_val++;
    }
    r.consumed += got;
    if (ms > 2000) {  // depois de encher e assentar
      r.min_frames = p.frames < r.min_frames ? p.frames : r.min_frames;
      r.max_frames = p.frames > r.max_frames ? p.frames : r.max_frames;
      r.n47 += p.frames == 47; r.n48 += p.frames == 48; r.n49 += p.frames == 49;
      r.min_fill = fill < r.min_fill ? fill : r.min_fill;
      r.max_fill = fill > r.max_fill ? fill : r.max_fill;
    }
  }
  r.underruns = pacer.underruns();
  r.overruns = ring.overruns();
  return r;
}

static void test_uac_pacing() {
  printf("UAC2: pacotes de 47, 48 e 49 quadros com deriva entre o I2S e a USB\n");
  // A decisão sozinha: acima do alvo vai 49, abaixo 47, no alvo 48; enchendo, silêncio de 48.
  {
    UacPacer p;
    p.reset();
    UacPacket k = p.next(100);
    CHECK(!p.primed() && k.frames == 48 && k.from_ring == 0);
    k = p.next(UacPacer::kTarget);
    CHECK(p.primed() && k.frames == 48 && k.from_ring == 48);
    for (int i = 0; i < 200; i++) k = p.next(UacPacer::kTarget + 60);
    CHECK(k.frames == 49 && k.from_ring == 49);
    for (int i = 0; i < 200; i++) k = p.next(UacPacer::kTarget - 60);
    CHECK(k.frames == 47 && k.from_ring == 47);
    for (int i = 0; i < 200; i++) k = p.next(UacPacer::kTarget);
    CHECK(k.frames == 48);
    // Um pico de uma rajada (o filtro segura): um pacote com o anel cheio não vira 49 na hora.
    k = p.next(UacPacer::kTarget + 96);
    CHECK(k.frames == 48);
    // O anel secou: o que tem e silêncio, e volta a encher.
    k = p.next(20);
    CHECK(k.from_ring == 20 && p.underruns() == 1);
    k = p.next(0);
    CHECK(k.from_ring == 0 && !p.primed() && k.frames == 48);
  }
  // Relógios: iguais, o I2S 100 ppm mais rápido, 100 ppm mais lento, e o pior aceitável (±1000 ppm:
  // cristal de ±50 ppm na placa, SOF de ±500 ppm do computador).
  const double ppms[] = {0, 100, -100, 1000, -1000};
  for (double ppm : ppms) {
    DriftResult r = drift(ppm, 60);
    bool sizes = r.min_frames >= 47 && r.max_frames <= 49;
    bool bounded = r.min_fill > 0 && r.max_fill < UacRing::kFrames &&
                   r.min_fill > UacPacer::kTarget - 150 && r.max_fill < UacPacer::kTarget + 150;
    bool balanced = r.produced - r.consumed >= 0 && r.produced - r.consumed < UacPacer::kTarget + 150;
    printf("  %+5.0f ppm: pacotes 47/48/49 = %d/%d/%d, anel %d..%d quadros\n", ppm, r.n47, r.n48, r.n49,
           r.min_fill, r.max_fill);
    CHECK(sizes && bounded && balanced);
    CHECK(r.underruns == 0 && r.overruns == 0 && r.samples_in_order);
    if (ppm > 0) CHECK(r.n49 > 0 && r.n47 == 0);
    if (ppm < 0) CHECK(r.n47 > 0 && r.n49 == 0);
    if (ppm == 0) CHECK(r.n47 + r.n49 < 50);
  }
  // Deriva além do que o ajuste dá conta (3%): os pacotes não passam de 49, o anel não estoura (o que
  // não cabe é descartado na entrada e contado) e o que sai continua em ordem.
  DriftResult r = drift(30000, 5);
  CHECK(r.max_frames <= 49 && r.overruns > 0 && r.samples_in_order && r.max_fill <= UacRing::kFrames);
}

// ------------------------------------------------------------------ atualização
static std::string hex(const uint8_t* p, int n) {
  static const char* d = "0123456789abcdef";
  std::string s;
  for (int i = 0; i < n; i++) { s += d[p[i] >> 4]; s += d[p[i] & 15]; }
  return s;
}

static void test_hashes() {
  printf("atualização: CRC-32 e SHA-256 contra os valores de referência\n");
  const uint8_t* abc = (const uint8_t*)"abc";
  CHECK(crc32((const uint8_t*)"123456789", 9) == 0xCBF43926u);  // o "check" do CRC-32/ISO-HDLC
  CHECK(crc32(nullptr, 0) == 0);
  uint8_t h[32];
  Sha256 s;
  s.update(abc, 3);
  s.final(h);
  CHECK(hex(h, 32) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  s.reset();
  s.final(h);
  CHECK(hex(h, 32) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  const char* two = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
  s.reset();
  s.update((const uint8_t*)two, (int)strlen(two));
  s.final(h);
  CHECK(hex(h, 32) == "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");
  // Um milhão de 'a' em pedaços de tamanhos diferentes.
  s.reset();
  std::vector<uint8_t> a(1000, 'a');
  for (int i = 0, n = 0; n < 1000000; i++) {
    int k = 1 + (i * 37) % 997;
    if (n + k > 1000000) k = 1000000 - n;
    s.update(a.data(), k);
    n += k;
  }
  s.final(h);
  CHECK(hex(h, 32) == "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
}

// Quadro de referência: o mesmo hex está no --selftest de firmware/tools/openchord_update.py.
static void test_frames() {
  printf("atualização: quadros, lixo no meio e CRC errado\n");
  uint8_t f[64];
  int n = frame_encode(kFrameHello, 7, nullptr, 0, f, sizeof f);
  CHECK(n == 10 && hex(f, n) == "a55a01070000fcaeb79c");
  CHECK(rd32(f + 6) == crc32(f + 2, 4));
  const uint8_t pl[5] = {1, 2, 3, 4, 5};
  n = frame_encode(kFrameData, 0x42, pl, 5, f, sizeof f);
  CHECK(n == 15 && hex(f, n) == "a55a034205000102030405b5ac2d67");
  CHECK(frame_encode(kFrameData, 0, pl, 5, f, 14) == 0);

  struct Got { std::vector<uint8_t> types, seqs; std::vector<int> lens; } got;
  auto handler = [](void* arg, uint8_t type, uint8_t seq, const uint8_t*, int len) {
    Got* g = (Got*)arg;
    g->types.push_back(type);
    g->seqs.push_back(seq);
    g->lens.push_back(len);
  };
  FrameParser p;
  // Texto de log (com "A5 5A" no meio, em UTF-8), um quadro bom, um com CRC errado, outro bom, em
  // pedaços de 1 a 7 bytes.
  std::vector<uint8_t> stream;
  const char* log = "I (123) openchord: CPU 3,2% \xc2\xa5Z ok\r\n";
  stream.insert(stream.end(), log, log + strlen(log));
  stream.push_back(0xA5); stream.push_back(0x5A); stream.push_back(0xFF); stream.push_back(0xFF);  // tamanho absurdo
  n = frame_encode(kFrameHello, 1, nullptr, 0, f, sizeof f);
  stream.insert(stream.end(), f, f + n);
  n = frame_encode(kFrameData, 2, pl, 5, f, sizeof f);
  f[8] ^= 0x10;  // um bit trocado nos dados
  stream.insert(stream.end(), f, f + n);
  n = frame_encode(kFrameEnd, 3, nullptr, 0, f, sizeof f);
  stream.insert(stream.end(), f, f + n);
  for (size_t i = 0, k = 1; i < stream.size(); i += k, k = k % 7 + 1)
    p.feed(stream.data() + i, (int)(i + k <= stream.size() ? k : stream.size() - i), handler, &got);
  CHECK(got.types.size() == 2 && got.types[0] == kFrameHello && got.types[1] == kFrameEnd);
  CHECK(got.seqs.size() == 2 && got.seqs[0] == 1 && got.seqs[1] == 3 && p.bad_crc() == 1);
  // Um quadro do maior tamanho passa inteiro.
  std::vector<uint8_t> big(kMaxPayload, 0x5A), out(kMaxFrame);
  n = frame_encode(kFrameData, 9, big.data(), kMaxPayload, out.data(), kMaxFrame);
  got = Got();
  p.feed(out.data(), n, handler, &got);
  CHECK(n == kMaxFrame && got.lens.size() == 1 && got.lens[0] == kMaxPayload);
}

// Partição de memória, como a placa a vê: begin/write em sequência/finish, com falhas sob encomenda.
struct MemTarget : UpdateTarget {
  std::vector<uint8_t> slot, committed;
  uint32_t size = 0;
  bool open = false, fail_write_at_byte = false, fail_finish = false, pending = false;
  uint32_t fail_at = 0;
  int begins = 0, aborts = 0, finishes = 0;
  uint32_t slot_size() override { return 1u << 20; }
  bool begin(uint32_t n) override { slot.clear(); size = n; open = true; begins++; return true; }
  bool write(const uint8_t* p, int n) override {
    if (!open) return false;
    if (fail_write_at_byte && slot.size() + n > fail_at) return false;
    slot.insert(slot.end(), p, p + n);
    return true;
  }
  bool finish() override {
    if (!open) return false;
    open = false;
    finishes++;
    if (fail_finish) return false;
    committed = slot;
    return true;
  }
  void abort() override { open = false; aborts++; }
  bool pending_verify() override { return pending; }
  const char* version() override { return "teste-1"; }
};

struct Host : UpdateLink {
  Updater* up = nullptr;
  FrameParser parser;
  struct Reply { uint8_t type, seq, status; uint32_t value; std::vector<uint8_t> payload; };
  std::vector<Reply> replies;
  uint8_t seq = 0;
  uint32_t now = 0;
  void send(const uint8_t* p, int n) override {
    parser.feed(p, n, [](void* arg, uint8_t type, uint8_t sq, const uint8_t* pl, int len) {
      Host* h = (Host*)arg;
      Reply r{type, sq, len ? pl[0] : (uint8_t)0xFF, len >= 5 ? rd32(pl + 1) : 0, std::vector<uint8_t>(pl, pl + len)};
      h->replies.push_back(r);
    }, this);
  }
  Reply cmd(uint8_t type, const uint8_t* pl, int len, bool corrupt = false) {
    std::vector<uint8_t> f(kMaxFrame);
    int n = frame_encode(type, ++seq, pl, len, f.data(), (int)f.size());
    if (corrupt) f[n - 1] ^= 1;
    size_t before = replies.size();
    up->feed(f.data(), n, now);
    if (replies.size() == before) return Reply{0, 0, 0xFE, 0, {}};  // sem resposta
    return replies.back();
  }
  Reply begin(uint32_t size, const uint8_t sha[32]) {
    uint8_t pl[36];
    for (int i = 0; i < 4; i++) pl[i] = (uint8_t)(size >> (8 * i));
    memcpy(pl + 4, sha, 32);
    return cmd(kFrameBegin, pl, 36);
  }
  Reply data(uint32_t off, const uint8_t* p, int n, bool corrupt = false) {
    std::vector<uint8_t> pl(4 + n);
    for (int i = 0; i < 4; i++) pl[i] = (uint8_t)(off >> (8 * i));
    memcpy(pl.data() + 4, p, (size_t)n);
    return cmd(kFrameData, pl.data(), (int)pl.size(), corrupt);
  }
};

static std::vector<uint8_t> image(int n, uint32_t seed) {
  std::vector<uint8_t> v((size_t)n);
  for (int i = 0; i < n; i++) { seed = seed * 1664525u + 1013904223u; v[(size_t)i] = (uint8_t)(seed >> 24); }
  v[0] = 0xE9;  // o primeiro byte de uma imagem do ESP-IDF
  return v;
}
static void sha_of(const std::vector<uint8_t>& v, uint8_t out[32]) {
  Sha256 s;
  s.update(v.data(), (int)v.size());
  s.final(out);
}
// Manda a imagem em blocos; devolve a última resposta de DATA.
static Host::Reply send_all(Host& h, const std::vector<uint8_t>& img, int chunk, uint32_t from = 0, uint32_t upto = 0) {
  Host::Reply r{};
  if (!upto) upto = (uint32_t)img.size();
  for (uint32_t off = from; off < upto; off += (uint32_t)chunk) {
    int n = (int)(upto - off < (uint32_t)chunk ? upto - off : (uint32_t)chunk);
    r = h.data(off, img.data() + off, n);
    if (r.status != kStOk) break;
  }
  return r;
}

static void test_update_protocol() {
  printf("atualização: imagem boa, CRC errado, cortada, tamanho errado, hash errado e flash com erro\n");
  const std::vector<uint8_t> img = image(300000 + 123, 7);
  uint8_t sha[32];
  sha_of(img, sha);
  {
    // Imagem boa, com um quadro corrompido no meio (sem resposta: o host repete) e um bloco repetido
    // (a resposta anterior se perdeu): aceito sem regravar.
    MemTarget t;
    t.pending = true;
    Updater up;
    Host h;
    h.up = &up;
    up.init(&t, &h);
    Host::Reply r = h.cmd(kFrameHello, nullptr, 0);
    CHECK(r.type == (kFrameHello | kFrameReply) && r.seq == h.seq && r.status == kStOk);
    CHECK(r.payload.size() == 10 + 7 && r.payload[1] == kProtoVersion && r.payload[2] == kUpIdle && r.payload[3] == 1);
    CHECK(rd16(&r.payload[4]) == kMaxChunk && rd32(&r.payload[6]) == (1u << 20));
    CHECK(std::string(r.payload.begin() + 10, r.payload.end()) == "teste-1");
    r = h.begin((uint32_t)img.size(), sha);
    CHECK(r.status == kStOk && up.active() && t.begins == 1);
    r = send_all(h, img, kMaxChunk, 0, 40960);
    CHECK(r.status == kStOk && r.value == 40960);
    r = h.data(40960, img.data() + 40960, kMaxChunk, true);
    CHECK(r.status == 0xFE && up.parser().bad_crc() == 1 && up.received() == 40960);
    r = h.data(40960 - kMaxChunk, img.data() + 40960 - kMaxChunk, kMaxChunk);  // repetido
    CHECK(r.status == kStOk && r.value == 40960 && t.slot.size() == 40960);
    r = h.data(45000, img.data() + 45000, 100);  // pulou um pedaço
    CHECK(r.status == kStOffset && r.value == 40960);
    r = send_all(h, img, kMaxChunk, 40960);
    CHECK(r.status == kStOk && r.value == img.size());
    r = h.cmd(kFrameEnd, nullptr, 0);
    CHECK(r.status == kStOk && up.state() == kUpReady && !up.active() && t.committed == img && t.finishes == 1);
    // Pronta: outra imagem só depois de reiniciar.
    r = h.begin((uint32_t)img.size(), sha);
    CHECK(r.status == kStState && t.begins == 1);
    r = h.cmd(kFrameReboot, nullptr, 0);
    CHECK(r.status == kStOk && up.reboot_requested() && t.aborts == 0);
  }
  {
    // Tamanho errado: zero, maior que a partição, e um bloco passando do tamanho anunciado.
    MemTarget t;
    Updater up;
    Host h;
    h.up = &up;
    up.init(&t, &h);
    Host::Reply r = h.begin(0, sha);
    CHECK(r.status == kStSize && !up.active());
    r = h.begin((1u << 20) + 1, sha);
    CHECK(r.status == kStSize && r.value == (1u << 20) && t.begins == 0);
    r = h.begin(1000, sha);
    CHECK(r.status == kStOk);
    r = h.data(0, img.data(), 1001 > kMaxChunk ? kMaxChunk : 1001);
    CHECK(r.status == kStSize && r.value == 1000 && up.received() == 0);
    // DATA sem BEGIN, comando curto e tipo desconhecido.
    up.init(&t, &h);
    r = h.data(0, img.data(), 10);
    CHECK(r.status == kStState);
    uint8_t shortp[3] = {};
    r = h.cmd(kFrameBegin, shortp, 3);
    CHECK(r.status == kStBadLen);
    r = h.cmd(0x33, nullptr, 0);
    CHECK(r.status == kStUnknown && r.type == (0x33 | kFrameReply));
  }
  {
    // Cortada: END antes do fim é recusado e espera; sem mais nada por 10 s, aborta sozinho.
    MemTarget t;
    Updater up;
    Host h;
    h.up = &up;
    up.init(&t, &h);
    h.begin((uint32_t)img.size(), sha);
    send_all(h, img, kMaxChunk, 0, 100000);
    Host::Reply r = h.cmd(kFrameEnd, nullptr, 0);
    CHECK(r.status == kStSize && r.value == 100000 && up.active() && t.committed.empty());
    up.tick(h.now + kTimeoutMs - 1);
    CHECK(up.active());
    up.tick(h.now + kTimeoutMs);
    CHECK(!up.active() && up.state() == kUpIdle && t.aborts == 1 && up.timeouts() == 1 && t.committed.empty());
    r = h.data(100000, img.data() + 100000, 100);
    CHECK(r.status == kStState);
    // O host recomeça do zero: BEGIN de novo no meio de outra transferência também aborta a anterior.
    h.begin((uint32_t)img.size(), sha);
    send_all(h, img, 1000, 0, 5000);
    r = h.begin((uint32_t)img.size(), sha);
    CHECK(r.status == kStOk && t.aborts == 2 && up.received() == 0);
    r = send_all(h, img, 1500);
    CHECK(r.status == kStOk && h.cmd(kFrameEnd, nullptr, 0).status == kStOk && t.committed == img);
  }
  {
    // Hash errado (um byte trocado na imagem enviada): recusada e abortada, nada vai para o boot.
    MemTarget t;
    Updater up;
    Host h;
    h.up = &up;
    up.init(&t, &h);
    std::vector<uint8_t> bad = img;
    bad[200000] ^= 0x01;
    h.begin((uint32_t)img.size(), sha);
    send_all(h, bad, kMaxChunk);
    Host::Reply r = h.cmd(kFrameEnd, nullptr, 0);
    CHECK(r.status == kStHash && up.state() == kUpIdle && t.aborts == 1 && t.finishes == 0 && t.committed.empty());
  }
  {
    // A flash falha no meio (ou a imagem não é válida no esp_ota_end): recusada, nada no boot.
    MemTarget t;
    t.fail_write_at_byte = true;
    t.fail_at = 50000;
    Updater up;
    Host h;
    h.up = &up;
    up.init(&t, &h);
    h.begin((uint32_t)img.size(), sha);
    Host::Reply r = send_all(h, img, kMaxChunk);
    CHECK(r.status == kStFlash && up.state() == kUpIdle && t.aborts == 1);
    t.fail_write_at_byte = false;
    t.fail_finish = true;
    h.begin((uint32_t)img.size(), sha);
    send_all(h, img, kMaxChunk);
    r = h.cmd(kFrameEnd, nullptr, 0);
    CHECK(r.status == kStFlash && up.state() == kUpIdle && t.committed.empty());
    // ABORT no meio.
    h.begin((uint32_t)img.size(), sha);
    send_all(h, img, kMaxChunk, 0, 8192);
    r = h.cmd(kFrameAbort, nullptr, 0);
    CHECK(r.status == kStOk && !up.active() && t.aborts == 2);
  }
}

static void test_rollback() {
  printf("rollback: a imagem nova só se marca válida com o áudio e a entrada rodando\n");
  {
    BootCheck b;
    b.start(true, 1000);
    CHECK(b.pending() && b.tick(1100, 0, 0) == kBootNothing);
    CHECK(b.tick(1600, 499, 600) == kBootNothing);  // áudio ainda não
    CHECK(b.tick(1700, 500, 499) == kBootNothing);  // entrada ainda não
    CHECK(b.tick(1800, 520, 520) == kBootMarkValid && !b.pending());
    CHECK(b.tick(60000, 0, 0) == kBootNothing);     // uma vez só
  }
  {
    // O áudio não sobe (a tarefa travou no I2S, por exemplo): rollback no prazo.
    BootCheck b;
    b.start(true, 0);
    CHECK(b.tick(BootCheck::kBootDeadlineMs - 1, 0, 19000) == kBootNothing);
    CHECK(b.tick(BootCheck::kBootDeadlineMs, 0, 20000) == kBootRollback);
    CHECK(b.tick(BootCheck::kBootDeadlineMs + 5000, 9999, 9999) == kBootNothing);
  }
  {
    // A entrada não sobe: rollback também. E o relógio dando a volta não engana o prazo.
    BootCheck b;
    b.start(true, 0xFFFFF000u);
    CHECK(b.tick(0xFFFFF000u + 1000, 5000, 0) == kBootNothing);
    CHECK(b.tick(0xFFFFF000u + BootCheck::kBootDeadlineMs, 20000, 3) == kBootRollback);
  }
  {
    // Gravada pela serial (sem OTA): nada a confirmar.
    BootCheck b;
    b.start(false, 0);
    CHECK(!b.pending() && b.tick(100000, 0, 0) == kBootNothing);
  }
}

int main() {
  test_descriptors();
  test_audio_clock_requests();
  test_midi_pack();
  test_midi_fanout();
  test_uac_pacing();
  test_hashes();
  test_frames();
  test_update_protocol();
  test_rollback();
  printf("usb: %d verificações, %d falhas\n", g_checks, g_fail);
  return g_fail ? 1 : 0;
}
