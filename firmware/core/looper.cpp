#include "looper.h"

#include <stdlib.h>
#include <string.h>

#include "util.h"

namespace openchord {

static constexpr uint32_t kBarUnits = 11520000;  // quadros × BPM de um compasso: 4 × 60 × 48 000
static constexpr float kScale = 16384.f;          // int16 por 1,0 (±32767 = ±2,0)
static constexpr float kRamp = 1.f / 240.f;       // rampa dos ganhos: 5 ms de 0 a 1
static constexpr float kLimRelease = 1.f / 2400.f;  // soltura do limitador, ~50 ms
static constexpr uint32_t kFoldPerBlock = 4096;   // quadros dobrados por bloco
static constexpr int kRestorePerBlock = 4;        // pedaços copiados de volta por bloco

uint32_t loop_bar_frames(int bars, int bpm) {
  if (bars <= 0 || bpm <= 0) return 0;
  return (uint32_t)(((uint64_t)bars * kBarUnits + (uint32_t)bpm / 2) / (uint32_t)bpm);
}

int loop_bars_near(uint32_t frames, int bpm) {
  if (bpm <= 0) return 1;
  int n = (int)(((uint64_t)frames * (uint32_t)bpm + kBarUnits / 2) / kBarUnits);
  return n < 1 ? 1 : n;
}

int loop_bars_fit(uint32_t frames, int bpm) {
  if (bpm <= 0) return 0;
  int n = (int)((uint64_t)frames * (uint32_t)bpm / kBarUnits);
  while (n > 0 && loop_bar_frames(n, bpm) > frames) n--;  // o arredondamento não passa do fim
  return n;
}

static inline bool bit(const uint32_t* m, uint32_t c) { return (m[c >> 5] >> (c & 31)) & 1u; }
static inline void set_bit(uint32_t* m, uint32_t c) { m[c >> 5] |= 1u << (c & 31); }
static inline void clr_bit(uint32_t* m, uint32_t c) { m[c >> 5] &= ~(1u << (c & 31)); }

static inline int16_t sat16(int32_t v) { return (int16_t)(v > 32767 ? 32767 : (v < -32768 ? -32768 : v)); }
static inline int32_t to16(float x) {
  float s = x * kScale;
  if (s > 65535.f) s = 65535.f;  // ±4: a soma com o que está lá satura do mesmo jeito
  if (s < -65535.f) s = -65535.f;
  return (int32_t)(s + (s >= 0.f ? 0.5f : -0.5f));
}

Looper::~Looper() { free(mem_); }

bool Looper::alloc(int seconds) {
  if (mem_) return true;
  if (seconds <= 0) return false;
  seconds = clampi(seconds, kLoopSecondsMin, kLoopSecondsMax);
  uint32_t cap = (uint32_t)seconds * 48000u;
  mem_ = (int16_t*)malloc((size_t)(kLoopTracks + 1) * cap * 2 * sizeof(int16_t));
  if (!mem_) return false;
  cap_ = cap;
  chunks_ = (cap_ + kLoopChunk - 1) / kLoopChunk;
  return true;
}

void Looper::reset() {
  clear_all();
  for (int t = 0; t < kLoopTracks; t++) {
    level_[t] = 1.f;
    pan_[t] = 0.f;
    mute_[t] = false;
    g_[t][0] = g_[t][1] = 1.f;
  }
  master_ = 1.f;
  out_ = 0.f;
  lim_ = 1.f;
  applied_ = limits_ = 0;
  bpm_ = 120;
  publish();
}

uint32_t Looper::chunk_frames(uint32_t c) const {
  uint32_t start = c * kLoopChunk;
  return cap_ - start < (uint32_t)kLoopChunk ? cap_ - start : (uint32_t)kLoopChunk;
}

float Looper::sample(int track, uint32_t frame, int ch) const {
  if (!mem_ || track < 0 || track >= kLoopTracks || frame >= cap_) return 0.f;
  if (!bit(valid_[track], frame / kLoopChunk)) return 0.f;
  return (float)track_ptr(track)[2 * frame + ch] / kScale;
}

// Uma gravação começa: ela é o que o desfazer desfaz.
void Looper::begin_take(int t, bool first) {
  rec_ = (uint8_t)t;
  undo_track_ = (int8_t)t;
  undo_first_ = first;
  for (int w = 0; w < kLoopMapWords; w++) {
    touched_[w] = 0;
    saved_[w] = valid_[t][w];
  }
}

// Primeira escrita no pedaço c nesta gravação: o que havia vai para o desfazer; um pedaço vazio é
// zerado.
void Looper::touch(int t, uint32_t c) {
  if (bit(touched_, c)) return;
  set_bit(touched_, c);
  int16_t* p = track_ptr(t) + c * kLoopChunk * 2;
  size_t bytes = chunk_frames(c) * 2 * sizeof(int16_t);
  if (bit(valid_[t], c)) {
    memcpy(undo_ptr() + c * kLoopChunk * 2, p, bytes);
  } else {
    memset(p, 0, bytes);
    set_bit(valid_[t], c);
    content_ = (uint8_t)(content_ | (1u << t));
  }
}

// Soma m quadros (dentro de um pedaço) na trilha t a partir de pos.
void Looper::write(int t, uint32_t pos, const float* L, const float* R, uint32_t m) {
  touch(t, pos / kLoopChunk);
  int16_t* d = track_ptr(t) + 2 * pos;
  for (uint32_t j = 0; j < m; j++) {
    d[2 * j] = sat16(d[2 * j] + to16(L[j]));
    d[2 * j + 1] = sat16(d[2 * j + 1] + to16(R[j]));
  }
}

// A primeira gravação vira um loop de len quadros. O que passou de len (fechar para baixo) é somado
// no começo, aos poucos (step_fold), atrás da posição que toca.
void Looper::close(uint32_t len, bool stop) {
  if (pos_ > len) {
    fold_track_ = rec_;
    fold_n_ = pos_ - len;
    fold_i_ = 0;
    pos_ -= len;
  } else if (pos_ == len) {
    pos_ = 0;
  }
  len_ = len;
  target_ = 0;
  if (stop) {
    state_ = kLoopStopped;
    pos_ = played_ = 0;
    out_ = 0.f;
  } else if (pos_ < len_ && played_ < len_) {
    target_ = len_;  // fechou para cima: continua gravando até a barra
  } else {
    state_ = kLoopPlay;
    out_ = 1.f;
  }
}

void Looper::close_near(bool stop) {
  int nmax = loop_bars_fit(cap_, bpm_);
  int n = clampi(loop_bars_near(pos_, bpm_), 1, nmax);
  close(loop_bar_frames(n, bpm_), stop);
}

void Looper::clear_all() {
  state_ = kLoopEmpty;
  len_ = target_ = pos_ = played_ = 0;
  memset(valid_, 0, sizeof valid_);
  content_ = 0;
  undo_track_ = restore_track_ = -1;
  undo_first_ = take_wait_ = false;
  fold_n_ = fold_i_ = 0;
}

void Looper::clear_track(int t) {
  mute_[t] = false;
  if (state_ == kLoopRec) {  // a primeira gravação é o loop inteiro
    clear_all();
    return;
  }
  if (rec_ == t && state_ == kLoopDub) {
    state_ = kLoopPlay;
    take_wait_ = false;
  }
  memset(valid_[t], 0, sizeof valid_[t]);
  content_ = (uint8_t)(content_ & ~(1u << t));
  if (undo_track_ == t) undo_track_ = -1;
  if (restore_track_ == t) restore_track_ = -1;
  if (fold_track_ == t) fold_n_ = fold_i_ = 0;
  if (!content_) clear_all();
}

void Looper::undo() {
  if (undo_track_ < 0) return;
  if (state_ == kLoopRec || undo_first_) {
    clear_all();
    return;
  }
  if (state_ == kLoopDub) state_ = kLoopPlay;  // para de gravar e descarta o que entrou
  int t = undo_track_;
  bool any = false, copy = false;
  for (int w = 0; w < kLoopMapWords; w++) {
    valid_[t][w] = saved_[w];
    restore_[w] = touched_[w] & saved_[w];
    any = any || saved_[w];
    copy = copy || restore_[w];
  }
  if (any) content_ = (uint8_t)(content_ | (1u << t));
  else content_ = (uint8_t)(content_ & ~(1u << t));
  undo_track_ = -1;
  take_wait_ = false;
  restore_track_ = copy ? (int8_t)t : (int8_t)-1;
  restore_word_ = 0;
  if (!content_) clear_all();
}

void Looper::command(uint8_t op, uint8_t track, int value) {
  applied_++;
  if (!mem_) {
    publish();
    return;
  }
  int t = track < kLoopTracks ? track : 0;
  switch (op) {
    case kLoopOpRec:
      if (state_ != kLoopEmpty) break;
      begin_take(t, true);
      state_ = kLoopRec;
      if (value > 0) {
        int n = clampi(value, 1, loop_bars_fit(cap_, bpm_));
        target_ = loop_bar_frames(n, bpm_);
      }
      break;
    case kLoopOpClose:
      if (state_ != kLoopRec) break;
      if (target_ && value == 0) break;  // já fecha na barra (compassos fixos ou já fechado para cima)
      if (target_) close(target_ > pos_ ? target_ : pos_, true);
      else close_near(value != 0);
      break;
    case kLoopOpDub:
      if (state_ != kLoopPlay) break;
      state_ = kLoopDub;
      rec_ = (uint8_t)t;
      if (restore_track_ >= 0) take_wait_ = true;  // começa quando a cópia do desfazer acabar
      else begin_take(t, false);
      break;
    case kLoopOpPunchOut:
      if (state_ == kLoopDub) state_ = kLoopPlay;
      if (take_wait_) take_wait_ = false;
      break;
    case kLoopOpPlay:
      if (state_ != kLoopStopped) break;
      state_ = kLoopPlay;
      pos_ = played_ = 0;
      out_ = 1.f;
      break;
    case kLoopOpStop:
      if (state_ == kLoopRec) close_near(true);
      else if (state_ == kLoopPlay || state_ == kLoopDub) state_ = kLoopStopped;  // a saída desce em 5 ms
      take_wait_ = false;
      break;
    case kLoopOpClear: clear_track(t); break;
    case kLoopOpClearAll:
      clear_all();
      for (bool& m : mute_) m = false;
      break;
    case kLoopOpUndo: undo(); break;
    case kLoopOpLevel: level_[t] = (float)clampi(value, 0, 100) / 100.f; break;
    case kLoopOpMute: mute_[t] = value != 0; break;
    case kLoopOpPan: pan_[t] = (float)clampi(value, -kLoopPanMax, kLoopPanMax) / kLoopPanMax; break;
    case kLoopOpMaster: master_ = (float)clampi(value, 0, 100) / 100.f; break;
    default: break;
  }
  publish();
}

// Dobra até kFoldPerBlock quadros do que passou da barra no começo do loop.
void Looper::step_fold() {
  if (fold_i_ >= fold_n_) return;
  uint32_t m = fold_n_ - fold_i_ < kFoldPerBlock ? fold_n_ - fold_i_ : kFoldPerBlock;
  int16_t* p = track_ptr(fold_track_);
  for (uint32_t k = fold_i_; k < fold_i_ + m; k++) {
    uint32_t s = 2 * (len_ + k), d = 2 * k;
    p[d] = sat16(p[d] + p[s]);
    p[d + 1] = sat16(p[d + 1] + p[s + 1]);
  }
  fold_i_ += m;
  if (fold_i_ >= fold_n_) fold_n_ = fold_i_ = 0;
}

// Copia de volta até kRestorePerBlock pedaços do desfazer. Até lá a reprodução lê do buffer de
// desfazer os pedaços que faltam.
void Looper::step_restore() {
  if (restore_track_ < 0) return;
  int done = 0;
  int16_t* tp = track_ptr(restore_track_);
  int16_t* up = undo_ptr();
  while (restore_word_ < (uint32_t)kLoopMapWords && done < kRestorePerBlock) {
    uint32_t w = restore_[restore_word_];
    if (!w) {
      restore_word_++;
      continue;
    }
    int b = 0;
    while (!((w >> b) & 1u)) b++;
    uint32_t c = restore_word_ * 32 + (uint32_t)b;
    memcpy(tp + c * kLoopChunk * 2, up + c * kLoopChunk * 2, chunk_frames(c) * 2 * sizeof(int16_t));
    clr_bit(restore_, c);
    done++;
  }
  if (restore_word_ >= (uint32_t)kLoopMapWords) {
    restore_track_ = -1;
    if (take_wait_ && state_ == kLoopDub) begin_take(rec_, false);
    take_wait_ = false;
  }
}

// Ganho alvo de cada trilha em L e R: nível × loop, mudo, e o pan como balanço (só no fone).
void Looper::mix_targets(bool stereo, float (*gt)[2]) const {
  for (int t = 0; t < kLoopTracks; t++) {
    float g = mute_[t] ? 0.f : level_[t] * master_;
    float p = stereo ? pan_[t] : 0.f;
    gt[t][0] = g * (p > 0.f ? 1.f - p : 1.f);
    gt[t][1] = g * (p < 0.f ? 1.f + p : 1.f);
  }
}

void Looper::process(float* L, float* R, int n, bool stereo) {
  if (!mem_ || n <= 0) return;
  if (n > kLoopBlock) n = kLoopBlock;
  step_fold();
  step_restore();
  float gt[kLoopTracks][2];
  mix_targets(stereo, gt);
  int i = 0;
  if (state_ == kLoopRec) {
    // Primeira gravação: nada toca ainda. Fecha sozinha na barra (target_) ou no fim da memória, e o
    // resto do bloco já toca do quadro 0.
    while (i < n && state_ == kLoopRec) {
      uint32_t end = target_ ? target_ : cap_;
      uint32_t m = (uint32_t)(n - i);
      uint32_t left = kLoopChunk - pos_ % kLoopChunk;
      if (m > left) m = left;
      if (m > end - pos_) m = end - pos_;
      write(rec_, pos_, L + i, R + i, m);
      pos_ += m;
      played_ += m;
      i += (int)m;
      if (pos_ < end) continue;
      if (target_) {
        close(target_, false);
      } else {
        limits_++;
        close(loop_bar_frames(loop_bars_fit(cap_, bpm_), bpm_), false);
      }
    }
  }
  bool playing = state_ == kLoopPlay || state_ == kLoopDub || (state_ == kLoopStopped && out_ > 0.f);
  if (i >= n || !playing || !len_) {
    for (int t = 0; t < kLoopTracks; t++) g_[t][0] = gt[t][0], g_[t][1] = gt[t][1];
    publish();
    return;
  }
  // Ganhos: de g_ até o alvo, no máximo kRamp por amostra; a saída desce ao parar.
  float g0[kLoopTracks][2], dg[kLoopTracks][2];
  float step = kRamp * (float)n;
  for (int t = 0; t < kLoopTracks; t++)
    for (int c = 0; c < 2; c++) {
      float d = clampf(gt[t][c] - g_[t][c], -step, step);
      g0[t][c] = g_[t][c];
      dg[t][c] = d / (float)n;
      g_[t][c] += d;
    }
  float o0 = out_, o1 = state_ == kLoopStopped ? clampf(out_ - step, 0.f, 1.f) : 1.f;
  float dout = (o1 - o0) / (float)n;
  out_ = o1;
  for (int j = 0; j < n; j++) mix_[0][j] = mix_[1][j] = 0.f;
  while (i < n) {
    uint32_t m = (uint32_t)(n - i);
    uint32_t left = kLoopChunk - pos_ % kLoopChunk;
    if (m > left) m = left;
    if (m > len_ - pos_) m = len_ - pos_;
    uint32_t c = pos_ / kLoopChunk;
    // As trilhas, antes da escrita: a que grava toca o que tinha (o que entra já soa ao vivo).
    for (int t = 0; t < kLoopTracks; t++) {
      if (!bit(valid_[t], c)) continue;
      float a0 = g0[t][0], a1 = g0[t][1], da = dg[t][0], db = dg[t][1];
      if (a0 == 0.f && a1 == 0.f && da == 0.f && db == 0.f) continue;
      const int16_t* s = (restore_track_ == t && bit(restore_, c) ? undo_ptr() : track_ptr(t)) + 2 * pos_;
      for (uint32_t j = 0; j < m; j++) {
        float k = (float)(i + (int)j + 1);
        mix_[0][i + j] += (float)s[2 * j] * (a0 + da * k);
        mix_[1][i + j] += (float)s[2 * j + 1] * (a1 + db * k);
      }
    }
    if (state_ == kLoopDub && !take_wait_) write(rec_, pos_, L + i, R + i, m);
    pos_ += m;
    played_ += m;
    if (pos_ >= len_) pos_ = 0;
    i += (int)m;
  }
  // Limitador de pico na soma das trilhas: teto 1,0, ataque instantâneo, soltura de ~50 ms.
  float lim = lim_;
  for (int j = 0; j < n; j++) {
    float o = (o0 + dout * (float)(j + 1)) * (1.f / kScale);
    float l = mix_[0][j] * o, r = mix_[1][j] * o;
    lim += (1.f - lim) * kLimRelease;
    float a = l < 0 ? -l : l, b = r < 0 ? -r : r;
    if (b > a) a = b;
    if (a * lim > 1.f) lim = 1.f / a;
    L[j] += l * lim;
    R[j] += r * lim;
  }
  lim_ = lim;
  if (state_ == kLoopStopped && out_ <= 0.f) pos_ = played_ = 0;  // parou: o play começa do quadro 0
  publish();
}

void Looper::publish() {
  pub_state_.store(state_, std::memory_order_relaxed);
  pub_rec_.store(rec_, std::memory_order_relaxed);
  pub_content_.store(content_, std::memory_order_relaxed);
  pub_undo_.store(undo_track_ >= 0 && state_ != kLoopEmpty, std::memory_order_relaxed);
  pub_len_.store(len_ ? len_ : target_, std::memory_order_relaxed);
  pub_played_.store(played_, std::memory_order_relaxed);
  pub_limits_.store(limits_, std::memory_order_relaxed);
  pub_lim_.store(lim_, std::memory_order_relaxed);
  pub_applied_.store(applied_, std::memory_order_release);
}

}  // namespace openchord
