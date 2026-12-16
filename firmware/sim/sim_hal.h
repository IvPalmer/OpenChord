// Circuito simulado: implementa a HAL como a placa se comportaria com as peças do PR #4.
// Usado pelo simulador web e pelos testes no host.
//   - teclas: pull-up de 10 kΩ para 3,3 V, fecham para o GND → ADC ~4095 solta, ~0 apertada;
//   - C9: divisor 100k/100k da bateria;
//   - canais sem nada ligado flutuam;
//   - botões e encoder: pull-up, ativos em nível baixo; o encoder gera a sequência de quadratura.
#pragma once
#include <stdint.h>

#include "config.h"
#include "hal.h"

namespace openchord {

class SimHal final : public Hal {
 public:
  void configure(const Config& cfg);

  // Mundo físico.
  void set_key(int k, bool down);
  void set_fn(int f, bool down);
  void set_enc_sw(bool down) { enc_sw_ = down; }
  void set_joy_sw(bool down) { joy_sw_ = down; }
  void set_joystick(float x, float y);  // -1..1, y positivo para cima
  void encoder_step(int dir);           // enfileira cliques (+ horário)
  void set_battery_mv(int mv) { battery_mv_ = mv; }
  void set_jack(bool inserted) { jack_ = inserted; }
  void tick();  // 1 ms: avança a quadratura do encoder

  int battery_mv() const { return battery_mv_; }
  uint8_t selected_channel() const { return ch_; }

  // HAL.
  void mux_select(uint8_t channel) override { ch_ = channel & 15; }
  uint16_t mux_read_raw() override;
  uint16_t raw_to_mv(uint16_t raw) override { return (uint16_t)((uint32_t)raw * 3300u / 4095u); }
  uint16_t joy_read_raw(uint8_t axis) override;
  bool gpio_level(Pin pin) override;
  int storage_read(uint8_t* buf, int max) override;
  bool storage_write(const uint8_t* buf, int len) override;

  // Memória simulada: continua igual em configure() e no init() da Device, como a flash ao
  // religar. O simulador web a copia para o localStorage a cada gravação (store_writes muda).
  static constexpr int kStoreSize = 2048;
  uint8_t* store_data() { return store_; }
  int store_len() const { return store_len_; }
  void set_store_len(int n) { store_len_ = n < 0 ? 0 : (n > kStoreSize ? kStoreSize : n); }
  uint32_t store_writes() const { return store_writes_; }

 private:
  int noise(int amp);

  Config cfg_;
  int8_t key_of_channel_[16];
  bool keys_[kMaxKeys] = {};
  bool fn_[kNumFn] = {};
  bool enc_sw_ = false, joy_sw_ = false, jack_ = false;
  float joy_[2] = {0, 0};
  int battery_mv_ = 3900;
  uint8_t ch_ = 0;
  uint8_t quad_ = 3;     // estado (A<<1)|B; repouso 11
  int pending_ = 0;      // cliques a gerar
  int phase_ = 0;        // posição dentro do clique (0..3)
  uint32_t rng_ = 12345;
  uint8_t store_[kStoreSize] = {};
  int store_len_ = 0;
  uint32_t store_writes_ = 0;
};

}  // namespace openchord
