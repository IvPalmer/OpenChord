// Carga do HiChord para o benchmark: módulos isolados e cenários completos.
#pragma once
#include <stdint.h>

namespace wl {

enum Module {
  M_BASE, M_OSC_SAW, M_OSC_FM, M_OSC_SAMPLE, M_DELAY, M_FILTER, M_TREMOLO, M_VOCODER,
  M_CHORUS, M_FLANGER, M_GATE, M_DRIVE, M_TAPE, M_REVERB, M_DRUMS, M_LOOPER, M_OUTPUT,
  M_COUNT
};

enum Scenario { S_HICHORD_MAX, S_ALL_ON, S_VOCODER, S_COUNT };

extern const char* const kModuleNames[M_COUNT];
extern const char* const kScenarioNames[S_COUNT];

void init();
void run_module(int m);    // processa um bloco (48 amostras) só do módulo m
void run_scenario(int s);  // processa um bloco da cadeia completa do cenário s
uint32_t checksum();
const int32_t* output_block();  // saída intercalada do último bloco de cenário
bool output_finite();           // falso se o último bloco teve NaN ou infinito

// Calibração com os mesmos laços ANSI do esp-dsp (números publicados de ciclos no P4).
void kernel_dotprod(const float* a, const float* b, float* out, int len);
void kernel_biquad(const float* in, float* out, int len, float* coef, float* w);
struct Fir { float* coeffs; float* delay; int N; int pos; };
void kernel_fir(Fir* fir, const float* in, float* out, int len);
void run_kernel(int k);  // 0 dotprod 256, 1 biquad 1024, 2 FIR 1024×256

}  // namespace wl
