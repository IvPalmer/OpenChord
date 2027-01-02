// HAL da placa: GPIO, CD74HC4067 (contatos como nível, bateria pelo ADC1) e eixos do joystick, com a
// calibração de fábrica do ADC, e os dados do usuário na NVS. Implementa openchord::Hal; o núcleo não sabe que está num
// ESP32-P4.
#pragma once
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_oneshot.h"
#include "hal.h"
#include "usb_dev.h"

class EspHal final : public openchord::Hal {
 public:
  void init();
  void mux_select(uint8_t channel, bool pull_up) override;
  uint16_t mux_read_raw() override;
  uint16_t raw_to_mv(uint16_t raw) override;
  uint16_t joy_read_raw(uint8_t axis) override;
  bool gpio_level(openchord::Pin pin) override;
  int storage_read(openchord::StoreArea area, uint8_t* buf, int max) override;
  bool storage_write(openchord::StoreArea area, const uint8_t* buf, int len) override;
  // Um computador montou o aparelho e o barramento não está suspenso (usb_dev.cpp). Bloqueia o repouso.
  bool usb_host_connected() override { return ::usb_host_connected(); }

 private:
  adc_oneshot_unit_handle_t adc_ = nullptr;
  adc_cali_handle_t cali_ = nullptr;
  adc_channel_t ch_sig_{}, ch_joy_[2]{};
  bool contact_ = false;  // o canal selecionado é um contato seco (lido como nível, sem o ADC)
};
