// Pontos de entrada da imagem bare-metal usada no emulador (Cortex-M7 e RISC-V).
#include "workload.h"

extern "C" {
typedef __SIZE_TYPE__ size_t;

void* memset(void* d, int c, size_t n) {
  unsigned char* p = (unsigned char*)d;
  while (n--) *p++ = (unsigned char)c;
  return d;
}
void* memcpy(void* d, const void* s, size_t n) {
  unsigned char* p = (unsigned char*)d;
  const unsigned char* q = (const unsigned char*)s;
  while (n--) *p++ = *q++;
  return d;
}
void* memmove(void* d, const void* s, size_t n) {
  unsigned char* p = (unsigned char*)d;
  const unsigned char* q = (const unsigned char*)s;
  if (p < q) { while (n--) *p++ = *q++; }
  else { p += n; q += n; while (n--) *--p = *--q; }
  return d;
}

void bench_init(void) { wl::init(); }
void bench_module(int m) { wl::run_module(m); }
void bench_scenario(int s) { wl::run_scenario(s); }
void bench_kernel(int k) { wl::run_kernel(k); }
unsigned bench_checksum(void) { return wl::checksum(); }
}
