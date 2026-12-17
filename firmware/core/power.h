// Energia (issue #8): quando a tela escurece, quando o aparelho entra em repouso, o que o acorda e o
// que fazer com a bateria. Aqui só se decide; quem age é a plataforma (placa: contraste e OLED
// desligado, amplificador e áudio parados, deep sleep; simulador: o brilho do canvas).
//
//   ACORDADO ── parado o tempo de "escurecer" ──→ ESCURO ── parado o tempo de "dormir" e
//      ↑   ↑                                         │      nada impedindo ──→ REPOUSO
//      │   └──────── qualquer entrada (vale) ────────┘                          │
//      └──────────── qualquer entrada (só acorda: ela e o resto do gesto não valem) ┘
//   bateria crítica por 5 s ──→ DESLIGANDO (estado salvo, áudio descendo, aviso) ── 3 s ──→ DESLIGADO
//
// O repouso não é o light sleep do ESP-IDF: as teclas e o joystick só são lidos pelo ADC (pelo
// multiplexador), então nenhum GPIO de wake os veria; e com menos de 45 mA por 32 s o MH-CD42 (IP5306)
// corta o 5 V, sem fio no KEY para religar. No repouso a tela apaga, o amplificador desliga, a síntese
// para e as entradas continuam sendo lidas a 1 kHz. Ver o plano do firmware, "Energia".
#pragma once
#include <stdint.h>

#include "input.h"

namespace openchord {

enum PowerState : uint8_t {
  kPowerAwake,     // normal
  kPowerDim,       // tela escurecida; tudo funciona e toda entrada vale
  kPowerSleep,     // repouso: tela apagada, áudio parado; a próxima entrada só acorda
  kPowerShutdown,  // bateria crítica: estado salvo, áudio descendo, aviso na tela
  kPowerOff,       // a plataforma desliga (placa: deep sleep; o MH-CD42 corta o 5 V depois)
};
enum BatteryLevel : uint8_t { kBatteryOk, kBatteryLow, kBatteryCritical };

// O que impede o repouso (bits). A Engine dá os quatro primeiros (Engine::sleep_blocks); a Device
// soma as vozes ainda soando na síntese e a USB.
enum SleepBlock : uint8_t {
  kBlockSound = 1 << 0,      // nota, acorde ou HOLD soando, ou o fim do release
  kBlockRunning = 1 << 1,    // ARP, REPEAT ou STRUM andando
  kBlockTransport = 1 << 2,  // gravando ou com o transporte andando (o LOOP; o SEQ, quando existir)
  kBlockClock = 1 << 3,      // MIDI clock saindo
  kBlockUsb = 1 << 4,        // um computador montou o aparelho pela USB
};

// LiPo de 1 célula (3,7 V; a tabela de bateria vai de 3,3 V = 0% a 4,2 V = 100%). O MH-CD42 corta a
// descarga só em 2,8–2,9 V; o aparelho desliga antes, com folga, para proteger a célula. Cada limiar
// tem histerese, e o filtro da leitura (Input::scan_battery) segura os picos do áudio.
constexpr uint16_t kBatLowMv = 3600;            // ~12%: aviso
constexpr uint16_t kBatLowClearMv = 3700;       // ~30%: o aviso some (carregando)
constexpr uint16_t kBatCriticalMv = 3400;       // ~2%: desliga
constexpr uint16_t kBatCriticalClearMv = 3500;  // para ligar de novo (sem carga, a tensão sobe sozinha)
constexpr uint32_t kBatLowMs = 2000;            // abaixo do limiar por 2 s seguidos
constexpr uint32_t kBatCriticalMs = 5000;       // abaixo do crítico por 5 s seguidos
constexpr uint32_t kShutdownMs = 3000;          // o aviso fica na tela antes de desligar
constexpr uint32_t kWakeGraceMs = 150;          // logo depois de acordar, nada que se aperta vale
constexpr uint32_t kEncQuietMs = 300;           // o giro que acordou vale até parar por 300 ms

// Tempos da página SISTEMA, em segundos (0 = nunca).
constexpr int kNumDimTimes = 6, kNumSleepTimes = 6;
extern const uint16_t kDimTimes[kNumDimTimes];      // 10 s, 30 s, 1, 2, 5 min, nunca
extern const uint16_t kSleepTimes[kNumSleepTimes];  // 1, 2, 5, 10, 30 min, nunca
constexpr uint8_t kDimTimeDefault = 1;    // 30 s
constexpr uint8_t kSleepTimeDefault = 2;  // 5 min
void time_text(int seconds, char* out, int max);  // "30 s", "5 min", "nunca"
void battery_text(int mv, int pct, char* out, int max);  // "3.85V 62%"

class Power {
 public:
  void init(uint32_t now_ms);
  // Uma entrada da Input. Devolve se ela vai para a Engine: no repouso ela só acorda, e o resto do
  // mesmo gesto (o soltar, os outros cliques do giro, o joystick até voltar ao centro) também não
  // vale. Desligando, nada vale (só o jack, que é estado).
  bool accept(const Event& ev, uint32_t now_ms);
  // A cada 1 ms: o que impede o repouso, a bateria filtrada e os tempos (ms, 0 = nunca).
  void tick(uint32_t now_ms, uint8_t blocks, uint16_t battery_mv, uint32_t dim_ms, uint32_t sleep_ms);
  // A decisão: nada soando, andando, gravando, com clock ou com a USB.
  static bool can_sleep(uint8_t blocks) { return blocks == 0; }

  PowerState state() const { return state_; }
  BatteryLevel battery() const { return battery_; }
  uint8_t blocks() const { return blocks_; }
  bool swallow_joy() const { return swallow_joy_; }  // a Engine vê o joystick no centro
  bool blink(uint32_t now_ms) const { return (now_ms / 500) % 2 == 0; }
  uint32_t idle_ms(uint32_t now_ms) const { return now_ms - last_input_; }
  uint32_t quiet_ms(uint32_t now_ms) const { return now_ms - quiet_since_; }
  // Bordas do último tick.
  bool entered_low() const { return entered_low_; }
  bool entered_shutdown() const { return entered_shutdown_; }

 private:
  void mark(const Event& ev, uint32_t now_ms);

  PowerState state_ = kPowerAwake;
  BatteryLevel battery_ = kBatteryOk;
  uint8_t blocks_ = 0;
  uint32_t last_input_ = 0, quiet_since_ = 0;
  // Bateria: desde quando está abaixo de cada limiar (pending), e se já passou do de ligar.
  bool low_pending_ = false, crit_pending_ = false, started_ = false;
  uint32_t low_since_ = 0, crit_since_ = 0, shutdown_at_ = 0;
  bool entered_low_ = false, entered_shutdown_ = false;
  // O gesto que acordou: teclas e botões ainda apertados, o encoder, o clique e o joystick.
  uint32_t wake_until_ = 0, enc_quiet_until_ = 0;
  uint16_t keys_ = 0;
  uint8_t fn_ = 0;
  bool enc_ = false, joy_click_ = false, swallow_joy_ = false;
};

}  // namespace openchord
