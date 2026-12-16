// OLED 128×64 I2C. O framebuffer do núcleo já vem no formato de páginas do controlador
// (byte = página·128 + x, bit = y % 8), então a escrita é uma cópia por página.
#pragma once
#include <stdint.h>

#include "driver/i2c_master.h"

bool oled_init(i2c_master_bus_handle_t bus);
void oled_draw(const uint8_t* fb);
// Energia: desligar (0xAE; o painel e a bomba de carga param, a RAM fica) e o contraste (0x81),
// baixo para escurecer.
void oled_power(bool on);
void oled_contrast(uint8_t level);
static constexpr uint8_t kOledContrast = 0xCF;
static constexpr uint8_t kOledContrastDim = 0x08;
