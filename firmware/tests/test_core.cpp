// Testes do núcleo no host: teoria, entrada (pelo circuito simulado), modos e hold, MIDI,
// orçamento de vozes e tela. Sem framework: cada CHECK que falha imprime e conta.
#include <math.h>
#include <stdio.h>
#include <string.h>

#include <chrono>

#include "device.h"
#include "sim_hal.h"
#include "theory.h"
#include "util.h"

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
  // Rótulos curtos das direções (a tela e as legendas do simulador leem daqui).
  CHECK_STR(dir_label(kDirCenter), ""); CHECK_STR(dir_label(kDirUp), "7"); CHECK_STR(dir_label(kDirLeft), "M/m");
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
  // Mensagens (status, nota) com hora em [t0, t1).
  int count_between(uint8_t status, uint32_t t0, uint32_t t1, int note = -1) const {
    int n = 0;
    for (int i = 0; i < midi_n; i += midi_msg_len(midi[i]))
      if (midi[i] == status && midi_t[i] >= t0 && midi_t[i] < t1 && (note < 0 || midi[i + 1] == note)) n++;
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
  // Botão f apertado durante g(). Espera 40 ms antes de g(): tecla e botão a até 30 ms um do outro
  // valem como tocar, e aqui o botão vem primeiro.
  static constexpr int kLate = 40;
  template <class G> void with_fn(int f, G g) { hal.set_fn(f, true); run(kLate); g(); hal.set_fn(f, false); run(6); }
  template <class G> void with_red(G g) { with_fn(2, g); }
  // Tecla segurada, depois um toque curto do botão f: ajusta a tecla.
  void edit(int f) { run(kLate); tap_fn(f); }
  void click_joy() { hal.set_joy_sw(true); run(6); hal.set_joy_sw(false); run(6); }
  // Menu: abre, vai à página e ao item e entra nele (nível 3, mudando o valor). As páginas são
  // contadas a partir da que o menu lembra.
  void menu_item(int page, int item) {
    click_enc();
    if (page != dev.engine().menu_page) turn(page - dev.engine().menu_page);
    click_enc();
    if (item) turn(item);
    click_enc();
  }
  void menu_close() {
    for (int i = 0; i < 4 && dev.engine().menu_level; i++) click_enc(520);
  }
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
  // Tecla segurada e depois o amarelo: próxima inversão dela. C com baixo C2 vira E3 G3 C4 (C, com o
  // baixo em C).
  b.press(0);
  int mark = b.midi_n;
  b.edit(1);
  CHECK(e.key_inv[0] == 1 && e.chord_pos == 1);
  CHECK(e.chord_n == 4 && e.chord_notes[0] == 36 && e.chord_notes[1] == 52 && e.chord_notes[3] == 60);
  CHECK(b.count(0x80, 48, mark) == 1 && b.count(0x90, 60, mark) == 1 && b.count(0x90, 36, mark) == 0);
  CHECK_STR(e.chord_name, "C");
  b.edit(1);
  CHECK(e.key_inv[0] == 2);
  b.edit(1);
  CHECK(e.key_inv[0] == 0 && e.chord_notes[1] == 48);  // tríade: depois da 2ª, a fundamental
  b.edit(1);
  b.edit(1);
  CHECK(e.key_inv[0] == 2 && e.sound[kLayerChord] == 0);  // o amarelo não trocou o som
  b.release(0);
  // A inversão fica na tecla: tocar de novo já sai na 2ª.
  b.press(0);
  CHECK(e.chord_notes[1] == 55 && e.chord_notes[2] == 60 && e.chord_notes[3] == 64);
  // Vermelho: oitava só dela, sem trocar o modo.
  b.edit(2);
  CHECK(e.key_oct[0] == 1 && e.scale == 0 && e.mode == kModeChord);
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
  b2.edit(1);
  b2.edit(1);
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
  b.turn(1);  // TOCAR, ACORDE, MODO, TEMPO, SOM
  CHECK(e.menu_page == 1);
  CHECK_STR(kMenuPages[e.menu_page].name, "ACORDE");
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
  // As teclas tocam com o menu aberto, e o baixo novo já vale. Com a tecla apertada, o encoder
  // continua no menu (mapa v2: ele não ajusta mais a tecla).
  b.press(0);
  b.turn(1);
  CHECK(e.key_inv[0] == 0 && e.menu_item == 2 && e.key == 0);
  b.edit(1);  // a inversão vem do amarelo
  CHECK(e.key_inv[0] == 1 && e.menu_level == 2);
  CHECK_STR(e.chord_name, "C/E");
  b.turn(-1);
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
  b.turn(6);  // limpar travas
  CHECK(e.menu_item == 7);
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

// Fila MIDI: mensagens de 3 bytes e de tempo real (1 byte) nunca saem cortadas.
static void test_midi_queue() {
  printf("fila MIDI com tempo real (issue #8)\n");
  MidiOut m;
  uint8_t out[600];
  m.note_on(0, 60, 100);
  m.realtime(kMidiClock);
  m.note_off(0, 60);
  CHECK(m.pop(out, 2) == 0);  // a primeira mensagem tem 3 bytes: não cabe, não sai pela metade
  CHECK(m.pop(out, 5) == 4 && out[0] == 0x90 && out[3] == kMidiClock);
  CHECK(m.pop(out, 600) == 3 && out[0] == 0x80);
  CHECK(midi_msg_len(0x90) == 3 && midi_msg_len(kMidiStart) == 1 && midi_msg_len(0xC0) == 2);
  // Cheia: descarta mensagens inteiras (511 bytes de espaço = 170 de 3 bytes e sobra 1).
  for (int i = 0; i < 200; i++) m.note_on(0, 60, 100);
  m.realtime(kMidiClock);
  int n = m.pop(out, 600);
  CHECK(n == 511 && out[510] == kMidiClock);
  for (int i = 0; i < 510; i += 3) CHECK(out[i] == 0x90);
}

// Tempo (issue #8): BPM no menu, tap tempo pelo menu e pelo vermelho + clique, MIDI clock.
static void test_tempo() {
  printf("tempo: bpm, tap e midi clock (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  CHECK(e.bpm == 120 && !e.clock_out);
  // Menu TEMPO (a quarta página): bpm de 1 em 1.
  b.click_enc();
  b.turn(3);
  CHECK(e.menu_level == 1 && e.menu_page == 3);
  CHECK_STR(kMenuPages[e.menu_page].name, "TEMPO");
  b.click_enc();
  b.click_enc();
  CHECK(e.menu_level == 3 && e.menu_item == 0);
  b.turn(5);
  CHECK(e.bpm == 125);
  b.turn(-3);
  CHECK(e.bpm == 122);
  b.click_enc();
  b.dev.engine_for_test().set_bpm(10);
  CHECK(e.bpm == 40);
  b.dev.engine_for_test().set_bpm(999);
  CHECK(e.bpm == 300);
  // Item TAP: cada clique do encoder é um toque. O primeiro não muda nada; a partir do segundo,
  // vale a média. Cliques a cada 500 ms: 120 BPM. O menu fica no item.
  b.turn(1);
  CHECK(e.menu_item == 1);
  b.click_enc();
  CHECK(e.bpm == 300 && e.overlay == kOvTap);
  b.run(488);  // click_enc leva 12 ms
  b.click_enc();
  CHECK(e.bpm == 120 && e.overlay == kOvBpm);
  b.run(488);
  b.click_enc();
  CHECK(e.bpm == 120 && e.menu_level == 2 && e.menu_item == 1);
  b.click_enc(520);
  b.click_enc(520);
  CHECK(e.menu_level == 0);
  // Vermelho + clique do joystick: tap. Com um acorde em hold, o clique não vira STOP, e soltar o
  // vermelho não troca o modo.
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  CHECK(e.chord_latched);
  b.run(2100);  // sem isso, o intervalo desde o último toque no menu (menos de 2 s) entraria na média
  b.hal.set_fn(2, true);
  b.run(6);
  for (int i = 0; i < 3; i++) {
    b.click_joy();  // 12 ms
    b.run(388);
  }
  b.click_joy();
  CHECK(e.bpm == 150);  // 400 ms
  // Pausa de mais de 2 s: recomeça. Intervalos de 500 e 300 ms: média 400, 150 BPM.
  b.dev.engine_for_test().set_bpm(100);
  b.run(2100);
  b.click_joy();
  CHECK(e.bpm == 100 && e.overlay == kOvTap);
  b.run(488);
  b.click_joy();
  CHECK(e.bpm == 120);
  b.run(288);
  b.click_joy();
  CHECK(e.bpm == 150);
  // Dois toques a 100 ms dariam 600: fica no máximo.
  b.run(2100);
  b.click_joy();
  b.run(88);
  b.click_joy();
  CHECK(e.bpm == 300);
  b.hal.set_fn(2, false);
  b.run(6);
  CHECK(e.mode == kModeChord && e.chord_on && e.chord_latched);

  // MIDI clock pelo menu (TEMPO > clock out): start, e 24 pulsos por semínima a partir dele.
  Bench c;
  const EngineState& ce = c.dev.engine();
  c.click_enc();
  c.turn(3);
  c.click_enc();
  c.turn(2);
  CHECK(ce.menu_item == 2);
  c.click_enc();
  CHECK(c.find(kMidiStart) < 0 && c.count(kMidiClock) == 0);  // desligado: nada
  c.turn(1);
  CHECK(ce.clock_out);
  int st = c.find(kMidiStart);
  CHECK(st >= 0 && st + 1 < c.midi_n && c.midi[st + 1] == kMidiClock);  // o primeiro pulso vem junto
  uint32_t t0 = c.midi_t[st];
  c.run(1100);
  CHECK(c.count_between(kMidiClock, t0, t0 + 1000) == 48);  // 1 s a 120 BPM
  // As notas continuam legíveis no meio dos pulsos de 1 byte.
  int mark = c.midi_n;
  c.press(0);
  CHECK(c.count(0x90, -1, mark) == 4 && c.count(0x90, 36, mark) == 1);
  c.release(0);
  // Sem escorregar: 137 BPM por 10 s são exatamente 548 pulsos.
  c.dev.engine_for_test().set_bpm(137);
  c.run(50);
  uint32_t t1 = c.dev.now_ms();
  c.run(10050);
  CHECK(c.count_between(kMidiClock, t1, t1 + 10000) == 548);
  // Desligar: stop, e nenhum pulso depois.
  c.click_enc();
  c.click_enc();
  c.turn(2);
  c.click_enc();
  c.turn(1);
  CHECK(!ce.clock_out && c.count(kMidiStop) == 1 && c.count(kMidiStart) == 1);
  uint32_t t2 = c.midi_t[c.find(kMidiStop)];
  c.run(500);
  CHECK(c.count_between(kMidiClock, t2, t2 + 1000) == 0);
}

// Modo pelo vermelho: toque percorre, vermelho + tecla escolhe, vermelho + encoder ajusta.
static void test_mode_select() {
  printf("modos pelo vermelho (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Mode order[] = {kModeNote, kModeStrum, kModeArp, kModeRepeat, kModeChord};
  for (Mode m : order) {
    b.tap_fn(2);
    CHECK(e.mode == m && e.overlay == kOvMode);
  }
  // Vermelho + tecla 1–7: modo direto. A tecla não toca, nem ao soltar, e o soltar do vermelho
  // não avança o modo. 6 e 7 (SEQ e LOOP) ainda não existem: avisam "em breve" e o modo fica.
  b.with_red([&] { b.press(3); b.release(3); });
  CHECK(e.mode == kModeArp && e.style == kModeArp && !e.chord_on);
  b.with_red([&] { b.press(1); b.release(1); });
  CHECK(e.mode == kModeNote && e.style == kModeArp);  // no NOTA, o estilo do acorde fica
  b.with_red([&] { b.press(4); b.release(4); });
  CHECK(e.mode == kModeRepeat);
  b.with_red([&] { b.press(5); b.release(5); });
  CHECK(e.mode == kModeRepeat && e.overlay == kOvSoon && e.soon == kSoonMode && e.ov_arg == kModeSeq);
  b.with_red([&] { b.press(6); b.release(6); });
  CHECK(e.mode == kModeRepeat && e.overlay == kOvSoon && e.ov_arg == kModeLoop);
  b.with_red([&] { b.press(0); b.release(0); });
  CHECK(e.mode == kModeChord);
  // Soltar o vermelho antes da tecla: o soltar da tecla também não toca.
  b.hal.set_fn(2, true);
  b.run(Bench::kLate);
  b.press(2);
  b.hal.set_fn(2, false);
  b.run(6);
  b.release(2);
  CHECK(e.mode == kModeStrum);
  CHECK(b.count(0x90) == 0 && b.count(0x80) == 0 && b.count(0x91) == 0);
  // Vermelho + encoder: o parâmetro de cada modo.
  b.with_red([&] { b.turn(2); });
  CHECK(e.strum_ms == 50 && e.overlay == kOvModeParam && e.key == 0);
  b.with_red([&] { b.press(3); b.release(3); b.turn(1); });
  CHECK(e.mode == kModeArp && e.arp_div == 4);  // 1/16 → 1/16t
  b.with_red([&] { b.press(4); b.release(4); b.turn(-1); });
  CHECK(e.mode == kModeRepeat && e.rep_div == 0);  // 1/8 → 1/4
  b.with_red([&] { b.press(1); b.release(1); b.turn(1); });
  CHECK(e.mode == kModeNote && e.note_octave == 1 && e.overlay == kOvOctave);
  b.with_red([&] { b.press(0); b.release(0); b.turn(-1); });
  CHECK(e.mode == kModeChord && e.chord_octave == -1 && e.overlay == kOvChordOctave);
  // O acorde em hold troca de estilo sem ser cortado: ACORDE → ARP → ACORDE.
  b.dev.engine_for_test().set_arp(kArpUp, 3);
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  int mark = b.midi_n;
  b.with_red([&] { b.press(3); b.release(3); });
  CHECK(e.chord_on && e.chord_latched);
  CHECK(b.count(0x80, -1, mark) >= 4);  // o acorde sustentado sai e o arpejo começa
  b.run(500);
  CHECK(b.count(0x90, -1, mark) >= 4);
  mark = b.midi_n;
  b.with_red([&] { b.press(0); b.release(0); });
  b.run(300);
  CHECK(b.count(0x90, -1, mark) == 4 && e.chord_n == 4);  // de volta ao acorde inteiro, sem arpejo
}

// STRUM: as notas saem uma depois da outra, o baixo primeiro.
static void test_strum() {
  printf("strum (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  uint8_t n[32];
  uint32_t t[32];
  b.with_red([&] { b.press(2); b.release(2); });
  CHECK(e.mode == kModeStrum && e.strum_ms == 40 && !e.strum_down);
  // C: baixo C2, depois C3 E3 G3, a cada 40 ms.
  int mark = b.midi_n;
  b.press(0);
  b.run(200);
  int k = b.note_ons(mark, n, t, 32);
  CHECK(k == 4 && n[0] == 36 && n[1] == 48 && n[2] == 52 && n[3] == 55);
  CHECK(k == 4 && t[1] - t[0] == 40 && t[2] - t[1] == 40 && t[3] - t[2] == 40);
  CHECK(e.chord_on && b.count(0x80, -1, mark) == 0);
  // Soltar solta todas.
  mark = b.midi_n;
  b.release(0);
  CHECK(!e.chord_on && b.count(0x80, -1, mark) == 4);
  // Descendo, a 20 ms: o baixo, depois G3 E3 C3.
  b.dev.engine_for_test().set_strum(20, true);
  mark = b.midi_n;
  b.press(0);
  b.run(100);
  k = b.note_ons(mark, n, t, 32);
  CHECK(k == 4 && n[0] == 36 && n[1] == 55 && n[2] == 52 && n[3] == 48);
  CHECK(k == 4 && t[3] - t[0] == 60);
  b.release(0);
  // Soltar no meio: o que falta não sai.
  b.dev.engine_for_test().set_strum(40, false);
  mark = b.midi_n;
  b.hal.set_key(0, true);
  b.run(50);  // duas notas (0 e 40 ms)
  b.hal.set_key(0, false);
  b.run(200);
  CHECK(b.count(0x90, -1, mark) == 2 && b.count(0x80, -1, mark) == 2);
  // Slash: segurar 6 e tocar 4 dedilha F/A, com o A2 primeiro.
  b.press(5);
  b.run(200);
  mark = b.midi_n;
  b.press(3);
  b.run(200);
  k = b.note_ons(mark, n, t, 32);
  CHECK(k == 4 && n[0] == 45 && n[1] == 53 && n[2] == 57 && n[3] == 60);
  CHECK_STR(e.chord_name, "F/A");
  b.release(3);
  b.release(5);
  // Hold: o acorde termina de soar e fica; o joystick muda o tipo sem redisparar.
  b.tap_fn(0);
  b.press(4);
  b.release(4);
  b.run(200);
  CHECK(e.chord_latched && e.chord_n == 4);
  mark = b.midi_n;
  b.joy(0, 1);  // G7
  CHECK_STR(e.chord_name, "G7");
  CHECK(b.count(0x90, -1, mark) == 1 && b.count(0x90, 65, mark) == 1 && b.count(0x80, -1, mark) == 0);
  b.joy(0, 0);
  // STOP solta tudo.
  b.click_joy();
  CHECK(!e.chord_on && b.count(0x90) == b.count(0x80));
}

// ARP: o padrão anda pelo acorde no tempo. A 120 BPM, 1/16 = 125 ms, nota de 62,5 ms.
static void test_arp() {
  printf("arpejo (issue #8)\n");
  uint8_t n[64];
  uint32_t t[64];
  // C com baixo: 36 48 52 55.
  const uint8_t expect[3][8] = {
      {36, 48, 52, 55, 36, 48, 52, 55},  // sobe
      {55, 52, 48, 36, 55, 52, 48, 36},  // desce
      {36, 48, 52, 55, 52, 48, 36, 48},  // vaivem, sem repetir as pontas
  };
  for (int p = 0; p < 3; p++) {
    Bench b;
    const EngineState& e = b.dev.engine();
    b.with_red([&] { b.press(3); b.release(3); });
    CHECK(e.mode == kModeArp);
    b.dev.engine_for_test().set_arp(p, 3);
    int mark = b.midi_n;
    b.press(0);
    b.run(1000);
    int k = b.note_ons(mark, n, t, 64);
    CHECK(k >= 8);
    bool order = k >= 8, timing = k >= 8;
    for (int i = 0; i < 8 && i < k; i++) {
      order = order && n[i] == expect[p][i];
      if (i) timing = timing && t[i] - t[i - 1] == 125;
    }
    CHECK(order);
    CHECK(timing);
    // Cada nota dura metade do passo: sai 63 ms depois (62,5 arredondado para cima).
    int off = b.find(0x80, n[0], mark);
    CHECK(off >= 0 && b.midi_t[off] - t[0] == 63);
    CHECK(b.count_between(0x90, t[0], t[0] + 1000) == 8);
    b.release(0);
    CHECK(!e.chord_on && b.count(0x90) == b.count(0x80));
  }
  // Aleatório: só notas do acorde, nunca a mesma duas vezes seguidas, todas aparecem.
  {
    Bench b;
    b.with_red([&] { b.press(3); b.release(3); });
    b.dev.engine_for_test().set_arp(kArpRandom, 3);
    int mark = b.midi_n;
    b.press(0);
    b.run(4000);
    int k = b.note_ons(mark, n, t, 64);
    CHECK(k >= 32);
    bool in_chord = true, no_repeat = true, timing = true;
    int seen[4] = {};
    const uint8_t chord[4] = {36, 48, 52, 55};
    for (int i = 0; i < k; i++) {
      bool found = false;
      for (int j = 0; j < 4; j++)
        if (n[i] == chord[j]) { found = true; seen[j]++; }
      in_chord = in_chord && found;
      if (i) no_repeat = no_repeat && n[i] != n[i - 1];
      if (i) timing = timing && t[i] - t[i - 1] == 125;
    }
    CHECK(in_chord && no_repeat && timing);
    CHECK(seen[0] && seen[1] && seen[2] && seen[3]);
    b.release(0);
  }
  // "+acorde": o acorde fica soando e o arpejo sobe pelas vozes de cima uma oitava acima.
  {
    Bench b;
    b.with_red([&] { b.press(3); b.release(3); });
    b.dev.engine_for_test().set_arp(kArpChord, 3);
    int mark = b.midi_n;
    b.press(0);
    b.run(800);
    int k = b.note_ons(mark, n, t, 64);
    CHECK(k >= 10);
    CHECK(n[0] == 36 && n[1] == 48 && n[2] == 52 && n[3] == 55);
    CHECK(n[4] == 60 && n[5] == 64 && n[6] == 67 && n[7] == 60 && t[4] == t[0] && t[5] - t[4] == 125);
    CHECK(b.count(0x80, 36, mark) == 0 && b.count(0x80, 55, mark) == 0);  // o acorde não pulsa
    CHECK(b.count(0x80, 60, mark) >= 2);
    b.release(0);
    CHECK(b.count(0x90) == b.count(0x80));
  }
  // Tercina: 1/8t a 90 BPM = 222,2 ms; nove passos dão 2 s certos, sem escorregar.
  {
    Bench b;
    b.with_red([&] { b.press(3); b.release(3); });
    b.dev.engine_for_test().set_bpm(90);
    b.dev.engine_for_test().set_arp(kArpUp, 2);
    int mark = b.midi_n;
    b.press(0);
    b.run(2100);
    int k = b.note_ons(mark, n, t, 64);
    CHECK(k >= 10 && t[9] - t[0] == 2000);
    bool steps = k >= 10;
    for (int i = 1; i < 10 && i < k; i++) steps = steps && (t[i] - t[i - 1] == 222 || t[i] - t[i - 1] == 223);
    CHECK(steps);
    b.release(0);
  }
  // Hold: o arpejo segue com a tecla solta, também no modo NOTA (as notas tocam por cima, no
  // canal 2). O joystick troca o tipo sem reiniciar. STOP para tudo.
  {
    Bench b;
    const EngineState& e = b.dev.engine();
    b.with_red([&] { b.press(3); b.release(3); });
    b.tap_fn(0);
    b.press(0);
    b.release(0);
    b.run(300);
    CHECK(e.chord_latched);
    b.joy(0, 1);  // Cmaj7: o B3 (59) entra no arpejo
    b.joy(0, 0);
    int mark = b.midi_n;
    b.run(700);
    CHECK(b.count(0x90, 59, mark) >= 1);
    b.with_red([&] { b.press(1); b.release(1); });  // NOTA
    CHECK(e.mode == kModeNote && e.style == kModeArp);
    mark = b.midi_n;
    b.press(2);
    b.run(500);
    b.release(2);
    CHECK(b.count(0x91, 64, mark) == 1 && b.count(0x90, -1, mark) >= 3);
    b.click_joy();
    CHECK(!e.chord_on);
    int after = b.midi_n;
    b.run(1000);
    CHECK(b.count(0x90, -1, after) == 0);
    CHECK(b.count(0x90) == b.count(0x80));
  }
}

// REPEAT: o acorde inteiro de novo a cada divisão, com o pulso do menu.
static void test_repeat() {
  printf("repeat (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  b.with_red([&] { b.press(4); b.release(4); });
  CHECK(e.mode == kModeRepeat && e.rep_div == 1 && e.rep_gate == 50);
  // 120 BPM, 1/8 = 250 ms: em 1 s, 4 batidas; cada uma dura 125 ms.
  int mark = b.midi_n;
  b.press(0);
  b.run(1100);
  int first = b.find(0x90, 48, mark);
  CHECK(first >= 0);
  uint32_t t0 = b.midi_t[first];
  CHECK(b.count_between(0x90, t0, t0 + 1000, 48) == 4);
  CHECK(b.count_between(0x90, t0, t0 + 1000) == 16);  // as 4 notas do acorde a cada batida
  int off = b.find(0x80, 48, first);
  CHECK(off >= 0 && b.midi_t[off] - t0 == 125);
  b.release(0);
  CHECK(!e.chord_on && b.count(0x90) == b.count(0x80));
  int after = b.midi_n;
  b.run(500);
  CHECK(b.midi_n == after);
  // Pulso de 20%: 50 ms de 250.
  b.dev.engine_for_test().set_repeat(1, 20);
  mark = b.midi_n;
  b.press(0);
  b.run(300);
  first = b.find(0x90, 48, mark);
  off = b.find(0x80, 48, first);
  CHECK(first >= 0 && off >= 0 && b.midi_t[off] - b.midi_t[first] == 50);
  b.release(0);
  // Com hold, segue; STOP para.
  b.tap_fn(0);
  b.press(5);
  b.release(5);
  mark = b.midi_n;
  b.run(1000);
  CHECK(b.count(0x90, 57, mark) == 4);
  b.click_joy();
  after = b.midi_n;
  b.run(600);
  CHECK(!e.chord_on && b.count(0x90, -1, after) == 0 && b.count(0x90) == b.count(0x80));
}

// Menu: páginas TEMPO e MODO, e tudo cabe nas linhas do OLED.
static void test_menu_pages() {
  printf("menu: páginas TEMPO e MODO (issue #8)\n");
  // Nomes em ASCII minúsculo; valores em ASCII (nomes de nota, som e modo vêm em maiúsculas); nome
  // + valor cabem em 21 colunas (126 px).
  EngineState probe;
  bool ascii = true, fits = true, named = true;
  for (int p = 0; p < kNumMenuPages; p++)
    for (int i = 0; i < kMenuPages[p].n; i++) {
      int id = kMenuPages[p].items[i];
      const char* name = menu_item_name(id);
      named = named && name[0];
      for (const char* c = name; *c; c++) ascii = ascii && *c >= 32 && *c < 127 && !(*c >= 'A' && *c <= 'Z');
      // Os valores mais largos de cada item.
      for (int v = 0; v < 24; v++) {
        probe.bpm = 300;
        probe.strum_ms = kStrumMsMax;
        probe.strum_down = true;
        probe.arp_pattern = (uint8_t)(v % kNumArpPatterns);
        probe.arp_div = probe.rep_div = (uint8_t)(v % kNumDivisions);
        probe.rep_gate = 90;
        probe.clock_out = v & 1;
        probe.key = (int8_t)(v % 12);
        probe.scale = (int8_t)(v % kNumScales);
        probe.mode = (Mode)(v % kNumModes);
        probe.hold = v & 1;
        probe.volume = 100;
        probe.chord_octave = probe.note_octave = -2;
        probe.lead = v & 2;
        probe.edit_key = 13;
        probe.key_oct[13] = -2;
        probe.key_inv[13] = (int8_t)(v % 4);
        probe.key_lock[13] = (JoyDir)(v % kDirCount);
        probe.sound[0] = probe.sound[1] = (uint8_t)(v % kNumPresets);
        probe.bright[0] = probe.bright[1] = 100;
        for (auto& f : probe.fav) f = (uint8_t)(v % kNumPresets);
        char val[16];
        Engine::menu_value(probe, id, val, sizeof val);
        for (const char* c = val; *c; c++) ascii = ascii && *c >= 32 && *c < 127;
        fits = fits && 2 + Display::text_width(name) + 6 + Display::text_width(val) <= 126;
      }
    }
  CHECK(ascii);
  CHECK(fits);
  CHECK(named);
  // Última linha da tela: o parâmetro do modo mais largo deixa um espaço (6 px) antes do tempo.
  Display scratch;
  int tempo_x = tempo_mark(scratch, 56, 300);
  CHECK(tempo_x == 100 && scratch.get(tempo_x, 62) && scratch.get(tempo_x + 2, 56));  // cabeça e haste
  bool row = Display::text_width("250ms desce") + 6 <= tempo_x && Display::text_width("1/16t 90%") + 6 <= tempo_x;
  for (int d = 0; d < kNumDivisions; d++)
    for (int a = 0; a < kNumArpPatterns; a++) {
      char buf[32];
      StrBuf sb(buf, sizeof buf);
      sb.add(kDivisions[d].name).add(" ").add(arp_pattern_name(a));
      row = row && Display::text_width(buf) + 6 <= tempo_x;
    }
  CHECK(row);

  Bench b;
  const EngineState& e = b.dev.engine();
  char v[16];
  b.click_enc();
  b.turn(2);
  CHECK(e.menu_page == 2);
  CHECK_STR(kMenuPages[e.menu_page].name, "MODO");
  b.click_enc();
  // strum veloc: 40 → 50 ms.
  b.click_enc();
  b.turn(2);
  CHECK(e.strum_ms == 50);
  Engine::menu_value(e, kMiStrumMs, v, sizeof v); CHECK_STR(v, "50 ms");
  b.click_enc();
  // strum direcao.
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.strum_down);
  Engine::menu_value(e, kMiStrumDir, v, sizeof v); CHECK_STR(v, "desce");
  b.click_enc();
  // arp padrao: dá a volta.
  b.turn(1);
  b.click_enc();
  b.turn(2);
  CHECK(e.arp_pattern == kArpUpDown);
  b.turn(-3);
  CHECK(e.arp_pattern == kArpChord);
  Engine::menu_value(e, kMiArpPattern, v, sizeof v); CHECK_STR(v, "+acorde");
  b.click_enc();
  // arp divisao: para no fim.
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  CHECK(e.arp_div == 2);
  Engine::menu_value(e, kMiArpDiv, v, sizeof v); CHECK_STR(v, "1/8t");
  b.turn(-9);
  CHECK(e.arp_div == 0);
  b.click_enc();
  // repeat divisao.
  b.turn(1);
  b.click_enc();
  b.turn(9);
  CHECK(e.rep_div == kNumDivisions - 1);
  Engine::menu_value(e, kMiRepDiv, v, sizeof v); CHECK_STR(v, "1/32");
  b.click_enc();
  // repeat pulso: de 10 em 10, entre 10 e 90%.
  b.turn(1);
  CHECK(e.menu_item == 5);
  b.click_enc();
  b.turn(-3);
  CHECK(e.rep_gate == 20);
  b.turn(-9);
  CHECK(e.rep_gate == 10);
  Engine::menu_value(e, kMiRepGate, v, sizeof v); CHECK_STR(v, "10%");
  b.click_enc();
  // A página TEMPO mostra o bpm e o clock.
  Engine::menu_value(e, kMiBpm, v, sizeof v); CHECK_STR(v, "120");
  Engine::menu_value(e, kMiClockOut, v, sizeof v); CHECK_STR(v, "deslig");
  // Teclas tocam com o menu aberto, já com o padrão novo.
  b.with_red([&] { b.press(3); b.release(3); });
  CHECK(e.menu_level == 2 && e.mode == kModeArp);
  int mark = b.midi_n;
  b.press(0);
  b.run(300);
  CHECK(b.count(0x90, 36, mark) == 1 && b.count(0x90, 60, mark) >= 1);  // acorde + arpejo
  b.release(0);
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
  // Oitava das notas: vermelho + encoder (mapa v2). O encoder sozinho é o tom, também no NOTA.
  b.with_red([&] { b.turn(1); });
  CHECK(b.dev.engine().note_octave == 1 && b.dev.engine().key == 0 && b.dev.engine().mode == kModeNote);
  b.press(0);
  CHECK(b.count(0x91, 72, mark) == 1);
  b.release(0);
  b.turn(2);
  CHECK(b.dev.engine().key == 2 && b.dev.engine().note_octave == 1);
  b.press(0);
  CHECK(b.count(0x91, 74, mark) == 1);  // D5: grau 1 de ré, uma oitava acima
  b.release(0);
  b.turn(-2);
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

// Mapa v2: a ordem decide. Tecla e depois botão ajusta a tecla; botão e depois tecla escolhe uma
// opção; a até 30 ms um do outro, vale tocar.
static void test_v2_order() {
  printf("mapa v2: tecla antes ou depois do botão (issue #8)\n");
  {
    // Tecla primeiro: cinza desce a oitava dela, vermelho sobe, até ±2. HOLD e modo não mudam.
    Bench b;
    const EngineState& e = b.dev.engine();
    b.press(0);
    int mark = b.midi_n;
    b.edit(0);
    CHECK(e.key_oct[0] == -1 && e.chord_notes[0] == 24 && e.chord_notes[1] == 36);
    CHECK(!e.hold && e.overlay == kOvKeyOctave && e.edit_key == 0 && e.chord_on);
    // Troca só as notas que mudam: o C2 (36), que era o baixo, vira a fundamental e não redispara.
    CHECK(b.count(0x90, 24, mark) == 1 && b.count(0x80, 52, mark) == 1 && b.count(0x80, 36, mark) == 0);
    for (int i = 0; i < 4; i++) b.edit(2);
    CHECK(e.key_oct[0] == 2 && e.mode == kModeChord && e.chord_notes[1] == 72);
    for (int i = 0; i < 5; i++) b.edit(0);
    CHECK(e.key_oct[0] == -2);
    b.release(0);
    b.press(1);
    CHECK(e.key_oct[1] == 0 && e.chord_notes[1] == 50);  // as outras teclas ficam como estavam
    b.release(1);
    CHECK(!e.hold && e.mode == kModeChord && e.sound[kLayerChord] == 0);
  }
  {
    // Botão primeiro: cinza + 1–4 preset (em breve), cinza + 5–7 nada; amarelo + tecla favorito.
    // A tecla não toca, e o soltar do botão não dispara o toque.
    Bench b;
    const EngineState& e = b.dev.engine();
    for (int k = 0; k < 4; k++) {
      b.with_fn(0, [&] { b.press(k); b.release(k); });
      CHECK(e.overlay == kOvSoon && e.soon == kSoonPreset && e.ov_arg == k && !e.hold);
    }
    b.run(1600);  // o aviso some
    b.with_fn(0, [&] { b.press(5); b.release(5); });
    CHECK(e.overlay == kOvNone && !e.hold);
    b.with_fn(1, [&] { b.press(2); b.release(2); });
    CHECK(e.sound[kLayerChord] == 2 && e.overlay == kOvFav && e.ov_arg == 2);
    CHECK(b.midi_n == 0 && !e.chord_on);
    // Com duas teclas (slash), o botão ajusta a de cima: segurar 6, tocar 4 (F/A), vermelho.
    b.press(5);
    b.press(3);
    CHECK_STR(e.chord_name, "F/A");
    b.edit(2);
    CHECK(e.key_oct[3] == 1 && e.key_oct[5] == 0 && e.edit_key == 3);
    CHECK_STR(e.chord_name, "F/A");
    CHECK(e.chord_notes[1] == 65);
    b.edit(1);
    CHECK(e.key_inv[3] == 1 && e.key_inv[5] == 0);
    b.edit(0);
    CHECK(e.key_oct[3] == 0 && !e.hold);
    b.release(3);
    b.release(5);
  }
  {
    // Juntos (até 30 ms): vale tocar. A nota sai na mesma hora que sairia sem o botão.
    Bench b;
    const EngineState& e = b.dev.engine();
    uint32_t t = b.dev.now_ms();
    b.hal.set_key(3, true);
    b.run(6);
    int i = b.find(0x90);
    uint32_t lat = i >= 0 ? b.midi_t[i] - t : 999;
    b.release(3);
    // Vermelho e, 10 ms depois, a tecla 3: toca F e o modo não muda, nem ao soltar o vermelho.
    b.hal.set_fn(2, true);
    b.run(10);
    int mark = b.midi_n;
    t = b.dev.now_ms();
    b.hal.set_key(3, true);
    b.run(6);
    i = b.find(0x90, -1, mark);
    CHECK(i >= 0 && b.midi_t[i] - t == lat && e.chord_on && e.mode == kModeChord);
    CHECK_STR(e.chord_name, "F");
    b.hal.set_fn(2, false);
    b.run(6);
    b.release(3);
    CHECK(e.mode == kModeChord);
    // Na borda: 30 ms ainda é tocar; 32 ms já é atalho.
    b.hal.set_fn(2, true);
    b.run(30);
    b.press(2);
    CHECK(e.chord_on && e.mode == kModeChord);
    b.release(2);
    b.hal.set_fn(2, false);
    b.run(6);
    b.hal.set_fn(2, true);
    b.run(32);
    b.press(2);
    CHECK(!e.chord_on && e.mode == kModeStrum);
    b.release(2);
    b.hal.set_fn(2, false);
    b.run(6);
    CHECK(e.mode == kModeStrum);
    // Tecla e, 10 ms depois, o cinza: toca, sem oitava nem HOLD.
    b.hal.set_key(0, true);
    b.run(10);
    b.tap_fn(0);
    CHECK(e.chord_on && e.key_oct[0] == 0 && !e.hold);
    b.release(0);
    // O vermelho segurado depois de uma tecla junta ainda vale com o encoder (parâmetro do modo).
    b.hal.set_key(0, true);
    b.run(5);
    b.hal.set_fn(2, true);
    b.run(6);
    b.turn(2);
    b.hal.set_fn(2, false);
    b.run(6);
    CHECK(e.strum_ms == 50 && e.mode == kModeStrum && e.key_oct[0] == 0);
    b.release(0);
  }
}

// Mapa v2: toques ao soltar, consumidos por giro, combinação e pressão longa; HOLD pelo cinza
// segurado com uma tecla.
static void test_v2_taps() {
  printf("mapa v2: toques, pressão longa e HOLD (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  // O toque dispara ao soltar.
  b.hal.set_fn(0, true);
  b.run(100);
  CHECK(!e.hold);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(e.hold);
  b.tap_fn(0);
  CHECK(!e.hold);
  // Pressão longa (0,5 s) sem tecla: nenhum botão dispara.
  for (int f = 0; f < kNumFn; f++) {
    b.hal.set_fn(f, true);
    b.run(600);
    b.hal.set_fn(f, false);
    b.run(6);
  }
  CHECK(!e.hold && e.sound[kLayerChord] == 0 && e.mode == kModeChord);
  // Giro: amarelo + encoder é brilho, e o som fica.
  b.with_fn(1, [&] { b.turn(-2); });
  CHECK(e.bright[kLayerChord] == 50 && e.sound[kLayerChord] == 0);
  // Combinação com o joystick: cinza + clique é STOP, e o HOLD fica.
  b.with_fn(0, [&] { b.click_joy(); });
  CHECK(!e.hold && e.overlay == kOvStop);
  // Toques sozinhos: amarelo troca o som, vermelho o modo.
  b.tap_fn(1);
  CHECK(e.sound[kLayerChord] == 1);
  b.tap_fn(2);
  CHECK(e.mode == kModeNote);
  b.with_red([&] { b.press(0); b.release(0); });
  CHECK(e.mode == kModeChord);

  // Com a tecla: segurar o cinza mostra o progresso e, em 0,5 s, liga o HOLD sem mexer na oitava.
  b.press(0);
  b.run(Bench::kLate);
  b.hal.set_fn(0, true);
  b.run(100);
  CHECK(e.overlay != kOvHoldPress);  // um toque curto não pisca o aviso
  b.run(200);
  CHECK(e.overlay == kOvHoldPress && e.hold_press >= 50 && e.hold_press <= 70 && !e.hold);
  b.run(250);
  CHECK(e.hold && e.key_oct[0] == 0 && e.overlay == kOvHold);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(e.hold && e.key_oct[0] == 0);
  b.release(0);
  CHECK(e.chord_latched);
  // Desliga do mesmo jeito, e o acorde em hold continua até soltar a tecla nova.
  b.press(4);
  b.run(Bench::kLate);
  b.hal.set_fn(0, true);
  b.run(560);
  CHECK(!e.hold && e.chord_on && !e.chord_latched);
  b.hal.set_fn(0, false);
  b.run(6);
  b.release(4);
  CHECK(!e.chord_on);
  // Soltar antes de 0,5 s: oitava -1 da tecla, e o HOLD fica como estava.
  b.press(4);
  b.run(Bench::kLate);
  b.hal.set_fn(0, true);
  b.run(300);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(e.key_oct[4] == -1 && !e.hold && e.overlay == kOvKeyOctave);
  // Girar com a tecla e o cinza: volume, sem oitava e sem HOLD, mesmo segurando mais de 0,5 s.
  b.run(Bench::kLate);
  b.hal.set_fn(0, true);
  b.run(10);
  b.turn(-1);
  b.run(700);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(e.volume == 75 && e.key_oct[4] == -1 && !e.hold && e.overlay == kOvVolume);
  // Outra tecla no meio: combinação, sem oitava e sem HOLD.
  b.run(Bench::kLate);
  b.hal.set_fn(0, true);
  b.run(100);
  b.press(2);
  b.run(600);
  b.hal.set_fn(0, false);
  b.run(6);
  CHECK(e.key_oct[4] == -1 && e.key_oct[2] == 0 && !e.hold && e.overlay != kOvHoldPress);
  b.release(2);
  b.release(4);
  // Vermelho com a tecla, segurado: perde o toque (sem oitava), e vermelho + clique é tap tempo.
  b.press(1);
  b.run(Bench::kLate);
  b.hal.set_fn(2, true);
  b.run(600);
  b.hal.set_fn(2, false);
  b.run(6);
  CHECK(e.key_oct[1] == 0 && e.mode == kModeChord);
  b.release(1);
}

// Mapa v2: o encoder não depende da tecla; favoritos; SEQ e LOOP em breve.
static void test_v2_encoder_and_favorites() {
  printf("mapa v2: encoder sempre tom e escala, favoritos (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  // Com a tecla apertada, girar muda o tom (e o acorde junto), não a inversão.
  b.press(0);
  b.turn(1);
  CHECK(e.key == 1 && e.key_inv[0] == 0 && e.chord_notes[1] == 49 && e.overlay == kOvKey);
  // Apertado + girar: escala, não a oitava da tecla.
  b.hal.set_enc_sw(true);
  b.run(5);
  b.turn(1);
  b.hal.set_enc_sw(false);
  b.run(5);
  CHECK(e.scale == 1 && e.key_oct[0] == 0 && e.menu_level == 0);
  b.release(0);
  b.turn(-1);
  b.hal.set_enc_sw(true);
  b.run(5);
  b.turn(-1);
  b.hal.set_enc_sw(false);
  b.run(5);
  CHECK(e.key == 0 && e.scale == 0);
  // Favoritos: os 6 sons e o PAD de novo no 7.
  const uint8_t def[kNumFavs] = {0, 1, 2, 3, 4, 5, 0};
  bool same = true;
  for (int i = 0; i < kNumFavs; i++) same = same && e.fav[i] == def[i];
  CHECK(same);
  b.with_fn(1, [&] { b.press(4); b.release(4); });
  CHECK(e.sound[kLayerChord] == 4 && e.sound[kLayerNote] == 3);
  b.with_fn(1, [&] { b.press(6); b.release(6); });
  CHECK(e.sound[kLayerChord] == 0);
  // No NOTA, o favorito vai para a camada das notas.
  b.with_red([&] { b.press(1); b.release(1); });
  b.with_fn(1, [&] { b.press(5); b.release(5); });
  CHECK(e.sound[kLayerNote] == 5 && e.sound[kLayerChord] == 0);
  // O favorito 3 trocado no menu SOM (fav 3 é o 7º item): amarelo + 3 já traz o som novo.
  b.menu_item(4, 6);
  CHECK(e.menu_level == 3);
  CHECK_STR(kMenuPages[e.menu_page].name, "SOM");
  b.turn(2);
  CHECK(e.fav[2] == 4);
  b.menu_close();
  b.with_fn(1, [&] { b.press(2); b.release(2); });
  CHECK(e.sound[kLayerNote] == 4);
  // Variante de 14 teclas: a fileira de cima repete os graus (tecla 10 = grau 3).
  Bench b14(14);
  b14.with_fn(1, [&] { b14.press(9); b14.release(9); });
  CHECK(b14.dev.engine().sound[kLayerChord] == 2 && b14.midi_n == 0);
  // SEQ e LOOP ainda não existem; o toque do vermelho os pula.
  CHECK(mode_ready(kModeRepeat) && !mode_ready(kModeSeq) && !mode_ready(kModeLoop));
  CHECK_STR(mode_name(kModeSeq), "SEQ");
  CHECK_STR(mode_name(kModeLoop), "LOOP");
}

// Mapa v2: todo atalho tem um item no menu (TOCAR, ACORDE e SOM; MODO e TEMPO têm testes próprios).
static void test_v2_menu() {
  printf("mapa v2: itens do menu para cada atalho (issue #8)\n");
  const char* pages[kNumMenuPages] = {"TOCAR", "ACORDE", "MODO", "TEMPO", "SOM"};
  for (int p = 0; p < kNumMenuPages; p++) CHECK_STR(kMenuPages[p].name, pages[p]);
  Bench b;
  const EngineState& e = b.dev.engine();
  // TOCAR: tom, escala, modo, hold, volume, oitava do acorde e das notas.
  b.menu_item(0, 0);
  b.turn(2);
  CHECK(e.key == 2 && e.overlay == kOvNone);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.scale == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.mode == kModeNote && e.overlay == kOvNone);
  b.turn(4);  // STRUM, ARP, REPEAT e, pulando SEQ e LOOP, ACORDE
  CHECK(e.mode == kModeChord);
  b.turn(-1);
  CHECK(e.mode == kModeRepeat);
  b.turn(1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.hold && e.overlay == kOvNone);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-2);
  CHECK(e.volume == 70);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.chord_octave == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  CHECK(e.note_octave == -1 && e.menu_item == 6);
  char v[16];
  Engine::menu_value(e, kMiKey, v, sizeof v); CHECK_STR(v, "D");
  Engine::menu_value(e, kMiMode, v, sizeof v); CHECK_STR(v, "ACORDE");
  Engine::menu_value(e, kMiChordOct, v, sizeof v); CHECK_STR(v, "+1");
  b.menu_close();
  CHECK(e.menu_level == 0);
  // Desligar o HOLD no menu solta o acorde retido.
  b.press(0);
  b.release(0);
  CHECK(e.chord_latched);
  b.menu_item(0, 3);
  b.turn(1);
  CHECK(!e.hold && !e.chord_on);
  b.menu_close();
  // ACORDE: escolhe a tecla 5 e ajusta oitava, inversão e trava dela.
  b.menu_item(1, 3);
  b.turn(4);
  CHECK(e.edit_key == 4);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.key_oct[4] == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.key_inv[4] == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.key_lock[4] == kDirUp);
  Engine::menu_value(e, kMiKeyLock, v, sizeof v); CHECK_STR(v, "7");
  Engine::menu_value(e, kMiKeyInv, v, sizeof v); CHECK_STR(v, "1a");
  // Com a tecla tocando, a trava do menu muda o acorde na hora (e o encoder segue no menu).
  b.press(4);
  // Am7 (grau 5 em ré menor), 1ª inversão: C6 embaixo (oitava global +1 e a da tecla +1).
  CHECK(e.chord_locked && e.chord_dir == kDirUp && e.chord_n == 5 && e.chord_notes[1] == 84);
  CHECK_STR(e.chord_name, "Am7");
  b.turn(-1);
  CHECK(e.key_lock[4] == kDirCenter && !e.chord_locked && e.key == 2 && e.chord_n == 4);
  CHECK_STR(e.chord_name, "Am");
  b.release(4);
  b.menu_close();
  // SOM: som e brilho de cada camada.
  b.menu_item(4, 0);
  b.turn(1);
  CHECK(e.sound[kLayerChord] == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  CHECK(e.sound[kLayerNote] == 2);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  CHECK(e.bright[kLayerChord] == 55);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  CHECK(e.bright[kLayerNote] == 65);
  b.menu_close();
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
  test_midi_queue();
  test_tempo();
  test_mode_select();
  test_strum();
  test_arp();
  test_repeat();
  test_menu_pages();
  test_hold_and_note_mode();
  test_joystick_on_held_chord();
  test_function_shift();
  test_v2_order();
  test_v2_taps();
  test_v2_encoder_and_favorites();
  test_v2_menu();
  test_14_keys();
  test_voice_budget();
  test_render_cost();
  test_display();
  printf("%d verificações, %d falhas\n", g_checks, g_fail);
  return g_fail ? 1 : 0;
}
