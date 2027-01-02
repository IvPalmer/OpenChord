// Pinagem da placa: Waveshare ESP32-P4-Module-DEV-KIT. Só #defines, sem ESP-IDF: o simulador
// inclui este arquivo para mostrar no painel de depuração os mesmos números de GPIO.
//
// Fontes: plano do PR #4 (docs/plans/2026-12-15-modelo-3d.md) e o esquema da Waveshare
// (ESP32-P4-Module-DEV-KIT.pdf, conector P6 de 40 pinos e bloco Codec). O header expõe 28 GPIOs;
// tirando a USB OTG da HW-189 (26/27), console (37/38), I2C do codec (7/8, compartilhado com o OLED), PA (53),
// C6 (6, 54) e cartão (45), sobram 15 digitais e os 4 com ADC (20–23). Os sinais digitais pedidos
// eram 16; por isso o clique do joystick vai pelo canal C15 do multiplexador.
// Tudo marcado PROPOSTA precisa ser conferido na placa antes de soldar.
//
// USB (issue #7): o P4 tem dois PHYs Full-Speed internos. O PHY 0 (GPIO24 D−, GPIO25 D+) é do USB
// Serial/JTAG; o PHY 1 (GPIO26 D−, GPIO27 D+) é do USB OTG 1.1, o que aceita classes de
// dispositivo (MIDI, áudio, CDC). A HW-189 vai no PHY 1, e o PCM DIN e o MIDI TX ficam nos
// GPIO24/25 como GPIO comum. O driver de GPIO do ESP-IDF desliga o pad USB quando o I2S ou a UART
// tomam o pino (gpio_ll_func_sel); o pull-up do D+ (GPIO25) o firmware desliga em main.cpp.
#pragma once

// Pino do header de 40 pinos de cada GPIO usado, na numeração da imagem "Pin Definitions" da
// página da DEV-KIT (a do Raspberry Pi: ímpares numa coluna, pares na outra), a mesma do plano do
// modelo 3D. A numeração do conector P6 no esquema troca as colunas (o 1 do esquema é o 2 daqui).
// GPIO  -> pino
//   0   -> 23      1 -> 22      2 -> 21      3 -> 19      4 -> 18      5 -> 16
//   7   -> 3       8 -> 5      20 -> 13     21 -> 11     22 -> 12     23 -> 7
//  24   -> 27     25 -> 28     26 -> 31     27 -> 38     32 -> 26     33 -> 29
//  36   -> 24     46 -> 36     47 -> 37     48 -> 33
//  5 V -> 2 e 4   3V3 -> 1 e 17   GND -> 6, 9, 14, 20, 25, 30, 34, 39
//  Conferir na serigrafia e com multímetro antes de soldar.
// CD74HC4067: canal selecionado por S0..S3, sinal no SIG (ADC1). As teclas e o
// clique do joystick fecham para o GND sem resistor: o firmware liga o pull-up interno do SIG ao
// ler esses canais e desliga ao ler a bateria (EspHal::mux_select).
#define PIN_MUX_SIG 20  // ADC1 canal 4; fixado no modelo 3D (PR #4, hardware/cad/pinagem.py)
#define PIN_MUX_S0 0    // PROPOSTA
#define PIN_MUX_S1 1    // PROPOSTA
#define PIN_MUX_S2 36   // PROPOSTA: pino de strapping, por isso só como saída
#define PIN_MUX_S3 2    // PROPOSTA

// KY-023 (alimentado em 3V3): eixos no ADC1; o clique vai pelo C15 do multiplexador, como
// as teclas, com o pull-up interno do SIG.
#define PIN_JOY_X 21  // ADC1 canal 5; fixado no modelo 3D (PR #4)
#define PIN_JOY_Y 22  // ADC1 canal 6; fixado no modelo 3D (PR #4)

// KY-040.
#define PIN_ENC_A 47   // CLK, PROPOSTA
#define PIN_ENC_B 48   // DT, PROPOSTA
#define PIN_ENC_SW 23  // PROPOSTA

// Botões de função: módulos 12×12, VCC em 3V3; nível alto = apertado (pull-down interno do GPIO).
#define PIN_FN_GRAY 3    // PROPOSTA
#define PIN_FN_YELLOW 4  // PROPOSTA
#define PIN_FN_RED 5     // PROPOSTA

// Contato de chave do jack de fone nº 1 (pull-up interno): muta o alto-falante.
#define PIN_JACK_DET 46  // plano do PR #4; polaridade em Config::jack_inserted_high

// PCM5102A (fone): segundo I2S. SCK do módulo no GND (PLL interno), FMT no GND (I2S).
#define PIN_PCM_BCK 32   // PROPOSTA
#define PIN_PCM_WS 33    // PROPOSTA (LCK)
#define PIN_PCM_DOUT 24  // PROPOSTA (DIN do módulo). Pad D− do PHY 0 da USB, usado como GPIO

// MIDI TRS tipo A: TX da UART pelo resistor de 10 Ω na ponta; 33 Ω do 3V3 no anel.
#define PIN_MIDI_TX 25  // PROPOSTA. Pad D+ do PHY 0 da USB, usado como GPIO (sem o pull-up do D+)

// USB-C da HW-189 no USB OTG Full-Speed (PHY 1). O firmware ainda não usa (issue #7).
#define PIN_USB_DM 26
#define PIN_USB_DP 27

// OLED 1,3" I2C (SH1106, endereço 0x3C) no mesmo barramento do ES8311 da placa.
#define PIN_I2C_SDA 7  // esquema: CODEC_SDA; pino 3 do header
#define PIN_I2C_SCL 8  // esquema: CODEC_SCL; pino 5 do header
#define OLED_I2C_ADDR 0x3C

// ES8311 + NS4150B da placa (alto-falante no conector MX1.25): pinos fixos da DEV-KIT.
#define PIN_CODEC_MCLK 13
#define PIN_CODEC_BCLK 12
#define PIN_CODEC_WS 10
#define PIN_CODEC_DOUT 9   // para o DSDIN do ES8311
#define PIN_CODEC_DIN 11   // do ASDOUT (microfone; não usado)
#define PIN_PA_CTRL 53     // liga o NS4150B
#define ES8311_I2C_ADDR 0x18
