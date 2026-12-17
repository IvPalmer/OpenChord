// Aparelho de mentira para testar firmware/tools/openchord_update.py sem placa: o mesmo Updater da
// placa, lendo quadros da entrada padrão e respondendo na saída padrão, com uma partição de memória.
// No REBOOT grava a imagem aceita em <saída> e termina.
//   ota_device <saída> [--lose N]   (--lose: perde uma resposta a cada N, para o host repetir)
//   ota_device <saída> --log        (mistura linhas de log na saída, como a CDC da placa)
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include <chrono>
#include <vector>

#include "update.h"

using namespace openchord::usb;

struct MemTarget : UpdateTarget {
  std::vector<uint8_t> slot, committed;
  bool open = false;
  uint32_t slot_size() override { return 3u << 20; }  // como as partições ota_0/ota_1 da placa
  bool begin(uint32_t) override { slot.clear(); open = true; return true; }
  bool write(const uint8_t* p, int n) override {
    if (!open || (slot.empty() && p[0] != 0xE9)) return false;  // como o esp_ota_write: só imagem do IDF
    slot.insert(slot.end(), p, p + n);
    return true;
  }
  bool finish() override { open = false; committed = slot; return true; }
  void abort() override { open = false; slot.clear(); }
  bool pending_verify() override { return false; }
  const char* version() override { return "ota_device"; }
};

struct StdoutLink : UpdateLink {
  int lose = 0, count = 0;
  bool log = false;
  void send(const uint8_t* p, int n) override {
    count++;
    if (lose && count % lose == 0) return;
    if (log) {
      const char* line = "I (42) openchord: CPU: controle 3.1%, áudio 1.4% \xc2\xa5Z\r\n";
      (void)!write(1, line, strlen(line));
    }
    while (n > 0) {
      ssize_t k = write(1, p, (size_t)n);
      if (k <= 0) return;
      p += k;
      n -= (int)k;
    }
  }
};

int main(int argc, char** argv) {
  if (argc < 2) {
    fprintf(stderr, "uso: ota_device <saída> [--lose N] [--log]\n");
    return 2;
  }
  StdoutLink link;
  for (int i = 2; i < argc; i++) {
    if (!strcmp(argv[i], "--lose") && i + 1 < argc) link.lose = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--log")) link.log = true;
  }
  MemTarget target;
  Updater up;
  up.init(&target, &link);
  auto t0 = std::chrono::steady_clock::now();
  uint8_t buf[4096];
  for (;;) {
    ssize_t n = read(0, buf, sizeof buf);
    if (n <= 0) return 1;  // o host fechou sem pedir REBOOT
    uint32_t now = (uint32_t)std::chrono::duration_cast<std::chrono::milliseconds>(
                       std::chrono::steady_clock::now() - t0).count();
    up.feed(buf, (int)n, now);
    up.tick(now);
    if (up.reboot_requested()) {
      FILE* f = fopen(argv[1], "wb");
      if (!f) return 3;
      fwrite(target.committed.data(), 1, target.committed.size(), f);
      fclose(f);
      return 0;
    }
  }
}
