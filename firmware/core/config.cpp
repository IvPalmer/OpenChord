#include "config.h"

namespace openchord {

void config_7_keys(Config& c) {
  c = Config();
  c.num_keys = 7;
  for (uint8_t i = 0; i < 7; i++) c.keys[i] = {i, i, 0};
}

void config_14_keys(Config& c) {
  c = Config();
  c.num_keys = 14;
  static const uint8_t upper[7] = {7, 8, 10, 11, 12, 13, 14};  // pula o C9 (bateria)
  for (uint8_t i = 0; i < 7; i++) {
    c.keys[i] = {i, i, 0};
    c.keys[7 + i] = {upper[i], i, 1};
  }
}

}  // namespace openchord
