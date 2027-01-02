// Configuração do aparelho: mapa das teclas no multiplexador, limiares do ADC, polaridades.
// O núcleo não fixa o número de teclas: a variante de 7 e a de 14 só diferem nesta tabela.
#pragma once
#include <stdint.h>

namespace openchord {

constexpr int kMuxChannels = 16;  // CD74HC4067
constexpr int kMaxKeys = 16;
constexpr int kNumFn = 3;         // cinza, amarelo, vermelho
constexpr uint8_t kNoChannel = 0xFF;

struct KeyDef {
  uint8_t mux_channel;  // C0..C15
  uint8_t degree;       // 0..6 = graus 1..7
  int8_t octave;        // oitava a mais (variante de 14 teclas: +1 na segunda fileira)
};

struct Config {
  // Teclas de acorde no multiplexador.
  uint8_t num_keys = 0;
  KeyDef keys[kMaxKeys] = {};
  uint8_t battery_channel = 9;   // divisor 100k/100k
  uint8_t joy_sw_channel = 15;   // clique do KY-023: não sobrou GPIO no header (ver docs)

  // ADC de 12 bits. Tecla solta: pull-up interno do SIG, lê ~4095. Tecla apertada: GND, lê ~0.
  uint16_t key_press_below = 1365;    // abaixo de 1/3 da escala: fechada
  uint16_t key_release_above = 2730;  // acima de 2/3: aberta (o meio é histerese)
  uint8_t debounce_ticks = 3;         // leituras iguais seguidas (1 tick = 1 ms)
  uint16_t battery_period_ticks = 50; // lê a bateria a cada 50 ms
  uint8_t joy_period_ticks = 4;       // lê o joystick a cada 4 ms
  float battery_divider = 2.0f;       // Vbat = mV no ADC × divisor

  // Joystick KY-023 (eixos analógicos).
  bool joy_swap_xy = false;
  bool joy_invert_x = false;
  bool joy_invert_y = false;
  float joy_deadzone = 0.35f;  // fração do curso até valer como direção

  // Polaridade das entradas digitais. Os botões de função (módulos 12×12) dão nível alto quando
  // apertados; o clique do encoder fecha para o GND, com pull-up.
  bool fn_active_low = false;
  bool enc_sw_active_low = true;
  bool jack_inserted_high = true;  // nível do GPIO46 com o plugue dentro: conferir na placa
  bool enc_reverse = false;
  uint8_t enc_transitions_per_detent = 4;  // KY-040: um ciclo de quadratura por clique

  // MIDI (0 = canal 1).
  uint8_t midi_chord_channel = 0;
  uint8_t midi_note_channel = 1;
  uint8_t midi_velocity = 100;

  // Notas de base.
  uint8_t chord_base_note = 48;  // C3: fundamental do grau 1 em dó, oitava 0
  uint8_t note_base_note = 60;   // C4: grau 1 do modo nota, oitava 0
  bool chord_bass = true;        // dobra a fundamental uma oitava abaixo

  // Looper: segundos por trilha (looper.h). Na placa, 20 (4 trilhas e o desfazer: 19,2 MB da PSRAM);
  // o simulador usa menos, para caber na memória do WASM. 0 desliga o looper.
  uint8_t loop_seconds = 20;
};

// 7 teclas: C0..C6 = graus 1..7.
void config_7_keys(Config& c);
// 14 teclas (duas oitavas): C0..C6 = graus 1..7; C7, C8, C10..C14 = graus 1..7 uma oitava acima.
void config_14_keys(Config& c);

}  // namespace openchord
