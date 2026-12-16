// Testes do núcleo no host: teoria, entrada (pelo circuito simulado), modos e hold, MIDI,
// orçamento de vozes e tela. Sem framework: cada CHECK que falha imprime e conta.
#include <math.h>
#include <stdio.h>
#include <string.h>

#include <chrono>

#include "device.h"
#include "sim_hal.h"
#include "theory.h"

using namespace openchord;

static int g_fail = 0, g_checks = 0;
#define CHECK(cond)                                                       \
  do {                                                                    \
    g_checks++;                                                           \
    if (!(cond)) { g_fail++; printf("  FALHOU %s:%d: %s\n", __FILE__, __LINE__, #cond); } \
  } while (0)
#define CHECK_STR(a, b)                                                                       \
  do {                                                                                        \
    g_checks++;                                                                               \
    if (strcmp((a), (b)) != 0) { g_fail++; printf("  FALHOU %s:%d: \"%s\" != \"%s\"\n", __FILE__, __LINE__, (a), (b)); } \
  } while (0)

static void name_of(int key, int scale, int degree, JoyDir dir, char* out) {
  Chord c = build_chord(key, scale, degree, dir);
  chord_name(c, key_uses_flats(key, scale), out, 16);
}

static void test_theory() {
  printf("teoria\n");
  char n[16];
  const char* triads[7] = {"C", "Dm", "Em", "F", "G", "Am", "Bdim"};
  const char* sevenths[7] = {"Cmaj7", "Dm7", "Em7", "Fmaj7", "G7", "Am7", "Bm7b5"};
  const char* ninths[7] = {"Cmaj9", "Dm9", "Em7(b9)", "Fmaj9", "G9", "Am9", "Bm7b5(b9)"};
  const char* parallel[7] = {"Cm", "D", "E", "Fm", "Gm", "A", "Bm"};
  for (int d = 0; d < 7; d++) {
    name_of(0, 0, d, kDirCenter, n); CHECK_STR(n, triads[d]);
    name_of(0, 0, d, kDirUp, n); CHECK_STR(n, sevenths[d]);
    name_of(0, 0, d, kDirUpRight, n); CHECK_STR(n, ninths[d]);
    name_of(0, 0, d, kDirLeft, n); CHECK_STR(n, parallel[d]);
  }
  name_of(0, 0, 0, kDirRight, n); CHECK_STR(n, "Cadd9");
  name_of(0, 0, 1, kDirRight, n); CHECK_STR(n, "Dm(add9)");
  name_of(0, 0, 0, kDirDown, n); CHECK_STR(n, "Csus4");
  name_of(0, 0, 1, kDirUpLeft, n); CHECK_STR(n, "Dsus2");
  name_of(0, 0, 1, kDirDownLeft, n); CHECK_STR(n, "D7");
  name_of(0, 0, 0, kDirDownRight, n); CHECK_STR(n, "C6");
  name_of(0, 0, 5, kDirDownRight, n); CHECK_STR(n, "Am6");
  name_of(0, 0, 6, kDirDownRight, n); CHECK_STR(n, "Bdim7");
  // Tons com bemóis.
  const char* eb[7] = {"Eb", "Fm", "Gm", "Ab", "Bb", "Cm", "Ddim"};
  for (int d = 0; d < 7; d++) { name_of(3, 0, d, kDirCenter, n); CHECK_STR(n, eb[d]); }
  name_of(5, 0, 3, kDirCenter, n); CHECK_STR(n, "Bb");  // IV de fá maior
  name_of(2, 1, 0, kDirCenter, n); CHECK_STR(n, "Dm");   // ré menor: Bb no VI
  name_of(2, 1, 5, kDirCenter, n); CHECK_STR(n, "Bb");
  // Menor harmônica de lá: III+, i(maj7), vii°7.
  name_of(9, 2, 2, kDirCenter, n); CHECK_STR(n, "Caug");
  name_of(9, 2, 2, kDirUp, n); CHECK_STR(n, "Cmaj7#5");
  name_of(9, 2, 0, kDirUp, n); CHECK_STR(n, "Am(maj7)");
  name_of(9, 2, 6, kDirUp, n); CHECK_STR(n, "G#dim7");
  name_of(9, 2, 4, kDirCenter, n); CHECK_STR(n, "E");
  // Dórico de ré: o IV é maior.
  name_of(2, 3, 3, kDirCenter, n); CHECK_STR(n, "G");
  // Algarismos romanos.
  Chord c = build_chord(0, 0, 6, kDirCenter);
  roman_name(c, n, sizeof n); CHECK_STR(n, "viio");
  c = build_chord(0, 0, 4, kDirCenter);
  roman_name(c, n, sizeof n); CHECK_STR(n, "V");
  // Vozes: dó maior no grau 1, base C3, com baixo.
  uint8_t notes[8];
  c = build_chord(0, 0, 0, kDirCenter);
  int k = voice_chord(c, 0, 0, 48, true, notes, 8);
  CHECK(k == 4);
  CHECK(notes[0] == 36 && notes[1] == 48 && notes[2] == 52 && notes[3] == 55);
  // A fundamental sobe com o grau: em lá maior, o grau 7 (G#) fica acima do grau 1 (A).
  c = build_chord(9, 0, 6, kDirCenter);
  k = voice_chord(c, 9, 0, 48, false, notes, 8);
  CHECK(notes[0] == 48 + 9 + 11);
  CHECK(scale_note(0, 0, 0, 0, 60) == 60);
  CHECK(scale_note(0, 0, 6, 1, 60) == 83);
  CHECK(scale_note(2, 3, 2, 0, 60) == 65);  // ré dórico: 3º grau = F
  note_name(61, false, n, sizeof n); CHECK_STR(n, "C#4");
  note_name(61, true, n, sizeof n); CHECK_STR(n, "Db4");
}

static void test_scales_and_positions() {
  printf("escalas novas e posição das vozes (issue #8)\n");
  char n[16];
  // Menor melódica de dó: Cm, Dm, Ebaug, F, G, Adim, Bdim.
  const char* mel[7] = {"Cm", "Dm", "Ebaug", "F", "G", "Adim", "Bdim"};
  for (int d = 0; d < 7; d++) { name_of(0, 7, d, kDirCenter, n); CHECK_STR(n, mel[d]); }
  // Pentatônica maior de dó: os acordes vêm de dó maior; as teclas 6 e 7 voltam a C e Dm em cima.
  const char* pmaj[7] = {"C", "Dm", "Em", "G", "Am", "C", "Dm"};
  for (int d = 0; d < 7; d++) { name_of(0, 8, d, kDirCenter, n); CHECK_STR(n, pmaj[d]); }
  CHECK(degree_offset(8, 5) == 12 && degree_offset(8, 6) == 14);
  Chord c = build_chord(0, 8, 3, kDirCenter);
  roman_name(c, n, sizeof n); CHECK_STR(n, "V");
  // Pentatônica menor de lá: acordes de lá menor.
  const char* pmin[7] = {"Am", "C", "Dm", "Em", "G", "Am", "C"};
  for (int d = 0; d < 7; d++) { name_of(9, 9, d, kDirCenter, n); CHECK_STR(n, pmin[d]); }
  // Blues de lá: acordes de lá dórico; a b5 vira diminuto de passagem.
  const char* blues[7] = {"Am", "C", "D", "D#dim", "Em", "G", "Am"};
  for (int d = 0; d < 7; d++) { name_of(9, 10, d, kDirCenter, n); CHECK_STR(n, blues[d]); }
  name_of(9, 10, 3, kDirUp, n); CHECK_STR(n, "D#dim7");
  c = build_chord(9, 10, 3, kDirCenter);
  roman_name(c, n, sizeof n); CHECK_STR(n, "bvo");
  CHECK(scale_note(0, 8, 5, 0, 60) == 72);  // pentatônica: a 6ª tecla já é a oitava
  CHECK(scale_note(9, 10, 3, 0, 60) == 75);  // blues de lá: Eb
  // Posições: fundamental, inversões, notas de cima descendo, oitava acima.
  uint8_t v[8];
  c = build_chord(0, 0, 0, kDirCenter);
  CHECK(voice_position(c, 48, 0, v, 8) == 3 && v[0] == 48 && v[1] == 52 && v[2] == 55);
  voice_position(c, 48, 1, v, 8); CHECK(v[0] == 52 && v[1] == 55 && v[2] == 60);
  voice_position(c, 48, 2, v, 8); CHECK(v[0] == 55 && v[1] == 60 && v[2] == 64);
  voice_position(c, 48, -1, v, 8); CHECK(v[0] == 43 && v[1] == 48 && v[2] == 52);
  voice_position(c, 48, 3, v, 8); CHECK(v[0] == 60 && v[1] == 64 && v[2] == 67);
  // Condução: de C (48 52 55) o F fica C-F-A e o G fica D-G-B.
  uint8_t prev[3] = {48, 52, 55};
  Chord f = build_chord(0, 0, 3, kDirCenter);
  CHECK(lead_position(f, 53, prev, 3) == -1);
  voice_position(f, 53, -1, v, 8); CHECK(v[0] == 48 && v[1] == 53 && v[2] == 57);
  Chord g = build_chord(0, 0, 4, kDirCenter);
  CHECK(lead_position(g, 55, prev, 3) == -1);
  CHECK(lead_position(c, 48, prev, 3) == 0);   // o mesmo acorde não se mexe
  CHECK(lead_position(f, 53, prev, 0) == 0);   // sem acorde anterior: fundamental
}

// Bancada: aparelho + circuito simulado. Guarda a saída MIDI com o ms em que cada byte saiu.
struct Bench {
  static constexpr int kMidiMax = 16384;
  Config cfg;
  SimHal hal;
  Device dev;
  uint8_t midi[kMidiMax];
  uint32_t midi_t[kMidiMax];
  int midi_n = 0;
  explicit Bench(int keys = 7) {
    if (keys == 14) config_14_keys(cfg); else config_7_keys(cfg);
    hal.configure(cfg);
    dev.init(&hal, cfg);
    run(20);  // joystick calibra o centro
    midi_n = 0;
  }
  void run(int ms) {
    for (int i = 0; i < ms; i++) {
      hal.tick();
      dev.control_tick();
      int n = dev.midi_pop(midi + midi_n, kMidiMax - midi_n);
      for (int j = 0; j < n; j++) midi_t[midi_n + j] = dev.now_ms() - 1;  // o tique que gerou
      midi_n += n;
    }
  }
  void press(int k) { hal.set_key(k, true); run(6); }
  void release(int k) { hal.set_key(k, false); run(6); }
  void tap_fn(int f) { hal.set_fn(f, true); run(6); hal.set_fn(f, false); run(6); }
  void joy(float x, float y) { hal.set_joystick(x, y); run(12); }
  void click_enc(int hold_ms = 6) { hal.set_enc_sw(true); run(hold_ms); hal.set_enc_sw(false); run(6); }
  void turn(int clicks) {
    for (int i = 0; i < (clicks < 0 ? -clicks : clicks); i++) hal.encoder_step(clicks > 0 ? 1 : -1);
    run(4 * (clicks < 0 ? -clicks : clicks) + 4);
  }
  // Conta mensagens MIDI (status, nota) desde o índice from. Anda pelo tamanho de cada mensagem:
  // as de tempo real (clock, start, stop) têm 1 byte.
  int count(uint8_t status, int note = -1, int from = 0) const {
    int n = 0;
    for (int i = from; i < midi_n; i += midi_msg_len(midi[i]))
      if (midi[i] == status && (note < 0 || (i + 1 < midi_n && midi[i + 1] == note))) n++;
    return n;
  }
  // Mensagens de status com hora em [t0, t1).
  int count_between(uint8_t status, uint32_t t0, uint32_t t1) const {
    int n = 0;
    for (int i = 0; i < midi_n; i += midi_msg_len(midi[i]))
      if (midi[i] == status && midi_t[i] >= t0 && midi_t[i] < t1) n++;
    return n;
  }
  // Índice da primeira mensagem de status (e nota) desde from, ou -1.
  int find(uint8_t status, int note = -1, int from = 0) const {
    for (int i = from; i < midi_n; i += midi_msg_len(midi[i]))
      if (midi[i] == status && (note < 0 || (i + 1 < midi_n && midi[i + 1] == note))) return i;
    return -1;
  }
  // Notas ligadas (note on, canal 1) desde from, na ordem, com a hora de cada uma.
  int note_ons(int from, uint8_t* notes, uint32_t* at, int max) const {
    int n = 0;
    for (int i = from; i < midi_n && n < max; i += midi_msg_len(midi[i]))
      if (midi[i] == 0x90) { notes[n] = midi[i + 1]; at[n] = midi_t[i]; n++; }
    return n;
  }
  // Vermelho apertado durante f().
  template <class F> void with_red(F f) { hal.set_fn(2, true); run(6); f(); hal.set_fn(2, false); run(6); }
  void click_joy() { hal.set_joy_sw(true); run(6); hal.set_joy_sw(false); run(6); }
  float render_peak(int ms) {
    float L[48], R[48], pk = 0;
    for (int b = 0; b < ms; b++) {
      dev.render(L, R, 48);
      for (int i = 0; i < 48; i++) {
        float a = fabsf(L[i]) > fabsf(R[i]) ? fabsf(L[i]) : fabsf(R[i]);
        if (!(a == a)) return -1;  // NaN
        if (a > pk) pk = a;
      }
    }
    return pk;
  }
};

static void test_input() {
  printf("entrada\n");
  Bench b;
  const InputState& in = b.dev.input();
  // Debounce: 3 leituras iguais. Com 2 ms ainda não vale.
  b.hal.set_key(2, true);
  b.run(2);
  CHECK(!in.keys[2]);
  b.run(2);
  CHECK(in.keys[2]);
  CHECK(in.mux_raw[2] < 100);
  CHECK((in.mux_pressed >> 2) & 1);
  b.hal.set_key(2, false);
  b.run(5);
  CHECK(!in.keys[2]);
  CHECK(in.mux_raw[2] > 4000);
  // Bateria: 3,9 V no divisor → ~1950 mV no C9, ~65%.
  b.hal.set_battery_mv(3900);
  b.run(400);
  CHECK(in.battery_mv > 3850 && in.battery_mv < 3950);
  CHECK(in.battery_pct >= 60 && in.battery_pct <= 70);
  CHECK(Input::battery_percent(4200) == 100 && Input::battery_percent(3300) == 0);
  // Encoder: 3 cliques horários sobem o tom de C para D#.
  b.turn(3);
  CHECK(b.dev.engine().key == 3);
  b.turn(-5);
  CHECK(b.dev.engine().key == 10);
  // Joystick: direções e zona morta.
  b.joy(0, 1);
  CHECK(in.joy_dir == kDirUp);
  b.joy(0.8f, 0.8f);
  CHECK(in.joy_dir == kDirUpRight);
  b.joy(-1, 0);
  CHECK(in.joy_dir == kDirLeft);
  b.joy(0.1f, 0.1f);
  CHECK(in.joy_dir == kDirCenter);
  // Fone: o contato do jack muta o alto-falante.
  CHECK(b.dev.speaker_enabled());
  b.hal.set_jack(true);
  b.run(30);
  CHECK(in.jack_inserted);
  CHECK(!b.dev.speaker_enabled());
}

static void test_chord_mode() {
  printf("modo acorde\n");
  Bench b;
  // Grau 1 em dó: C3 com baixo C2, E3, G3.
  b.press(0);
  CHECK(b.dev.engine().chord_on);
  CHECK_STR(b.dev.engine().chord_name, "C");
  CHECK(b.count(0x90, 36) == 1 && b.count(0x90, 48) == 1 && b.count(0x90, 52) == 1 && b.count(0x90, 55) == 1);
  // Joystick para cima com a tecla apertada: vira Cmaj7 sem redisparar as notas comuns.
  int mark = b.midi_n;
  b.joy(0, 1);
  CHECK_STR(b.dev.engine().chord_name, "Cmaj7");
  CHECK(b.count(0x90, -1, mark) == 1 && b.count(0x90, 59, mark) == 1);
  CHECK(b.count(0x80, -1, mark) == 0);
  b.joy(0, 0);
  CHECK_STR(b.dev.engine().chord_name, "Cmaj7");  // a volta ao centro espera 80 ms
  b.run(80);
  CHECK_STR(b.dev.engine().chord_name, "C");
  // Soltar sem hold: o acorde para.
  mark = b.midi_n;
  b.release(0);
  CHECK(!b.dev.engine().chord_on);
  CHECK(b.count(0x80, -1, mark) == 4);
  // Duas teclas: a de cima dá o acorde e a de baixo o baixo (G/C); ao soltar a de cima, volta
  // para a que ficou apertada depois de 80 ms.
  b.press(0);
  b.press(4);
  CHECK_STR(b.dev.engine().chord_name, "G/C");
  b.release(4);
  b.run(80);
  CHECK_STR(b.dev.engine().chord_name, "C");
  b.release(0);
  CHECK(!b.dev.engine().chord_on);
  // Tom pelo encoder: com o acorde em hold, ele muda junto.
  b.tap_fn(0);
  b.press(5);
  b.release(5);
  b.turn(2);  // D maior
  CHECK_STR(b.dev.engine().chord_name, "Bm");
  b.tap_fn(0);
  CHECK(!b.dev.engine().chord_on);
  // Escala: apertar e girar o encoder.
  b.hal.set_enc_sw(true);
  b.run(5);
  b.turn(1);
  b.hal.set_enc_sw(false);
  b.run(5);
  CHECK(b.dev.engine().scale == 1);
  b.press(0);
  CHECK_STR(b.dev.engine().chord_name, "Dm");
  b.release(0);
}

// Expressão do acorde (issue #8): inversão, oitava por tecla, baixo, slash, trava e condução.
static void test_chord_expression() {
  printf("expressão do acorde (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  // Tecla apertada + encoder: inversão dela. C com baixo C2 vira E3 G3 C4 (C, com o baixo em C).
  b.press(0);
  int mark = b.midi_n;
  b.turn(1);
  CHECK(e.key_inv[0] == 1 && e.chord_pos == 1);
  CHECK(e.chord_n == 4 && e.chord_notes[0] == 36 && e.chord_notes[1] == 52 && e.chord_notes[3] == 60);
  CHECK(b.count(0x80, 48, mark) == 1 && b.count(0x90, 60, mark) == 1 && b.count(0x90, 36, mark) == 0);
  CHECK_STR(e.chord_name, "C");
  b.turn(5);
  CHECK(e.key_inv[0] == 2);  // tríade: até a 2ª inversão
  b.release(0);
  // A inversão fica na tecla: tocar de novo já sai na 2ª.
  b.press(0);
  CHECK(e.chord_notes[1] == 55 && e.chord_notes[2] == 60 && e.chord_notes[3] == 64);
  // Apertado + girar com a tecla: oitava só dela.
  b.hal.set_enc_sw(true);
  b.run(5);
  b.turn(1);
  b.hal.set_enc_sw(false);
  b.run(5);
  CHECK(e.key_oct[0] == 1 && e.scale == 0);
  CHECK(e.chord_notes[0] == 48 && e.chord_notes[1] == 67);
  b.release(0);
  b.press(1);
  CHECK(e.chord_notes[0] == 38);  // as outras teclas não mudaram
  b.release(1);
  // Baixo na inversão: C na 2ª inversão vira C/G.
  Bench b2;
  const EngineState& e2 = b2.dev.engine();
  b2.dev.engine_for_test().set_bass(kBassInversion);
  b2.press(0);
  b2.turn(2);
  CHECK_STR(e2.chord_name, "C/G");
  CHECK(e2.chord_notes[0] == 43);
  b2.release(0);
  // Sem baixo, o nome segue a nota mais grave.
  b2.dev.engine_for_test().set_bass(kBassOff);
  b2.press(0);
  CHECK_STR(e2.chord_name, "C/G");
  CHECK(e2.chord_n == 3);
  b2.release(0);
  // Slash: segurar 6 (A) e tocar 4 (F) dá F/A com o baixo em A2.
  Bench b3;
  const EngineState& e3 = b3.dev.engine();
  b3.press(5);
  b3.press(3);
  CHECK_STR(e3.chord_name, "F/A");
  CHECK(e3.chord_notes[0] == 45 && e3.chord_notes[1] == 53);
  // Soltar o baixo: o F perde o slash depois de 80 ms, sem redisparar.
  mark = b3.midi_n;
  b3.release(5);
  CHECK_STR(e3.chord_name, "F/A");
  b3.run(80);
  CHECK_STR(e3.chord_name, "F");
  CHECK(b3.count(0x90, 53, mark) == 0 && b3.count(0x90, 41, mark) == 1);
  b3.release(3);
  // Com hold, soltar as duas juntas guarda o F/A.
  b3.tap_fn(0);
  b3.press(5);
  b3.press(3);
  b3.hal.set_key(5, false);
  b3.hal.set_key(3, false);
  b3.run(100);
  CHECK(e3.chord_latched);
  CHECK_STR(e3.chord_name, "F/A");
  b3.tap_fn(0);
  // Duas teclas no modo "troca": a última manda, sem baixo extra.
  b3.dev.engine_for_test().set_two_key_slash(false);
  b3.press(5);
  b3.press(3);
  CHECK_STR(e3.chord_name, "F");
  b3.release(3);
  b3.release(5);
  // Trava: tecla + joystick + clique fixa o tipo; no centro + clique, destrava.
  Bench b4;
  const EngineState& e4 = b4.dev.engine();
  b4.press(4);
  b4.joy(0, 1);  // G7
  b4.hal.set_joy_sw(true);
  b4.run(10);
  b4.hal.set_joy_sw(false);
  b4.run(10);
  CHECK(e4.key_lock[4] == kDirUp && e4.chord_on);  // o clique não virou STOP
  b4.joy(0, 0);
  b4.run(80);
  CHECK_STR(e4.chord_name, "G7");
  b4.release(4);
  b4.press(4);
  CHECK_STR(e4.chord_name, "G7");
  CHECK(e4.chord_locked);
  b4.joy(-1, 0);  // o joystick ainda manda enquanto está fora do centro
  CHECK_STR(e4.chord_name, "Gm");
  b4.joy(0, 0);
  b4.run(80);
  CHECK_STR(e4.chord_name, "G7");
  b4.hal.set_joy_sw(true);
  b4.run(10);
  b4.hal.set_joy_sw(false);
  b4.run(10);
  CHECK(e4.key_lock[4] == kDirCenter);
  b4.release(4);
  b4.press(4);
  CHECK_STR(e4.chord_name, "G");
  b4.release(4);
  // Condução de vozes: C, depois F sai C-F-A e G sai D-G-B (mais o baixo).
  Bench b5;
  const EngineState& e5 = b5.dev.engine();
  b5.dev.engine_for_test().set_lead(true);
  b5.press(0);
  b5.release(0);
  b5.press(3);
  CHECK(e5.chord_notes[1] == 48 && e5.chord_notes[2] == 53 && e5.chord_notes[3] == 57);
  CHECK_STR(e5.chord_name, "F");
  b5.release(3);
  b5.press(0);
  CHECK(e5.chord_notes[1] == 48 && e5.chord_notes[2] == 52 && e5.chord_notes[3] == 55);
  b5.release(0);
  b5.press(4);
  CHECK(e5.chord_notes[1] == 50 && e5.chord_notes[2] == 55 && e5.chord_notes[3] == 59);
  b5.release(4);
  // Escala nova pelo encoder: pentatônica maior (índice 8), tecla 4 = G.
  Bench b6;
  for (int i = 0; i < 8; i++) {
    b6.hal.set_enc_sw(true);
    b6.run(5);
    b6.turn(1);
    b6.hal.set_enc_sw(false);
    b6.run(5);
  }
  CHECK(b6.dev.engine().scale == 8);
  b6.press(3);
  CHECK_STR(b6.dev.engine().chord_name, "G");
  b6.release(3);
}

// Menu do encoder: abrir, entrar, mudar, voltar e fechar sozinho.
static void test_menu() {
  printf("menu do encoder (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  b.click_enc();
  CHECK(e.menu_level == 1 && e.menu_page == 0);
  b.turn(1);  // TEMPO, ACORDE, MODO
  CHECK(e.menu_page == 1);
  b.click_enc();  // ACORDE
  CHECK(e.menu_level == 2 && e.menu_item == 0);
  b.click_enc();  // condução: mudar
  CHECK(e.menu_level == 3);
  b.turn(1);
  CHECK(e.lead && e.key == 0);  // girar no menu não muda o tom
  b.click_enc();  // confirma
  CHECK(e.menu_level == 2);
  b.turn(1);  // baixo
  b.click_enc();
  b.turn(1);
  CHECK(e.bass == kBassInversion);
  b.click_enc();
  // As teclas tocam com o menu aberto, e o baixo novo já vale.
  b.press(0);
  b.turn(1);  // tecla apertada: o encoder ajusta a inversão dela, mesmo com o menu
  CHECK(e.key_inv[0] == 1 && e.menu_item == 1);
  CHECK_STR(e.chord_name, "C/E");
  b.release(0);
  // Trava numa tecla e "limpar travas" no menu.
  b.press(2);
  b.joy(0, 1);
  b.hal.set_joy_sw(true);
  b.run(6);
  b.hal.set_joy_sw(false);
  b.run(6);
  b.joy(0, 0);
  b.release(2);
  CHECK(e.key_lock[2] == kDirUp);
  b.turn(2);  // limpar travas
  CHECK(e.menu_item == 3);
  b.click_enc();
  CHECK(e.key_lock[2] == kDirCenter && e.menu_level == 2);
  // Segurar parado 0,5 s volta um nível; o soltar não conta como clique.
  b.click_enc(520);
  CHECK(e.menu_level == 1);
  b.click_enc(520);
  CHECK(e.menu_level == 0);
  // Sem uso por 8 s, fecha sozinho.
  b.click_enc();
  CHECK(e.menu_level == 1);
  b.run(8100);
  CHECK(e.menu_level == 0);
  // Fechado, girar volta a mudar o tom.
  b.turn(1);
  CHECK(e.key == 1);
}

static void test_hold_and_note_mode() {
  printf("hold e modo nota (issue #5)\n");
  Bench b;
  b.tap_fn(0);  // cinza: HOLD
  CHECK(b.dev.engine().hold);
  b.press(5);
  b.release(5);
  CHECK(b.dev.engine().chord_on && b.dev.engine().chord_latched);
  CHECK_STR(b.dev.engine().chord_name, "Am");
  // Próximo acorde substitui o retido.
  int mark = b.midi_n;
  b.press(3);
  b.release(3);
  CHECK_STR(b.dev.engine().chord_name, "F");
  CHECK(b.count(0x80, -1, mark) == 4 && b.count(0x90, -1, mark) == 4);
  // Vermelho: modo nota. O acorde em hold não é cortado.
  mark = b.midi_n;
  b.tap_fn(2);
  CHECK(b.dev.engine().mode == kModeNote);
  CHECK(b.dev.engine().chord_on);
  CHECK(b.count(0x80, -1, mark) == 0);
  // Notas no canal 2 por cima do acorde (canal 1).
  b.press(0);
  CHECK(b.count(0x91, 60, mark) == 1);
  b.press(2);
  CHECK(b.count(0x91, 64, mark) == 1);
  b.release(0);
  b.release(2);
  CHECK(b.count(0x81, 60, mark) == 1 && b.count(0x81, 64, mark) == 1);
  CHECK(b.count(0x80, -1, mark) == 0);  // nada saiu do acorde
  CHECK(b.dev.engine().chord_on);
  // Encoder no modo nota: oitava.
  b.turn(1);
  CHECK(b.dev.engine().note_octave == 1);
  b.press(0);
  CHECK(b.count(0x91, 72, mark) == 1);
  b.release(0);
  // Joystick no modo nota: pitch bend no canal 2 e vibrato (CC1).
  b.joy(1, 0);
  CHECK(b.count(0xE1, -1, mark) >= 1);
  b.joy(0, 1);
  CHECK(b.count(0xB1, 1, mark) >= 1);
  b.joy(0, 0);
  CHECK(b.dev.engine().bend == 0);
  // Clique do joystick: STOP.
  mark = b.midi_n;
  b.hal.set_joy_sw(true);
  b.run(6);
  b.hal.set_joy_sw(false);
  b.run(6);
  CHECK(!b.dev.engine().chord_on);
  CHECK(b.count(0x80, -1, mark) == 4);
  // Desligar o hold solta o acorde retido.
  for (int i = 0; i < 4; i++) b.tap_fn(2);  // NOTA → STRUM → ARP → REPEAT → ACORDE
  CHECK(b.dev.engine().mode == kModeChord);
  b.press(1);
  b.release(1);
  CHECK(b.dev.engine().chord_latched);
  b.tap_fn(0);
  CHECK(!b.dev.engine().hold && !b.dev.engine().chord_on);
}

static void test_joystick_on_held_chord() {
  printf("joystick sobre o acorde em hold\n");
  Bench b;
  // Sem hold: com a tecla solta não há acorde, e o joystick não toca nada.
  b.press(0);
  b.release(0);
  b.joy(0, 1);
  CHECK(!b.dev.engine().chord_on);
  b.joy(0, 0);
  // Com hold: uma direção nova troca o tipo do acorde retido, sem redisparar as notas comuns.
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  CHECK_STR(b.dev.engine().chord_name, "C");
  int from = b.midi_n;
  b.joy(0, 1);
  CHECK_STR(b.dev.engine().chord_name, "Cmaj7");
  CHECK(b.dev.engine().chord_latched);
  CHECK(b.count(0x90, -1, from) == 1);  // só a 7ª entra
  CHECK(b.count(0x80, -1, from) == 0);
  // A mola volta ao centro: o acorde fica.
  b.joy(0, 0);
  CHECK_STR(b.dev.engine().chord_name, "Cmaj7");
  // Outra direção troca de novo.
  b.joy(1, 0);
  CHECK_STR(b.dev.engine().chord_name, "Cadd9");
  b.joy(0, 0);
  CHECK_STR(b.dev.engine().chord_name, "Cadd9");
  // Tecla e joystick soltos juntos (o joystick chega ao centro primeiro): o tipo escolhido fica.
  b.joy(-0.8f, 0.8f);
  b.press(4);
  CHECK_STR(b.dev.engine().chord_name, "Gsus2");
  b.hal.set_joystick(0, 0);
  b.run(10);
  b.release(4);
  b.run(100);
  CHECK_STR(b.dev.engine().chord_name, "Gsus2");
  CHECK(b.dev.engine().chord_latched);
  // No modo nota o joystick é bend e não mexe no acorde retido.
  b.tap_fn(2);
  b.joy(0, -1);
  CHECK_STR(b.dev.engine().chord_name, "Gsus2");
  b.joy(0, 0);
}

static void test_function_shift() {
  printf("botões de função com o encoder\n");
  Bench b;
  // Segurar cinza e girar: volume, sem alternar o hold ao soltar.
  b.hal.set_fn(0, true);
  b.run(6);
  b.turn(-2);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(b.dev.engine().volume == 70);
  CHECK(!b.dev.engine().hold);
  // Amarelo: toque troca o som da camada do modo.
  b.tap_fn(1);
  CHECK(b.dev.engine().sound[kLayerChord] == 1);
  CHECK(b.dev.engine().sound[kLayerNote] == 3);
  b.tap_fn(2);
  b.tap_fn(1);
  CHECK(b.dev.engine().sound[kLayerNote] == 4);
  // Vermelho + girar: oitava do acorde.
  for (int i = 0; i < 4; i++) b.tap_fn(2);  // NOTA → STRUM → ARP → REPEAT → ACORDE
  b.hal.set_fn(2, true);
  b.run(6);
  b.turn(1);
  b.hal.set_fn(2, false);
  b.run(6);
  CHECK(b.dev.engine().chord_octave == 1);
  CHECK(b.dev.engine().mode == kModeChord);  // não alternou o modo
  b.press(0);
  CHECK(b.count(0x90, 60) == 1);  // C4: uma oitava acima
  b.release(0);
}

static void test_14_keys() {
  printf("variante de 14 teclas\n");
  Bench b(14);
  CHECK(b.dev.config().num_keys == 14);
  b.press(7);  // C7: grau 1, uma oitava acima
  CHECK_STR(b.dev.engine().chord_name, "C");
  CHECK(b.count(0x90, 60) == 1);
  b.release(7);
  b.press(13);  // C14: grau 7 de cima
  CHECK_STR(b.dev.engine().chord_name, "Bdim");
  b.release(13);
  // O C9 continua na bateria e não é tecla.
  CHECK(b.dev.config().keys[8].mux_channel == 8 && b.dev.config().keys[9].mux_channel == 10);
  for (int k = 0; k < 14; k++) CHECK(b.dev.config().keys[k].mux_channel != 9);
}

static void test_voice_budget() {
  printf("orçamento de vozes\n");
  Bench b;
  b.tap_fn(0);  // hold
  b.joy(0.8f, 0.8f);
  b.press(0);  // Cmaj9 com baixo: 6 notas
  b.release(0);
  b.joy(0, 0);  // a volta ao centro não desfaz o acorde em hold
  CHECK(b.dev.engine().chord_n == 6);
  b.tap_fn(2);  // modo nota
  for (int k = 0; k < 7; k++) b.press(k);
  float pk = b.render_peak(200);
  printf("  pico com 6 + 7 vozes: %.3f\n", pk);
  CHECK(pk > 0.01f && pk <= 1.0f);
  CHECK(b.dev.synth().active_voices(kLayerChord) == 6);  // as notas não roubam o acorde
  CHECK(b.dev.synth().active_voices(kLayerNote) == 7);
  for (int k = 0; k < 7; k++) b.release(k);
  b.hal.set_joy_sw(true);
  b.run(6);
  b.hal.set_joy_sw(false);
  b.run(6);
  b.render_peak(3000);  // PAD solta em 1,6 s
  CHECK(b.dev.synth().active_voices(kLayerChord) == 0);
  CHECK(b.dev.synth().active_voices(kLayerNote) == 0);
}

static void test_render_cost() {
  printf("custo do áudio no host (pior caso: 6 + 8 vozes, 28 osciladores)\n");
  Bench b;
  b.tap_fn(0);
  b.joy(0.8f, 0.8f);
  b.press(0);
  b.release(0);
  b.tap_fn(2);
  for (int k = 0; k < 7; k++) b.press(k);
  b.render_peak(10);
  float L[48], R[48];
  auto t0 = std::chrono::steady_clock::now();
  const int blocks = 4000;  // 4 s de áudio
  for (int i = 0; i < blocks; i++) b.dev.render(L, R, 48);
  double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count();
  printf("  %.2f us por bloco de 1 ms (%.1f%% de um núcleo deste computador)\n", us / blocks, us / blocks / 10.0);
  CHECK(us / blocks < 1000.0);
}

static void test_display() {
  printf("tela\n");
  Bench b;
  CHECK(Display::text_width("Am7") == 17);
  b.press(5);
  b.run(80);
  const uint8_t* fb = b.dev.framebuffer();
  int lit = 0;
  for (int i = 0; i < Display::kBytes; i++)
    for (int bit = 0; bit < 8; bit++) lit += (fb[i] >> bit) & 1;
  CHECK(lit > 200);
  uint32_t id = b.dev.frame_id();
  b.release(5);
  b.run(80);
  CHECK(b.dev.frame_id() != id);  // a tela mudou e o aparelho avisou
}

// --placa: os canais do multiplexador do Config, para o alinhamento.py comparar com o modelo 3D.
static int dump_board() {
  Config c;
  config_7_keys(c);
  printf("{\"teclas\": [");
  for (int k = 0; k < c.num_keys; k++) printf("%s%d", k ? ", " : "", c.keys[k].mux_channel);
  printf("], \"bateria\": %d, \"clique_joystick\": %d}\n", c.battery_channel, c.joy_sw_channel);
  return 0;
}

int main(int argc, char** argv) {
  if (argc > 1 && strcmp(argv[1], "--placa") == 0) return dump_board();
  test_theory();
  test_scales_and_positions();
  test_input();
  test_chord_mode();
  test_chord_expression();
  test_menu();
  test_hold_and_note_mode();
  test_joystick_on_held_chord();
  test_function_shift();
  test_14_keys();
  test_voice_budget();
  test_render_cost();
  test_display();
  printf("%d verificações, %d falhas\n", g_checks, g_fail);
  return g_fail ? 1 : 0;
}
