// Duas saídas de áudio a 48 kHz, alimentadas pelo mesmo bloco de render():
//   fone: PCM5102A no I2S1 (32 bits, PLL interno do módulo, sem MCLK)
//   alto-falante: ES8311 + NS4150B da placa no I2S0 (16 bits, MCLK 256·fs)
#pragma once
#include "driver/i2c_master.h"

void audio_init(i2c_master_bus_handle_t bus);
// Escreve n quadros estéreo nas duas saídas; bloqueia até haver espaço no DMA.
void audio_write(const float* L, const float* R, int n);
// Liga ou desliga o amplificador do alto-falante (desligado com o fone conectado).
void audio_speaker(bool on);
