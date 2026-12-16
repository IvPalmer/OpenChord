// OLED 128×64 I2C. O framebuffer do núcleo já vem no formato de páginas do controlador
// (byte = página·128 + x, bit = y % 8), então a escrita é uma cópia por página.
#pragma once
#include <stdint.h>

#include "driver/i2c_master.h"

bool oled_init(i2c_master_bus_handle_t bus);
void oled_draw(const uint8_t* fb);
