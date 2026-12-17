// Atualização do firmware pela USB-C da caixa (issue #7): um protocolo pequeno de quadros sobre a mesma
// serial CDC dos logs, gravando na partição OTA que não está rodando. O lado do computador é
// firmware/tools/openchord_update.py.
//
// Por que CDC e não DFU: o host só precisa do pyserial, que o Python do ESP-IDF já tem (o DFU pediria o
// dfu-util e a libusb, e no Windows um driver WinUSB instalado à parte); a CDC já está no aparelho
// para os logs, então não gasta interface nem endpoint (o OTG FS está no limite de IN); e a imagem nova
// é gravada com o aparelho tocando, sem um modo de boot à parte.
//
// Quadro (os dois sentidos):
//   A5 5A | tipo | seq | tamanho (u16 LE) | dados (até kMaxPayload) | CRC-32 (u32 LE)
// O CRC é o do zlib (IEEE, refletido), sobre tipo, seq, tamanho e dados. Quadro com CRC errado é
// ignorado (o host repete por tempo esgotado). A resposta tem o tipo | 0x80, o mesmo seq, e nos dados
// o estado (Status) e um u32 (o próximo deslocamento, o tamanho recebido ou o da partição).
//
//   HELLO              → status, versão do protocolo, estado, boot, maior bloco (u16), partição (u32), versão do app
//   BEGIN tamanho, SHA-256 da imagem (32 bytes)
//   DATA  deslocamento (u32), bytes      (em ordem; repetido é aceito sem regravar)
//   END                → confere tamanho e SHA-256; a placa valida a imagem e a marca para o boot
//   ABORT / REBOOT
// Sem quadro por kTimeoutMs no meio de uma transferência: aborta (transferência cortada).
#pragma once
#include <stdint.h>

namespace openchord {
namespace usb {

uint32_t crc32(const uint8_t* p, int n, uint32_t crc = 0);

class Sha256 {
 public:
  Sha256() { reset(); }
  void reset();
  void update(const uint8_t* p, int n);
  void final(uint8_t out[32]);

 private:
  void block(const uint8_t* p);
  uint32_t h_[8];
  uint8_t buf_[64];
  uint64_t bytes_ = 0;
  int used_ = 0;
};

constexpr uint8_t kSync0 = 0xA5, kSync1 = 0x5A;
constexpr int kHeader = 6, kTrailer = 4;
constexpr int kMaxChunk = 2048;
constexpr int kMaxPayload = 4 + kMaxChunk;
constexpr int kMaxFrame = kHeader + kMaxPayload + kTrailer;
constexpr uint8_t kProtoVersion = 1;
constexpr uint32_t kTimeoutMs = 10000;

enum FrameType : uint8_t {
  kFrameHello = 0x01,
  kFrameBegin = 0x02,
  kFrameData = 0x03,
  kFrameEnd = 0x04,
  kFrameAbort = 0x05,
  kFrameReboot = 0x06,
  kFrameReply = 0x80,
};

enum Status : uint8_t {
  kStOk,
  kStState,    // comando fora de hora (DATA sem BEGIN, BEGIN depois de END sem reiniciar)
  kStSize,     // tamanho zero ou maior que a partição; END antes do fim; bloco passando do tamanho
  kStOffset,   // deslocamento fora de ordem (o u32 da resposta diz qual é o esperado)
  kStFlash,    // a gravação ou a validação da imagem falhou (esp_ota_*)
  kStHash,     // o SHA-256 da imagem não confere
  kStUnknown,  // tipo desconhecido
  kStBadLen,   // dados curtos demais para o comando
};

enum UpdateState : uint8_t { kUpIdle, kUpReceiving, kUpReady };

// Monta um quadro em out. Devolve o tamanho ou 0 se não couber.
int frame_encode(uint8_t type, uint8_t seq, const uint8_t* payload, int len, uint8_t* out, int max);

// Junta bytes soltos em quadros válidos, pulando lixo (os logs, um terminal aberto) e quadros com CRC
// errado. Chama on_frame(arg, tipo, seq, dados, tamanho) para cada quadro bom.
class FrameParser {
 public:
  using Handler = void (*)(void* arg, uint8_t type, uint8_t seq, const uint8_t* payload, int len);
  void feed(const uint8_t* p, int n, Handler on_frame, void* arg);
  uint32_t bad_crc() const { return bad_crc_; }

