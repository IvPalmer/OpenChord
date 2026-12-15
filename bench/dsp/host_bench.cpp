// Benchmark no Mac: tempo por amostra de cada módulo e de cada cenário, mais um WAV do cenário A.
// Compilar escalar (sem vetorização), para ficar comparável ao que um MCU executa.
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include <chrono>

#include "workload.h"

static const double kNsPerSampleRealtime = 1e9 / 48000.0;

template <class F>
static double ns_per_sample(F f) {
  for (int i = 0; i < 300; i++) f();
  double best = 1e30;
  for (int rep = 0; rep < 7; rep++) {
    const int blocks = 4000;
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < blocks; i++) f();
    auto t1 = std::chrono::steady_clock::now();
    double ns = std::chrono::duration<double, std::nano>(t1 - t0).count() / (blocks * 48.0);
    if (ns < best) best = ns;
  }
  return best;
}

static void write_wav(const char* path, int seconds) {
  FILE* fp = fopen(path, "wb");
  if (!fp) { perror(path); return; }
  const uint32_t sr = 48000, frames = sr * seconds, bytes = frames * 2 * 2;
  auto u32 = [&](uint32_t v) { fwrite(&v, 4, 1, fp); };
  auto u16 = [&](uint16_t v) { fwrite(&v, 2, 1, fp); };
  fwrite("RIFF", 1, 4, fp); u32(36 + bytes); fwrite("WAVEfmt ", 1, 8, fp);
  u32(16); u16(1); u16(2); u32(sr); u32(sr * 4); u16(4); u16(16);
  fwrite("data", 1, 4, fp); u32(bytes);
  for (uint32_t b = 0; b < frames / 48; b++) {
    wl::run_scenario(wl::S_HICHORD_MAX);
    const int32_t* o = wl::output_block();
    for (int i = 0; i < 96; i++) u16((uint16_t)(int16_t)(o[i] >> 16));
  }
  fclose(fp);
}

int main(int argc, char** argv) {
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
  wl::init();
  bool csv = argc > 1 && strcmp(argv[1], "--csv") == 0;
  double base = ns_per_sample([] { wl::run_module(wl::M_BASE); });
  if (csv) printf("kind,name,ns_per_sample,net_ns_per_sample\n");
  else printf("%-36s %10s %10s %9s\n", "modulo", "ns/amostra", "liquido", "% tempo");
  for (int m = 0; m < wl::M_COUNT; m++) {
    double ns = ns_per_sample([m] { wl::run_module(m); });
    bool copies = m != wl::M_OSC_SAW && m != wl::M_OSC_FM && m != wl::M_OSC_SAMPLE && m != wl::M_BASE;
    double net = copies ? ns - base : ns;
    if (csv) printf("module,%s,%.3f,%.3f\n", wl::kModuleNames[m], ns, net);
    else printf("%-36s %10.2f %10.2f %8.3f%%\n", wl::kModuleNames[m], ns, net, 100 * net / kNsPerSampleRealtime);
  }
  bool finite = true;
  for (int s = 0; s < wl::S_COUNT; s++) {
    double ns = ns_per_sample([s, &finite] { wl::run_scenario(s); finite &= wl::output_finite(); });
    if (csv) printf("scenario,%s,%.3f,%.3f\n", wl::kScenarioNames[s], ns, ns);
    else printf("%-36s %10.2f %10s %8.3f%%\n", wl::kScenarioNames[s], ns, "", 100 * ns / kNsPerSampleRealtime);
  }
  if (argc > 2) write_wav(argv[2], 6);
  fprintf(stderr, "checksum %08x, saida finita: %s\n", wl::checksum(), finite ? "sim" : "NAO");
  return finite ? 0 : 1;
}
