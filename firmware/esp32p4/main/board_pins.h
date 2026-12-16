// Pinagem da placa: Waveshare ESP32-P4-Module-DEV-KIT. Só #defines, sem ESP-IDF: o simulador
// inclui este arquivo para mostrar no painel de depuração os mesmos números de GPIO.
//
// Fontes: plano do PR #4 (docs/plans/2026-12-15-modelo-3d.md) e o esquema da Waveshare
// (ESP32-P4-Module-DEV-KIT.pdf, conector P6 de 40 pinos e bloco Codec). O header expõe 28 GPIOs;
// tirando USB (24/25), console (37/38), I2C do codec (7/8, compartilhado com o OLED), PA (53),
// C6 (6, 54) e cartão (45), sobram 15 digitais e os 4 com ADC (20–23). Os sinais digitais pedidos
// eram 16; por isso o clique do joystick vai pelo canal C15 do multiplexador.
// Tudo marcado PROPOSTA precisa ser conferido na placa antes de soldar.
#pragma once

// Pino do header P6 de cada GPIO usado (para montar a fiação).
// GPIO  -> pino P6
//   0   -> 24      1 -> 21      2 -> 22      3 -> 20      4 -> 17      5 -> 15
//   7   -> 4       8 -> 6      20 -> 14     21 -> 12     22 -> 11     23 -> 8
//  26   -> 32     27 -> 37     32 -> 25     33 -> 30     36 -> 23     46 -> 35
//  47   -> 38     48 -> 34     5 V -> 1 e 3   3V3 -> 2 e 18   GND -> 5, 10, 13, 19, 26, 29, 33, 40
//  (28 GPIOs + 2 de 5 V + 2 de 3V3 + 8 GND = 40, lido do esquema; conferir com multímetro.)

// CD74HC4067: canal selecionado por S0..S3, sinal no SIG (ADC1).
#define PIN_MUX_SIG 20  // ADC1 canal 4. Plano: GPIO20 ou GPIO22
#define PIN_MUX_S0 0    // PROPOSTA
#define PIN_MUX_S1 1    // PROPOSTA
#define PIN_MUX_S2 36   // PROPOSTA: pino de strapping, por isso só como saída
#define PIN_MUX_S3 2    // PROPOSTA

// KY-023: eixos no ADC1; o clique vai pelo C15 do multiplexador.
#define PIN_JOY_X 21  // PROPOSTA, ADC1 canal 5
#define PIN_JOY_Y 22  // PROPOSTA, ADC1 canal 6

// KY-040.
#define PIN_ENC_A 47   // CLK, PROPOSTA
#define PIN_ENC_B 48   // DT, PROPOSTA
#define PIN_ENC_SW 23  // PROPOSTA

// Botões de função (pull-up, fecham para o GND).
#define PIN_FN_GRAY 3    // PROPOSTA
#define PIN_FN_YELLOW 4  // PROPOSTA
#define PIN_FN_RED 5     // PROPOSTA

// Contato de chave do jack de fone nº 1 (pull-up de 10 kΩ): muta o alto-falante.
#define PIN_JACK_DET 46  // plano do PR #4; polaridade em Config::jack_inserted_high

// PCM5102A (fone): segundo I2S. SCK do módulo no GND (PLL interno), FMT no GND (I2S).
#define PIN_PCM_BCK 32   // PROPOSTA
#define PIN_PCM_WS 33    // PROPOSTA (LCK)
#define PIN_PCM_DOUT 26  // PROPOSTA (DIN do módulo)

// MIDI TRS tipo A: TX da UART pelo resistor de 10 Ω na ponta; 33 Ω do 3V3 no anel.
#define PIN_MIDI_TX 27  // PROPOSTA

// OLED 1,3" I2C (SH1106, endereço 0x3C) no mesmo barramento do ES8311 da placa.
#define PIN_I2C_SDA 7  // esquema: CODEC_SDA, pino 4 do P6
#define PIN_I2C_SCL 8  // esquema: CODEC_SCL, pino 6 do P6
#define OLED_I2C_ADDR 0x3C

// ES8311 + NS4150B da placa (alto-falante no conector MX1.25): pinos fixos da DEV-KIT.
#define PIN_CODEC_MCLK 13
#define PIN_CODEC_BCLK 12
#define PIN_CODEC_WS 10
#define PIN_CODEC_DOUT 9   // para o DSDIN do ES8311
#define PIN_CODEC_DIN 11   // do ASDOUT (microfone; não usado)
#define PIN_PA_CTRL 53     // liga o NS4150B
#define ES8311_I2C_ADDR 0x18
