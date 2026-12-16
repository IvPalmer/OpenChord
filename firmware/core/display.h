// Tela de 128×64, 1 bit por pixel, no formato de páginas do SSD1306/SH1106: byte = página × 128
// + x, bit = y % 8. O núcleo desenha; a placa manda os bytes por I2C e o simulador, para um canvas.
#pragma once
#include <stdint.h>

namespace openchord {

const uint8_t* font_rows(char ch);  // 7 linhas de 5 bits (font5x7.cpp)

class Display {
 public:
  static constexpr int kW = 128, kH = 64;
  static constexpr int kBytes = kW * kH / 8;

  void clear() {
    for (auto& b : fb_) b = 0;
  }
  void pixel(int x, int y, bool on = true) {
    if (x < 0 || y < 0 || x >= kW || y >= kH) return;
    uint8_t& b = fb_[(y >> 3) * kW + x];
    uint8_t m = (uint8_t)(1u << (y & 7));
    b = on ? (uint8_t)(b | m) : (uint8_t)(b & ~m);
  }
  bool get(int x, int y) const {
    if (x < 0 || y < 0 || x >= kW || y >= kH) return false;
    return (fb_[(y >> 3) * kW + x] >> (y & 7)) & 1;
  }
  void fill(int x, int y, int w, int h, bool on = true) {
    for (int j = y; j < y + h; j++)
      for (int i = x; i < x + w; i++) pixel(i, j, on);
  }
  void frame(int x, int y, int w, int h) {
    fill(x, y, w, 1); fill(x, y + h - 1, w, 1); fill(x, y, 1, h); fill(x + w - 1, y, 1, h);
  }
  static int text_width(const char* s, int scale = 1);
  // Escreve s com o canto de cima à esquerda em (x, y). Devolve a largura usada.
  int text(int x, int y, const char* s, int scale = 1, bool on = true);
  // Texto com fundo aceso e letras apagadas (rótulo invertido).
  int label(int x, int y, const char* s);

  const uint8_t* buffer() const { return fb_; }

 private:
  uint8_t fb_[kBytes] = {};
};

struct EngineState;
struct InputState;
// Marca de andamento (semínima = bpm) alinhada à direita na linha y. Devolve o x onde começa.
int tempo_mark(Display& d, int y, int bpm);
// Desenha a tela principal a partir do estado da lógica e da entrada.
void draw_ui(Display& d, const EngineState& e, const InputState& in, bool flats);

}  // namespace openchord
