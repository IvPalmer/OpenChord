#include "oled.h"

#include <string.h>

#include "board_pins.h"
#include "esp_log.h"

// O módulo de 1,3" costuma vir com SH1106 (132 colunas, imagem começa na coluna 2). Para um
// SSD1306 de 0,96", troque para 0.
#ifndef OLED_SH1106
#define OLED_SH1106 1
#endif

static const char* TAG = "oled";
static i2c_master_dev_handle_t s_dev = nullptr;

static bool cmds(const uint8_t* c, size_t n) {
  uint8_t buf[32];
  buf[0] = 0x00;  // byte de controle: comandos
  memcpy(buf + 1, c, n);
  return i2c_master_transmit(s_dev, buf, n + 1, 50) == ESP_OK;
}

bool oled_init(i2c_master_bus_handle_t bus) {
  i2c_device_config_t dev = {};
  dev.dev_addr_length = I2C_ADDR_BIT_LEN_7;
  dev.device_address = OLED_I2C_ADDR;
  dev.scl_speed_hz = 400000;
  if (i2c_master_bus_add_device(bus, &dev, &s_dev) != ESP_OK) return false;
  if (i2c_master_probe(bus, OLED_I2C_ADDR, 50) != ESP_OK) {
    ESP_LOGE(TAG, "nenhum OLED em 0x%02X", OLED_I2C_ADDR);
    return false;
  }
  static const uint8_t init[] = {
      0xAE,        // desliga
      0xD5, 0x80,  // clock
      0xA8, 0x3F,  // 64 linhas
      0xD3, 0x00,  // sem deslocamento vertical
      0x40,        // linha inicial 0
#if OLED_SH1106
      0xAD, 0x8B,  // bomba de carga do SH1106
#else
      0x8D, 0x14,  // bomba de carga do SSD1306
      0x20, 0x02,  // endereçamento por página
#endif
      0xA1,        // espelha colunas (conector em cima)
      0xC8,        // varre de baixo para cima
      0xDA, 0x12,  // pinos COM
      0x81, kOledContrast,  // contraste
      0xD9, 0xF1,  // pré-carga
      0xDB, 0x40,  // VCOMH
      0xA4, 0xA6,  // segue a RAM, não invertido
      0xAF,        // liga
  };
  if (!cmds(init, sizeof init)) {
    ESP_LOGE(TAG, "falha ao iniciar o OLED");
    return false;
  }
  return true;
}

void oled_draw(const uint8_t* fb) {
  if (!s_dev) return;
  const uint8_t col = OLED_SH1106 ? 2 : 0;
  uint8_t data[129];
  data[0] = 0x40;  // byte de controle: dados
  for (int page = 0; page < 8; page++) {
    const uint8_t at[] = {(uint8_t)(0xB0 | page), (uint8_t)(col & 0x0F), (uint8_t)(0x10 | (col >> 4))};
    cmds(at, sizeof at);
    memcpy(data + 1, fb + page * 128, 128);
    i2c_master_transmit(s_dev, data, sizeof data, 50);
  }
}

void oled_power(bool on) {
  if (!s_dev) return;
  const uint8_t c[] = {(uint8_t)(on ? 0xAF : 0xAE)};
  cmds(c, sizeof c);
}

void oled_contrast(uint8_t level) {
  if (!s_dev) return;
  const uint8_t c[] = {0x81, level};
  cmds(c, sizeof c);
}
