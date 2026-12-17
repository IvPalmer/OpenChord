#include "update.h"

#include <string.h>

namespace openchord {
namespace usb {

// CRC-32 IEEE refletido, o mesmo do zlib.crc32 do Python. Bit a bit: os quadros têm até 2 KB.
uint32_t crc32(const uint8_t* p, int n, uint32_t crc) {
  crc = ~crc;
  for (int i = 0; i < n; i++) {
    crc ^= p[i];
    for (int b = 0; b < 8; b++) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
  }
  return ~crc;
}

// ------------------------------------------------------------------ SHA-256 (FIPS 180-4)
static const uint32_t kK[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};

static inline uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }

void Sha256::reset() {
  static const uint32_t h0[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                                 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  memcpy(h_, h0, sizeof h_);
  bytes_ = 0;
  used_ = 0;
}

void Sha256::block(const uint8_t* p) {
  uint32_t w[64];
  for (int i = 0; i < 16; i++)
    w[i] = (uint32_t)p[4 * i] << 24 | (uint32_t)p[4 * i + 1] << 16 | (uint32_t)p[4 * i + 2] << 8 | p[4 * i + 3];
  for (int i = 16; i < 64; i++) {
    uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
    uint32_t s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
    w[i] = w[i - 16] + s0 + w[i - 7] + s1;
  }
  uint32_t a = h_[0], b = h_[1], c = h_[2], d = h_[3], e = h_[4], f = h_[5], g = h_[6], h = h_[7];
  for (int i = 0; i < 64; i++) {
    uint32_t t1 = h + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + kK[i] + w[i];
    uint32_t t2 = (rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
    h = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
  }
  h_[0] += a; h_[1] += b; h_[2] += c; h_[3] += d; h_[4] += e; h_[5] += f; h_[6] += g; h_[7] += h;
}

void Sha256::update(const uint8_t* p, int n) {
  bytes_ += (uint64_t)n;
  while (n > 0) {
    int k = 64 - used_ < n ? 64 - used_ : n;
    memcpy(buf_ + used_, p, (size_t)k);
    used_ += k;
    p += k;
    n -= k;
    if (used_ == 64) {
      block(buf_);
      used_ = 0;
    }
  }
}

void Sha256::final(uint8_t out[32]) {
  uint64_t bits = bytes_ * 8;
  uint8_t pad = 0x80;
  update(&pad, 1);
  uint8_t zero = 0;
  while (used_ != 56) update(&zero, 1);
  uint8_t len[8];
  for (int i = 0; i < 8; i++) len[i] = (uint8_t)(bits >> (56 - 8 * i));
  update(len, 8);
  for (int i = 0; i < 8; i++) {
    out[4 * i] = (uint8_t)(h_[i] >> 24);
    out[4 * i + 1] = (uint8_t)(h_[i] >> 16);
    out[4 * i + 2] = (uint8_t)(h_[i] >> 8);
    out[4 * i + 3] = (uint8_t)h_[i];
  }
}

// ------------------------------------------------------------------ quadros
static inline uint32_t rd32(const uint8_t* p) {
  return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static inline void wr32(uint8_t* p, uint32_t v) {
  p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}

int frame_encode(uint8_t type, uint8_t seq, const uint8_t* payload, int len, uint8_t* out, int max) {
  if (len < 0 || len > kMaxPayload || kHeader + len + kTrailer > max) return 0;
  out[0] = kSync0;
  out[1] = kSync1;
  out[2] = type;
  out[3] = seq;
  out[4] = (uint8_t)len;
  out[5] = (uint8_t)(len >> 8);
  if (len) memcpy(out + kHeader, payload, (size_t)len);
  wr32(out + kHeader + len, crc32(out + 2, 4 + len));
  return kHeader + len + kTrailer;
}

void FrameParser::drop(int n) {
  if (n >= len_) {
    len_ = 0;
    return;
  }
  memmove(buf_, buf_ + n, (size_t)(len_ - n));
  len_ -= n;
}

void FrameParser::feed(const uint8_t* p, int n, Handler on_frame, void* arg) {
  while (n > 0) {
    int k = (int)sizeof buf_ - len_ < n ? (int)sizeof buf_ - len_ : n;
    memcpy(buf_ + len_, p, (size_t)k);
    len_ += k;
    p += k;
    n -= k;
    for (;;) {
      // Começo do quadro: pula até o primeiro A5 seguido de 5A.
      int s = 0;
      while (s < len_ && buf_[s] != kSync0) s++;
      drop(s);
      if (len_ < 2) break;
      if (buf_[1] != kSync1) { drop(1); continue; }
      if (len_ < kHeader) break;
      int plen = buf_[4] | buf_[5] << 8;
      if (plen > kMaxPayload) { drop(1); continue; }
      int total = kHeader + plen + kTrailer;
      if (len_ < total) break;
      if (crc32(buf_ + 2, 4 + plen) != rd32(buf_ + kHeader + plen)) {
        bad_crc_++;
        drop(1);  // pode ter sido um A5 5A no meio do lixo: procura de novo a partir do próximo byte
        continue;
      }
      on_frame(arg, buf_[2], buf_[3], buf_ + kHeader, plen);
      drop(total);
    }
  }
}

// ------------------------------------------------------------------ máquina de estados
void Updater::init(UpdateTarget* target, UpdateLink* link) {
  target_ = target;
  link_ = link;
  state_ = kUpIdle;
  size_ = received_ = 0;
  reboot_ = false;
}

void Updater::feed(const uint8_t* p, int n, uint32_t now_ms) {
  now_ms_ = now_ms;
  parser_.feed(p, n, &Updater::on_frame, this);
}

void Updater::tick(uint32_t now_ms) {
  now_ms_ = now_ms;
  if (state_ == kUpReceiving && now_ms - last_ms_ >= kTimeoutMs) {
    cancel();
    timeouts_++;
  }
}

void Updater::on_frame(void* self, uint8_t type, uint8_t seq, const uint8_t* payload, int len) {
  static_cast<Updater*>(self)->handle(type, seq, payload, len);
}

void Updater::cancel() {
  if (state_ == kUpReceiving) target_->abort();
  state_ = kUpIdle;
  size_ = received_ = 0;
}

void Updater::reply(uint8_t type, uint8_t seq, Status st, uint32_t value) {
  uint8_t pl[5] = {st, 0, 0, 0, 0};
  wr32(pl + 1, value);
  uint8_t out[kHeader + 5 + kTrailer];
  int n = frame_encode((uint8_t)(type | kFrameReply), seq, pl, 5, out, (int)sizeof out);
  link_->send(out, n);
}

void Updater::hello(uint8_t seq) {
  uint8_t pl[10 + 32] = {};
  pl[0] = kStOk;
  pl[1] = kProtoVersion;
  pl[2] = state_;
  pl[3] = target_->pending_verify() ? 1 : 0;
  pl[4] = (uint8_t)kMaxChunk;
  pl[5] = (uint8_t)(kMaxChunk >> 8);
  wr32(pl + 6, target_->slot_size());
  const char* v = target_->version();
  int n = 0;
  while (v && v[n] && n < 32) {
    pl[10 + n] = (uint8_t)v[n];
    n++;
  }
  uint8_t out[kHeader + sizeof pl + kTrailer];
  int k = frame_encode(kFrameHello | kFrameReply, seq, pl, 10 + n, out, (int)sizeof out);
  link_->send(out, k);
}

void Updater::handle(uint8_t type, uint8_t seq, const uint8_t* payload, int len) {
  last_ms_ = now_ms_;
  switch (type) {
    case kFrameHello:
      hello(seq);
      return;

    case kFrameBegin: {
      if (len < 36) return reply(type, seq, kStBadLen, 0);
      // Depois de END a próxima imagem já está marcada para o boot: só depois de reiniciar.
      if (state_ == kUpReady) return reply(type, seq, kStState, 0);
      if (state_ == kUpReceiving) cancel();  // o host recomeçou
      uint32_t size = rd32(payload);
      uint32_t slot = target_->slot_size();
      if (size == 0 || size > slot) return reply(type, seq, kStSize, slot);
      if (!target_->begin(size)) return reply(type, seq, kStFlash, 0);
      memcpy(want_, payload + 4, 32);
      sha_.reset();
      size_ = size;
      received_ = 0;
      state_ = kUpReceiving;
      return reply(type, seq, kStOk, 0);
    }

    case kFrameData: {
      if (state_ != kUpReceiving) return reply(type, seq, kStState, 0);
      if (len < 5) return reply(type, seq, kStBadLen, received_);
      uint32_t off = rd32(payload);
      int n = len - 4;
      if ((uint64_t)off + (uint64_t)n > size_) return reply(type, seq, kStSize, size_);
      if (off < received_ && off + (uint32_t)n <= received_)
        return reply(type, seq, kStOk, received_);  // repetido (a resposta anterior se perdeu)
      if (off != received_) return reply(type, seq, kStOffset, received_);
      if (!target_->write(payload + 4, n)) {
        cancel();
        return reply(type, seq, kStFlash, 0);
      }
      sha_.update(payload + 4, n);
      received_ += (uint32_t)n;
      return reply(type, seq, kStOk, received_);
    }

    case kFrameEnd: {
      if (state_ != kUpReceiving) return reply(type, seq, kStState, 0);
      if (received_ != size_) return reply(type, seq, kStSize, received_);  // cortada: espera o resto
      uint8_t got[32];
      sha_.final(got);
      if (memcmp(got, want_, 32) != 0) {
        cancel();
        return reply(type, seq, kStHash, 0);
      }
      if (!target_->finish()) {
        state_ = kUpIdle;  // finish já descartou a gravação
        return reply(type, seq, kStFlash, 0);
      }
      state_ = kUpReady;
      return reply(type, seq, kStOk, received_);
    }

    case kFrameAbort:
      cancel();
      return reply(type, seq, kStOk, 0);

    case kFrameReboot:
      cancel();
      reboot_ = true;
      return reply(type, seq, kStOk, 0);

    default:
      return reply(type, seq, kStUnknown, 0);
  }
}

}  // namespace usb
}  // namespace openchord
