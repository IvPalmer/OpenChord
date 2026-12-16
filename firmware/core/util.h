// Utilitários pequenos do núcleo: sem alocação e sem stdio.
#pragma once
#include <stdint.h>

#include <initializer_list>

namespace openchord {

inline int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline int wrap12(int v) { return ((v % 12) + 12) % 12; }

// Monta texto num buffer fixo, sempre terminado em zero.
class StrBuf {
 public:
  StrBuf(char* out, int max) : out_(out), max_(max) {
    if (max_ > 0) out_[0] = 0;
  }
  StrBuf& add(const char* s) {
    while (s && *s) put(*s++);
    return *this;
  }
  StrBuf& put(char ch) {
    if (len_ + 1 < max_) { out_[len_++] = ch; out_[len_] = 0; }
    return *this;
  }
  StrBuf& add_int(int v) {
    char tmp[12];
    int n = 0;
    bool neg = v < 0;
    unsigned u = neg ? (unsigned)(-(long)v) : (unsigned)v;
    do { tmp[n++] = (char)('0' + u % 10); u /= 10; } while (u && n < 11);
    if (neg) put('-');
    while (n) put(tmp[--n]);
    return *this;
  }
  StrBuf& add_signed(int v) {  // "+1", "0", "-2"
    if (v > 0) put('+');
    return add_int(v);
  }
  int len() const { return len_; }

 private:
  char* out_;
  int max_;
  int len_ = 0;
};

}  // namespace openchord