 private:
  void drop(int n);
  uint8_t buf_[kMaxFrame];
  int len_ = 0;
  uint32_t bad_crc_ = 0;
};

// A partição de destino. Na placa, esp_ota_*; nos testes, memória.
struct UpdateTarget {
  virtual uint32_t slot_size() = 0;
  virtual bool begin(uint32_t size) = 0;
  virtual bool write(const uint8_t* p, int n) = 0;  // sempre em sequência
  virtual bool finish() = 0;                        // valida a imagem e a marca para o próximo boot
  virtual void abort() = 0;
  virtual bool pending_verify() = 0;                // a imagem rodando ainda não se marcou válida
  virtual const char* version() = 0;

 protected:
  ~UpdateTarget() = default;
};

// Para onde vão as respostas (a CDC na placa).
struct UpdateLink {
  virtual void send(const uint8_t* p, int n) = 0;

 protected:
  ~UpdateLink() = default;
};

class Updater {
 public:
  void init(UpdateTarget* target, UpdateLink* link);
  // Bytes que chegaram da CDC.
  void feed(const uint8_t* p, int n, uint32_t now_ms);
  // A cada passada da tarefa: o tempo esgotado no meio da transferência.
  void tick(uint32_t now_ms);

  UpdateState state() const { return state_; }
  bool active() const { return state_ == kUpReceiving; }  // a placa cala os logs na CDC
  bool reboot_requested() const { return reboot_; }
  uint32_t received() const { return received_; }
  uint32_t timeouts() const { return timeouts_; }
  const FrameParser& parser() const { return parser_; }

 private:
  static void on_frame(void* self, uint8_t type, uint8_t seq, const uint8_t* payload, int len);
  void handle(uint8_t type, uint8_t seq, const uint8_t* payload, int len);
  void reply(uint8_t type, uint8_t seq, Status st, uint32_t value);
  void hello(uint8_t seq);
  void cancel();

  UpdateTarget* target_ = nullptr;
  UpdateLink* link_ = nullptr;
  FrameParser parser_;
  UpdateState state_ = kUpIdle;
  uint32_t size_ = 0, received_ = 0, last_ms_ = 0, now_ms_ = 0, timeouts_ = 0;
  uint8_t want_[32] = {};
  Sha256 sha_;
  bool reboot_ = false;
};

// Rollback: depois de uma atualização, a imagem nova roda "pendente" (CONFIG_BOOTLOADER_APP_ROLLBACK_
// ENABLE). Ela só se marca válida depois que o áudio e a entrada rodaram de verdade; se isso não
// acontecer em kBootDeadlineMs, pede o rollback, e o bootloader volta à imagem anterior. Um reset antes
// disso (pânico, watchdog) também volta: o bootloader acha a imagem ainda pendente.
enum BootAction : uint8_t { kBootNothing, kBootMarkValid, kBootRollback };

class BootCheck {
 public:
  static constexpr uint32_t kAudioBlocks = 500;     // 0,5 s de blocos de 1 ms
  static constexpr uint32_t kControlTicks = 500;    // 0,5 s de tiques de 1 ms
  static constexpr uint32_t kBootDeadlineMs = 20000;

  void start(bool pending, uint32_t now_ms) {
    pending_ = pending;
    t0_ = now_ms;
    done_ = !pending;
  }
  BootAction tick(uint32_t now_ms, uint32_t audio_blocks, uint32_t control_ticks) {
    if (done_) return kBootNothing;
    if (audio_blocks >= kAudioBlocks && control_ticks >= kControlTicks) {
      done_ = true;
      return kBootMarkValid;
    }
    if (now_ms - t0_ >= kBootDeadlineMs) {
      done_ = true;
      return kBootRollback;
    }
    return kBootNothing;
  }
  bool pending() const { return pending_ && !done_; }

 private:
  bool pending_ = false, done_ = true;
  uint32_t t0_ = 0;
};

}  // namespace usb
}  // namespace openchord
