// Fronteira entre o núcleo e o hardware. A camada ESP-IDF implementa com GPIO, ADC e I2S de
// verdade; o simulador implementa simulando o circuito (pull-ups, multiplexador, divisor).
#pragma once
#include <stdint.h>

namespace openchord {

// Entradas digitais lidas por GPIO.
enum Pin : uint8_t {
  kPinFnGray,    // botão cinza
  kPinFnYellow,  // botão amarelo
  kPinFnRed,     // botão vermelho
  kPinEncA,      // KY-040 CLK
  kPinEncB,      // KY-040 DT
  kPinEncSw,     // KY-040 SW
  kPinJack,      // contato de chave do jack de fone (GPIO46)
  kPinCount
};

// Blocos gravados.
enum StoreArea : uint8_t { kStoreSounds, kStorePresets, kStoreSeq, kNumStoreAreas };

struct Hal {
  // Seleciona o canal do CD74HC4067 (S0..S3) e espera o sinal assentar. `pull_up` liga o pull-up
  // do SIG: as teclas e o clique do joystick são contatos secos para o GND, sem resistor próprio.
  // Nos canais analógicos (bateria) ele fica desligado, para não puxar a medida.
  virtual void mux_select(uint8_t channel, bool pull_up) = 0;
  // Lê o SIG do multiplexador na escala do ADC de 12 bits. Num contato (pull_up) a plataforma pode ler só o
  // nível do pino e devolver um dos extremos.
  virtual uint16_t mux_read_raw() = 0;
  // Converte uma leitura crua em milivolts (calibração do ADC da placa).
  virtual uint16_t raw_to_mv(uint16_t raw) = 0;
  // Lê um eixo do joystick (0 = VRx, 1 = VRy): ADC de 12 bits, valor cru.
  virtual uint16_t joy_read_raw(uint8_t axis) = 0;
  // Nível elétrico do pino (true = alto).
  virtual bool gpio_level(Pin pin) = 0;
  // Memória que sobrevive ao desligar (NVS na placa, localStorage no simulador), em blocos
  // separados: os sons do usuário (sound.h, store_encode), os presets com os ajustes do SISTEMA
  // (preset.h, preset_encode) e os padrões do SEQ (seq.h, seq_encode). storage_read devolve quantos
  // bytes leu (0: nada gravado, erro ou maior que max); storage_write devolve se gravou.
  virtual int storage_read(StoreArea area, uint8_t* buf, int max) = 0;
  virtual bool storage_write(StoreArea area, const uint8_t* buf, int len) = 0;
  // Um computador montou o aparelho pela USB (issue #7: TinyUSB na USB OTG, tud_mounted() e os
  // callbacks de suspend/resume). Não há pino de VBUS: o VBUS da HW-189 vai só ao VIN do MH-CD42,
  // então um cabo só de carga não aparece aqui. Enquanto for true, o aparelho não dorme.
  virtual bool usb_host_connected() = 0;

 protected:
  ~Hal() = default;
};

}  // namespace openchord
