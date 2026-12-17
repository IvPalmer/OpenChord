// Camada web: expõe o núcleo ao AudioWorklet. O aparelho roda inteiro dentro do worklet:
// a cada 48 amostras (1 ms a 48 kHz) um control_tick, como a tarefa de controle da placa.
#include "board_pins.h"
#include "device.h"
#include "sim_hal.h"
#include "theory.h"

using namespace openchord;

static Config g_cfg;
static SimHal g_hal;
static Device g_dev;
static float g_l[128], g_r[128];
static uint8_t g_midi[255];  // midi_pop só devolve mensagens inteiras (3 bytes, ou 1 no tempo real)
static int32_t g_debug[96];
static int g_until_tick = 0;

extern "C" {

void sim_init(int keys) {
  if (keys == 14) config_14_keys(g_cfg);
  else config_7_keys(g_cfg);
  // Looper: 8 s por trilha (7,68 MB com o desfazer), para caber nos 16 MB do WASM; a placa tem 20.
  g_cfg.loop_seconds = 8;
  g_hal.configure(g_cfg);
  g_dev.init(&g_hal, g_cfg);
  g_until_tick = 0;
}

float* sim_buf_l() { return g_l; }
float* sim_buf_r() { return g_r; }

void sim_process(int n) {
  if (n > 128) n = 128;
  int done = 0;
  while (done < n) {
    if (g_until_tick == 0) {
      // Desligado pela bateria crítica: a placa acorda a cada minuto e só religa acima de 3,5 V. Aqui
      // religa assim que o painel sobe a bateria até lá (carregando).
      if (g_dev.power_state() == kPowerOff && g_hal.battery_mv() >= kBatCriticalClearMv) g_dev.init(&g_hal, g_cfg);
      g_hal.tick();
      g_dev.control_tick();
      g_until_tick = 48;
    }
    int k = n - done < g_until_tick ? n - done : g_until_tick;
    g_dev.render(g_l + done, g_r + done, k);
    done += k;
    g_until_tick -= k;
  }
}

void sim_key(int k, int down) { g_hal.set_key(k, down != 0); }
void sim_fn(int f, int down) { g_hal.set_fn(f, down != 0); }
void sim_enc_sw(int down) { g_hal.set_enc_sw(down != 0); }
void sim_joy_sw(int down) { g_hal.set_joy_sw(down != 0); }
void sim_joystick(float x, float y) { g_hal.set_joystick(x, y); }
void sim_encoder(int dir) { g_hal.encoder_step(dir); }
void sim_battery(int mv) { g_hal.set_battery_mv(mv); }
void sim_jack(int inserted) { g_hal.set_jack(inserted != 0); }
// Um computador montou a USB (na placa, o TinyUSB da issue #7): o aparelho não dorme.
void sim_usb(int host) { g_hal.set_usb(host != 0); }

const uint8_t* sim_framebuffer() { return g_dev.framebuffer(); }
uint32_t sim_frame_id() { return g_dev.frame_id(); }
int sim_midi_pop() { return g_dev.midi_pop(g_midi, (int)sizeof g_midi); }
uint8_t* sim_midi_buf() { return g_midi; }

int sim_num_keys() { return g_cfg.num_keys; }
int sim_key_channel(int k) { return k >= 0 && k < g_cfg.num_keys ? g_cfg.keys[k].mux_channel : -1; }
int sim_key_degree(int k) {  // grau + 7 × oitava
  return k >= 0 && k < g_cfg.num_keys ? g_cfg.keys[k].degree + 7 * g_cfg.keys[k].octave : -1;
}
const char* sim_preset_name(int i) { return i >= 0 && i < kNumFactory ? kFactory[i].name : ""; }
const char* sim_scale_name(int i) { return i >= 0 && i < kNumScales ? kScales[i].name : ""; }

// Nome do som da camada, com "*" quando foi editado e não gravado.
const char* sim_sound_name(int layer) {
  static char buf[16];
  sound_label(g_dev.engine(), layer < 0 || layer >= kNumLayers ? 0 : layer, buf, sizeof buf);
  return buf;
}

// Memória do usuário, os mesmos blocos que a placa guarda na NVS: área 0 (kStoreSounds) os slots de
// som e os favoritos, área 1 (kStorePresets) P1–P4 e os tempos do SISTEMA, área 2 (kStoreSeq) os
// padrões do SEQ. A página copia o que tem no
// localStorage para sim_store_buf(área) e chama sim_store_load(área, n) antes do sim_init; o worklet
// devolve o bloco à página quando sim_store_writes(área) muda.
uint8_t* sim_store_buf(int area) { return g_hal.store_data(area); }
int sim_store_max() { return SimHal::kStoreSize; }
int sim_store_len(int area) { return g_hal.store_len(area); }
void sim_store_load(int area, int len) { g_hal.set_store_len(len, area); }
uint32_t sim_store_writes(int area) { return g_hal.store_writes(area); }

// Rótulo da direção dir (1–8, sentido horário a partir de cima) no modo do joystick map (JoyMap:
// 0 padrão, 1 empréstimo, 2 tensões, 3 expressão), das tabelas de theory.cpp. Mapa ou direção que
// não existem devolvem "".
// Legendas do clique do joystick (0) e do MODO (1) no modo m: vêm do firmware (control_hint).
const char* sim_hint(int control, int mode) { return control_hint(control, mode); }

const char* sim_dir_label(int map, int dir) {
  if (dir <= kDirCenter || dir >= kDirCount) return "";
  return joy_label(map, (JoyDir)dir);
}

// GPIOs da placa, na ordem que o painel usa.
int sim_pin(int which) {
  static const int kPins[] = {
      PIN_MUX_SIG, PIN_MUX_S0, PIN_MUX_S1, PIN_MUX_S2, PIN_MUX_S3, PIN_JOY_X, PIN_JOY_Y,
      PIN_ENC_A, PIN_ENC_B, PIN_ENC_SW, PIN_FN_GRAY, PIN_FN_YELLOW, PIN_FN_RED, PIN_JACK_DET,
      PIN_PCM_BCK, PIN_PCM_WS, PIN_PCM_DOUT, PIN_MIDI_TX, PIN_I2C_SDA, PIN_I2C_SCL, PIN_PA_CTRL,
      PIN_USB_DM, PIN_USB_DP,
  };
  return which >= 0 && which < (int)(sizeof kPins / sizeof kPins[0]) ? kPins[which] : -1;
}

// Estado para o painel de depuração. A ordem dos campos é a de app.js (DBG).
int32_t* sim_debug() {
  const InputState& in = g_dev.input();
  const EngineState& e = g_dev.engine();
  const Synth& s = g_dev.synth();
  int32_t* d = g_debug;
  int i = 0;
  d[i++] = g_hal.selected_channel();
  d[i++] = in.mux_pressed;
  d[i++] = in.mux_scanned;
  for (int c = 0; c < kMuxChannels; c++) d[i++] = in.mux_raw[c];
  int32_t gpio = 0;
  for (int p = 0; p < kPinCount; p++) gpio |= (in.gpio[p] ? 1 : 0) << p;
  d[i++] = gpio;
  d[i++] = (in.fn[0] ? 1 : 0) | (in.fn[1] ? 2 : 0) | (in.fn[2] ? 4 : 0);
  d[i++] = in.enc_sw;
  d[i++] = in.joy_sw;
  d[i++] = in.jack_inserted;
  d[i++] = in.joy_raw[0];
  d[i++] = in.joy_raw[1];
  d[i++] = (int32_t)(in.joy_x * 1000.f);
  d[i++] = (int32_t)(in.joy_y * 1000.f);
  d[i++] = in.joy_dir;
  d[i++] = in.battery_adc_mv;
  d[i++] = in.battery_mv;
  d[i++] = in.battery_pct;
  d[i++] = g_hal.battery_mv();
  d[i++] = s.active_voices(kLayerChord);
  d[i++] = s.active_voices(kLayerNote);
  d[i++] = (int32_t)(s.peak(0) * 1000.f);
  d[i++] = (int32_t)(s.peak(1) * 1000.f);
  d[i++] = (int32_t)s.clipped_samples();
  d[i++] = e.mode;
  d[i++] = e.hold;
  d[i++] = e.key;
  d[i++] = e.scale;
  d[i++] = e.note_octave;
  d[i++] = e.chord_octave;
  d[i++] = e.volume;
  d[i++] = e.sound[kLayerChord];
  d[i++] = e.sound[kLayerNote];
  d[i++] = e.chord_on;
  d[i++] = e.chord_latched;
  d[i++] = e.chord_n;
  for (int k = 0; k < kMaxChordNotes; k++) d[i++] = k < e.chord_n ? e.chord_notes[k] : -1;
  d[i++] = e.last_note;
  d[i++] = e.bend;
  d[i++] = e.vibrato;
  d[i++] = g_dev.speaker_enabled();
  d[i++] = (int32_t)g_dev.now_ms();
  d[i++] = (int32_t)g_dev.midi().sent_messages();
  int32_t keys = 0;
  for (int k = 0; k < g_cfg.num_keys; k++) keys |= (in.keys[k] ? 1 : 0) << k;
  d[i++] = keys;
  d[i++] = e.bright[kLayerChord];
  d[i++] = e.bright[kLayerNote];
  d[i++] = key_uses_flats(e.key, e.scale);
  d[i++] = e.chord_dir;
  d[i++] = e.bpm;
  d[i++] = e.clock_out;
  d[i++] = e.style;
  d[i++] = e.fx_on;
  d[i++] = e.dly_div;
  d[i++] = s.delay_current() / 48;  // ms
  d[i++] = (int32_t)(s.delay_peak() * 1000.f);
  // Energia (74–79): estado, nível da bateria, o que impede o repouso (bits de SleepBlock), USB, e os
  // segundos desde a última entrada e desde que nada impede.
  const Power& pw = g_dev.power();
  d[i++] = pw.state();
  d[i++] = pw.battery();
  d[i++] = pw.blocks();
  d[i++] = in.usb_host;
  d[i++] = (int32_t)(pw.idle_ms(g_dev.now_ms()) / 1000);
  d[i++] = (int32_t)(pw.quiet_ms(g_dev.now_ms()) / 1000);
  // Modos do joystick (80–81): o ativo e o do acorde que soa (uma trava leva o modo dela).
  d[i++] = e.joy_map;
  d[i++] = e.chord_map;
  // Looper (82–90): estado do transporte, trilha escolhida, a que grava, trilhas com conteúdo (bits),
  // comprimento e posição (quadros), compassos, ganho do limitador (×1000) e segundos por trilha (0:
  // sem memória).
  const Looper& lp = s.looper();
  d[i++] = e.loop;
  d[i++] = e.loop_track;
  d[i++] = e.loop_rec;
  d[i++] = e.loop_content;
  d[i++] = (int32_t)e.loop_len;
  d[i++] = (int32_t)e.loop_pos;
  d[i++] = e.loop_len ? loop_bars_near(e.loop_len, e.bpm) : 0;
  d[i++] = (int32_t)(lp.limiter() * 1000.f);
  d[i++] = lp.ok() ? (int32_t)(lp.capacity() / 48000) : 0;
  // SEQ (91–95): estado, passo que toca (-1: parado), cursor, padrão escolhido e comprimento dele.
  d[i++] = e.seq;
  d[i++] = e.seq_play;
  d[i++] = e.seq_cursor;
  d[i++] = e.seq_bank.active;
  d[i++] = e.seq_bank.pat[e.seq_bank.active % kSeqPatterns].length;
  return d;
}

const char* sim_chord_name() { return g_dev.engine().chord_name; }
int sim_debug_len() { return 96; }

}  // extern "C"
