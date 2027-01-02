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

// Nome, romano e origem de um acorde num mapa do joystick, com a grafia que a tela usa.
struct Named { char name[16], roman[12]; const char* src; int root_off; };
static Named named(int key, int scale, int degree, JoyDir dir, int map) {
  Named r{};
  Chord c = build_chord(key, scale, degree, dir, map);
  chord_name(c, chord_flats(c, key_uses_flats(key, scale)), r.name, sizeof r.name);
  roman_name(c, r.roman, sizeof r.roman);
  r.src = borrow_source(c);
  r.root_off = c.root_off;
  return r;
}

static void test_joy_maps_theory() {
  printf("modos do joystick: rótulos, empréstimo e tensões (issue #8)\n");
  // Rótulos: o centro vazio e o ↑ preenchido em todo mapa (o simulador lista os mapas até um ↑ vazio);
  // o padrão é o de dir_label; mapa ou direção inválidos não têm rótulo.
  bool labels = true;
  for (int m = 0; m < kNumJoyMaps; m++) {
    labels = labels && joy_label(m, kDirCenter)[0] == 0 && joy_label(m, kDirUp)[0] && joy_map_name(m)[0];
    labels = labels && (m == kMapDefault) == (joy_map_tag(m)[0] == 0);
  }
  for (int d = 0; d < kDirCount; d++) labels = labels && strcmp(joy_label(kMapDefault, (JoyDir)d), dir_label((JoyDir)d)) == 0;
  CHECK(labels);
  CHECK_STR(joy_label(kNumJoyMaps, kDirUp), "");
  CHECK_STR(joy_label(kMapBorrow, kDirCount), "");
  CHECK_STR(joy_label(kMapBorrow, kDirUp), "paralelo");
  CHECK_STR(joy_label(kMapTension, kDirUpLeft), "9sus4");
  CHECK_STR(joy_label(kMapExpr, kDirDown), "filtro");
  CHECK_STR(joy_map_name(kMapBorrow), "emprestimo");
  CHECK(!joy_map_types(kMapExpr) && joy_map_types(kMapBorrow));
  // Dó maior, ↑ paralelo: a menor natural, com a grafia em bemóis (Ab, não G#).
  const char* par_c[7] = {"Cm", "Ddim", "Eb", "Fm", "Gm", "Ab", "Bb"};
  const char* par_c_r[7] = {"i", "iio", "bIII", "iv", "v", "bVI", "bVII"};
  for (int d = 0; d < 7; d++) {
    Named n = named(0, 0, d, kDirUp, kMapBorrow);
    CHECK_STR(n.name, par_c[d]);
    CHECK_STR(n.roman, par_c_r[d]);
    CHECK_STR(n.src, "menor");
  }
  // As outras escalas de origem em dó maior.
  Named n = named(0, 0, 1, kDirDown, kMapBorrow);  // napolitano
  CHECK_STR(n.name, "Db"); CHECK_STR(n.roman, "bII"); CHECK_STR(n.src, "frigio");
  n = named(0, 0, 3, kDirUpRight, kMapBorrow);  // lídio: #iv°, com sustenido
  CHECK_STR(n.name, "F#dim"); CHECK_STR(n.roman, "#ivo"); CHECK_STR(n.src, "lidio");
  n = named(0, 0, 1, kDirUpRight, kMapBorrow);
  CHECK_STR(n.name, "D"); CHECK_STR(n.roman, "II");
  n = named(0, 0, 6, kDirRight, kMapBorrow);
  CHECK_STR(n.name, "Bb"); CHECK_STR(n.roman, "bVII"); CHECK_STR(n.src, "mixo");
  n = named(0, 0, 3, kDirDownRight, kMapBorrow);  // dórico: o IV é o mesmo
  CHECK_STR(n.name, "F"); CHECK_STR(n.roman, "IV"); CHECK_STR(n.src, "dorico");
  n = named(0, 0, 2, kDirDownLeft, kMapBorrow);  // harmônica: III+
  CHECK_STR(n.name, "Ebaug"); CHECK_STR(n.roman, "bIII+"); CHECK_STR(n.src, "m harm");
  n = named(0, 0, 3, kDirDownLeft, kMapBorrow);
  CHECK_STR(n.name, "Fm"); CHECK_STR(n.roman, "iv");
  // Funções: V/x e subV/x, com 7ª, perto da tecla.
  n = named(0, 0, 1, kDirLeft, kMapBorrow);
  CHECK_STR(n.name, "A7"); CHECK_STR(n.roman, "V/ii"); CHECK_STR(n.src, "dom sec"); CHECK(n.root_off == 9);
  n = named(0, 0, 4, kDirLeft, kMapBorrow);
  CHECK_STR(n.name, "D7"); CHECK_STR(n.roman, "V/V"); CHECK(n.root_off == 2);
  n = named(0, 0, 0, kDirLeft, kMapBorrow);
  CHECK_STR(n.name, "G7"); CHECK_STR(n.roman, "V/I"); CHECK(n.root_off == 7);
  n = named(0, 0, 6, kDirLeft, kMapBorrow);
  CHECK_STR(n.name, "F#7"); CHECK_STR(n.roman, "V/vii");
  n = named(0, 0, 1, kDirUpLeft, kMapBorrow);
  CHECK_STR(n.name, "Eb7"); CHECK_STR(n.roman, "subV/ii"); CHECK_STR(n.src, "tritono"); CHECK(n.root_off == 3);
  n = named(0, 0, 6, kDirUpLeft, kMapBorrow);
  CHECK_STR(n.roman, "subV/vii");
  // Fá maior: bVI, bVII e iv.
  n = named(5, 0, 5, kDirUp, kMapBorrow); CHECK_STR(n.name, "Db"); CHECK_STR(n.roman, "bVI");
  n = named(5, 0, 6, kDirUp, kMapBorrow); CHECK_STR(n.name, "Eb"); CHECK_STR(n.roman, "bVII");
  n = named(5, 0, 3, kDirUp, kMapBorrow); CHECK_STR(n.name, "Bbm"); CHECK_STR(n.roman, "iv");
  // Lá menor, ↑ paralelo: a maior (IV e V maiores); ↙ harmônica: V e vii°; ↘ dórico: IV.
  const char* par_a[7] = {"A", "Bm", "C#m", "D", "E", "F#m", "G#dim"};
  const char* par_a_r[7] = {"I", "ii", "#iii", "IV", "V", "#vi", "#viio"};
  for (int d = 0; d < 7; d++) {
    Named m = named(9, 1, d, kDirUp, kMapBorrow);
    CHECK_STR(m.name, par_a[d]);
    CHECK_STR(m.roman, par_a_r[d]);
    CHECK_STR(m.src, "maior");
  }
  n = named(9, 1, 4, kDirDownLeft, kMapBorrow); CHECK_STR(n.name, "E"); CHECK_STR(n.roman, "V");
  n = named(9, 1, 6, kDirDownLeft, kMapBorrow); CHECK_STR(n.name, "G#dim"); CHECK_STR(n.roman, "#viio");
  n = named(9, 1, 3, kDirDownRight, kMapBorrow); CHECK_STR(n.name, "D"); CHECK_STR(n.roman, "IV");
  // Pentatônica maior de dó (5 notas): o grau é o da escala dos acordes (maior), e as teclas de cima
  // ficam na oitava de cima.
  n = named(0, 8, 3, kDirUp, kMapBorrow); CHECK_STR(n.name, "Gm"); CHECK_STR(n.roman, "v"); CHECK(n.root_off == 7);
  n = named(0, 8, 5, kDirUp, kMapBorrow); CHECK_STR(n.name, "Cm"); CHECK_STR(n.roman, "i"); CHECK(n.root_off == 12);
  n = named(0, 8, 6, kDirDown, kMapBorrow); CHECK_STR(n.name, "Db"); CHECK_STR(n.roman, "bII"); CHECK(n.root_off == 13);
  // Pentatônica menor de lá: o paralelo é a maior.
  n = named(9, 9, 1, kDirUp, kMapBorrow); CHECK_STR(n.name, "C#m"); CHECK_STR(n.roman, "#iii"); CHECK_STR(n.src, "maior");
  // Blues de lá (6 notas): a b5 não tem grau, fica o diminuto de passagem, em qualquer direção.
  for (int d = 1; d < kDirCount; d++) {
    n = named(9, 10, 3, (JoyDir)d, kMapBorrow);
    CHECK_STR(n.name, "D#dim");
    CHECK_STR(n.roman, "bvo");
    CHECK_STR(n.src, "");
  }
  n = named(9, 10, 2, kDirUp, kMapBorrow); CHECK_STR(n.name, "D"); CHECK_STR(n.roman, "IV");
  // Origem igual à escala: o mesmo acorde (dórico num tom dórico).
  n = named(2, 3, 3, kDirDownRight, kMapBorrow); CHECK_STR(n.name, "G"); CHECK_STR(n.roman, "IV");
  // No centro, todo mapa toca a tríade da escala.
  for (int m = 0; m < kNumJoyMaps; m++) {
    n = named(0, 0, 5, kDirCenter, m);
    CHECK_STR(n.name, "Am");
  }
  // TENSOES: cores fixas na fundamental do grau.
  const char* ten[kDirCount] = {"C", "C13", "Cmaj7(#11)", "C6/9", "Cm9", "Cm11", "C7(b9)", "C7(#9)", "C9sus4"};
  for (int d = 0; d < kDirCount; d++) { n = named(0, 0, 0, (JoyDir)d, kMapTension); CHECK_STR(n.name, ten[d]); }
  Chord t = build_chord(0, 0, 0, kDirUp, kMapTension);
  CHECK(t.n == 5 && t.iv[1] == 4 && t.iv[2] == 10 && t.iv[3] == 14 && t.iv[4] == 21);
  n = named(0, 0, 1, kDirDown, kMapTension); CHECK_STR(n.name, "Dm11"); CHECK_STR(n.roman, "ii");
  n = named(0, 0, 4, kDirUp, kMapTension); CHECK_STR(n.name, "G13"); CHECK_STR(n.roman, "V");
  // EXPRESSAO não muda o acorde.
  n = named(0, 0, 0, kDirUp, kMapExpr); CHECK_STR(n.name, "C");
  // Nenhum romano, origem ou rótulo passa do que a linha de baixo do acorde comporta: romano à
  // esquerda, "trava " e o rótulo (ou a origem) à direita, com 4 px entre eles.
  bool fits = true;
  for (int m = 0; m < kNumJoyMaps; m++)
    for (int sc = 0; sc < kNumScales; sc++)
      for (int dg = 0; dg < 7; dg++)
        for (int d = 1; d < kDirCount; d++) {
          Chord c = build_chord(0, sc, dg, (JoyDir)d, m);
          char rn[12], right[24];
          roman_name(c, rn, sizeof rn);
          StrBuf rb(right, sizeof right);
          rb.add("trava ").add(m == kMapBorrow ? (c.source ? borrow_source(c) : "sem grau") : joy_label(m, (JoyDir)d));
          fits = fits && Display::text_width(rn) + 4 + Display::text_width(right) <= 128;
        }
  CHECK(fits);
}

// Bancada: aparelho + circuito simulado. Guarda a saída MIDI com o ms em que cada byte saiu.
struct Bench {
  static constexpr int kMidiMax = 16384;
  Config cfg;
  SimHal hal;
  // No heap: cada aparelho tem ~200 KB de linhas de atraso (reverb e chorus), e os testes inteiros
  // inlinados no main passariam dos 8 MB de pilha.
  Device& dev;
  uint8_t midi[kMidiMax];
  uint32_t midi_t[kMidiMax];
  int midi_n = 0;
  // audio: cada tique também gera 48 quadros, como no simulador (o looper precisa do áudio andando);
  // com cap, guarda a saída (até cap_max quadros).
  bool audio = false;
  float* cap_l = nullptr;
  float* cap_r = nullptr;
  int cap_n = 0, cap_max = 0;
  // loop_s: segundos do looper (-1: o padrão da placa; 0: sem memória).
  explicit Bench(int keys = 7, int loop_s = -1) : dev(*new Device) {
    if (keys == 14) config_14_keys(cfg); else config_7_keys(cfg);
    if (loop_s >= 0) cfg.loop_seconds = (uint8_t)loop_s;
    hal.configure(cfg);
    dev.init(&hal, cfg);
    run(20);  // joystick calibra o centro
    midi_n = 0;
  }
  ~Bench() { delete &dev; }
  Bench(const Bench&) = delete;
  Bench& operator=(const Bench&) = delete;
  void run(int ms) {
    for (int i = 0; i < ms; i++) {
      hal.tick();
      dev.control_tick();
      if (audio) {
        float L[48], R[48];
        dev.render(L, R, 48);
        for (int j = 0; j < 48 && cap_l && cap_n < cap_max; j++, cap_n++) {
          cap_l[cap_n] = L[j];
          cap_r[cap_n] = R[j];
        }
      }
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
  void hold_joy(int ms) { hal.set_joy_sw(true); run(ms); hal.set_joy_sw(false); run(6); }
  // Atalhos dos testes de som, sem o menu (o menu tem testes próprios).
  void engine_set_sound(int layer, int id) { dev.engine_for_test().set_sound(layer, id); run(1); }
  void engine_set_param(int layer, int p, int v) { dev.engine_for_test().set_param(layer, p, v); run(1); }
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
  // Polaridade na placa: botões de função em nível alto quando apertados, clique do encoder em baixo.
  for (int f = 0; f < kNumFn; f++) {
    CHECK(!in.gpio[kPinFnGray + f] && !in.fn[f]);
    b.hal.set_fn(f, true);
    b.run(6);
    CHECK(in.gpio[kPinFnGray + f] && in.fn[f]);
    b.hal.set_fn(f, false);
    b.run(6);
    CHECK(!in.fn[f]);
  }
  CHECK(in.gpio[kPinEncSw] && !in.enc_sw);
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
  // Menu TEMPO (a quinta página): bpm de 1 em 1.
  b.click_enc();
  b.turn(kPageTempo);
  CHECK(e.menu_level == 1 && e.menu_page == kPageTempo);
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
  c.turn(kPageTempo);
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
  const Mode order[] = {kModeNote, kModeStrum, kModeArp, kModeRepeat, kModeSeq, kModeLoop, kModeChord};
  for (Mode m : order) {
    b.tap_fn(2);
    CHECK(e.mode == m && e.overlay == kOvMode);
  }
  // Vermelho + tecla 1–7: modo direto. A tecla não toca, nem ao soltar, e o soltar do vermelho
  // não avança o modo. 6 é o SEQ e 7 o LOOP (nos dois, o estilo do acorde fica).
  b.with_red([&] { b.press(3); b.release(3); });
  CHECK(e.mode == kModeArp && e.style == kModeArp && !e.chord_on);
  b.with_red([&] { b.press(1); b.release(1); });
  CHECK(e.mode == kModeNote && e.style == kModeArp);  // no NOTA, o estilo do acorde fica
  b.with_red([&] { b.press(4); b.release(4); });
  CHECK(e.mode == kModeRepeat);
  b.with_red([&] { b.press(5); b.release(5); });
  CHECK(e.mode == kModeSeq && e.style == kModeRepeat && e.overlay == kOvMode);
  b.with_red([&] { b.press(6); b.release(6); });
  CHECK(e.mode == kModeLoop && e.style == kModeRepeat && e.overlay == kOvMode);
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
        probe.fx_on = v & 1;
        probe.dly_div = (uint8_t)(v % kNumDelayDivs);
        probe.dly_fb = 90;
        probe.dly_tone = probe.reverb = 100;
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
        probe.key_lock_map[13] = (uint8_t)(v / kDirCount % 3);  // PADRAO, EMPRESTIMO, TENSOES
        probe.joy_map = (uint8_t)(v % kNumJoyMaps);
        probe.sound[0] = probe.sound[1] = (uint8_t)(v % kNumFactory);
        probe.bright[0] = probe.bright[1] = 100;
        for (auto& f : probe.fav) f = (uint8_t)(v % kNumFactory);
        // Sons do usuário com o nome mais longo possível ("U8 " + 6 letras) e editados ("*").
        for (int i = 0; i < kNumUserSlots; i++) {
          StrBuf nb(probe.user[i].name, kSoundName);
          nb.add("U").add_int(i + 1).add(" ").add("FELTRO");
        }
        probe.edit[0] = probe.edit[1] = probe.user[7];
        probe.edited[0] = probe.edited[1] = true;
        probe.edit_layer = (uint8_t)(v & 1);
        probe.save_slot = (uint8_t)(v % kNumUserSlots);
        // Presets com o som de nome mais longo, tempos do SISTEMA, bateria cheia e a USB.
        probe.preset_sel = (uint8_t)(v % kNumPresets);
        for (auto& pr : probe.preset) {
          pr.used = v & 2;
          pr.mode = (uint8_t)(v % kNumModes);
          pr.sound[0] = pr.sound[1] = probe.user[7];
        }
        probe.dim_time = (uint8_t)(v % kNumDimTimes);
        probe.sleep_time = (uint8_t)(v % kNumSleepTimes);
        probe.battery_mv = (uint16_t)(4200 - v);
        probe.battery_pct = (uint8_t)(100 - (v & 1) * 90);
        probe.usb = v & 1;
        // Looper: todos os estados, a trilha 4, o pan mais largo, "livre" e os números de compassos.
        probe.loop_ok = v % 7 != 0;
        probe.loop = (uint8_t)(v % 6);
        probe.loop_track = probe.loop_rec = (uint8_t)(v % 4);
        probe.loop_content = (uint8_t)(v & 15);
        probe.loop_undo = v & 1;
        probe.loop_bars = (uint8_t)(v % 9);
        for (int t = 0; t < kLoopTracks; t++) {
          probe.loop_pan[t] = (int8_t)(v & 1 ? -kLoopPanMax : kLoopPanMax);
          probe.loop_level[t] = 100;
          probe.loop_mute[t] = v & 2;
        }
        probe.loop_master = 100;
        probe.loop_cue = v & 4;
        // SEQ: todos os estados, o cursor no 16 (ou no 10), os 4 padrões, passos de todo tipo com o
        // slash, a divisão mais larga, swing e gate no máximo.
        probe.seq = (uint8_t)(v % 5);
        probe.seq_cursor = (uint8_t)(v & 1 ? 15 : 9);
        probe.seq_bank.active = (uint8_t)(v % kSeqPatterns);
        for (auto& pt : probe.seq_bank.pat) {
          pt.length = (uint8_t)(v & 2 ? 16 : 10);
          pt.div = (uint8_t)(v % kNumSeqDivs);
          pt.swing = (uint8_t)(v & 1 ? kSeqSwingMax : kSeqSwingMin);
          pt.gate = (uint8_t)(v & 2 ? kSeqGateMax : kSeqGateMin);
          for (int i = 0; i < kSeqSteps; i++) {
            Step& st = pt.step[i];
            st.kind = (uint8_t)((v + i) % 3);
            st.degree = (uint8_t)((v + i) % 7);
            st.dir = (uint8_t)(v % kDirCount);
            st.map = (uint8_t)(v / kDirCount % 3);
            st.bass = (int8_t)((v + 3) % 8 - 1);
          }
        }
        if (v & 1) {
          probe.sound[0] = probe.sound[1] = (uint8_t)(kSoundUser + 7);
          for (auto& f : probe.fav) f = (uint8_t)(kSoundUser + 7);
        }
        char val[16];
        Engine::menu_value(probe, id, val, sizeof val);
        for (const char* c = val; *c; c++) ascii = ascii && *c >= 32 && *c < 127;
        fits = fits && 2 + Display::text_width(name) + 6 + Display::text_width(val) <= 126;
      }
    }
  // Parâmetros do som: todos os valores de cada um cabem ao lado do nome.
  for (int sp = 0; sp < kNumSoundParams; sp++)
    for (int v = kParams[sp].min; v <= kParams[sp].max; v++) {
      char val[16];
      param_text(sp, v, val, sizeof val);
      for (const char* c = val; *c; c++) ascii = ascii && *c >= 32 && *c < 127;
      fits = fits && val[0] && 2 + Display::text_width(kParams[sp].name) + 6 + Display::text_width(val) <= 126;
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
  // No LOOP, a última linha é a trilha e o nível dela; no SEQ, o cursor.
  row = row && Display::text_width("trilha 4 100%") + 6 <= tempo_x;
  row = row && Display::text_width("passo 16/16") + 6 <= tempo_x;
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
  for (int i = 0; i < 6; i++) b.tap_fn(2);  // NOTA → STRUM → ARP → REPEAT → SEQ → LOOP → ACORDE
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

// A tela tem o texto s em algum lugar (escala scale; label: invertido, como Display::label). O texto
// precisa de uma coluna apagada de cada lado, para "bVI" não casar dentro de "bVII".
static bool screen_has(const Device& dev, const char* s, int scale = 1, bool label = false) {
  Display t;
  int w = label ? t.label(0, 0, s) : Display::text_width(s, scale);
  if (!label) t.text(0, 0, s, scale);
  int h = label ? 9 : 7 * scale;
  const uint8_t* fb = dev.framebuffer();
  auto px = [fb](int x, int y) -> bool {
    if (x < 0 || x >= Display::kW || y < 0 || y >= Display::kH) return false;
    return (fb[(y >> 3) * Display::kW + x] >> (y & 7)) & 1;
  };
  for (int y0 = 0; y0 + h <= Display::kH; y0++)
    for (int x0 = 0; x0 + w <= Display::kW; x0++) {
      bool ok = true;
      for (int y = 0; y < h && ok; y++) {
        for (int x = 0; x < w && ok; x++) ok = px(x0 + x, y0 + y) == t.get(x, y);
        if (!label) ok = ok && !px(x0 - 1, y0 + y) && !px(x0 + w, y0 + y);
      }
      if (ok) return true;
    }
  return false;
}

// Valor da última mensagem de controle cc no canal ch (status 0xB0 | ch), ou -1.
static int last_cc(const Bench& b, int ch, int cc) {
  int v = -1;
  for (int i = 0; i < b.midi_n; i += midi_msg_len(b.midi[i]))
    if (b.midi[i] == (0xB0 | ch) && b.midi[i + 1] == cc) v = b.midi[i + 2];
  return v;
}

static void test_joy_maps() {
  printf("modos do joystick no aparelho: menu, tela, trava e EXPRESSAO (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  Engine& en = b.dev.engine_for_test();
  // JOYSTICK > modo, pelo encoder: padrao, emprestimo, tensoes, expressao, em ciclo.
  CHECK_STR(kMenuPages[kPageJoy].name, "JOYSTICK");
  b.menu_item(kPageJoy, 0);
  char v[16];
  Engine::menu_value(e, kMiJoyMap, v, sizeof v);
  CHECK_STR(v, "padrao");
  b.turn(1);
  Engine::menu_value(e, kMiJoyMap, v, sizeof v);
  CHECK(e.joy_map == kMapBorrow && e.menu_level == 3);
  CHECK_STR(v, "emprestimo");
  b.turn(3);
  CHECK(e.joy_map == kMapDefault);
  b.turn(-3);
  CHECK(e.joy_map == kMapBorrow);
  b.menu_close();
  // Tecla 6 em dó maior + ↑: o bVI da menor, Ab (com o baixo). A tela mostra o acorde, o romano, a
  // origem e o EMP no cabeçalho.
  b.press(5);
  b.joy(0, 1);
  CHECK_STR(e.chord_name, "Ab");
  CHECK_STR(e.chord_roman, "bVI");
  CHECK(e.chord_map == kMapBorrow && e.chord_n == 4 && e.chord_notes[0] % 12 == 8 && e.chord_notes[2] % 12 == 0 &&
        e.chord_notes[3] % 12 == 3);
  b.run(50);
  CHECK(screen_has(b.dev, "Ab", 3) && screen_has(b.dev, "bVI") && screen_has(b.dev, "menor"));
  CHECK(screen_has(b.dev, "EMP", 1, true) && screen_has(b.dev, "ACORDE", 1, true));
  // Trava: tecla + ↑ + clique; o modo vai junto, e o aviso diz o que foi emprestado.
  b.click_joy();
  CHECK(e.key_lock[5] == kDirUp && e.key_lock_map[5] == kMapBorrow && e.chord_on && e.overlay == kOvLock);
  b.run(50);
  CHECK(screen_has(b.dev, "bVI menor", 2));
  b.joy(0, 0);
  b.run(100);
  CHECK_STR(e.chord_name, "Ab");
  b.release(5);
  // Com o PADRAO ativo, a tecla 6 continua tocando o Ab travado; o joystick fora do centro manda, no
  // modo ativo (↑ = 7), e no centro volta a trava.
  en.set_joy_map(kMapDefault);
  b.run(1600);  // o aviso da trava some
  b.press(5);
  CHECK_STR(e.chord_name, "Ab");
  CHECK(e.chord_locked && e.chord_map == kMapBorrow);
  b.run(50);
  CHECK(screen_has(b.dev, "trava menor") && !screen_has(b.dev, "EMP", 1, true));
  b.joy(0, 1);
  CHECK_STR(e.chord_name, "Am7");
  b.joy(0, 0);
  b.run(100);
  CHECK_STR(e.chord_name, "Ab");
  b.click_joy();  // centro + clique: destrava
  CHECK(e.key_lock[5] == kDirCenter && e.key_lock_map[5] == kMapDefault && e.chord_on);
  b.release(5);
  b.press(5);
  CHECK_STR(e.chord_name, "Am");
  b.release(5);
  b.run(1600);  // o aviso "solta" some
  // TENSOES: ↖ 9sus4 travado na tecla 1 vale no EMPRESTIMO também; centro + clique destrava.
  en.set_joy_map(kMapTension);
  b.press(0);
  b.joy(-0.8f, 0.8f);
  CHECK_STR(e.chord_name, "C9sus4");
  b.run(50);
  CHECK(screen_has(b.dev, "TEN", 1, true) && screen_has(b.dev, "9sus4"));
  b.click_joy();
  CHECK(e.key_lock[0] == kDirUpLeft && e.key_lock_map[0] == kMapTension);
  b.joy(0, 0);
  b.release(0);
  en.set_joy_map(kMapBorrow);
  b.press(0);
  CHECK_STR(e.chord_name, "C9sus4");
  b.click_joy();
  CHECK(e.key_lock[0] == kDirCenter);
  b.release(0);
  b.press(0);
  CHECK_STR(e.chord_name, "C");
  b.release(0);
  // ACORDE > tecla trava percorre as direções do modo ativo (aqui o EMPRESTIMO).
  b.menu_item(1, 3);  // tecla
  b.turn(5 - e.edit_key);
  b.click_enc();
  b.turn(3);  // tecla trava
  b.click_enc();
  b.turn(1);
  CHECK(e.edit_key == 5 && e.key_lock[5] == kDirUp && e.key_lock_map[5] == kMapBorrow);
  Engine::menu_value(e, kMiKeyLock, v, sizeof v);
  CHECK_STR(v, "paralelo");
  b.menu_close();
  // Sobre o acorde em hold, uma direção nova troca o acorde e fica, no modo ativo.
  b.tap_fn(0);
  b.press(3);
  b.release(3);
  b.joy(0, 1);
  CHECK_STR(e.chord_name, "Fm");
  CHECK(e.chord_latched && e.chord_map == kMapBorrow);
  b.joy(0, 0);
  CHECK_STR(e.chord_name, "Fm");
  b.click_joy();  // sem tecla: STOP, em qualquer modo
  CHECK(!e.chord_on && e.overlay == kOvStop);
  b.tap_fn(0);
  // EXPRESSAO: a trava da tecla 6 (do menu, no EMPRESTIMO) continua valendo, e o joystick não muda o
  // acorde: é bend, vibrato e filtro na camada do acorde (canal 1), sem tocar no canal das notas.
  en.set_joy_map(kMapExpr);
  b.run(1600);
  int mark = b.midi_n;
  b.press(5);
  CHECK_STR(e.chord_name, "Ab");
  b.joy(1, 0);
  CHECK_STR(e.chord_name, "Ab");
  CHECK(e.bend > 4000 && b.count(0xE0, -1, mark) >= 1 && b.count(0xE1, -1, mark) == 0);
  b.run(50);
  CHECK(screen_has(b.dev, "EXP", 1, true));
  b.joy(0, 1);
  CHECK(e.vibrato > 50 && e.bend == 0 && b.count(0xB0, 1, mark) >= 1 && b.count(0xB1, -1, mark) == 0);
  b.joy(0, -1);
  b.render_peak(1);
  CHECK(e.darken > 50 && e.vibrato == 0 && last_cc(b, 0, 74) >= 0 && last_cc(b, 0, 74) < 20);
  CHECK(b.dev.synth().bright(kLayerChord) < 0.2f);
  CHECK_STR(e.chord_name, "Ab");
  b.joy(0, 0);
  b.render_peak(1);
  CHECK(e.darken == 0 && e.bend == 0 && last_cc(b, 0, 74) == 64 && last_cc(b, 0, 1) == 0);
  CHECK(fabsf(b.dev.synth().bright(kLayerChord) - 0.6f) < 0.001f);
  // Tecla + clique no EXPRESSAO destrava (o modo não escolhe acorde).
  b.joy(0, 1);
  b.click_joy();
  CHECK(e.key_lock[5] == kDirCenter && e.chord_on);
  b.joy(0, 0);
  b.release(5);
  // Do EXPRESSAO para o NOTA com o bend no meio: o acorde volta ao centro na hora, e o bend passa
  // para as notas (canal 2).
  b.joy(1, 0);
  mark = b.midi_n;
  b.tap_fn(2);
  b.run(20);
  int last_bend = -1;
  for (int i = mark; i < b.midi_n; i += midi_msg_len(b.midi[i]))
    if (b.midi[i] == 0xE0) last_bend = b.midi[i + 1] | (b.midi[i + 2] << 7);
  CHECK(e.mode == kModeNote && last_bend == 8192 && b.count(0xE1, -1, mark) >= 1);
  b.joy(0, 0);
  for (int i = 0; i < 6; i++) b.tap_fn(2);
  CHECK(e.mode == kModeChord);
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
  // SOM: toque troca o som da camada do modo (NUVEM → VIDRO no acorde; RAIO → GRAVE nas notas).
  b.tap_fn(1);
  CHECK(b.dev.engine().sound[kLayerChord] == 1);
  CHECK(b.dev.engine().sound[kLayerNote] == 5);
  b.tap_fn(2);
  b.tap_fn(1);
  CHECK(b.dev.engine().sound[kLayerNote] == 6);
  // Vermelho + girar: oitava do acorde.
  for (int i = 0; i < 6; i++) b.tap_fn(2);  // NOTA → STRUM → ARP → REPEAT → SEQ → LOOP → ACORDE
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
    // Botão primeiro: cinza + 1–4 preset (vazios: só o aviso), cinza + 5–7 nada; amarelo + tecla
    // favorito. A tecla não toca, e o soltar do botão não dispara o toque.
    Bench b;
    const EngineState& e = b.dev.engine();
    for (int k = 0; k < 4; k++) {
      b.with_fn(0, [&] { b.press(k); b.release(k); });
      CHECK(e.overlay == kOvPresetEmpty && e.ov_arg == k && !e.hold);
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

// Mapa v2: o encoder não depende da tecla; favoritos; todos os modos existem.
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
  // Favoritos: os 7 primeiros sons de fábrica (pad, teclado, pluck, órgão, sino, lead, baixo).
  const uint8_t def[kNumFavs] = {0, 1, 2, 3, 4, 5, 6};
  bool same = true;
  for (int i = 0; i < kNumFavs; i++) same = same && e.fav[i] == def[i];
  CHECK(same);
  b.with_fn(1, [&] { b.press(4); b.release(4); });
  CHECK(e.sound[kLayerChord] == 4 && e.sound[kLayerNote] == 5);
  b.with_fn(1, [&] { b.press(6); b.release(6); });
  CHECK(e.sound[kLayerChord] == 6);
  b.with_fn(1, [&] { b.press(0); b.release(0); });
  CHECK(e.sound[kLayerChord] == 0);
  // No NOTA, o favorito vai para a camada das notas.
  b.with_red([&] { b.press(1); b.release(1); });
  b.with_fn(1, [&] { b.press(5); b.release(5); });
  CHECK(e.sound[kLayerNote] == 5 && e.sound[kLayerChord] == 0);
  // O favorito 3 trocado no menu SOM > favoritos (o 13º item da SOM, e o fav 3 é o 3º da
  // subpágina): SOM + 3 já traz o som novo.
  b.menu_item(kPageSound, 12);
  CHECK(e.menu_level == 2);
  CHECK_STR(kMenuPages[e.menu_page].name, "FAVORITOS");
  b.turn(2);
  b.click_enc();
  CHECK(e.menu_level == 3);
  b.turn(2);
  CHECK(e.fav[2] == 4);
  b.menu_close();
  b.with_fn(1, [&] { b.press(2); b.release(2); });
  CHECK(e.sound[kLayerNote] == 4);
  // Variante de 14 teclas: a fileira de cima repete os graus (tecla 10 = grau 3).
  Bench b14(14);
  b14.with_fn(1, [&] { b14.press(9); b14.release(9); });
  CHECK(b14.dev.engine().sound[kLayerChord] == 2 && b14.midi_n == 0);
  // Todos os modos existem (o LOOP sem memória é pulado à parte).
  CHECK(mode_ready(kModeRepeat) && mode_ready(kModeSeq) && mode_ready(kModeLoop) && !mode_ready(kNumModes));
  CHECK_STR(mode_name(kModeSeq), "SEQ");
  CHECK_STR(mode_name(kModeLoop), "LOOP");
}

// Mapa v2: todo atalho tem um item no menu (TOCAR, ACORDE e SOM; MODO e TEMPO têm testes próprios).
static void test_v2_menu() {
  printf("mapa v2: itens do menu para cada atalho (issue #8)\n");
  const char* pages[kNumRootPages] = {"TOCAR", "ACORDE", "MODO", "LOOP", "TEMPO", "SOM", "EFEITOS", "JOYSTICK", "PRESET", "SISTEMA"};
  for (int p = 0; p < kNumRootPages; p++) CHECK_STR(kMenuPages[p].name, pages[p]);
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
  b.turn(6);  // STRUM, ARP, REPEAT, SEQ, LOOP e ACORDE
  CHECK(e.mode == kModeChord);
  b.turn(-1);
  CHECK(e.mode == kModeLoop);
  b.turn(-1);
  CHECK(e.mode == kModeSeq);
  b.turn(2);  // LOOP e ACORDE
  CHECK(e.mode == kModeChord);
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
  b.menu_item(kPageSound, 0);
  b.turn(1);
  CHECK(e.sound[kLayerChord] == 1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  CHECK(e.sound[kLayerNote] == 4);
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

// ------------------------------------------------------------------ som (issue #8, PR 3a)
// Amplitude da componente de frequência f (DFT direta numa janela de n amostras).
static double amp_at(const float* x, int n, double f) {
  double re = 0, im = 0;
  for (int i = 0; i < n; i++) {
    double ph = 2.0 * M_PI * f * i / 48000.0;
    re += x[i] * cos(ph);
    im -= x[i] * sin(ph);
  }
  return 2.0 * sqrt(re * re + im * im) / n;
}
static double db(double a, double ref) { return 20.0 * log10(a / ref + 1e-12); }

static void test_waveforms() {
  printf("formas de onda (issue #8)\n");
  static float x[9600];  // 0,2 s: componentes múltiplas de 5 Hz caem no centro de um bin
  const int n = 9600;
  // Seno: harmônicos desprezíveis.
  render_wave(kWaveSine, 1000, 0.5f, x, n);
  double h1 = amp_at(x, n, 1000);
  bool clean = h1 > 0.99 && h1 < 1.01;
  for (int k = 2; k <= 9; k++) clean = clean && db(amp_at(x, n, 1000.0 * k), h1) < -70;
  CHECK(clean);
  // Triângulo: só harmônicos ímpares, caindo com 1/k² (-19, -28, -34 dB); pares desprezíveis.
  render_wave(kWaveTri, 1000, 0.5f, x, n);
  h1 = amp_at(x, n, 1000);
  double h3 = db(amp_at(x, n, 3000), h1), h5 = db(amp_at(x, n, 5000), h1), h7 = db(amp_at(x, n, 7000), h1);
  printf("  triângulo: h3 %.1f h5 %.1f h7 %.1f dB\n", h3, h5, h7);
  CHECK(fabs(h3 + 19.1) < 1.0 && fabs(h5 + 28.0) < 1.0 && fabs(h7 + 33.8) < 1.5 && h5 < h3 && h7 < h5);
  CHECK(db(amp_at(x, n, 2000), h1) < -60 && db(amp_at(x, n, 4000), h1) < -60);
  // Aliasing do triângulo agudo (4,1 kHz): as dobras dos harmônicos acima de 24 kHz, somadas, ficam
  // 40 dB abaixo da fundamental (o PolyBLAMP tira ~14 dB do triângulo ingênuo).
  render_wave(kWaveTri, 4100, 0.5f, x, n);
  h1 = amp_at(x, n, 4100);
  double alias = 0;
  for (int k = 3; k < 120; k += 2) {
    double f = k * 4100.0;
    if (f < 24000) continue;
    double fa = fmod(f, 48000.0);
    if (fa > 24000) fa = 48000 - fa;
    double a = amp_at(x, n, fa);
    alias += a * a;
  }
  printf("  aliasing do triângulo a 4,1 kHz: %.1f dB\n", 10 * log10(alias) - 20 * log10(h1));
  CHECK(10 * log10(alias) - 20 * log10(h1) < -40);
  // Pulso: a fração do ciclo em cima segue a largura, e a média é zero.
  for (float pw : {0.1f, 0.25f, 0.5f, 0.75f}) {
    render_wave(kWavePulse, 400, pw, x, n);
    int hi = 0;
    double mean = 0;
    for (int i = 0; i < n; i++) { hi += x[i] > 0; mean += x[i]; }
    CHECK(fabs((double)hi / n - pw) < 0.02 && fabs(mean / n) < 0.01);
  }
  // Serra: o 2º harmônico na metade (-6 dB). Todas as formas sem NaN e dentro de ±1 (o pulso, sem a
  // média, vai a 1 + |2·largura - 1|).
  render_wave(kWaveSaw, 1000, 0.5f, x, n);
  CHECK(fabs(db(amp_at(x, n, 2000), amp_at(x, n, 1000)) + 6.02) < 0.5);
  bool sane = true;
  for (int w = 0; w < kNumWaves; w++) {
    render_wave(w, 220, 0.3f, x, n);
    float lim = w == kWavePulse ? 1.45f : 1.02f;
    for (int i = 0; i < n; i++) sane = sane && x[i] == x[i] && fabsf(x[i]) <= lim;
  }
  CHECK(sane);
  CHECK(exp2_fast(0.f) == 1.f && fabsf(exp2_fast(-1.25f) - 0.4204482f) < 1e-4f && fabsf(exp2_fast(7.5f) / 181.0193f - 1.f) < 1e-4f);
}

// Síntese sozinha, sem a lógica: um som de teste (seno no osc 1, filtro aberto, sem LFO).
static Synth g_syn;
static Sound plain_sound() {
  Sound s = kFactory[0];
  s.v[kSpWave1] = kWaveSine; s.v[kSpSemi1] = 0; s.v[kSpFine1] = 0; s.v[kSpLevel1] = 100;
  s.v[kSpLevel2] = 0; s.v[kSpDetune] = 0;
  s.v[kSpAttack] = 5; s.v[kSpDecay] = 100; s.v[kSpSustain] = 100; s.v[kSpRelease] = 300;
  s.v[kSpCutoff] = 12000; s.v[kSpReso] = 0; s.v[kSpLfoDepth] = 0; s.v[kSpGlide] = 0;
  s.v[kSpWidth] = 0; s.v[kSpChorus] = 0;
  s.v[kSpDrive] = 0; s.v[kSpTape] = 0; s.v[kSpFlanger] = 0; s.v[kSpDelay] = 0;  // sem efeitos
  return s;
}
static void syn_prep(const Sound& s, int layer = kLayerChord) {
  g_syn.init();
  g_syn.post(SynthCmd{kCmdJack, 0, 0, 1});
  g_syn.post_sound((uint8_t)layer, s);
}
static void syn_run(int ms) {
  float L[48], R[48];
  for (int i = 0; i < ms; i++) g_syn.render(L, R, 48);
}
static void syn_on(int layer, int note) { g_syn.post(SynthCmd{kCmdNoteOn, (uint8_t)layer, (uint8_t)note, 100}); }
static void syn_off(int layer, int note) { g_syn.post(SynthCmd{kCmdNoteOff, (uint8_t)layer, (uint8_t)note, 0}); }
static int syn_voice(int layer, int note) {  // voz ativa segurando a nota, ou -1
  for (int i = 0; i < kVoicesPerLayer; i++) {
    Synth::VoiceView v = g_syn.voice(layer, i);
    if (v.active && v.note == note) return i;
  }
  return -1;
}

static void test_envelope() {
  printf("envelope: attack e release (issue #8)\n");
  for (int atk : {5, 200, 1000}) {
    Sound s = plain_sound();
    s.v[kSpAttack] = (int16_t)atk;
    syn_prep(s);
    syn_on(kLayerChord, 69);
    syn_run(1);
    int v = syn_voice(kLayerChord, 69), t = 1;
    while (v >= 0 && g_syn.voice(kLayerChord, v).env < 0.999f && t < 3000) { syn_run(1); t++; }
    printf("  ataque de %d ms: chegou ao topo em %d ms\n", atk, t);
    CHECK(v >= 0 && t >= atk * 0.95 - 1 && t <= atk * 1.05 + 1);
  }
  for (int rel : {50, 300, 2000}) {
    Sound s = plain_sound();
    s.v[kSpRelease] = (int16_t)rel;
    syn_prep(s);
    syn_on(kLayerChord, 69);
    syn_run(100);  // sustain 100%
    syn_off(kLayerChord, 69);
    int t = 0;
    do { syn_run(1); t++; } while (g_syn.active_voices(kLayerChord) && t < 12000);
    printf("  release de %d ms: a voz parou (-60 dB) em %d ms\n", rel, t);
    CHECK(t >= rel * 0.95 - 1 && t <= rel * 1.05 + 1);
  }
}

static void test_glide() {
  printf("glide (issue #8)\n");
  // Camada do acorde: a voz que solta desliza até a nota nova, em 100 ms.
  Sound s = plain_sound();
  s.v[kSpGlide] = 100;
  syn_prep(s);
  syn_on(kLayerChord, 60);
  syn_run(50);
  syn_off(kLayerChord, 60);
  syn_on(kLayerChord, 72);
  syn_run(50);
  int v = syn_voice(kLayerChord, 72);
  CHECK(v >= 0 && fabsf(g_syn.voice(kLayerChord, v).pitch - 66.f) < 0.3f && g_syn.active_voices(kLayerChord) == 1);
  syn_run(51);
  CHECK(v >= 0 && g_syn.voice(kLayerChord, v).pitch == 72.f);
  // Troca de acorde: cada nota nova sai da mais próxima do acorde anterior (C → F: 48 fica, 52 → 53,
  // 55 → 57), sem vozes a mais.
  syn_prep(s);
  for (int n : {48, 52, 55}) syn_on(kLayerChord, n);
  syn_run(30);
  for (int n : {48, 52, 55}) syn_off(kLayerChord, n);
  for (int n : {48, 53, 57}) syn_on(kLayerChord, n);
  syn_run(30);
  int v53 = syn_voice(kLayerChord, 53), v57 = syn_voice(kLayerChord, 57);
  CHECK(g_syn.active_voices(kLayerChord) == 3 && v53 >= 0 && v57 >= 0);
  CHECK(v53 >= 0 && g_syn.voice(kLayerChord, v53).pitch > 52.f && g_syn.voice(kLayerChord, v53).pitch < 53.f);
  CHECK(v57 >= 0 && g_syn.voice(kLayerChord, v57).pitch > 55.f && g_syn.voice(kLayerChord, v57).pitch < 57.f);
  syn_run(80);
  CHECK(v57 >= 0 && g_syn.voice(kLayerChord, v57).pitch == 57.f);
  // Sem glide, o mesmo gesto começa cada nota na altura dela.
  syn_prep(plain_sound());
  syn_on(kLayerChord, 60);
  syn_run(10);
  syn_off(kLayerChord, 60);
  syn_on(kLayerChord, 72);
  syn_run(1);
  v = syn_voice(kLayerChord, 72);
  CHECK(v >= 0 && g_syn.voice(kLayerChord, v).pitch == 72.f && g_syn.active_voices(kLayerChord) == 2);
  // Camada de notas com glide: lead mono. Legato desliza sem redisparar; soltar volta à nota
  // segurada; soltar a última solta a voz.
  s.v[kSpGlide] = 80;
  syn_prep(s, kLayerNote);
  syn_on(kLayerNote, 60);
  syn_run(40);
  syn_on(kLayerNote, 67);
  syn_run(40);
  v = syn_voice(kLayerNote, 67);
  CHECK(v >= 0 && g_syn.active_voices(kLayerNote) == 1);
  CHECK(v >= 0 && g_syn.voice(kLayerNote, v).pitch > 63.f && g_syn.voice(kLayerNote, v).pitch < 64.f);
  CHECK(v >= 0 && g_syn.voice(kLayerNote, v).env > 0.99f);  // legato: o envelope não voltou a zero
  syn_run(41);
  CHECK(v >= 0 && g_syn.voice(kLayerNote, v).pitch == 67.f);
  syn_off(kLayerNote, 67);
  syn_run(81);
  CHECK(v >= 0 && g_syn.voice(kLayerNote, v).note == 60 && g_syn.voice(kLayerNote, v).pitch == 60.f &&
        g_syn.voice(kLayerNote, v).gate);
  syn_off(kLayerNote, 60);
  syn_run(400);
  CHECK(g_syn.active_voices(kLayerNote) == 0);
  // Sem glide, a camada de notas é polifônica.
  syn_prep(plain_sound(), kLayerNote);
  syn_on(kLayerNote, 60);
  syn_on(kLayerNote, 64);
  syn_run(5);
  CHECK(g_syn.active_voices(kLayerNote) == 2);
}

// Razão entre o maior e o menor incremento de fase da voz em ms milissegundos.
static float pitch_swing(int layer, int note, int ms) {
  int v = syn_voice(layer, note);
  float lo = 1e9f, hi = 0;
  for (int i = 0; i < ms && v >= 0; i++) {
    syn_run(1);
    float inc = g_syn.voice(layer, v).inc;
    lo = inc < lo ? inc : lo;
    hi = inc > hi ? inc : hi;
  }
  return v >= 0 ? hi / lo : 0;
}

static void test_lfo() {
  printf("LFO e vibrato (issue #8)\n");
  Sound s = plain_sound();
  syn_prep(s);
  syn_on(kLayerChord, 69);
  syn_run(1);
  CHECK(fabsf(g_syn.voice(kLayerChord, syn_voice(kLayerChord, 69)).inc * 48000.f - 440.f) < 0.2f);
  CHECK(pitch_swing(kLayerChord, 69, 400) == 1.f);  // sem LFO, a altura não anda
  // LFO na altura, profundidade 100 a 5 Hz: ±1 semitom.
  s.v[kSpLfoDepth] = 100;
  s.v[kSpLfoRate] = 50;
  s.v[kSpLfoDest] = kLfoPitch;
  syn_prep(s);
  syn_on(kLayerChord, 69);
  syn_run(1);
  float sw = pitch_swing(kLayerChord, 69, 400);
  printf("  LFO na altura: %.4f (±1 semitom = %.4f)\n", sw, powf(2.f, 2.f / 12.f));
  CHECK(fabsf(sw - powf(2.f, 2.f / 12.f)) < 0.005f);
  // O vibrato do joystick continua valendo, sozinho e junto com o LFO.
  syn_prep(plain_sound());
  g_syn.post(SynthCmd{kCmdVibrato, kLayerChord, 0, 100});
  syn_on(kLayerChord, 69);
  syn_run(1);
  float vib = pitch_swing(kLayerChord, 69, 400);
  CHECK(vib > 1.02f && vib < 1.03f);
  syn_prep(s);
  g_syn.post(SynthCmd{kCmdVibrato, kLayerChord, 0, 100});
  syn_on(kLayerChord, 69);
  syn_run(1);
  CHECK(pitch_swing(kLayerChord, 69, 1000) > sw + 0.01f);
  // LFO no corte e na largura do pulso não mexem na altura.
  s.v[kSpLfoDest] = kLfoFilter;
  syn_prep(s);
  syn_on(kLayerChord, 69);
  syn_run(1);
  CHECK(pitch_swing(kLayerChord, 69, 200) == 1.f);
}

// Pico e soma |L - R| de ms milissegundos da Device.
static void render_lr(Bench& b, int ms, float& peak, float& diff, bool& nan) {
  float L[48], R[48];
  peak = diff = 0;
  nan = false;
  for (int k = 0; k < ms; k++) {
    b.dev.render(L, R, 48);
    for (int i = 0; i < 48; i++) {
      if (!(L[i] == L[i]) || !(R[i] == R[i])) nan = true;
      peak = fmaxf(peak, fmaxf(fabsf(L[i]), fabsf(R[i])));
      diff += fabsf(L[i] - R[i]);
    }
  }
}

static void test_stereo() {
  printf("estéreo no fone, mono no alto-falante (issue #8)\n");
  Bench b;
  float peak, diff;
  bool nan;
  b.press(0);  // NUVEM: estéreo 70
  render_lr(b, 300, peak, diff, nan);
  CHECK(!b.dev.synth().stereo() && peak > 0.01f && diff == 0.f && !nan);  // alto-falante: L == R
  b.hal.set_jack(true);
  b.run(30);  // o contato do jack tem 20 ms de debounce
  CHECK(b.dev.engine().jack);
  render_lr(b, 300, peak, diff, nan);
  printf("  fone: |L - R| médio %.4f\n", diff / (300 * 48));
  CHECK(b.dev.synth().stereo() && diff / (300 * 48) > 0.005f && !nan);
  b.hal.set_jack(false);
  b.run(30);
  render_lr(b, 100, peak, diff, nan);
  CHECK(!b.dev.synth().stereo() && diff == 0.f);
  b.release(0);
  // A HAL do fone desde o início: a Device já começa em estéreo.
  b.hal.set_jack(true);
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  render_lr(b, 1, peak, diff, nan);
  CHECK(b.dev.synth().stereo());
}

// Brilho do que soa: soma das diferenças entre amostras sobre a soma das amostras (cresce com os
// harmônicos).
static float brightness(Bench& b, int ms) {
  float L[48], R[48], d = 0, a = 0, last = 0;
  for (int k = 0; k < ms; k++) {
    b.dev.render(L, R, 48);
    for (int i = 0; i < 48; i++) { d += fabsf(L[i] - last); a += fabsf(L[i]); last = L[i]; }
  }
  return a > 0 ? d / a : 0;
}

static void test_sound_editor() {
  printf("editor de som no menu SOM (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  b.tap_fn(0);  // HOLD: o acorde fica soando enquanto se mexe no menu
  b.press(0);
  b.release(0);
  b.render_peak(500);
  float before = brightness(b, 200);
  // SOM > osciladores: onda 1 e onda 2 de serra para seno, ouvidas na hora.
  b.menu_item(kPageSound, 5);
  CHECK(e.menu_level == 2);
  CHECK_STR(kMenuPages[e.menu_page].name, "OSC");
  b.click_enc();
  b.turn(3);
  CHECK(e.edit[kLayerChord].v[kSpWave1] == kWaveSine && e.edited[kLayerChord] && !e.edited[kLayerNote]);
  char val[16];
  Engine::menu_value(e, kMiParam1 + (int)kSpWave1, val, sizeof val);
  CHECK_STR(val, "seno");
  b.click_enc();
  b.turn(4);
  b.click_enc();
  b.turn(3);
  b.render_peak(1);
  CHECK(b.dev.synth().param(kLayerChord, kSpWave1) == kWaveSine && b.dev.synth().param(kLayerChord, kSpWave2) == kWaveSine);
  float after = brightness(b, 200);
  printf("  brilho do acorde: serra %.3f, seno %.3f\n", before, after);
  CHECK(after < before * 0.5f && after > 0);
  sound_label(e, kLayerChord, val, sizeof val);
  CHECK_STR(val, "NUVEM*");
  // Segurar volta para a SOM, no item que abriu a subpágina; o envelope: ataque pela tabela de tempos.
  b.click_enc(520);
  b.click_enc(520);
  CHECK(e.menu_level == 2 && e.menu_page == kPageSound && e.menu_item == 5);
  b.turn(1);
  b.click_enc();
  CHECK_STR(kMenuPages[e.menu_page].name, "ENVELOPE");
  b.click_enc();
  b.turn(1);
  CHECK(e.edit[kLayerChord].v[kSpAttack] == 500);  // 400 → 500 ms
  Engine::menu_value(e, kMiParam1 + (int)kSpAttack, val, sizeof val);
  CHECK_STR(val, "500 ms");
  b.menu_close();
  // A raiz do menu continua com 5 páginas: girar no nível 1 não entra nas subpáginas.
  b.click_enc();
  for (int i = 0; i < 7; i++) {
    b.turn(1);
    CHECK(e.menu_page < kNumRootPages);
  }
  b.menu_close();
  // "editar notas": as subpáginas mexem na camada das notas, e a do acorde fica.
  b.menu_item(kPageSound, 4);
  b.turn(1);
  CHECK(e.edit_layer == kLayerNote);
  b.click_enc();
  b.turn(5);  // voz
  b.click_enc();
  b.click_enc();
  b.turn(2);  // glide: deslig → 1 → 2 ms
  CHECK(e.edit[kLayerNote].v[kSpGlide] == 2 && e.edit[kLayerChord].v[kSpGlide] == 0 && e.edited[kLayerNote]);
  b.menu_close();
  // Escolher outro som descarta a edição.
  b.engine_set_sound(kLayerChord, 2);
  CHECK(!e.edited[kLayerChord] && e.edit[kLayerChord].v[kSpWave1] == kWaveSaw);
  b.render_peak(1);
  CHECK(b.dev.synth().param(kLayerChord, kSpPw) == 30);  // GOTA chegou à síntese
}

// Monta um bloco gravado à mão (um slot ocupado com nparams parâmetros), como faria uma versão
// anterior do firmware: a 1 (antes dos efeitos, 25 parâmetros) ou a 2 com menos parâmetros.
static int make_blob(uint8_t* out, int nparams, const Sound& s, uint8_t fav0, int version = kStoreVersion) {
  uint8_t* p = out + 12;
  *p++ = 1; *p++ = (uint8_t)nparams; *p++ = kNumFavs; *p++ = 0;
  *p++ = fav0;
  for (int i = 1; i < kNumFavs; i++) *p++ = (uint8_t)i;
  *p++ = 1;
  for (int i = 0; i < kSoundName; i++) *p++ = (uint8_t)s.name[i];
  for (int k = 0; k < nparams; k++) { *p++ = (uint8_t)(s.v[k] & 0xFF); *p++ = (uint8_t)((uint16_t)s.v[k] >> 8); }
  int len = (int)(p - out) - 12;
  uint32_t h = 2166136261u;
  for (int i = 0; i < len; i++) h = (h ^ out[12 + i]) * 16777619u;
  const uint8_t head[12] = {'O', 'C', 'S', 'N', (uint8_t)version, 0, (uint8_t)(len & 0xFF), (uint8_t)(len >> 8),
                            (uint8_t)h, (uint8_t)(h >> 8), (uint8_t)(h >> 16), (uint8_t)(h >> 24)};
  memcpy(out, head, 12);
  return len + 12;
}

static void test_user_slots() {
  printf("slots do usuário, favoritos e memória (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  CHECK(b.hal.store_len() == 0 && b.hal.store_writes() == 0);
  for (int i = 0; i < kNumUserSlots; i++) CHECK(e.user[i].name[0] == 0);
  // Mexe no corte e grava: o primeiro slot livre, sem pergunta.
  b.engine_set_param(kLayerChord, kSpCutoff, 700);
  b.menu_item(kPageSound, 11);
  CHECK(e.menu_level == 3 && e.save_slot == 0);
  char val[16];
  Engine::menu_value(e, kMiSave, val, sizeof val);
  CHECK_STR(val, "U1 vazio");
  b.click_enc();
  CHECK(!e.confirm && e.menu_level == 2 && e.overlay == kOvSaved);
  CHECK_STR(e.user[0].name, "U1 NUVEM");
  CHECK(e.user[0].v[kSpCutoff] == 700 && e.sound[kLayerChord] == kSoundUser && !e.edited[kLayerChord]);
  CHECK(b.hal.store_writes() == 1 && b.hal.store_len() > 12);
  // Por cima de um ocupado: o primeiro clique pergunta, girar cancela, e o segundo clique grava.
  b.engine_set_param(kLayerChord, kSpCutoff, 900);
  b.click_enc();  // entra de novo no "gravar em" (U1, o slot do som)
  CHECK(e.menu_level == 3 && e.save_slot == 0);
  b.click_enc();
  CHECK(e.confirm && e.menu_level == 3 && e.user[0].v[kSpCutoff] == 700 && b.hal.store_writes() == 1);
  b.run(50);
  {
    // A caixa de confirmação está na tela.
    const uint8_t* fb = b.dev.framebuffer();
    int lit = 0;
    for (int i = 0; i < Display::kBytes; i++) lit += fb[i] != 0;
    CHECK(lit > 100);
  }
  b.turn(1);
  CHECK(!e.confirm && e.user[0].v[kSpCutoff] == 700 && e.save_slot == 0);
  b.click_enc();
  CHECK(e.confirm);
  b.click_enc();
  CHECK(!e.confirm && e.user[0].v[kSpCutoff] == 900 && b.hal.store_writes() == 2);
  // Outro slot: girar escolhe; grava no U3 a partir de um som de fábrica.
  b.menu_close();
  b.engine_set_sound(kLayerChord, 4);  // SINO
  b.engine_set_param(kLayerChord, kSpDecay, 1000);
  b.menu_item(kPageSound, 11);
  CHECK(e.save_slot == 1);  // o primeiro livre
  b.turn(1);
  b.click_enc();
  CHECK_STR(e.user[2].name, "U3 SINO");
  CHECK(e.user[1].name[0] == 0 && b.hal.store_writes() == 3);
  b.menu_close();
  // O próximo som (SOM) passa pelos de fábrica e depois pelos slots ocupados.
  CHECK(next_sound(e, kNumFactory - 1, 1) == kSoundUser && next_sound(e, kSoundUser, 1) == kSoundUser + 2);
  CHECK(next_sound(e, kSoundUser + 2, 1) == 0 && next_sound(e, 0, -1) == kSoundUser + 2);
  // Favorito 7 no U1, pelo menu; grava ao sair do valor.
  b.menu_item(kPageSound, 12);
  b.turn(6);
  b.click_enc();
  b.turn(5);  // GRAVE (6) → ... → APITO (10) → U1
  CHECK(e.fav[6] == kSoundUser && b.hal.store_writes() == 3);
  b.click_enc();
  CHECK(b.hal.store_writes() == 4);
  b.menu_close();
  b.with_fn(1, [&] { b.press(6); b.release(6); });
  CHECK(e.sound[kLayerChord] == kSoundUser && e.edit[kLayerChord].v[kSpCutoff] == 900);
  // Religar: os slots e os favoritos voltam da memória; os sons das camadas voltam ao padrão.
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK_STR(e.user[0].name, "U1 NUVEM");
  CHECK_STR(e.user[2].name, "U3 SINO");
  CHECK(e.user[1].name[0] == 0 && e.user[0].v[kSpCutoff] == 900 && e.user[2].v[kSpDecay] == 1000);
  CHECK(e.fav[6] == kSoundUser && e.sound[kLayerChord] == 0 && e.fav[0] == 0);
  b.with_fn(1, [&] { b.press(6); b.release(6); });
  b.render_peak(1);
  CHECK(e.sound[kLayerChord] == kSoundUser && b.dev.synth().param(kLayerChord, kSpCutoff) == 900);
  // Memória corrompida (um byte trocado), de outra versão, cortada ou vazia: slots vazios e
  // favoritos de fábrica, sem travar.
  uint8_t good[kStoreMax];
  int good_n = b.hal.store_len();
  memcpy(good, b.hal.store_data(), good_n);
  auto reboot_with = [&](const uint8_t* data, int n) {
    memcpy(b.hal.store_data(), data, n);
    b.hal.set_store_len(n);
    b.dev.init(&b.hal, b.cfg);
    b.run(20);
  };
  auto is_default = [&] {
    bool ok = true;
    for (int i = 0; i < kNumUserSlots; i++) ok = ok && e.user[i].name[0] == 0;
    for (int i = 0; i < kNumFavs; i++) ok = ok && e.fav[i] == i;
    return ok;
  };
  uint8_t bad[kStoreMax];
  memcpy(bad, good, good_n);
  bad[40] ^= 0x55;
  reboot_with(bad, good_n);
  CHECK(is_default());
  memcpy(bad, good, good_n);
  bad[4] = 0;  // versão 0
  reboot_with(bad, good_n);
  CHECK(is_default());
  memcpy(bad, good, good_n);
  bad[4] = 3;  // versão mais nova que esta
  reboot_with(bad, good_n);
  CHECK(is_default());
  reboot_with(good, 5);
  CHECK(is_default());
  reboot_with(good, 0);
  CHECK(is_default());
  for (int i = 0; i < 300; i++) bad[i] = (uint8_t)(i * 37 + 11);
  reboot_with(bad, 300);
  CHECK(is_default());
  b.press(0);
  CHECK(b.render_peak(50) > 0);  // e o aparelho toca
  b.release(0);
  reboot_with(good, good_n);
  CHECK_STR(e.user[0].name, "U1 NUVEM");
  // Um bloco com menos parâmetros (versão anterior com menos campos): os que faltam vêm do padrão;
  // valores fora da faixa voltam para dentro dela; favorito para slot vazio volta ao de fábrica.
  Sound s = kFactory[1];
  s.v[kNumSoundParams - 1] = 33;  // o último parâmetro (o envio ao delay) fica de fora do bloco
  s.v[kSpCutoff] = 30000;
  StrBuf nb(s.name, kSoundName);
  nb.add("U1 VIDRO");
  uint8_t blob[kStoreMax];
  int n = make_blob(blob, kNumSoundParams - 1, s, kSoundUser + 5);
  UserBank bank = {};
  CHECK(store_decode(blob, n, bank));
  CHECK_STR(bank.slot[0].name, "U1 VIDRO");
  CHECK(bank.slot[0].v[kNumSoundParams - 1] == kParams[kNumSoundParams - 1].def && bank.slot[0].v[kSpCutoff] == 12000);
  CHECK(bank.slot[0].v[kSpFmIndex] == 36 && bank.slot[1].name[0] == 0);
  reboot_with(blob, n);
  CHECK_STR(e.user[0].name, "U1 VIDRO");
  CHECK(e.fav[0] == 0);  // apontava para o U6, vazio
  // O que store_encode escreve, store_decode lê igual.
  bank.slot[3] = kFactory[10];
  bank.fav[2] = kSoundUser + 3;
  uint8_t enc[kStoreMax];
  int en = store_encode(bank, enc, sizeof enc);
  UserBank back = {};
  CHECK(en > 0 && store_decode(enc, en, back) && memcmp(&back, &bank, sizeof bank) == 0);
  CHECK(store_encode(bank, enc, 100) == 0);  // não cabe: não escreve
}

static void test_factory_presets() {
  printf("sons de fábrica (issue #8)\n");
  // Nomes nossos, curtos ("U8 " + nome cabe em 9 letras), sem repetir; valores dentro da faixa.
  bool names = true, ranges = true;
  for (int p = 0; p < kNumFactory; p++) {
    const Sound& s = kFactory[p];
    int len = (int)strlen(s.name);
    names = names && len > 0 && len <= 6 && !(s.name[0] == 'U' && s.name[1] >= '1' && s.name[1] <= '9');
    for (int c = 0; c < len; c++) names = names && s.name[c] >= 'A' && s.name[c] <= 'Z';
    for (int q = 0; q < p; q++) names = names && strcmp(kFactory[q].name, s.name) != 0;
    Sound t = s;
    sound_clamp(t);
    ranges = ranges && memcmp(&t, &s, sizeof s) == 0;
  }
  CHECK(names && ranges && kNumFactory >= 8 && kNumFactory <= 12);
  // Efeitos de fábrica (PR 3b): cada efeito aparece em pelo menos um som; tape no teclado macio
  // (FELTRO), delay no pluck (GOTA), drive no órgão (TUBO), flanger no pad de pulso (BRUMA).
  int used[4] = {0, 0, 0, 0};
  for (int p = 0; p < kNumFactory; p++) {
    used[0] += kFactory[p].v[kSpDrive] > 0;
    used[1] += kFactory[p].v[kSpTape] > 0;
    used[2] += kFactory[p].v[kSpFlanger] > 0;
    used[3] += kFactory[p].v[kSpDelay] > 0;
  }
  CHECK(used[0] && used[1] && used[2] && used[3]);
  CHECK(kFactory[8].v[kSpTape] > 0 && kFactory[2].v[kSpDelay] > 0 && kFactory[3].v[kSpDrive] > 0 && kFactory[7].v[kSpFlanger] > 0);
  // Cada um, nas duas camadas, a volume 100, no fone e no alto-falante: acorde de 6 notas em hold e
  // 3 notas por cima, 1,5 s. Sem NaN, sem silêncio e sem passar de 1 antes do limitador.
  for (int p = 0; p < kNumFactory; p++)
    for (int jack = 0; jack < 2; jack++) {
      Bench b;
      b.hal.set_jack(jack);
      b.run(30);
      b.engine_set_sound(kLayerChord, p);
      b.engine_set_sound(kLayerNote, p);
      b.with_fn(0, [&] { b.turn(4); });  // volume 80 → 100
      b.tap_fn(0);
      b.joy(0.8f, 0.8f);
      b.press(0);  // Cmaj9 com baixo
      b.release(0);
      b.joy(0, 0);
      b.tap_fn(2);  // NOTA
      for (int k : {2, 4, 6}) b.press(k);
      float peak, diff;
      bool nan;
      render_lr(b, 1500, peak, diff, nan);
      uint32_t clipped = b.dev.synth().clipped_samples();
      if (jack) printf("  %-6s pico %.2f\n", kFactory[p].name, peak);
      CHECK(b.dev.engine().volume == 100 && b.dev.engine().chord_n == 6);
      CHECK(!nan && peak > 0.05f && peak < 0.95f && clipped == 0);
    }
}

// ------------------------------------------------------------------ efeitos (issue #8, PR 3b)
// Roda um efeito de inserção (Drive, Tape, Flanger) sobre x (mono, nos dois canais) em blocos de 48.
template <class Fx>
static void fx_run(Fx& fx, const float* x, float* outL, float* outR, int n, bool on = true) {
  float L[48], R[48];
  for (int i = 0; i < n; i += 48) {
    int k = n - i < 48 ? n - i : 48;
    for (int j = 0; j < k; j++) L[j] = R[j] = x[i + j];
    fx.process(L, R, k, on);
    for (int j = 0; j < k; j++) { outL[i + j] = L[j]; if (outR) outR[i + j] = R[j]; }
  }
}
static double rms(const float* x, int n) {
  double a = 0;
  for (int i = 0; i < n; i++) a += (double)x[i] * x[i];
  return sqrt(a / n);
}

// Resposta do delay a um impulso no envio: L e R de n amostras.
static void delay_impulse(Delay& d, float* L, float* R, int n) {
  float inL[48], inR[48];
  for (int i = 0; i < n; i += 48) {
    int k = n - i < 48 ? n - i : 48;
    for (int j = 0; j < k; j++) { inL[j] = inR[j] = (i + j == 0) ? 1.f : 0.f; L[i + j] = R[i + j] = 0; }
    d.process(inL, inR, L + i, R + i, k, 1.f, 1.f);
  }
}

static void test_delay() {
  printf("delay no BPM: divisões, troca de tempo e retorno (issue #8)\n");
  static Delay d;
  CHECK(d.alloc());
  // Tamanho da linha: o eco mais longo (1/4 a 40 BPM, 1,5 s) cabe, e a linha estéreo tem 576 KB.
  CHECK(delay_samples(40, 0) == 72000 && delay_samples(40, 0) <= kDelayMax && kDelayLen * 2 * 4 < 600 * 1024);
  CHECK(delay_samples(120, 1) == 18000 && delay_samples(120, 3) == 12000 && delay_samples(120, 4) == 8000);
  CHECK(delay_samples(10, 0) == 72000 && delay_samples(999, 6) == 1600);  // BPM fora da faixa
  static float L[160000], R[160000];
  // Cada divisão, a 40, 120 e 300 BPM: o primeiro eco sai na esquerda no tempo exato e o segundo na
  // direita, no dobro (pingue-pongue); entre eles, nada.
  bool timing = true;
  for (int bpm : {40, 120, 300})
    for (int div = 0; div < kNumDelayDivs; div++) {
      int t = delay_samples(bpm, div);
      CHECK(t == (30000 * kDelayDivs[div].pulses + bpm / 2) / bpm);
      d.set(50, 100);
      d.set_time(t);
      d.clear();
      delay_impulse(d, L, R, 2 * t + 48);
      int first_l = -1, first_r = -1;
      for (int i = 0; i < 2 * t + 48; i++) {
        // 0,3: acima dos 30% que cada lado leva do eco do outro.
        if (first_l < 0 && fabsf(L[i]) > 0.3f) first_l = i;
        if (first_r < 0 && fabsf(R[i]) > 0.3f) first_r = i;
      }
      float between = 0;
      for (int i = t + 50; i < 2 * t - 1; i++) between = fmaxf(between, fmaxf(fabsf(L[i]), fabsf(R[i])));
      timing = timing && first_l == t && first_r == 2 * t && L[t] > R[t] && R[2 * t] > L[2 * t] && between < 0.01f;
      if (!(first_l == t && first_r == 2 * t)) printf("  %d BPM %s: eco em %d/%d, esperado %d/%d\n", bpm, kDelayDivs[div].name, first_l, first_r, t, 2 * t);
    }
  CHECK(timing);
  // Troca de tempo (BPM ou tap): o eco passa ao tempo novo depois do crossfade.
  d.set(0, 100);
  d.set_time(delay_samples(120, 3));
  d.clear();
  delay_impulse(d, L, R, 13000);
  d.set_time(delay_samples(90, 3));  // 16 000
  CHECK(d.time() == 16000 && d.current() == 12000);
  {
    float z[48] = {}, l[48], r[48];
    for (int i = 0; i < 100; i++) { for (int j = 0; j < 48; j++) l[j] = r[j] = 0; d.process(z, z, l, r, 48, 1, 1); }
  }
  CHECK(d.current() == 16000);
  delay_impulse(d, L, R, 17000);
  int at = -1;
  for (int i = 0; i < 17000 && at < 0; i++) if (fabsf(L[i]) > 0.2f) at = i;
  CHECK(at == 16000);
  // Sem clique: um seno no envio e o tempo mudando a cada 30 ms (como um tap): a maior diferença
  // entre amostras seguidas não passa da que o seno tem sozinho.
  d.set(40, 100);
  d.set_time(12000);
  d.clear();
  float maxd_steady = 0, maxd_change = 0, last = 0;
  float in[48], l[48], r[48];
  int k = 0;
  for (int blk = 0; blk < 3000; blk++) {
    for (int j = 0; j < 48; j++, k++) in[j] = 0.5f * sinf(2.f * 3.14159265f * 300.f * k / 48000.f);
    if (blk >= 1500 && blk % 30 == 0) d.set_time(12000 + (blk % 90) * 97);
    for (int j = 0; j < 48; j++) l[j] = r[j] = 0;
    d.process(in, in, l, r, 48, 1, 1);
    for (int j = 0; j < 48; j++) {
      float dy = fabsf(l[j] - last);
      last = l[j];
      if (blk > 600 && blk < 1500) maxd_steady = fmaxf(maxd_steady, dy);
      if (blk >= 1500) maxd_change = fmaxf(maxd_change, dy);
    }
  }
  printf("  troca de tempo: maior passo %.4f (parado %.4f)\n", maxd_change, maxd_steady);
  CHECK(maxd_steady > 0.01f && maxd_change < maxd_steady * 1.2f);
  // Retorno máximo (90%): os ecos de um impulso só diminuem; em 40 ecos caem mais de 20 dB.
  d.set(90, 100);
  d.set_time(2000);
  d.clear();
  delay_impulse(d, L, R, 2000 * 41 + 48);
  bool decays = true;
  float prev = 1e9f, first = 0, lastpk = 0;
  for (int e = 1; e <= 40; e++) {
    float pk = 0;
    for (int i = e * 2000 - 100; i < e * 2000 + 100; i++) pk = fmaxf(pk, fmaxf(fabsf(L[i]), fabsf(R[i])));
    if (e == 1) first = pk;
    decays = decays && pk <= prev * 1.0001f;
    prev = lastpk = pk;
  }
  printf("  retorno 90%%: 1º eco %.3f, 40º eco %.4f\n", first, lastpk);
  CHECK(decays && lastpk < first * 0.1f);
  // E com o envio cheio de ruído alto por 5 s, a saída fica limitada.
  dsp::Rng rng;
  float pk = 0;
  bool nan = false;
  for (int blk = 0; blk < 5000; blk++) {
    for (int j = 0; j < 48; j++) { in[j] = rng.next(); l[j] = r[j] = 0; }
    d.process(in, in, l, r, 48, 1, 1);
    for (int j = 0; j < 48; j++) { pk = fmaxf(pk, fmaxf(fabsf(l[j]), fabsf(r[j]))); nan = nan || l[j] != l[j]; }
  }
  printf("  retorno 90%% com ruído cheio: pico %.2f\n", pk);
  CHECK(!nan && pk < 2.7f);
}

// O delay dentro da síntese: o som com envio, um BPM e um eco no tempo; o BPM muda, o eco segue.
static void test_delay_in_synth() {
  printf("delay na síntese: eco no tempo do BPM (issue #8)\n");
  Sound s = plain_sound();
  s.v[kSpRelease] = 5;
  s.v[kSpDelay] = 100;
  syn_prep(s);
  g_syn.post(SynthCmd{kCmdFx, 0, kFxDelayFb, 0});
  g_syn.post(SynthCmd{kCmdFx, 0, kFxReverb, 0});
  g_syn.post(SynthCmd{kCmdFx, 0, kFxDelayDiv, 3});  // 1/8
  auto echo = [&](int bpm, float& ratio, float& gap) {
    g_syn.post(SynthCmd{kCmdTempo, 0, 0, (int16_t)bpm});
    syn_run(100);  // o crossfade do tempo novo termina
    int t = delay_samples(bpm, 3);
    static float buf[48 * 1000];
    float L[48], R[48];
    syn_on(kLayerChord, 69);
    for (int b = 0; b < 1000; b++) {
      if (b == 20) syn_off(kLayerChord, 69);
      g_syn.render(L, R, 48);
      for (int j = 0; j < 48; j++) buf[b * 48 + j] = L[j] + R[j];
    }
    double dry = rms(buf, 960), wet = rms(buf + t, 960), mid = rms(buf + 2400, t - 2400 - 48);
    ratio = (float)(wet / dry);
    gap = (float)(mid / dry);
    return g_syn.delay_time() == t;
  };
  float ratio, gap;
  CHECK(echo(120, ratio, gap));
  printf("  120 BPM, 1/8: eco/som %.2f, entre os dois %.5f\n", ratio, gap);
  CHECK(ratio > 0.3f && ratio < 1.5f && gap < 0.01f);
  CHECK(echo(75, ratio, gap));
  printf("  75 BPM, 1/8: eco/som %.2f, entre os dois %.5f\n", ratio, gap);
  CHECK(ratio > 0.3f && ratio < 1.5f && gap < 0.01f);
}

static void test_drive() {
  printf("drive: harmônicos e nível (issue #8)\n");
  static float x[9600], y[9600];
  const int n = 9600;
  for (int i = 0; i < n; i++) x[i] = 0.25f * sinf(2.f * 3.14159265f * 200.f * i / 48000.f);
  Drive dr;
  dr.reset();
  dr.set(0);
  fx_run(dr, x, y, nullptr, n);
  CHECK(memcmp(x, y, sizeof x) == 0);  // desligado: o sinal passa igual
  double h3_prev = -200;
  bool more = true, level = true;
  for (int a : {25, 50, 100}) {
    dr.reset();
    dr.set(a);
    fx_run(dr, x, y, nullptr, n);  // a rampa liga nos primeiros 5 ms; mede depois
    fx_run(dr, x, y, nullptr, n);
    double h1 = amp_at(y, n, 200), h3 = db(amp_at(y, n, 600), h1);
    double gain = 20 * log10(rms(y, n) / rms(x, n));
    printf("  drive %d%%: h3 %.1f dB, nível %+.1f dB\n", a, h3, gain);
    more = more && h3 > h3_prev + 3;
    level = level && fabs(gain) < 3.0;
    h3_prev = h3;
  }
  CHECK(more && h3_prev > -20);
  CHECK(level);
  // Qualquer entrada até ±1 sai limitada, com o drive no máximo.
  float pk = 0;
  for (float amp : {0.05f, 0.5f, 1.f}) {
    for (int i = 0; i < n; i++) x[i] = amp * sinf(2.f * 3.14159265f * 200.f * i / 48000.f);
    fx_run(dr, x, y, nullptr, n);
    for (int i = 0; i < n; i++) pk = fmaxf(pk, fabsf(y[i]));
  }
  CHECK(pk < 0.3f);
}

static void test_tape() {
  printf("tape: wow e flutter na altura (issue #8)\n");
  const int n = 48000 * 3;
  static float x[48000 * 3], y[48000 * 3];
  for (int i = 0; i < n; i++) x[i] = (float)(0.2 * sin(2.0 * M_PI * fmod(i / 48.0, 1.0)));  // 1 kHz exato
  // Frequência de cada ciclo pelos cruzamentos do zero; o desvio em cents entre o maior e o menor.
  auto swing = [&](const float* s) {
    double lo = 1e9, hi = 0, prev = -1;
    for (int i = 4800; i < n; i++)
      if (s[i - 1] < 0.f && s[i] >= 0.f) {
        double t = i - 1 + s[i - 1] / (s[i - 1] - s[i]);
        if (prev > 0) { double f = 48000.0 / (t - prev); lo = fmin(lo, f); hi = fmax(hi, f); }
        prev = t;
      }
    return 1200.0 * log2(hi / lo);
  };
  Tape tp;
  tp.reset();
  tp.set(0);
  fx_run(tp, x, y, nullptr, n);
  CHECK(memcmp(x, y, sizeof x) == 0);
  double dry = swing(x);
  tp.set(25);
  fx_run(tp, x, y, nullptr, n);
  double low = swing(y);
  tp.reset();
  tp.set(100);
  fx_run(tp, x, y, nullptr, n);
  double full = swing(y);
  printf("  desvio de altura: seco %.2f, tape 25%% %.1f, tape 100%% %.1f cents (de pico a pico)\n", dry, low, full);
  CHECK(dry < 0.5 && low > 2 && full > low * 2 && full < 40);
  // Os agudos caem e o nível fica perto do seco.
  CHECK(fabs(20 * log10(rms(y + 4800, n - 4800) / rms(x, n))) < 2.0);
}

static void test_flanger() {
  printf("flanger: o vale do pente anda (issue #8)\n");
  const int n = 48000 * 2;
  static float x[48000 * 2], y[48000 * 2], yr[48000 * 2];
  for (int i = 0; i < n; i++) x[i] = 0.5f * sinf(2.f * 3.14159265f * 1000.f * i / 48000.f);
  // Nível do seno de 1 kHz em janelas de 5 ms: com profundidade, o vale passa por ele e ele some;
  // sem profundidade (o pente parado), o nível não muda.
  auto env = [&](const float* s, double& lo, double& hi) {
    lo = 1e9;
    hi = 0;
    for (int i = 4800; i + 240 <= n; i += 240) { double r = rms(s + i, 240); lo = fmin(lo, r); hi = fmax(hi, r); }
  };
  Flanger fl;
  fl.reset();
  fl.set(5, 100, 0, 100);  // 0,5 Hz: uma volta em 2 s
  fx_run(fl, x, y, yr, n);
  double lo, hi;
  env(y, lo, hi);
  printf("  1 kHz com o flanger: de %.1f a %.1f dB\n", db(lo, rms(x, n)), db(hi, rms(x, n)));
  CHECK(db(lo, hi) < -20 && db(hi, rms(x, n)) > -1.5);
  double rlo, rhi;
  env(yr, rlo, rhi);
  CHECK(db(rlo, rhi) < -20 && memcmp(y, yr, sizeof y) != 0);  // a direita também varre, defasada
  fl.reset();
  fl.set(5, 0, 0, 100);
  fx_run(fl, x, y, nullptr, n);
  env(y, lo, hi);
  CHECK(db(lo, hi) > -0.1);
  // Com realimentação, o pico do pente sobe, mas a saída fica limitada.
  fl.reset();
  fl.set(5, 100, 80, 100);
  fx_run(fl, x, y, nullptr, n);
  float pk = 0;
  for (int i = 0; i < n; i++) pk = fmaxf(pk, fabsf(y[i]));
  printf("  retorno 80%%: pico %.2f para entrada 0,5\n", pk);
  CHECK(pk < 1.6f);
  fl.set(5, 100, 0, 0);
  fx_run(fl, x, y, nullptr, n);
  CHECK(memcmp(x + 480, y + 480, sizeof(float) * (n - 480)) == 0);  // mistura 0: desliga em 5 ms
}

// Um som com todos os efeitos no máximo.
static Sound all_fx(Sound s) {
  s.v[kSpDrive] = 100;
  s.v[kSpTape] = 100;
  s.v[kSpFlanger] = 100;
  s.v[kSpFlgRate] = 20;
  s.v[kSpFlgDepth] = 100;
  s.v[kSpFlgFb] = 80;
  s.v[kSpChorus] = 100;
  s.v[kSpDelay] = 100;
  return s;
}

static void test_fx_bypass_and_silence() {
  printf("efeitos: desligar tudo, silêncio sem subnormais (issue #8)\n");
  // Efeitos no máximo com EFEITOS > efeitos desligado soa igual, bit a bit, ao som sem efeitos.
  Synth& a = *new Synth;
  Synth& b = *new Synth;
  Sound dry = plain_sound();
  dry.v[kSpWave1] = kWaveSaw;
  dry.v[kSpLevel2] = 60;
  dry.v[kSpWave2] = kWavePulse;
  dry.v[kSpCutoff] = 3000;
  a.init();
  b.init();
  a.post_sound(kLayerChord, all_fx(dry));
  a.post_sound(kLayerNote, all_fx(dry));
  a.post(SynthCmd{kCmdFx, 0, kFxOn, 0});
  a.post(SynthCmd{kCmdFx, 0, kFxReverb, 100});
  a.post(SynthCmd{kCmdJack, 0, 0, 1});
  b.post_sound(kLayerChord, dry);
  b.post_sound(kLayerNote, dry);
  b.post(SynthCmd{kCmdFx, 0, kFxReverb, 0});
  b.post(SynthCmd{kCmdJack, 0, 0, 1});
  float la[48], ra[48], lb[48], rb[48];
  for (int i = 0; i < 50; i++) { a.render(la, ra, 48); b.render(lb, rb, 48); }
  for (int nt : {48, 52, 55, 60}) {
    a.post(SynthCmd{kCmdNoteOn, kLayerChord, (uint8_t)nt, 100});
    b.post(SynthCmd{kCmdNoteOn, kLayerChord, (uint8_t)nt, 100});
  }
  a.post(SynthCmd{kCmdNoteOn, kLayerNote, 72, 100});
  b.post(SynthCmd{kCmdNoteOn, kLayerNote, 72, 100});
  float diff = 0, level = 0;
  for (int i = 0; i < 1000; i++) {
    a.render(la, ra, 48);
    b.render(lb, rb, 48);
    for (int j = 0; j < 48; j++) {
      diff = fmaxf(diff, fmaxf(fabsf(la[j] - lb[j]), fabsf(ra[j] - rb[j])));
      level = fmaxf(level, fabsf(lb[j]));
    }
  }
  printf("  desligado × sem efeitos: diferença máxima %g (nível %.2f)\n", diff, level);
  CHECK(diff == 0.f && level > 0.05f && !a.fx_on());
  // Ligar de novo muda o som (em 5 ms, sem salto).
  a.post(SynthCmd{kCmdFx, 0, kFxOn, 1});
  float jump = 0, lastl = la[47];
  for (int i = 0; i < 200; i++) {
    a.render(la, ra, 48);
    b.render(lb, rb, 48);
    for (int j = 0; j < 48; j++) { jump = fmaxf(jump, fabsf(la[j] - lastl)); lastl = la[j]; }
  }
  diff = 0;
  for (int j = 0; j < 48; j++) diff = fmaxf(diff, fabsf(la[j] - lb[j]));
  CHECK(a.fx_on() && diff > 0.01f && jump < 0.5f);
  // Tudo no máximo (o retorno do delay em 90% também), 1 s de acorde e 60 s de silêncio: sem NaN,
  // e no fim nenhum subnormal no estado dos efeitos e do reverb; o delay dorme.
  a.post(SynthCmd{kCmdFx, 0, kFxDelayFb, 90});
  for (int nt : {48, 52, 55, 60}) a.post(SynthCmd{kCmdNoteOff, kLayerChord, (uint8_t)nt, 0});
  a.post(SynthCmd{kCmdNoteOff, kLayerNote, 72, 0});
  bool nan = false;
  float tail = 0;
  for (int i = 0; i < 60000; i++) {
    a.render(la, ra, 48);
    for (int j = 0; j < 48; j++) {
      nan = nan || la[j] != la[j] || ra[j] != ra[j];
      if (i >= 58000) tail = fmaxf(tail, fmaxf(fabsf(la[j]), fabsf(ra[j])));
    }
  }
  int sub = a.subnormals();
  printf("  60 s de silêncio: %d subnormais, cauda %g\n", sub, tail);
  CHECK(!nan && sub == 0 && tail < 1e-5f);
  // O silêncio não custa mais que o som: o tempo de um bloco em silêncio fica abaixo do pior caso.
  double best = 1e9;
  for (int rep = 0; rep < 3; rep++) {
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < 2000; i++) a.render(la, ra, 48);
    double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / 2000;
    best = us < best ? us : best;
  }
  printf("  bloco de 1 ms em silêncio, efeitos ligados: %.2f us\n", best);
  CHECK(best < 20.0 && a.subnormals() == 0);
  delete &a;
  delete &b;
}

// Editor: os efeitos do som pelo menu SOM > efeitos, gravados num slot; a página EFEITOS.
static void test_fx_menu() {
  printf("menu: efeitos do som e página EFEITOS (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  // SOM > efeitos (o 11º item): drive de "deslig" a 20%, delay a 50%, ouvidos na hora.
  b.menu_item(kPageSound, 10);
  CHECK(e.menu_level == 2);
  CHECK_STR(kMenuPages[e.menu_page].name, "EFEITOS");
  CHECK(kMenuPages[e.menu_page].parent == kPageSound);
  char val[16];
  Engine::menu_value(e, kMiParam1 + (int)kSpDrive, val, sizeof val);
  CHECK_STR(val, "deslig");
  b.click_enc();
  b.turn(4);
  CHECK(e.edit[kLayerChord].v[kSpDrive] == 20 && e.edited[kLayerChord]);
  Engine::menu_value(e, kMiParam1 + (int)kSpDrive, val, sizeof val);
  CHECK_STR(val, "20%");
  b.click_enc();
  b.turn(7);  // delay
  b.click_enc();
  b.turn(5);  // NUVEM tem 25%: vai a 50%
  CHECK(e.edit[kLayerChord].v[kSpDelay] == 50);
  b.click_enc();
  b.turn(-1);  // chorus, que veio da VOZ
  b.click_enc();
  b.turn(-10);
  CHECK(e.edit[kLayerChord].v[kSpChorus] == 0);
  b.render_peak(2);
  CHECK(b.dev.synth().param(kLayerChord, kSpDrive) == 20 && b.dev.synth().param(kLayerChord, kSpDelay) == 50);
  b.menu_close();
  // Grava em U1; ao religar, o slot volta com os efeitos e os leva à síntese.
  b.menu_item(kPageSound, 11);
  b.click_enc();
  CHECK_STR(e.user[0].name, "U1 NUVEM");
  b.menu_close();
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK(e.user[0].v[kSpDrive] == 20 && e.user[0].v[kSpDelay] == 50 && e.user[0].v[kSpChorus] == 0);
  b.engine_set_sound(kLayerChord, kSoundUser);
  b.render_peak(2);
  CHECK(b.dev.synth().param(kLayerChord, kSpDrive) == 20 && b.dev.synth().param(kLayerChord, kSpDelay) == 50);
  // EFEITOS: efeitos ligados, divisão, retorno, cor e reverb; cada um chega à síntese.
  CHECK(e.fx_on && e.dly_div == kDelayDivDefault && e.dly_fb == 40 && e.dly_tone == 60 && e.reverb == 25);
  b.menu_item(kPageFx, 0);
  b.turn(1);
  b.render_peak(1);
  CHECK(!e.fx_on && !b.dev.synth().fx_on());
  Engine::menu_value(e, kMiFxOn, val, sizeof val);
  CHECK_STR(val, "deslig");
  b.turn(1);
  b.render_peak(1);
  CHECK(e.fx_on && b.dev.synth().fx_on());
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(2);  // 1/8. → 1/4t → 1/8
  Engine::menu_value(e, kMiDlyDiv, val, sizeof val);
  CHECK_STR(val, "1/8");
  b.render_peak(1);
  CHECK(e.dly_div == 3 && b.dev.synth().delay_time() == delay_samples(e.bpm, 3));
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(20);
  CHECK(e.dly_fb == 90);  // no máximo, 90%
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-2);
  CHECK(e.dly_tone == 50);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-5);
  CHECK(e.reverb == 0);
  b.menu_close();
  // Tap tempo: o delay segue o BPM novo.
  b.with_red([&] {
    for (int i = 0; i < 3; i++) { b.click_joy(); b.run(600 - 12); }
  });
  b.render_peak(1);
  printf("  tap: %d BPM, delay %d amostras\n", e.bpm, b.dev.synth().delay_time());
  CHECK(e.bpm == 100 && b.dev.synth().delay_time() == delay_samples(100, 3));
  // TEMPO > bpm também.
  b.menu_item(kPageTempo, 0);
  b.turn(20);
  b.render_peak(1);
  CHECK(e.bpm == 120 && b.dev.synth().delay_time() == 12000);
  b.menu_close();
}

static void test_store_v1() {
  printf("memória: um bloco da versão 1 (sem efeitos) continua valendo (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  // Um slot gravado pela versão 1: 25 parâmetros por som, sem os efeitos.
  Sound s = kFactory[8];  // FELTRO, que de fábrica tem tape
  s.v[kSpCutoff] = 1700;
  StrBuf nb(s.name, kSoundName);
  nb.add("U1 FELTRO");
  uint8_t blob[kStoreMax];
  int n = make_blob(blob, kNumSoundParamsV1, s, kSoundUser, 1);
  CHECK(blob[4] == 1 && blob[13] == 25);
  UserBank bank = {};
  CHECK(store_decode(blob, n, bank));
  CHECK_STR(bank.slot[0].name, "U1 FELTRO");
  bool off = true;
  for (int p = kNumSoundParamsV1; p < kNumSoundParams; p++) off = off && bank.slot[0].v[p] == kParams[p].def;
  CHECK(off && bank.slot[0].v[kSpTape] == 0 && bank.slot[0].v[kSpDelay] == 0 && bank.slot[0].v[kSpCutoff] == 1700);
  // O aparelho liga com o slot (não volta à fábrica) e o favorito que apontava para ele.
  memcpy(b.hal.store_data(), blob, n);
  b.hal.set_store_len(n);
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK_STR(e.user[0].name, "U1 FELTRO");
  CHECK(e.fav[0] == kSoundUser && e.user[0].v[kSpCutoff] == 1700 && e.user[0].v[kSpTape] == 0);
  // A próxima gravação já sai na versão 2, com os 32 parâmetros.
  uint32_t writes = b.hal.store_writes();
  b.engine_set_param(kLayerChord, kSpDrive, 30);
  b.menu_item(kPageSound, 11);  // o primeiro livre é o U2
  b.click_enc();
  b.menu_close();
  CHECK(b.hal.store_writes() == writes + 1);
  const uint8_t* st = b.hal.store_data();
  CHECK(st[4] == kStoreVersion && st[13] == kNumSoundParams);
  CHECK_STR(e.user[1].name, "U2 NUVEM");
  CHECK(e.user[1].v[kSpDrive] == 30 && e.user[0].v[kSpCutoff] == 1700);
  // Um bloco da versão 1 com mais parâmetros do que ela tinha é inválido.
  n = make_blob(blob, kNumSoundParamsV1 + 1, s, kSoundUser, 1);
  CHECK(!store_decode(blob, n, bank));
}

// ------------------------------------------------------------------ presets e energia (issue #8)

// Tudo o que um preset guarda é igual nos dois estados (volume, HOLD e o acorde que soa ficam de fora).
static bool same_setup(const EngineState& a, const EngineState& b) {
  bool ok = a.key == b.key && a.scale == b.scale && a.mode == b.mode && a.style == b.style && a.bpm == b.bpm &&
            a.strum_ms == b.strum_ms && a.strum_down == b.strum_down && a.arp_pattern == b.arp_pattern &&
            a.arp_div == b.arp_div && a.rep_div == b.rep_div && a.rep_gate == b.rep_gate &&
            a.chord_octave == b.chord_octave && a.note_octave == b.note_octave && a.lead == b.lead &&
            a.bass == b.bass && a.two_key_slash == b.two_key_slash && a.fx_on == b.fx_on &&
            a.dly_div == b.dly_div && a.dly_fb == b.dly_fb && a.dly_tone == b.dly_tone && a.reverb == b.reverb &&
            a.joy_map == b.joy_map;
  for (int k = 0; k < kMaxKeys; k++)
    ok = ok && a.key_oct[k] == b.key_oct[k] && a.key_inv[k] == b.key_inv[k] && a.key_lock[k] == b.key_lock[k] &&
         a.key_lock_map[k] == b.key_lock_map[k];
  for (int l = 0; l < kNumLayers; l++) {
    ok = ok && a.bright[l] == b.bright[l] && a.sound[l] == b.sound[l] && a.edited[l] == b.edited[l] &&
         strcmp(a.edit[l].name, b.edit[l].name) == 0;
    for (int p = 0; p < kNumSoundParams; p++) ok = ok && a.edit[l].v[p] == b.edit[l].v[p];
  }
  return ok;
}

static bool same_preset(const Preset& a, const Preset& b) {
  bool ok = a.used == b.used && a.key == b.key && a.scale == b.scale && a.mode == b.mode && a.style == b.style &&
            a.bpm == b.bpm && a.strum_ms == b.strum_ms && a.strum_down == b.strum_down &&
            a.arp_pattern == b.arp_pattern && a.arp_div == b.arp_div && a.rep_div == b.rep_div &&
            a.rep_gate == b.rep_gate && a.chord_octave == b.chord_octave && a.note_octave == b.note_octave &&
            a.lead == b.lead && a.bass == b.bass && a.two_key_slash == b.two_key_slash && a.fx_on == b.fx_on &&
            a.dly_div == b.dly_div && a.dly_fb == b.dly_fb && a.dly_tone == b.dly_tone && a.reverb == b.reverb &&
            a.joy_map == b.joy_map;
  for (int k = 0; k < kMaxKeys; k++)
    ok = ok && a.key_oct[k] == b.key_oct[k] && a.key_inv[k] == b.key_inv[k] && a.key_lock[k] == b.key_lock[k] &&
         a.key_lock_map[k] == b.key_lock_map[k];
  for (int l = 0; l < kNumLayers; l++) {
    ok = ok && a.bright[l] == b.bright[l] && a.sound_id[l] == b.sound_id[l] &&
         strcmp(a.sound[l].name, b.sound[l].name) == 0;
    for (int p = 0; p < kNumSoundParams; p++) ok = ok && a.sound[l].v[p] == b.sound[l].v[p];
  }
  return ok;
}

// Um estado cheio de ajustes, longe do de fábrica, em cada coisa que o preset guarda.
static void rich_setup(Bench& b) {
  Engine& en = b.dev.engine_for_test();
  b.turn(2);  // tom: ré
  b.hal.set_enc_sw(true);
  b.run(6);
  b.turn(3);  // escala: dórico
  b.hal.set_enc_sw(false);
  b.run(6);
  b.with_red([&] { b.press(3); b.release(3); });  // ARP
  en.set_arp(kArpUpDown, 4);
  en.set_bpm(97);
  en.set_strum(80, true);
  en.set_repeat(2, 70);
  en.set_fx(kFxDelayFb, 65);
  en.set_fx(kFxReverb, 40);
  en.set_fx(kFxDelayDiv, 5);
  en.set_fx(kFxDelayTone, 30);
  en.set_lead(true);
  en.set_bass(kBassInversion);
  en.set_two_key_slash(false);
  b.menu_item(0, 5);  // TOCAR > oitava acorde -1, oitava notas +2
  b.turn(-1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(2);
  b.menu_close();
  b.with_fn(1, [&] { b.turn(-3); });  // brilho do acorde 45
  b.press(4);  // tecla 5: oitava +1, 1ª inversão, trava no ↑
  b.edit(2);
  b.edit(1);
  b.joy(0, 1);
  b.click_joy();
  b.joy(0, 0);
  b.release(4);
  // Notas: um som do usuário (U1 SINO); acorde: BRUMA mexida no editor.
  b.engine_set_sound(kLayerChord, 4);
  b.engine_set_param(kLayerChord, kSpDecay, 1000);
  en.save_user(0);
  b.engine_set_sound(kLayerNote, kSoundUser);
  b.engine_set_sound(kLayerChord, 7);
  b.engine_set_param(kLayerChord, kSpCutoff, 900);
  b.with_fn(0, [&] { b.turn(-6); });  // volume 50: não vai no preset
  b.run(1600);                         // os avisos somem
}

static void test_presets() {
  printf("presets P1–P4: gravar, chamar com HOLD + 1–4, religar, confirmação (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  rich_setup(b);
  CHECK(e.key == 2 && e.scale == 3 && e.mode == kModeArp && e.chord_octave == -1 && e.note_octave == 2);
  CHECK(e.key_oct[4] == 1 && e.key_inv[4] == 1 && e.key_lock[4] == kDirUp && e.bright[kLayerChord] == 45);
  CHECK(e.edited[kLayerChord] && !e.edited[kLayerNote] && e.sound[kLayerNote] == kSoundUser && e.volume == 50);
  EngineState* want = new EngineState(e);
  // PRESET > gravar em P1 (vazio): grava sem perguntar, num bloco só dos presets.
  uint32_t sounds_w = b.hal.store_writes();
  b.menu_item(kPagePreset, 1);
  CHECK(e.menu_level == 3 && e.preset_sel == 0);
  char v[16];
  Engine::menu_value(e, kMiPresetSave, v, sizeof v);
  CHECK_STR(v, "P1 vazio");
  b.click_enc();
  CHECK(!e.confirm && e.menu_level == 2 && e.preset[0].used && e.overlay == kOvPresetSaved);
  Engine::menu_value(e, kMiPresetSave, v, sizeof v);
  CHECK_STR(v, "P1 BRUMA");  // o som da camada do modo (ARP: o acorde)
  b.menu_close();
  CHECK(b.hal.store_writes(kStorePresets) == 1 && b.hal.store_writes() == sounds_w);
  // Muda tudo e chama P1 com HOLD + 1: volta, sem tocar a tecla; o volume fica o de agora.
  b.turn(5);
  b.with_red([&] { b.press(0); b.release(0); });
  b.engine_set_sound(kLayerChord, 2);
  b.engine_set_sound(kLayerNote, 3);
  Engine& en = b.dev.engine_for_test();
  en.set_bpm(150);
  en.set_fx(kFxReverb, 0);
  en.clear_locks();
  en.set_lead(false);
  b.run(1600);
  CHECK(!same_setup(e, *want));
  int mark = b.midi_n;
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(same_setup(e, *want) && e.overlay == kOvPreset && e.ov_arg == 0 && e.volume == 50 && !e.hold);
  CHECK(b.count(0x90, -1, mark) == 0 && !e.chord_on);
  b.render_peak(1);
  CHECK(b.dev.synth().param(kLayerChord, kSpCutoff) == 900 && b.dev.synth().param(kLayerNote, kSpDecay) == 1000);
  // Religar: os presets voltam do bloco; o aparelho liga no padrão e HOLD + 1 traz tudo de novo.
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK(e.preset[0].used && !e.preset[1].used && e.key == 0 && e.mode == kModeChord && e.sound[kLayerChord] == 0);
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(same_setup(e, *want) && e.overlay == kOvPreset);
  // HOLD + 2 (vazio): só o aviso; nada muda.
  b.run(1600);
  EngineState* before = new EngineState(e);
  b.with_fn(0, [&] { b.press(1); b.release(1); });
  CHECK(e.overlay == kOvPresetEmpty && e.ov_arg == 1 && same_setup(e, *before) && e.preset_sel == before->preset_sel);
  CHECK(e.volume == before->volume && !e.chord_on);
  // Gravar por cima: o primeiro clique pergunta (a caixa na tela), girar cancela, o segundo clique
  // grava.
  b.turn(1);  // tom: mi bemol
  uint32_t pw = b.hal.store_writes(kStorePresets);
  b.menu_item(kPagePreset, 1);
  CHECK(e.preset_sel == 0);
  b.click_enc();
  CHECK(e.confirm && e.menu_level == 3 && e.preset[0].key == 2 && b.hal.store_writes(kStorePresets) == pw);
  b.run(50);
  {
    const uint8_t* fb = b.dev.framebuffer();
    int lit = 0;
    for (int i = 0; i < Display::kBytes; i++) lit += fb[i] != 0;
    CHECK(lit > 100);
  }
  b.turn(1);
  CHECK(!e.confirm && e.preset_sel == 0 && e.preset[0].key == 2);
  b.click_enc();
  CHECK(e.confirm);
  b.click_enc();
  CHECK(!e.confirm && e.preset[0].key == 3 && b.hal.store_writes(kStorePresets) == pw + 1);
  b.menu_close();
  // PRESET > carregar: o mesmo que HOLD + tecla, e um vazio só avisa.
  b.turn(4);
  b.menu_item(kPagePreset, 0);
  CHECK(e.menu_level == 3);
  b.click_enc();
  CHECK(e.key == 3 && e.menu_level == 2 && e.overlay == kOvPreset);
  b.click_enc();
  b.turn(2);  // P3, vazio
  Engine::menu_value(e, kMiPresetLoad, v, sizeof v);
  CHECK_STR(v, "P3 vazio");
  b.click_enc();
  CHECK(e.key == 3 && e.overlay == kOvPresetEmpty && e.ov_arg == 2);
  b.menu_close();
  // O som vai por valor: regravar o U1 com outro som não muda o preset; a camada volta com o som
  // gravado e o "*".
  b.engine_set_sound(kLayerChord, 1);
  en.save_user(0);
  CHECK_STR(e.user[0].name, "U1 VIDRO");
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(e.sound[kLayerNote] == kSoundUser && e.edited[kLayerNote] && e.edit[kLayerNote].v[kSpDecay] == 1000);
  CHECK_STR(e.edit[kLayerNote].name, "U1 SINO");
  char lab[16];
  sound_label(e, kLayerNote, lab, sizeof lab);
  CHECK_STR(lab, "U1 SINO*");
  // Com um acorde em hold, chamar um preset não corta: o acorde segue, no tom e no estilo do preset.
  b.with_red([&] { b.press(0); b.release(0); });  // ACORDE
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  CHECK(e.chord_latched && e.style == kModeChord);
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(e.chord_on && e.chord_latched && e.style == kModeArp && e.hold);
  CHECK_STR(e.chord_name, "Ebm");  // mi bemol dórico
  delete want;
  delete before;
}

// Refaz um bloco dos presets com menos parâmetros por som (como uma versão que tivesse menos).
static uint32_t fnv(const uint8_t* p, int n) {
  uint32_t h = 2166136261u;
  for (int i = 0; i < n; i++) h = (h ^ p[i]) * 16777619u;
  return h;
}
static int repack_presets(const uint8_t* in, uint8_t* out, int params) {
  int records = in[12], keys = in[13], old = in[14];
  memcpy(out, in, 20);
  out[14] = (uint8_t)params;
  const uint8_t* p = in + 20;
  uint8_t* q = out + 20;
  for (int r = 0; r < records; r++) {
    memcpy(q, p, 1 + kPresetFields + 3 * keys);
    p += 1 + kPresetFields + 3 * keys;
    q += 1 + kPresetFields + 3 * keys;
    for (int l = 0; l < kNumLayers; l++) {
      memcpy(q, p, 1 + kSoundName + 2 * params);
      p += 1 + kSoundName + 2 * old;
      q += 1 + kSoundName + 2 * params;
    }
  }
  int len = (int)(q - out) - 12;
  out[6] = (uint8_t)(len & 0xFF);
  out[7] = (uint8_t)(len >> 8);
  uint32_t h = fnv(out + 12, len);
  for (int i = 0; i < 4; i++) out[8 + i] = (uint8_t)(h >> (8 * i));
  return len + 12;
}

static void test_preset_store() {
  printf("presets na memória: bloco próprio, migração e corrupção (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  auto reboot = [&] {
    b.dev.init(&b.hal, b.cfg);
    b.run(20);
    b.render_peak(1);  // esvazia a fila da síntese, como o áudio faria
  };
  auto presets_empty = [&] {
    bool ok = e.dim_time == kDimTimeDefault && e.sleep_time == kSleepTimeDefault;
    for (int p = 0; p < kNumPresets; p++) ok = ok && !e.preset[p].used;
    return ok;
  };
  // Um aparelho de antes dos presets, com só o bloco dos sons (versão 1, até sem os efeitos): liga com
  // os slots e os favoritos, os presets vazios e os tempos de fábrica, sem gravar nada.
  Sound s = kFactory[2];
  StrBuf nb(s.name, kSoundName);
  nb.add("U1 GOTA");
  uint8_t blob[kStoreMax];
  int n = make_blob(blob, kNumSoundParamsV1, s, kSoundUser, 1);
  memcpy(b.hal.store_data(), blob, n);
  b.hal.set_store_len(n);
  reboot();
  CHECK_STR(e.user[0].name, "U1 GOTA");
  CHECK(e.fav[0] == kSoundUser && presets_empty() && b.hal.store_writes(kStorePresets) == 0);
  // Também a partir de um bloco da versão 2.
  n = make_blob(blob, kNumSoundParams, s, kSoundUser, 2);
  memcpy(b.hal.store_data(), blob, n);
  b.hal.set_store_len(n);
  reboot();
  CHECK_STR(e.user[0].name, "U1 GOTA");
  CHECK(presets_empty());
  // Gravar um preset escreve só o bloco dos presets; o dos sons continua na versão 2.
  uint32_t sw = b.hal.store_writes();
  b.engine_set_sound(kLayerChord, kSoundUser);
  b.dev.engine_for_test().save_preset(2);
  b.run(1);
  CHECK(b.hal.store_writes(kStorePresets) == 1 && b.hal.store_writes() == sw);
  CHECK(b.hal.store_data()[4] == kStoreVersion && b.hal.store_data(kStorePresets)[4] == kPresetVersion);
  printf("  bloco dos presets: %d bytes\n", b.hal.store_len(kStorePresets));
  CHECK(b.hal.store_len(kStorePresets) <= kPresetStoreMax);
  // SISTEMA: escurecer em 2 min e dormir em 2 min, gravados ao sair do valor.
  b.menu_item(kPageSystem, 0);
  b.turn(2);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-1);
  b.menu_close();
  CHECK(e.dim_time == 3 && e.sleep_time == 1 && b.hal.store_writes(kStorePresets) == 3);
  CHECK(b.dev.engine_for_test().dim_ms() == 120000 && b.dev.engine_for_test().sleep_ms() == 120000);
  reboot();
  CHECK(e.preset[2].used && e.dim_time == 3 && e.sleep_time == 1);
  CHECK_STR(e.user[0].name, "U1 GOTA");
  // O bloco dos presets corrompido, de versão mais nova, cortado, vazio ou lixo: presets vazios e
  // tempos de fábrica; os sons do usuário ficam.
  uint8_t good[kPresetStoreMax];
  int good_n = b.hal.store_len(kStorePresets);
  memcpy(good, b.hal.store_data(kStorePresets), good_n);
  auto reboot_presets = [&](const uint8_t* data, int len) {
    memcpy(b.hal.store_data(kStorePresets), data, len);
    b.hal.set_store_len(len, kStorePresets);
    reboot();
  };
  uint8_t bad[kPresetStoreMax];
  memcpy(bad, good, good_n);
  bad[100] ^= 0x55;
  reboot_presets(bad, good_n);
  CHECK(presets_empty());
  CHECK_STR(e.user[0].name, "U1 GOTA");
  memcpy(bad, good, good_n);
  bad[4] = kPresetVersion + 1;
  reboot_presets(bad, good_n);
  CHECK(presets_empty());
  reboot_presets(good, good_n - 1);
  CHECK(presets_empty());
  reboot_presets(good, 5);
  CHECK(presets_empty());
  reboot_presets(good, 0);
  CHECK(presets_empty());
  for (int i = 0; i < 600; i++) bad[i] = (uint8_t)(i * 37 + 11);
  reboot_presets(bad, 600);
  CHECK(presets_empty());
  b.press(0);
  CHECK(b.render_peak(50) > 0);  // e o aparelho toca
  b.release(0);
  // O bloco dos sons corrompido: os presets ficam. O P3 apontava para o U1, agora vazio: a camada volta
  // com o som gravado no preset, marcado como editado.
  reboot_presets(good, good_n);
  CHECK(e.preset[2].used);
  uint8_t* st = b.hal.store_data();
  st[20] ^= 0x33;
  reboot();
  CHECK(e.user[0].name[0] == 0 && e.preset[2].used && e.dim_time == 3);
  b.with_fn(0, [&] { b.press(2); b.release(2); });
  CHECK(e.overlay == kOvPreset && e.sound[kLayerChord] == kSoundUser && e.edited[kLayerChord]);
  CHECK_STR(e.edit[kLayerChord].name, "U1 GOTA");
  b.render_peak(1);
  CHECK(b.dev.synth().param(kLayerChord, kSpPw) == kFactory[2].v[kSpPw]);
  // Menos parâmetros por som que os desta versão: os que faltam vêm do padrão (efeitos desligados).
  uint8_t small[kPresetStoreMax];
  int sn = repack_presets(good, small, kNumSoundParamsV1);
  PresetBank bank = {};
  CHECK(preset_decode(small, sn, bank));
  CHECK(bank.preset[2].used && bank.preset[2].sound[kLayerChord].v[kSpPw] == kFactory[2].v[kSpPw]);
  CHECK(bank.preset[2].sound[kLayerChord].v[kSpDelay] == 0 && bank.dim_time == 3);
  // O que preset_encode escreve, preset_decode lê igual; valores fora da faixa voltam para dentro.
  PresetBank back = {};
  uint8_t enc[kPresetStoreMax];
  bank.preset[0] = bank.preset[2];
  bank.preset[0].key_lock[3] = kDirDownLeft;
  bank.resume = bank.preset[2];
  int en = preset_encode(bank, enc, sizeof enc);
  CHECK(en > 0 && preset_decode(enc, en, back));
  bool same = same_preset(back.resume, bank.resume) && back.dim_time == bank.dim_time;
  for (int p = 0; p < kNumPresets; p++) same = same && same_preset(back.preset[p], bank.preset[p]);
  CHECK(same);
  CHECK(preset_encode(bank, enc, 100) == 0);  // não cabe: não escreve
  bank.preset[1] = bank.preset[2];
  bank.preset[1].chord_octave = 9;
  bank.preset[1].key_lock[0] = 77;
  bank.preset[1].sound[kLayerNote].v[kSpCutoff] = 30000;
  en = preset_encode(bank, enc, sizeof enc);
  CHECK(preset_decode(enc, en, back));
  CHECK(back.preset[1].chord_octave == 2 && back.preset[1].key_lock[0] == kDirCenter);
  CHECK(back.preset[1].sound[kLayerNote].v[kSpCutoff] == 12000);
}

// Fecha um bloco dos presets montado à mão: tamanho e soma no cabeçalho.
static int seal_presets(uint8_t* out, const uint8_t* end) {
  int len = (int)(end - out) - 12;
  out[6] = (uint8_t)(len & 0xFF);
  out[7] = (uint8_t)(len >> 8);
  uint32_t h = fnv(out + 12, len);
  for (int i = 0; i < 4; i++) out[8 + i] = (uint8_t)(h >> (8 * i));
  return len + 12;
}

// Um bloco da versão 2 reescrito como o firmware de antes gravava (versão 1): sem o 25º campo (o modo
// do joystick), a trava só com a direção e o byte de campos zerado. extra > 0: em vez disso, a versão 2
// com extra bytes de campos a mais (de uma versão mais nova), que quem lê tem de pular.
static int reshape_presets(const uint8_t* in, uint8_t* out, int extra = 0) {
  int records = in[12], keys = in[13], params = in[14], fields = in[15];
  memcpy(out, in, 20);
  if (!extra) {
    out[4] = 1;
    out[5] = 0;
    out[15] = 0;
  } else {
    out[15] = (uint8_t)(fields + extra);
  }
  const uint8_t* p = in + 20;
  uint8_t* q = out + 20;
  int sounds = kNumLayers * (1 + kSoundName + 2 * params);
  for (int r = 0; r < records; r++) {
    int keep = extra ? 1 + fields : 1 + kPresetFieldsV1;
    memcpy(q, p, keep);
    q += keep;
    for (int i = 0; i < extra; i++) *q++ = 0xAB;
    p += 1 + fields;
    for (int k = 0; k < keys; k++, p += 3, q += 3) {
      q[0] = p[0];
      q[1] = p[1];
      q[2] = extra ? p[2] : (uint8_t)(p[2] & 0x0F);
    }
    memcpy(q, p, sounds);
    p += sounds;
    q += sounds;
  }
  return seal_presets(out, q);
}

static void test_joy_map_presets() {
  printf("modos do joystick nos presets: versão 2 e migração da 1 (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  Engine& en = b.dev.engine_for_test();
  auto reboot = [&] {
    b.dev.init(&b.hal, b.cfg);
    b.run(20);
    b.render_peak(1);
  };
  auto lock = [&](int k) {  // tecla k + ↑ + clique
    b.press(k);
    b.joy(0, 1);
    b.click_joy();
    b.joy(0, 0);
    b.release(k);
  };
  // P1 com o EMPRESTIMO, a tecla 6 travada no bVI (EMPRESTIMO) e a 5 no G7 (PADRAO).
  en.set_joy_map(kMapBorrow);
  lock(5);
  en.set_joy_map(kMapDefault);
  lock(4);
  en.set_joy_map(kMapBorrow);
  en.save_preset(0);
  b.run(1);
  const Preset& p0 = e.preset[0];
  CHECK(p0.joy_map == kMapBorrow && p0.key_lock[5] == kDirUp && p0.key_lock_map[5] == kMapBorrow);
  CHECK(p0.key_lock[4] == kDirUp && p0.key_lock_map[4] == kMapDefault);
  const uint8_t* blk = b.hal.store_data(kStorePresets);
  CHECK(blk[4] == 2 && blk[15] == kPresetFields);
  printf("  bloco dos presets na versão 2: %d bytes\n", b.hal.store_len(kStorePresets));
  CHECK(b.hal.store_len(kStorePresets) == 1140);
  // Outro modo e sem travas; HOLD + 1 traz tudo de volta.
  en.set_joy_map(kMapTension);
  en.clear_locks();
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(e.overlay == kOvPreset && e.joy_map == kMapBorrow);
  CHECK(e.key_lock[5] == kDirUp && e.key_lock_map[5] == kMapBorrow && e.key_lock_map[4] == kMapDefault);
  b.press(5);
  CHECK_STR(e.chord_name, "Ab");
  b.release(5);
  b.press(4);
  CHECK_STR(e.chord_name, "G7");
  b.release(4);
  // Religar: o P1 volta da memória com os modos; ligar não carrega preset nenhum.
  reboot();
  CHECK(e.preset[0].used && e.preset[0].joy_map == kMapBorrow && e.preset[0].key_lock_map[5] == kMapBorrow);
  CHECK(e.joy_map == kMapDefault);
  // A sessão salva na bateria crítica leva o modo também.
  en.set_joy_map(kMapExpr);
  b.hal.set_battery_mv(3300);
  for (int t = 0; t < 8000 && b.dev.power_state() == kPowerAwake; t++) b.run(1);
  b.hal.set_battery_mv(3900);
  reboot();
  CHECK(e.overlay == kOvResumed && e.joy_map == kMapExpr);
  // Versão 1 (o firmware de antes, 1135 bytes): modo PADRAO e as travas no PADRAO, com a direção.
  uint8_t v2[kPresetStoreMax], v1[kPresetStoreMax], wide[kPresetStoreMax];
  int n2 = b.hal.store_len(kStorePresets);
  memcpy(v2, b.hal.store_data(kStorePresets), n2);
  int n1 = reshape_presets(v2, v1);
  CHECK(n1 == 1135 && v1[4] == 1);
  PresetBank bank = {};
  CHECK(preset_decode(v1, n1, bank));
  const Preset& m0 = bank.preset[0];
  CHECK(m0.used && m0.joy_map == kMapDefault && m0.key_lock[5] == kDirUp && m0.key_lock_map[5] == kMapDefault);
  CHECK(m0.key_lock[4] == kDirUp && m0.key_lock_map[4] == kMapDefault);
  memcpy(b.hal.store_data(kStorePresets), v1, n1);
  b.hal.set_store_len(n1, kStorePresets);
  reboot();
  b.with_fn(0, [&] { b.press(0); b.release(0); });
  CHECK(e.overlay == kOvPreset && e.joy_map == kMapDefault && e.key_lock_map[5] == kMapDefault);
  b.press(5);
  CHECK_STR(e.chord_name, "Am7");  // o ↑ do PADRAO
  b.release(5);
  en.save_preset(1);  // gravar de novo escreve a versão 2
  b.run(1);
  CHECK(b.hal.store_data(kStorePresets)[4] == 2 && b.hal.store_len(kStorePresets) == 1140);
  // Campos a mais (de uma versão 2 mais nova): pulados, o resto igual.
  PresetBank orig = {}, back = {};
  CHECK(preset_decode(v2, n2, orig));
  int nw = reshape_presets(v2, wide, 3);
  CHECK(preset_decode(wide, nw, back));
  bool same = true;
  for (int p = 0; p < kNumPresets; p++) same = same && same_preset(back.preset[p], orig.preset[p]);
  CHECK(same && back.preset[0].joy_map == kMapBorrow);
  // Fora da faixa: modo inválido vira PADRAO; trava num modo inválido ou no EXPRESSAO, sem trava.
  bank.preset[1] = orig.preset[0];
  bank.preset[1].joy_map = 9;
  bank.preset[1].key_lock[2] = kDirUp;
  bank.preset[1].key_lock_map[2] = 7;
  bank.preset[1].key_lock[3] = kDirUp;
  bank.preset[1].key_lock_map[3] = kMapExpr;
  uint8_t enc[kPresetStoreMax];
  int en_n = preset_encode(bank, enc, sizeof enc);
  CHECK(preset_decode(enc, en_n, back));
  CHECK(back.preset[1].joy_map == kMapDefault && back.preset[1].key_lock[2] == kDirCenter &&
        back.preset[1].key_lock[3] == kDirCenter && back.preset[1].key_lock[5] == kDirUp &&
        back.preset[1].key_lock_map[5] == kMapBorrow);
  // Menos campos que 24 numa versão 2: recusado.
  memcpy(enc, v2, n2);
  enc[15] = kPresetFieldsV1 - 1;
  CHECK(!preset_decode(enc, n2, back));
}

// Bench com os tempos do SISTEMA mais curtos: escurecer em 10 s e dormir em 1 min.
static void short_times(Bench& b) {
  b.dev.engine_for_test().set_times(0, 0);
  b.run(1);
}

static int lit_pixels(const Device& d) {
  int lit = 0;
  for (int i = 0; i < Display::kBytes; i++)
    for (int bit = 0; bit < 8; bit++) lit += (d.framebuffer()[i] >> bit) & 1;
  return lit;
}

static void test_power_idle() {
  printf("energia: escurecer, repouso e o acordar engolido (issue #8)\n");
  {
    // Padrão: escurece em 30 s parado; uma tecla escuro toca (e acorda a tela).
    Bench b;
    const Device& d = b.dev;
    CHECK(d.engine().dim_time == kDimTimeDefault && kDimTimes[kDimTimeDefault] == 30);
    CHECK(kSleepTimes[kSleepTimeDefault] == 300);
    b.run(29900);
    CHECK(d.power_state() == kPowerAwake);
    b.run(200);
    CHECK(d.power_state() == kPowerDim && d.engine().power == kPowerDim && d.audio_active());
    int mark = b.midi_n;
    b.press(0);
    CHECK(d.power_state() == kPowerAwake && b.count(0x90, 48, mark) == 1);
    b.release(0);
    // Escuro de novo e, sem nada impedindo, repouso em 5 min desde a última entrada.
    b.run(300000 - 6 - 100);
    CHECK(d.power_state() == kPowerDim);
    b.run(200);
    CHECK(d.power_state() == kPowerSleep && !d.audio_active());
    b.run(50);
    CHECK(lit_pixels(d) == 0);  // tela apagada
  }
  Bench b;
  const Device& d = b.dev;
  const EngineState& e = d.engine();
  short_times(b);
  b.run(10100);
  CHECK(d.power_state() == kPowerDim);
  b.run(50000);
  CHECK(d.power_state() == kPowerSleep);
  auto sleep_again = [&] {
    b.run(61000);
    return d.power_state() == kPowerSleep;
  };
  // A tecla que acorda não toca, nem ao soltar; a próxima toca.
  int mark = b.midi_n;
  b.press(0);
  CHECK(d.power_state() == kPowerAwake && !e.chord_on && b.midi_n == mark);
  b.release(0);
  CHECK(b.midi_n == mark && !e.chord_on);
  b.run(50);
  CHECK(lit_pixels(d) > 100);  // a tela voltou
  b.run(kWakeGraceMs);         // passado o instante do acordar
  b.press(0);
  CHECK(e.chord_on && b.count(0x90, 48, mark) == 1);
  b.release(0);
  // Duas teclas juntas no acordar: nenhuma toca.
  CHECK(sleep_again());
  mark = b.midi_n;
  b.hal.set_key(2, true);
  b.run(2);
  b.hal.set_key(4, true);
  b.run(10);
  b.hal.set_key(2, false);
  b.hal.set_key(4, false);
  b.run(10);
  CHECK(b.midi_n == mark && !e.chord_on);
  // HOLD: o toque que acorda não liga o HOLD.
  CHECK(sleep_again());
  b.tap_fn(0);
  CHECK(d.power_state() == kPowerAwake && !e.hold && e.overlay == kOvNone);
  b.run(kWakeGraceMs);
  b.tap_fn(0);
  CHECK(e.hold);
  b.tap_fn(0);
  // Encoder: o giro que acorda não muda o tom até parar; depois, muda.
  CHECK(sleep_again());
  b.turn(3);
  CHECK(d.power_state() == kPowerAwake && e.key == 0);
  b.run(400);
  b.turn(1);
  CHECK(e.key == 1);
  b.turn(-1);
  // Clique do encoder: não abre o menu.
  CHECK(sleep_again());
  b.click_enc();
  CHECK(d.power_state() == kPowerAwake && e.menu_level == 0);
  // Clique do joystick: não é STOP (nem aviso).
  CHECK(sleep_again());
  b.click_joy();
  CHECK(d.power_state() == kPowerAwake && e.overlay == kOvNone);
  b.run(kWakeGraceMs);
  // Joystick no NOTA: o empurrão que acorda não vira bend até voltar ao centro.
  b.with_red([&] { b.press(1); b.release(1); });
  CHECK(e.mode == kModeNote);
  CHECK(sleep_again());
  mark = b.midi_n;
  b.joy(0.9f, 0);
  b.run(30);
  CHECK(d.power_state() == kPowerAwake && e.bend == 0 && b.count(0xE1, -1, mark) == 0);
  b.joy(0, 0);
  b.run(kWakeGraceMs);
  b.joy(0.9f, 0);
  CHECK(e.bend > 0);
  b.joy(0, 0);
}

static void test_power_blocks() {
  printf("energia: o que impede o repouso (issue #8)\n");
  CHECK(Power::can_sleep(0) && !Power::can_sleep(kBlockUsb) && !Power::can_sleep(kBlockSound));
  auto sleeps_after = [](Bench& b, int ms) {
    b.run(ms);
    return b.dev.power_state() == kPowerSleep;
  };
  {
    // Nota soando (tecla segurada).
    Bench b;
    short_times(b);
    b.press(0);
    CHECK(!sleeps_after(b, 70000) && (b.dev.power().blocks() & kBlockSound));
    CHECK(b.dev.power_state() == kPowerDim);  // escurece mesmo assim
    b.release(0);
    CHECK(sleeps_after(b, 61000));
  }
  {
    // Nota no NOTA.
    Bench b;
    short_times(b);
    b.with_red([&] { b.press(1); b.release(1); });
    b.press(2);
    CHECK(!sleeps_after(b, 70000) && (b.dev.power().blocks() & kBlockSound));
    b.release(2);
  }
  {
    // HOLD: o acorde retido.
    Bench b;
    short_times(b);
    b.tap_fn(0);
    b.press(0);
    b.release(0);
    CHECK(b.dev.engine().chord_latched);
    CHECK(!sleeps_after(b, 70000) && (b.dev.power().blocks() & kBlockSound));
    b.click_joy();  // STOP
    CHECK(sleeps_after(b, 61000));
  }
  {
    // ARP andando (em hold).
    Bench b;
    short_times(b);
    b.with_red([&] { b.press(3); b.release(3); });
    b.tap_fn(0);
    b.press(0);
    b.release(0);
    CHECK(!sleeps_after(b, 70000) && (b.dev.power().blocks() & kBlockRunning));
    CHECK(b.dev.engine_for_test().sleep_blocks() == (kBlockSound | kBlockRunning));
  }
  {
    // MIDI clock saindo.
    Bench b;
    short_times(b);
    b.dev.engine_for_test().set_clock_out(true);
    CHECK(!sleeps_after(b, 70000) && b.dev.power().blocks() == kBlockClock);
    b.dev.engine_for_test().set_clock_out(false);
    CHECK(sleeps_after(b, 61000));
  }
  {
    // USB com um computador: não dorme; desconectar conta o tempo de dormir a partir dali.
    Bench b;
    short_times(b);
    b.hal.set_usb(true);
    CHECK(!sleeps_after(b, 70000) && b.dev.power().blocks() == kBlockUsb && b.dev.input().usb_host);
    CHECK(b.dev.engine().usb);
    char v[16];
    Engine::menu_value(b.dev.engine(), kMiUsb, v, sizeof v);
    CHECK_STR(v, "conectado");
    // No cabeçalho, o símbolo da USB em x 101–107 (o tridente: a ponta no meio, x 104, y 1), e o
    // número da bateria encosta nele; sem a USB, a coluna fica vazia e o número volta para perto do ícone.
    b.hal.set_battery_mv(4100);
    b.run(1100);
    auto column = [&](int x) { return b.dev.framebuffer()[x] & 0xFE; };  // page 0, linhas 1–7
    auto lit = [&](int x0, int x1) {
      int n = 0;
      for (int x = x0; x <= x1; x++) n += column(x) != 0;
      return n;
    };
    CHECK(column(104) == 0xFE && column(101) == 0x18 && column(107) == 0x18);
    CHECK(column(100) == 0 && column(108) == 0 && lit(93, 99) > 0);
    b.hal.set_usb(false);
    b.run(100);
    CHECK(column(104) != 0xFE && lit(101, 107) > 0 && lit(110, 125) > 10);
    CHECK(!sleeps_after(b, 58900));
    CHECK(sleeps_after(b, 2000));
  }
  {
    // "nunca": nem escurece nem dorme.
    Bench b;
    b.dev.engine_for_test().set_times(kNumDimTimes - 1, kNumSleepTimes - 1);
    b.run(1);
    CHECK(!sleeps_after(b, 1900000) && b.dev.power_state() == kPowerAwake);
  }
}

static void test_battery_levels() {
  printf("energia: bateria baixa e crítica, com histerese (issue #8)\n");
  {
    // A política sozinha, com a tensão exata.
    Power p;
    p.init(0);
    uint32_t t = 0;
    auto at = [&](int mv, int ms) {
      for (int i = 0; i < ms; i++) p.tick(t++, 0, (uint16_t)mv, 0, 0);
    };
    at(3900, 10);
    CHECK(p.battery() == kBatteryOk);
    at(kBatLowMv, kBatLowMs - 10);
    CHECK(p.battery() == kBatteryOk);  // precisa de 2 s seguidos
    at(kBatLowMv + 1, 5);
    at(kBatLowMv, kBatLowMs + 5);
    CHECK(p.battery() == kBatteryLow);
    // Sem flapping: tudo entre o limiar e o de limpar mantém o aviso.
    int changes = 0;
    BatteryLevel last = p.battery();
    for (int i = 0; i < 4000; i++) {
      at(i % 2 ? kBatLowMv - 20 : kBatLowClearMv - 1, 1);
      if (p.battery() != last) { changes++; last = p.battery(); }
    }
    CHECK(changes == 0 && p.battery() == kBatteryLow);
    at(kBatLowClearMv, 1);
    CHECK(p.battery() == kBatteryOk);
    // Crítico: 5 s seguidos; um mergulho curto não desliga.
    at(kBatCriticalMv, kBatCriticalMs - 100);
    at(kBatCriticalMv + 50, 10);
    CHECK(p.state() == kPowerAwake);
    at(kBatCriticalMv, kBatCriticalMs + 5);
    CHECK(p.state() == kPowerShutdown && p.battery() == kBatteryCritical);
    at(4000, kShutdownMs - 10);  // nem carregando volta: desliga
    CHECK(p.state() == kPowerShutdown);
    at(4000, 20);
    CHECK(p.state() == kPowerOff);
    // Ao ligar, vale o limiar de ligar de novo (3,5 V): sem carga, a tensão sobe sozinha.
    Power q;
    q.init(0);
    t = 0;
    for (int i = 0; i < (int)kBatCriticalMs + 10; i++) q.tick(t++, 0, kBatCriticalMv + 50, 0, 0);
    CHECK(q.state() == kPowerShutdown);
    Power r;
    r.init(0);
    t = 0;
    for (int i = 0; i < 10; i++) r.tick(t++, 0, kBatCriticalClearMv, 0, 0);
    for (int i = 0; i < (int)kBatCriticalMs + 10; i++) r.tick(t++, 0, kBatCriticalMv + 50, 0, 0);
    CHECK(r.state() == kPowerAwake);
  }
  // No aparelho, pelo divisor simulado: aviso na tela e o ícone piscando.
  Bench b;
  const EngineState& e = b.dev.engine();
  b.hal.set_battery_mv(3580);
  b.run(3500);
  CHECK(e.battery == kBatteryLow && e.overlay == kOvBattery && b.dev.power_state() == kPowerAwake);
  b.run(1600);
  bool on = false, off = false;
  for (int i = 0; i < 20; i++) {
    b.run(50);
    // O ícone da bateria fica em x 110–125, y 1–7.
    int px = 0;
    const uint8_t* fb = b.dev.framebuffer();
    for (int x = 110; x < 126; x++) px += fb[x] != 0;
    on = on || px > 10;
    off = off || px == 0;
  }
  CHECK(on && off);
  b.hal.set_battery_mv(3650);
  b.run(3000);
  CHECK(e.battery == kBatteryLow);  // ainda dentro da histerese
  b.hal.set_battery_mv(3750);
  b.run(3000);
  CHECK(e.battery == kBatteryOk);
  char v[16];
  Engine::menu_value(e, kMiBattery, v, sizeof v);
  printf("  SISTEMA > bateria: %s\n", v);
  CHECK(v[0] == '3' && v[1] == '.' && v[4] == 'V');
}

static void test_critical_shutdown() {
  printf("energia: bateria crítica salva a sessão, cala o áudio e desliga (issue #8)\n");
  Bench b;
  const Device& d = b.dev;
  const EngineState& e = d.engine();
  // Tocando: um acorde em hold no tom de fá, com um som mexido e o clock saindo.
  b.turn(5);
  b.engine_set_param(kLayerChord, kSpCutoff, 2200);
  b.dev.engine_for_test().set_clock_out(true);
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  float peak = 0;
  for (int i = 0; i < 300; i++) { b.run(1); float p = b.render_peak(1); peak = p > peak ? p : peak; }
  CHECK(peak > 0.01f && e.chord_latched);
  uint32_t pw = b.hal.store_writes(kStorePresets);
  // Bateria crítica: 5 s abaixo de 3,4 V (o filtro da leitura leva ~1 s para chegar lá).
  b.hal.set_battery_mv(3300);
  int mark = b.midi_n;
  int t = 0;
  while (d.power_state() == kPowerAwake && t < 8000) { b.run(1); b.render_peak(1); t++; }
  printf("  desligando %d ms depois de a bateria cair\n", t);
  CHECK(d.power_state() == kPowerShutdown && t > (int)kBatCriticalMs && t < (int)kBatCriticalMs + 2000);
  // Estado salvo (o bloco dos presets, com a sessão), tudo parado, o clock mandou o stop.
  CHECK(b.hal.store_writes(kStorePresets) == pw + 1 && !e.chord_on && !e.clock_out);
  CHECK(b.count(0xFC, -1, mark) == 1 && b.count(0x80, -1, mark) >= 3);
  // O áudio desce até o silêncio em 300 ms, sem degrau.
  float first = 0, last = 1;
  for (int i = 0; i < 400; i++) {
    b.run(1);
    float p = b.render_peak(1);
    if (i < 5) first = p > first ? p : first;
    if (i >= 350) last = p;
  }
  CHECK(first > 0.001f && last < 1e-4f);
  b.run(50);
  CHECK(lit_pixels(d) > 200);  // o aviso na tela
  // Durante o aviso, as entradas não valem.
  b.press(3);
  b.release(3);
  CHECK(!e.chord_on);
  b.run(kShutdownMs);
  CHECK(d.power_state() == kPowerOff && !d.audio_active());
  b.run(50);
  CHECK(lit_pixels(d) == 0);
  // Carregou e religou: a sessão volta uma vez (tom, som mexido; o HOLD e o acorde, não).
  b.hal.set_battery_mv(3900);
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK(e.key == 5 && e.edit[kLayerChord].v[kSpCutoff] == 2200 && e.edited[kLayerChord] && e.overlay == kOvResumed);
  CHECK(!e.chord_on && !e.clock_out && b.hal.store_writes(kStorePresets) == pw + 2);  // a sessão saiu do bloco
  b.dev.init(&b.hal, b.cfg);
  b.run(20);
  CHECK(e.key == 0 && !e.edited[kLayerChord] && e.overlay == kOvNone);
}

// Anda até logo depois de um quadro da tela, para ela mostrar o estado de agora.
static void to_frame(Bench& b) {
  do b.run(1); while (b.dev.now_ms() % 40 != 1);  // um quadro a cada 40 ms (kFrameMs, device.cpp)
}

static void test_critical_message() {
  printf("energia: a tela crítica diz para carregar, com a tensão (issue #8)\n");
  char bat[16];
  {
    // Caindo até o crítico com o aparelho ligado.
    Bench b;
    const Device& d = b.dev;
    const EngineState& e = d.engine();
    b.hal.set_battery_mv(3300);
    for (int t = 0; t < 8000 && d.power_state() == kPowerAwake; t++) b.run(1);
    to_frame(b);
    battery_text(e.battery_mv, e.battery_pct, bat, sizeof bat);
    printf("  tocando: %s\n", bat);
    CHECK(d.power_state() == kPowerShutdown && e.battery_mv < 3400);
    CHECK(screen_has(d, "CARREGUE", 2) && screen_has(d, "A BATERIA", 2) && screen_has(d, bat));
    CHECK(screen_has(d, "salvo, desligando"));
  }
  {
    // Ligando com 3,45 V: abaixo do limiar de religar (3,5 V), desliga em ~5 s, com a mesma tela.
    Bench b;
    const Device& d = b.dev;
    const EngineState& e = d.engine();
    b.hal.set_battery_mv(3450);
    b.dev.init(&b.hal, b.cfg);
    int t = 0;
    while (d.power_state() == kPowerAwake && t < 8000) { b.run(1); t++; }
    to_frame(b);
    battery_text(e.battery_mv, e.battery_pct, bat, sizeof bat);
    printf("  ligando com 3,45 V: desliga em %d ms, %s\n", t, bat);
    CHECK(d.power_state() == kPowerShutdown && t >= (int)kBatCriticalMs && t < (int)kBatCriticalMs + 1000);
    CHECK(strncmp(bat, "3.4", 3) == 0);
    CHECK(screen_has(d, "CARREGUE", 2) && screen_has(d, "A BATERIA", 2) && screen_has(d, bat));
  }
  battery_text(3405, 1, bat, sizeof bat);
  CHECK_STR(bat, "3.40V 1%");
}

static void test_system_menu() {
  printf("menu: páginas PRESET e SISTEMA (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  // SISTEMA: escurecer e dormir pelo encoder; bateria e USB só mostram (o clique não faz nada).
  b.menu_item(kPageSystem, 0);
  char v[16];
  Engine::menu_value(e, kMiDimTime, v, sizeof v);
  CHECK_STR(v, "30 s");
  b.turn(-1);
  Engine::menu_value(e, kMiDimTime, v, sizeof v);
  CHECK_STR(v, "10 s");
  b.turn(9);
  Engine::menu_value(e, kMiDimTime, v, sizeof v);
  CHECK_STR(v, "nunca");
  b.click_enc();
  b.turn(1);
  b.click_enc();
  Engine::menu_value(e, kMiSleepTime, v, sizeof v);
  CHECK_STR(v, "5 min");
  b.turn(-2);
  Engine::menu_value(e, kMiSleepTime, v, sizeof v);
  CHECK_STR(v, "1 min");
  b.click_enc();
  b.turn(1);
  b.click_enc();
  CHECK(e.menu_level == 2 && e.menu_item == 2);
  Engine::menu_value(e, kMiBattery, v, sizeof v);
  CHECK(strstr(v, "V ") != nullptr && strchr(v, '%') != nullptr);
  b.turn(1);
  b.click_enc();
  CHECK(e.menu_level == 2);
  Engine::menu_value(e, kMiUsb, v, sizeof v);
  CHECK_STR(v, "nao");
  b.menu_close();
  // Escurecer "nunca", dormir em 1 min: 61 s parado já dorme, sem escurecer antes.
  b.run(59000);
  CHECK(b.dev.power_state() == kPowerAwake);
  b.run(3000);
  CHECK(b.dev.power_state() == kPowerSleep);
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
  b.render_peak(3000);  // NUVEM solta em 1,5 s
  CHECK(b.dev.synth().active_voices(kLayerChord) == 0);
  CHECK(b.dev.synth().active_voices(kLayerNote) == 0);
}

// Pior caso: 2 camadas × 8 vozes × 2 osciladores, todos FM (o motor mais caro), com LFO, filtro,
// reverb e o fone (estéreo). Duas medidas: só com o chorus nas duas camadas (o pior caso do PR 3a) e
// com todos os efeitos ligados nas duas (drive, flanger com retorno, chorus, tape e o envio ao delay
// no máximo). O menor de 5 tempos, para fugir do ruído da máquina.
static double render_cost(const Sound& s) {
  syn_prep(s, kLayerChord);
  g_syn.post_sound(kLayerNote, s);
  for (int l = 0; l < kNumLayers; l++)
    for (int v = 0; v < kVoicesPerLayer; v++) syn_on(l, 48 + 3 * v + l);
  syn_run(20);
  CHECK(g_syn.active_voices(kLayerChord) == 8 && g_syn.active_voices(kLayerNote) == 8);
  float L[48], R[48];
  double best = 1e9;
  const int blocks = 2000;  // 2 s de áudio
  for (int rep = 0; rep < 5; rep++) {
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < blocks; i++) g_syn.render(L, R, 48);
    double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / blocks;
    best = us < best ? us : best;
  }
  CHECK(g_syn.active_voices(kLayerChord) == 8 && g_syn.active_voices(kLayerNote) == 8);
  return best;
}

static void test_render_cost() {
  printf("custo do áudio no host (pior caso: 8 + 8 vozes, 32 osciladores FM)\n");
  Sound s = kFactory[1];
  s.v[kSpWave2] = kWaveFm;
  s.v[kSpLevel2] = 50;
  s.v[kSpChorus] = 50;
  s.v[kSpLfoDepth] = 30;
  s.v[kSpSustain] = 100;
  s.v[kSpDelay] = 0;
  double base = render_cost(s);
  printf("  só chorus (o pior caso do PR 3a): %.2f us por bloco de 1 ms (%.1f%% de um núcleo deste computador)\n", base, base / 10.0);
  double all = render_cost(all_fx(s));
  bool echoing = g_syn.delay_peak() > 0.f;
  printf("  todos os efeitos: %.2f us por bloco de 1 ms (%.1f%% de um núcleo deste computador)\n", all, all / 10.0);
  CHECK(echoing);  // o delay estava mesmo rodando na medida
  // Orçamento no host: 10% de um núcleo (ver o plano do firmware, CPU).
  CHECK(base < 100.0 && all < 100.0);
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

// ------------------------------------------------------------------ looper (issue #8)
// O looper sozinho: blocos de 48 quadros de uma entrada in(quadro, l, r), com a saída em out.
struct LoopRig {
  Looper lp;
  uint32_t t = 0;  // quadros desde o começo
  bool stereo = true;
  LoopRig(int seconds, int bpm) {
    lp.alloc(seconds);
    lp.reset();
    lp.set_bpm(bpm);
  }
  void cmd(int op, int track = 0, int v = 0) { lp.command((uint8_t)op, (uint8_t)track, v); }
  template <class In, class Out>
  void run(uint32_t frames, In in, Out out) {
    float L[48], R[48];
    while (frames > 0) {
      int n = frames < 48 ? (int)frames : 48;
      for (int i = 0; i < n; i++) in(t + (uint32_t)i, L[i], R[i]);
      lp.process(L, R, n, stereo);
      for (int i = 0; i < n; i++) out(t + (uint32_t)i, L[i], R[i]);
      t += (uint32_t)n;
      frames -= (uint32_t)n;
    }
  }
  template <class In>
  void feed(uint32_t frames, In in) { run(frames, in, [](uint32_t, float, float) {}); }
  void silence(uint32_t frames) { feed(frames, [](uint32_t, float& l, float& r) { l = r = 0; }); }
};

static auto dc(float a, float b) {
  return [a, b](uint32_t, float& l, float& r) { l = a; r = b; };
}

static void test_loop_bars() {
  printf("looper: comprimento em compassos no BPM (issue #8)\n");
  CHECK(loop_bar_frames(1, 120) == 96000 && loop_bar_frames(4, 120) == 384000);
  CHECK(loop_bar_frames(1, 70) == 164571 && loop_bar_frames(3, 40) == 864000);
  CHECK(loop_bars_near(134400, 120) == 1 && loop_bars_near(153600, 120) == 2 && loop_bars_near(1000, 120) == 1);
  // Quanto cabe: 20 s na placa, 8 s no simulador (os números do plano).
  CHECK(loop_bars_fit(960000, 120) == 10 && loop_bars_fit(960000, 96) == 8 && loop_bars_fit(960000, 40) == 3);
  CHECK(loop_bars_fit(384000, 120) == 4 && loop_bars_fit(384000, 40) == 1);
  // Os 6 s mínimos cabem um compasso em qualquer BPM, e o arredondamento nunca passa do fim.
  bool ok = true;
  for (int bpm = kBpmMin; bpm <= kBpmMax; bpm++) {
    int n = loop_bars_fit(288000, bpm);
    ok = ok && n >= 1 && loop_bar_frames(n, bpm) <= 288000 && loop_bar_frames(n + 1, bpm) > 288000;
  }
  CHECK(ok);
}

static void test_loop_take() {
  printf("looper: a primeira gravação fecha no compasso, e a volta fica alinhada à amostra (issue #8)\n");
  auto none = [](uint32_t, float, float) {};
  {
    // Compassos fixos a 70 BPM: 164 571 quadros, que não é múltiplo do bloco de 48, então o loop fecha
    // no meio de um bloco. Os impulsos dos quadros 0 e 12 345 voltam exatamente a cada volta.
    LoopRig r(6, 70);
    uint32_t L = loop_bar_frames(1, 70);
    r.cmd(kLoopOpRec, 0, 1);
    CHECK(r.lp.state() == kLoopRec && r.lp.length() == L && r.lp.content() == 0);
    uint32_t hit[8] = {};
    float val[8] = {};
    int n = 0;
    r.run(3 * L + 100,
          [](uint32_t t, float& l, float& rr) {
            l = rr = 0;
            if (t == 0) l = 0.5f;
            if (t == 12345) rr = -0.25f;
          },
          [&](uint32_t t, float l, float rr) {
            if (t >= L && (l != 0.f || rr != 0.f) && n < 8) {
              hit[n] = t;
              val[n++] = l != 0.f ? l : rr;
            }
          });
    CHECK(r.lp.state() == kLoopPlay && r.lp.length() == L && r.lp.played() == 3 * L + 100);
    CHECK(n == 5 && hit[0] == L && hit[1] == L + 12345 && hit[2] == 2 * L && hit[3] == 2 * L + 12345 &&
          hit[4] == 3 * L);
    CHECK(val[0] == 0.5f && val[1] == -0.25f && val[4] == 0.5f);
  }
  {
    // Livre, fechando em 1,4 compasso a 120 BPM: arredonda para 1. O que passou da barra (o impulso
    // do quadro 96 500) é somado no começo, e a volta continua de onde está.
    LoopRig r(6, 120);
    r.cmd(kLoopOpRec);
    r.feed(134400, [](uint32_t t, float& l, float& rr) {
      l = rr = 0;
      if (t == 100) l = 0.25f;
      if (t == 96500) l = 0.5f;
    });
    CHECK(r.lp.state() == kLoopRec && r.lp.length() == 0);
    r.cmd(kLoopOpClose);
    CHECK(r.lp.state() == kLoopPlay && r.lp.length() == 96000);
    uint32_t hit[4] = {};
    int n = 0;
    r.run(96000, dc(0, 0), [&](uint32_t t, float l, float) {
      if (l != 0.f && n < 4) hit[n++] = t;
    });
    CHECK(n == 2 && hit[0] == 192100 && hit[1] == 192500);
    CHECK(r.lp.sample(0, 500, 0) == 0.5f && r.lp.sample(0, 100, 0) == 0.25f);
  }
  {
    // 1,6 compasso: arredonda para 2; grava até a barra e passa a tocar sozinho.
    LoopRig r(6, 120);
    r.cmd(kLoopOpRec);
    r.feed(153600, [](uint32_t t, float& l, float& rr) { l = rr = t == 150000 ? 0.5f : 0.f; });
    r.cmd(kLoopOpClose);
    CHECK(r.lp.state() == kLoopRec && r.lp.length() == 192000);
    r.cmd(kLoopOpClose);  // um segundo clique não muda nada
    CHECK(r.lp.state() == kLoopRec && r.lp.length() == 192000);
    r.silence(192000 - 153600);
    CHECK(r.lp.state() == kLoopPlay && r.lp.content() == 1);
    uint32_t hit = 0;
    r.run(192000, dc(0, 0), [&](uint32_t t, float l, float) {
      if (l != 0.f && !hit) hit = t;
    });
    CHECK(hit == 192000 + 150000);
  }
  {
    // No fim da memória (6 s a 100 BPM: cabem 2 compassos de 115 200), fecha sozinho no que cabe; o
    // fim (o impulso do último quadro) vai para o começo.
    LoopRig r(6, 100);
    r.cmd(kLoopOpRec);
    r.feed(288000 + 480, [](uint32_t t, float& l, float& rr) { l = rr = t == 287999 ? 0.5f : 0.f; });
    CHECK(r.lp.limits() == 1 && r.lp.length() == 230400 && r.lp.state() == kLoopPlay);
    r.silence(48 * 20);
    CHECK(r.lp.sample(0, 287999 - 230400, 0) == 0.5f);
  }
  {
    // Parar na primeira gravação fecha no compasso mais perto e para; o play seguinte é do começo.
    LoopRig r(6, 120);
    r.cmd(kLoopOpRec);
    r.silence(150000);
    r.cmd(kLoopOpStop);
    CHECK(r.lp.state() == kLoopStopped && r.lp.length() == 192000 && r.lp.played() == 0);
    r.silence(4800);
    CHECK(r.lp.played() == 0);
    r.cmd(kLoopOpPlay);
    CHECK(r.lp.state() == kLoopPlay && r.lp.played() == 0);
    r.run(480, dc(0, 0), none);
    CHECK(r.lp.played() == 480);
  }
}

static void test_loop_overdub_undo() {
  printf("looper: sobreposição na trilha escolhida e desfazer (issue #8)\n");
  auto none = [](uint32_t, float, float) {};
  LoopRig r(6, 120);
  r.cmd(kLoopOpRec, 0, 1);
  r.feed(96000, dc(0.25f, 0.125f));
  CHECK(r.lp.state() == kLoopPlay && r.lp.content() == 1 && r.lp.can_undo());
  // Somando na T2, vazia: sai o que entra mais a T1; a T1 não muda.
  r.cmd(kLoopOpDub, 1);
  CHECK(r.lp.state() == kLoopDub && r.lp.rec_track() == 1);
  bool ok = true;
  r.run(96000, dc(0.5f, 0.5f), [&](uint32_t, float l, float rr) { ok = ok && l == 0.75f && rr == 0.625f; });
  r.cmd(kLoopOpPunchOut);
  CHECK(ok && r.lp.state() == kLoopPlay && r.lp.content() == 3);
  CHECK(r.lp.sample(1, 0, 0) == 0.5f && r.lp.sample(1, 95999, 1) == 0.5f);
  CHECK(r.lp.sample(0, 5000, 0) == 0.25f && r.lp.sample(0, 5000, 1) == 0.125f);
  // Somando de novo na T1: soma ao que estava; o que entra não toca duas vezes.
  r.cmd(kLoopOpDub, 0);
  ok = true;
  r.run(96000, dc(0.1f, 0.f), [&](uint32_t, float l, float) { ok = ok && fabsf(l - 0.85f) < 1e-4f; });
  r.cmd(kLoopOpPunchOut);
  CHECK(ok && fabsf(r.lp.sample(0, 1234, 0) - 0.35f) < 2e-4f && r.lp.sample(0, 1234, 1) == 0.125f);
  // Desfazer: a T1 volta ao que era. A volta já soa certa no bloco seguinte, antes da cópia acabar.
  r.cmd(kLoopOpUndo);
  CHECK(!r.lp.can_undo() && r.lp.state() == kLoopPlay && r.lp.content() == 3);
  ok = true;
  r.run(96000, dc(0, 0), [&](uint32_t, float l, float) { ok = ok && l == 0.75f; });
  CHECK(ok && r.lp.sample(0, 1234, 0) == 0.25f && r.lp.sample(0, 95999, 0) == 0.25f);
  r.cmd(kLoopOpUndo);  // um nível só
  CHECK(r.lp.sample(0, 1234, 0) == 0.25f && r.lp.content() == 3);
  // Desfazer uma sobreposição numa trilha vazia: ela volta a vazia.
  r.cmd(kLoopOpDub, 2);
  r.feed(48000, dc(0.1f, 0.1f));
  r.cmd(kLoopOpPunchOut);
  CHECK(r.lp.content() == 7);
  r.cmd(kLoopOpUndo);
  CHECK(r.lp.content() == 3 && r.lp.sample(2, 100, 0) == 0.f);
  // Desfazer gravando: para e descarta o que entrou (a T2 tinha 0,5 entre 48 000 e 52 800).
  r.cmd(kLoopOpDub, 1);
  r.feed(4800, dc(0.2f, 0.f));
  CHECK(r.lp.state() == kLoopDub);
  r.cmd(kLoopOpUndo);
  CHECK(r.lp.state() == kLoopPlay);
  r.silence(48 * 40);
  CHECK(r.lp.sample(1, 50000, 0) == 0.5f);
  // Uma sobreposição pedida logo depois do desfazer espera a cópia acabar: nada se mistura.
  r.cmd(kLoopOpDub, 0);
  r.feed(96000, dc(0.2f, 0.f));
  r.cmd(kLoopOpPunchOut);
  r.cmd(kLoopOpUndo);
  r.cmd(kLoopOpDub, 0);
  r.feed(96000, dc(0.2f, 0.f));
  r.cmd(kLoopOpPunchOut);
  int old = 0, now = 0;
  ok = true;
  for (uint32_t f = 0; f < 96000; f += 97) {
    float v = r.lp.sample(0, f, 0);
    if (fabsf(v - 0.25f) < 1e-4f) old++;
    else if (fabsf(v - 0.45f) < 2e-4f) now++;
    else ok = false;
  }
  printf("  sobreposição depois do desfazer: %d pontos esperaram a cópia, %d gravados\n", old, now);
  CHECK(ok && now > 900 && old < 30);
  // Desfazer a primeira gravação (ou durante ela) esvazia o loop.
  LoopRig r2(6, 120);
  r2.cmd(kLoopOpRec, 0, 1);
  r2.feed(96000, dc(0.25f, 0.25f));
  r2.cmd(kLoopOpUndo);
  CHECK(r2.lp.state() == kLoopEmpty && r2.lp.content() == 0 && r2.lp.length() == 0);
  r2.cmd(kLoopOpRec, 0, 0);
  r2.feed(4800, dc(0.25f, 0.25f));
  r2.cmd(kLoopOpUndo);
  CHECK(r2.lp.state() == kLoopEmpty && r2.lp.content() == 0);
  r2.run(4800, dc(0, 0), none);
}

static void test_loop_mixer() {
  printf("looper: mixer (nível, mudo, pan só no fone, nível do loop) e a folga com 4 trilhas (issue #8)\n");
  LoopRig r(6, 120);
  r.cmd(kLoopOpRec, 0, 1);
  r.feed(96000, dc(0.25f, 0.25f));
  r.cmd(kLoopOpDub, 1);
  r.feed(96000, dc(0.5f, 0.5f));
  r.cmd(kLoopOpPunchOut);
  float l = 0, rr = 0;
  auto settle = [&]() { r.run(480, dc(0, 0), [&](uint32_t, float a, float b) { l = a; rr = b; }); };
  settle();
  CHECK(l == 0.75f && rr == 0.75f);
  r.cmd(kLoopOpLevel, 1, 50);
  settle();
  CHECK(fabsf(l - 0.5f) < 1e-5f && fabsf(rr - 0.5f) < 1e-5f);
  // Mudo: numa rampa de 5 ms, sem degrau.
  r.cmd(kLoopOpMute, 0, 1);
  float prev = l, step = 0;
  r.run(480, dc(0, 0), [&](uint32_t, float a, float) {
    step = fabsf(a - prev) > step ? fabsf(a - prev) : step;
    prev = a;
  });
  CHECK(fabsf(prev - 0.25f) < 1e-5f && step < 0.25f / 240.f * 1.01f);
  // Pan D50 na T2, no fone: a esquerda vai a zero.
  r.cmd(kLoopOpPan, 1, 50);
  settle();
  CHECK(fabsf(l) < 1e-6f && fabsf(rr - 0.25f) < 1e-5f);
  // No alto-falante o pan não vale.
  r.stereo = false;
  settle();
  CHECK(fabsf(l - 0.25f) < 1e-5f && l == rr);
  r.stereo = true;
  r.cmd(kLoopOpMaster, 0, 50);
  settle();
  CHECK(fabsf(rr - 0.125f) < 1e-5f);
  // Folga: 4 trilhas no fundo de escala (±2; a entrada satura), em fase, somariam 8. O limitador da
  // soma segura no teto de 1,0, sem NaN.
  LoopRig q(6, 120);
  auto loud = [](uint32_t t, float& a, float& b) { a = b = (t / 24) % 2 ? 4.f : -4.f; };
  q.cmd(kLoopOpRec, 0, 1);
  q.feed(96000, loud);
  for (int t = 1; t < kLoopTracks; t++) {
    q.cmd(kLoopOpDub, t);
    q.feed(96000, loud);
    q.cmd(kLoopOpPunchOut);
  }
  CHECK(q.lp.content() == 15 && fabsf(q.lp.sample(3, 100, 0)) > 1.99f);
  float pk = 0;
  bool finite = true;
  q.run(96000, dc(0, 0), [&](uint32_t, float a, float b) {
    finite = finite && a == a && b == b;
    a = fabsf(a) > fabsf(b) ? fabsf(a) : fabsf(b);
    pk = a > pk ? a : pk;
  });
  printf("  4 trilhas no máximo: pico %.4f, limitador em %.3f\n", pk, q.lp.limiter());
  CHECK(finite && pk <= 1.0f + 1e-6f && pk > 0.99f && q.lp.limiter() < 0.2f);
  // Uma trilha abaixo do teto passa intacta.
  CHECK(r.lp.limiter() == 1.f);
}

// Grava o primeiro loop pelo clique: arma, segura a tecla key por ms (a partir da primeira nota) e
// fecha com o clique em total ms, no compasso mais perto.
static void loop_take(Bench& b, int key, int hold_ms, int total_ms) {
  b.click_joy();
  b.press(key);
  b.run(hold_ms - 6);
  b.release(key);
  b.run(total_ms - hold_ms - 6 - 3);
  b.click_joy();
}

static void enter_loop(Bench& b) { b.with_red([&] { b.press(6); b.release(6); }); }

static void test_loop_transport() {
  printf("looper: transporte pelo clique do joystick no LOOP (issue #8)\n");
  Bench b;
  b.audio = true;
  Engine& en = b.dev.engine_for_test();
  const EngineState& e = b.dev.engine();
  CHECK(e.loop_ok && e.loop == kLoopEmpty && b.dev.synth().looper().capacity() == 960000);
  // MODO + 7: LOOP, com o estilo do último modo de acorde (ARP aqui).
  b.with_red([&] { b.press(3); b.release(3); });
  enter_loop(b);
  CHECK(e.mode == kModeLoop && e.style == kModeArp && e.overlay == kOvMode);
  b.click_joy();
  CHECK(e.loop == kLoopArmed && !en.tempo_locked() && !en.transport_active());
  b.click_joy();
  CHECK(e.loop == kLoopEmpty);
  // Segurar na ESPERA desarma; o progresso aparece antes.
  b.click_joy();
  b.hal.set_joy_sw(true);
  b.run(300);
  CHECK(e.overlay == kOvLoop && e.loop_msg == kLmHoldStop && e.hold_press >= 50);
  b.run(300);
  b.hal.set_joy_sw(false);
  b.run(6);
  CHECK(e.loop == kLoopEmpty && e.overlay != kOvLoop);
  // Armado, a primeira nota começa a gravação; ela sai no mesmo tique, arpejada (o estilo ficou).
  b.click_joy();
  int mark = b.midi_n;
  b.press(0);
  CHECK(e.loop == kLoopRec && e.loop_rec == 0 && b.count(0x90, -1, mark) >= 1);
  CHECK(en.transport_active() && (en.sleep_blocks() & kBlockTransport) && (en.sleep_blocks() & kBlockRunning));
  b.run(1400);
  b.release(0);
  b.run(1400 - 21);
  b.click_joy();  // 2,8 s: 1,4 compasso a 120 BPM, fecha em 1
  CHECK(e.loop == kLoopPlay && e.loop_len == 96000 && e.loop_content == 1);
  // MODO + girar escolhe a trilha; o clique soma nela; gravando, a trilha não muda.
  b.with_red([&] { b.turn(1); });
  CHECK(e.loop_track == 1 && e.overlay == kOvLoop && e.loop_msg == kLmTrack);
  b.click_joy();
  CHECK(e.loop == kLoopDub && e.loop_rec == 1);
  b.with_red([&] { b.turn(1); });
  CHECK(e.loop_track == 1 && e.loop_msg == kLmRecTrack && e.ov_arg == 1);
  b.press(4);
  b.run(500);
  b.release(4);
  b.run(1500);
  b.click_joy();
  CHECK(e.loop == kLoopPlay && e.loop_content == 3 && e.loop_undo);
  // Segurar 0,5 s para; o clique seguinte toca do começo.
  b.hold_joy(600);
  CHECK(e.loop == kLoopStopped && !en.transport_active() && !(en.sleep_blocks() & kBlockTransport));
  b.click_joy();
  CHECK(e.loop == kLoopPlay && e.loop_pos < 48 * 20);
  // Fora do LOOP o loop continua, e o clique volta a ser o STOP das notas.
  b.tap_fn(2);
  CHECK(e.mode == kModeChord && e.loop == kLoopPlay);
  b.click_joy();
  CHECK(e.loop == kLoopPlay && e.overlay == kOvStop);
  // No alto-falante, com pan, L == R; e o loop soando (sem tecla) não satura no volume padrão.
  enter_loop(b);
  b.menu_item(kPageLoop, 5);
  b.turn(10);
  b.menu_close();
  CHECK(e.loop_pan[1] == 50);
  float L[48 * 50], R[48 * 50];
  b.cap_l = L;
  b.cap_r = R;
  b.cap_n = 0;
  b.cap_max = 48 * 50;
  uint32_t clip = b.dev.synth().clipped_samples();
  b.run(50);
  bool mono = b.cap_n == 48 * 50, sound = false;
  for (int i = 0; i < b.cap_n; i++) {
    mono = mono && L[i] == R[i];
    sound = sound || L[i] != 0.f;
  }
  b.cap_l = b.cap_r = nullptr;
  CHECK(mono && sound && b.dev.synth().clipped_samples() == clip);
}

static void test_loop_menu() {
  printf("looper: página LOOP do menu, com confirmação para apagar (issue #8)\n");
  Bench b;
  b.audio = true;
  const EngineState& e = b.dev.engine();
  char v[16];
  CHECK_STR(kMenuPages[kPageLoop].name, "LOOP");
  // compassos: 1 (a gravação fecha sozinha na barra).
  b.menu_item(kPageLoop, 7);
  Engine::menu_value(e, kMiLoopBars, v, sizeof v);
  CHECK_STR(v, "livre");
  b.turn(1);
  b.click_enc();
  CHECK(e.loop_bars == 1 && e.menu_level == 2);
  // transporte: arma; a caixa mostra o estado novo.
  b.turn(-7);
  Engine::menu_value(e, kMiLoopTransport, v, sizeof v);
  CHECK_STR(v, "vazio");
  b.click_enc();
  CHECK(e.loop == kLoopArmed && e.overlay == kOvLoop && e.loop_msg == kLmState);
  b.press(2);
  b.run(300);
  b.release(2);
  b.run(1900);
  CHECK(e.loop == kLoopPlay && e.loop_len == 96000);
  Engine::menu_value(e, kMiLoopTransport, v, sizeof v);
  CHECK_STR(v, "tocando");
  // trilha, nível, mudo, pan.
  b.turn(2);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  CHECK(e.loop_track == 1);
  Engine::menu_value(e, kMiLoopTrack, v, sizeof v);
  CHECK_STR(v, "T2 vazia");
  b.turn(1);
  b.click_enc();
  b.turn(-2);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(1);
  b.click_enc();
  b.turn(-10);
  b.click_enc();
  CHECK(e.loop_level[1] == 90 && e.loop_mute[1] && e.loop_pan[1] == -50 && e.loop_level[0] == 100);
  Engine::menu_value(e, kMiLoopPan, v, sizeof v);
  CHECK_STR(v, "E50");
  Engine::menu_value(e, kMiLoopMute, v, sizeof v);
  CHECK_STR(v, "sim");
  // Somando na T2 pelo transporte; desfazer volta a T2 a vazia.
  b.turn(-5);
  CHECK(e.menu_item == 0);
  b.click_enc();
  CHECK(e.loop == kLoopDub && e.loop_rec == 1);
  b.press(4);
  b.run(200);
  b.release(4);
  b.click_enc();
  CHECK(e.loop == kLoopPlay && e.loop_content == 3);
  Engine::menu_value(e, kMiLoopUndo, v, sizeof v);
  CHECK_STR(v, "T2");
  b.turn(8);
  b.click_enc();
  CHECK(e.loop_content == 1 && !e.loop_undo && e.overlay == kOvLoop && e.loop_msg == kLmUndo);
  Engine::menu_value(e, kMiLoopUndo, v, sizeof v);
  CHECK_STR(v, "nada");
  // apagar trilha (a T1): o primeiro clique pergunta, girar cancela, o segundo clique apaga.
  b.turn(-6);
  b.click_enc();
  b.turn(-1);
  b.click_enc();
  CHECK(e.loop_track == 0);
  b.turn(7);
  CHECK(e.menu_item == 9);
  b.click_enc();
  CHECK(e.confirm && e.loop_content == 1);
  to_frame(b);
  CHECK(screen_has(b.dev, "APAGAR A TRILHA") && screen_has(b.dev, "clique: apaga"));
  b.turn(1);
  CHECK(!e.confirm && e.menu_item == 9 && e.loop_content == 1);
  b.click_enc();
  b.click_enc();
  CHECK(!e.confirm && e.loop_content == 0 && e.loop == kLoopEmpty && e.loop_msg == kLmCleared);
  CHECK(!e.loop_mute[0]);
  // Apagar uma trilha vazia só avisa.
  b.click_enc();
  CHECK(!e.confirm && e.loop_msg == kLmEmptyTrack);
  // apagar tudo, com a mesma caixa; tira os mudos.
  b.turn(-9);
  b.click_enc();
  b.press(0);
  b.run(300);
  b.release(0);
  b.run(1900);
  CHECK(e.loop == kLoopPlay && e.loop_mute[1]);
  b.turn(10);
  CHECK(e.menu_item == 10);
  b.click_enc();
  CHECK(e.confirm);
  to_frame(b);
  CHECK(screen_has(b.dev, "APAGAR TODO O LOOP") && screen_has(b.dev, "1 TRILHA", 2));
  b.click_enc();
  CHECK(!e.confirm && e.loop == kLoopEmpty && e.loop_content == 0 && !e.loop_mute[1]);
  b.render_peak(1);
  CHECK(b.dev.synth().looper().state() == kLoopEmpty && b.dev.synth().looper().content() == 0);
}

static void test_loop_tempo_clock() {
  printf("looper: BPM travado com loop e MIDI clock no começo do loop (issue #8)\n");
  Bench b;
  b.audio = true;
  Engine& en = b.dev.engine_for_test();
  const EngineState& e = b.dev.engine();
  en.set_bpm(100);
  en.save_preset(0);  // P1 a 100 BPM
  en.set_bpm(120);
  b.menu_item(kPageLoop, 7);
  b.turn(1);  // compassos: 1
  b.menu_close();
  en.set_clock_out(true);
  b.run(1);
  enter_loop(b);
  // Na ESPERA o BPM ainda muda.
  b.click_joy();
  en.set_bpm(121);
  CHECK(e.loop == kLoopArmed && e.bpm == 121);
  en.set_bpm(120);
  int mark = b.midi_n;
  b.press(0);
  int st = b.find(kMidiStart, -1, mark);
  CHECK(st >= 0 && b.midi[st + 1] == kMidiClock && b.find(0x90, -1, mark) > st);
  uint32_t t0 = b.midi_t[st];
  b.release(0);
  // 10 voltas e meia: 96 pulsos por volta desde o start, sem escorregar.
  b.run(21000 - 6);
  CHECK(e.loop == kLoopPlay && e.loop_len == 96000);
  int clocks = b.count(kMidiClock, -1, st);
  int expect = 10 * 96 + (int)((uint64_t)e.loop_pos * 96 / 96000) + 1;
  printf("  %d pulsos em %u ms (esperado %d, posição %u)\n", clocks, b.dev.now_ms() - t0, expect, e.loop_pos);
  CHECK(clocks == expect && e.loop_pos > 47000 && e.loop_pos < 49000);
  // Com loop, o BPM não muda: menu, tap e preset.
  en.set_bpm(100);
  CHECK(e.bpm == 120 && e.overlay == kOvLoop && e.loop_msg == kLmTempoLocked);
  b.menu_item(kPageTempo, 0);
  b.turn(-5);
  CHECK(e.bpm == 120 && e.overlay == kOvLoop && e.loop_msg == kLmTempoLocked);
  b.menu_close();
  b.with_red([&] { b.click_joy(); b.run(400); b.click_joy(); });
  CHECK(e.bpm == 120 && e.loop_msg == kLmTempoLocked && e.loop == kLoopPlay);
  b.with_fn(0, [&] { b.press(0); b.release(0); });  // HOLD + 1: P1 (gravado no ACORDE)
  CHECK(e.overlay == kOvPreset && e.bpm == 120 && e.mode == kModeChord && e.loop == kLoopPlay);
  enter_loop(b);
  // Parar manda o stop; o clock segue livre no BPM.
  mark = b.midi_n;
  b.hold_joy(600);
  CHECK(e.loop == kLoopStopped && b.count(kMidiStop, -1, mark) == 1);
  mark = b.midi_n;
  b.run(1000);
  CHECK(b.count(kMidiClock, -1, mark) >= 47 && b.count(kMidiClock, -1, mark) <= 49);
  // Tocar do começo manda o start de novo.
  mark = b.midi_n;
  b.click_joy();
  CHECK(e.loop == kLoopPlay && b.count(kMidiStart, -1, mark) == 1);
  // Ligar o clock com o loop tocando: o start espera a próxima volta.
  en.set_clock_out(false);
  b.run(500);
  mark = b.midi_n;
  en.set_clock_out(true);
  b.run(1);
  CHECK(b.find(kMidiStart, -1, mark) < 0);
  uint32_t before = e.loop_pos;
  int guard = 0;
  while (e.loop_pos >= before && guard++ < 3000) {
    before = e.loop_pos;
    b.run(1);
  }
  b.run(2);
  st = b.find(kMidiStart, -1, mark);
  CHECK(st >= 0 && b.count(kMidiClock, -1, mark) <= 3 && e.loop_pos < 48 * 4);
  // Apagado o loop, o BPM volta a mudar.
  b.menu_item(kPageLoop, 10);  // apagar tudo: pergunta
  b.click_enc();               // apaga
  b.menu_close();
  CHECK(e.loop == kLoopEmpty);
  en.set_bpm(100);
  CHECK(e.bpm == 100);
}

static void test_loop_power_and_screen() {
  printf("looper: o repouso espera o loop parar; a tela do LOOP (issue #8)\n");
  Bench b;
  b.audio = true;
  const EngineState& e = b.dev.engine();
  short_times(b);
  enter_loop(b);
  b.run(1500);  // o aviso do modo some
  to_frame(b);
  CHECK(screen_has(b.dev, "VAZIO", 2) && screen_has(b.dev, "clique: arma") && screen_has(b.dev, "nao fica salvo"));
  b.click_joy();
  to_frame(b);
  CHECK(screen_has(b.dev, "ESPERA", 2) && screen_has(b.dev, "toque para gravar"));
  b.click_joy();
  loop_take(b, 0, 300, 2400);
  to_frame(b);
  CHECK(e.loop == kLoopPlay);
  CHECK(screen_has(b.dev, "TOCANDO", 2) && screen_has(b.dev, "trilha 1 100%") && screen_has(b.dev, "T1", 1, true));
  b.run(70000);
  CHECK(b.dev.power_state() != kPowerSleep && (b.dev.power().blocks() & kBlockTransport));
  b.hold_joy(600);
  to_frame(b);
  CHECK(screen_has(b.dev, "PARADO", 2));
  b.run(61000);
  CHECK(b.dev.power_state() == kPowerSleep);
  // Bateria crítica com loop: a tela avisa que ele se perde.
  Bench c;
  c.audio = true;
  enter_loop(c);
  loop_take(c, 0, 300, 2400);
  c.hal.set_battery_mv(3300);
  for (int t = 0; t < 8000 && c.dev.power_state() == kPowerAwake; t++) c.run(1);
  to_frame(c);
  CHECK(c.dev.power_state() == kPowerShutdown && c.dev.engine().loop == kLoopStopped);
  CHECK(screen_has(c.dev, "salvo; loop perdido"));
}

static void test_loop_no_memory() {
  printf("looper: sem PSRAM, desligado e o resto tocando (issue #8)\n");
  Looper lp;
  CHECK(!lp.alloc(0) && !lp.ok());
  lp.reset();
  float L[4] = {0.5f, -0.5f, 0.25f, 0.f}, R[4] = {0.1f, 0.2f, 0.3f, 0.4f};
  lp.command(kLoopOpRec, 0, 0);
  lp.process(L, R, 4, true);
  CHECK(L[0] == 0.5f && R[3] == 0.4f && lp.state() == kLoopEmpty && lp.applied() == 1);
  Bench b(7, 0);
  b.audio = true;
  const EngineState& e = b.dev.engine();
  CHECK(!e.loop_ok && !b.dev.synth().looper().ok());
  enter_loop(b);
  CHECK(e.mode == kModeChord && e.overlay == kOvLoop && e.loop_msg == kLmNoMemory);
  to_frame(b);
  CHECK(screen_has(b.dev, "sem memoria"));
  // O toque do MODO pula o LOOP.
  b.with_red([&] { b.press(4); b.release(4); });
  b.tap_fn(2);
  CHECK(e.mode == kModeSeq);
  b.tap_fn(2);
  CHECK(e.mode == kModeChord);
  char v[16];
  Engine::menu_value(e, kMiLoopTransport, v, sizeof v);
  CHECK_STR(v, "desligado");
  b.menu_item(kPageLoop, 0);
  CHECK(e.loop == kLoopEmpty && e.loop_msg == kLmNoMemory);
  b.menu_close();
  b.press(0);
  float pk = b.render_peak(100);
  b.release(0);
  CHECK(pk > 0.01f && b.dev.engine().chord_on == false);
}

static void test_loop_hints() {
  printf("looper: legendas do clique e do MODO pelo modo (issue #8)\n");
  CHECK_STR(control_hint(kHintJoyClick, kModeChord), "clique: STOP; com tecla: trava o acorde");
  CHECK_STR(control_hint(kHintModo, kModeChord), "toque: próximo modo; + girar: parâmetro do modo");
  const char* click = control_hint(kHintJoyClick, kModeLoop);
  CHECK(strstr(click, "fecha o loop") && strstr(click, "soma na trilha") && strstr(click, "segurar 0,5 s: para"));
  CHECK(strstr(control_hint(kHintModo, kModeLoop), "trilha do loop"));
  // O simulador lista os modos até a legenda vazia.
  bool all = true;
  for (int m = 0; m < kNumModes; m++)
    for (int c = 0; c < kNumHints; c++) all = all && control_hint(c, m)[0];
  CHECK(all && !control_hint(kHintJoyClick, kNumModes)[0] && !control_hint(kHintModo, -1)[0]);
}

// Pior caso do looper: o pior caso de todos os efeitos (8 + 8 vozes FM) com as 4 trilhas tocando e
// uma somando.
static void test_loop_render_cost() {
  printf("custo do áudio com o looper: 4 trilhas tocando, uma somando, todos os efeitos\n");
  Sound s = kFactory[1];
  s.v[kSpWave2] = kWaveFm;
  s.v[kSpLevel2] = 50;
  s.v[kSpChorus] = 50;
  s.v[kSpLfoDepth] = 30;
  s.v[kSpSustain] = 100;
  s = all_fx(s);
  CHECK(g_syn.loop_alloc(8));
  syn_prep(s, kLayerChord);
  g_syn.post_sound(kLayerNote, s);
  for (int l = 0; l < kNumLayers; l++)
    for (int v = 0; v < kVoicesPerLayer; v++) syn_on(l, 48 + 3 * v + l);
  g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpRec, 1});
  syn_run(2001);
  for (int t = 1; t < kLoopTracks; t++) {
    g_syn.post(SynthCmd{kCmdLoop, (uint8_t)t, kLoopOpDub, 0});
    syn_run(2000);
    g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpPunchOut, 0});
  }
  g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpDub, 0});
  syn_run(1);
  const Looper& lp = g_syn.looper();
  CHECK(lp.state() == kLoopDub && lp.content() == 15 && g_syn.active_voices(kLayerChord) == 8);
  float L[48], R[48];
  double best = 1e9;
  for (int rep = 0; rep < 5; rep++) {
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < 2000; i++) g_syn.render(L, R, 48);
    double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / 2000;
    best = us < best ? us : best;
  }
  printf("  todos os efeitos e o looper: %.2f us por bloco de 1 ms (%.1f%% de um núcleo deste computador)\n", best,
         best / 10.0);
  CHECK(lp.state() == kLoopDub && g_syn.active_voices(kLayerChord) == 8 && g_syn.active_voices(kLayerNote) == 8);
  CHECK(best < 100.0);
  g_syn.init();  // o próximo teste começa sem loop
}

// ------------------------------------------------------------------ sequenciador (issue #8)
// Um bloco OCSQ à mão: pats padrões de steps passos, sb bytes por passo, fields campos; o byte k de cada
// passo e o campo k de cada padrão vêm de step_byte e field (os a mais, em 0x77).
template <class S, class F>
static int seq_blob(uint8_t* out, int pats, int steps, int sb, int fields, int active, S step_byte, F field) {
  uint8_t* p = out + 12;
  *p++ = (uint8_t)pats;
  *p++ = (uint8_t)steps;
  *p++ = (uint8_t)sb;
  *p++ = (uint8_t)fields;
  *p++ = (uint8_t)active;
  *p++ = 0;
  *p++ = 0;
  *p++ = 0;
  for (int i = 0; i < pats; i++) {
    for (int k = 0; k < fields; k++) *p++ = k < kSeqFields ? field(i, k) : 0x77;
    for (int s = 0; s < steps; s++)
      for (int k = 0; k < sb; k++) *p++ = k < kSeqStepBytes ? step_byte(i, s, k) : 0x77;
  }
  int len = (int)(p - out) - 12;
  const uint8_t magic[4] = {'O', 'C', 'S', 'Q'};
  memcpy(out, magic, 4);
  out[4] = kSeqVersion;
  out[5] = 0;
  out[6] = (uint8_t)(len & 0xFF);
  out[7] = (uint8_t)(len >> 8);
  uint32_t h = fnv(out + 12, len);
  for (int i = 0; i < 4; i++) out[8 + i] = (uint8_t)(h >> (8 * i));
  return len + 12;
}

static bool same_step(const Step& a, const Step& b) {
  return a.kind == b.kind && a.degree == b.degree && a.octave == b.octave && a.inv == b.inv && a.dir == b.dir &&
         a.map == b.map && a.bass == b.bass;
}

static void test_seq_codec() {
  printf("seq: bloco OCSQ (ida e volta, menos e mais campos, fora da faixa, recusas) (issue #8)\n");
  // Ida e volta com tudo o que um passo guarda.
  SeqBank a;
  a.active = 2;
  for (int i = 0; i < kSeqPatterns; i++) {
    Pattern& p = a.pat[i];
    p.length = (uint8_t)(3 + i);
    p.div = (uint8_t)(i % kNumSeqDivs);
    p.swing = (uint8_t)(50 + 8 * i);
    p.gate = (uint8_t)(100 - 20 * i);
    for (int s = 0; s < kSeqSteps; s++) {
      Step& st = p.step[s];
      st.kind = (uint8_t)(s % 3);
      if (st.kind != kStepChord) continue;
      st.degree = (uint8_t)(s % 7);
      st.octave = (int8_t)(s % 7 - 3);
      st.inv = (uint8_t)(s % 4);
      st.dir = (uint8_t)(1 + s % (kDirCount - 1));
      st.map = (uint8_t)(i % 3);
      st.bass = (int8_t)(s % 8 - 1);
    }
  }
  uint8_t buf[512];
  int n = seq_encode(a, buf, sizeof buf);
  CHECK(n == kSeqStoreSize && n == 292 && memcmp(buf, "OCSQ", 4) == 0);
  CHECK(seq_encode(a, buf, n - 1) == 0);
  SeqBank b;
  bool same = seq_decode(buf, n, b) && b.active == 2;
  for (int i = 0; i < kSeqPatterns; i++) {
    same = same && b.pat[i].length == a.pat[i].length && b.pat[i].div == a.pat[i].div &&
           b.pat[i].swing == a.pat[i].swing && b.pat[i].gate == a.pat[i].gate;
    for (int s = 0; s < kSeqSteps; s++) same = same && same_step(a.pat[i].step[s], b.pat[i].step[s]);
  }
  CHECK(same);
  // Menos: 2 padrões de 8 passos, 1 byte por passo e 2 campos. O resto fica no padrão.
  auto chord_byte = [](int, int s, int k) -> uint8_t { return k == 0 ? (uint8_t)(kStepChord | (s % 7) << 2) : 0; };
  auto two_fields = [](int, int k) -> uint8_t { return k == 0 ? 8 : 2; };
  n = seq_blob(buf, 2, 8, 1, 2, 1, chord_byte, two_fields);
  SeqBank c;
  CHECK(seq_decode(buf, n, c));
  CHECK(c.active == 1 && c.pat[1].length == 8 && c.pat[1].div == 2 && c.pat[1].swing == 50 && c.pat[1].gate == 75);
  CHECK(c.pat[1].step[6].kind == kStepChord && c.pat[1].step[6].degree == 6 && c.pat[1].step[6].bass == -1 &&
        c.pat[1].step[6].dir == kDirCenter && c.pat[1].step[8].kind == kStepRest);
  CHECK(!seq_has_chords(c.pat[2]) && c.pat[3].length == kSeqSteps);
  // Mais: 5 padrões de 20 passos, 6 bytes por passo e 6 campos. Os a mais são pulados.
  auto full = [](int i, int s, int k) -> uint8_t {
    const uint8_t st[4] = {(uint8_t)(kStepChord | (s % 7) << 2 | 1 << 5), 0xFF, (uint8_t)(kDirUp | 1 << 4), 3};
    return i < 4 ? st[k] : 0;
  };
  auto fields = [](int, int k) -> uint8_t { return (uint8_t)(k == 0 ? 12 : k == 1 ? 1 : k == 2 ? 60 : 30); };
  n = seq_blob(buf, 5, 20, 6, 6, 3, full, fields);
  SeqBank d;
  CHECK(seq_decode(buf, n, d));
  const Step& s5 = d.pat[3].step[5];
  CHECK(d.active == 3 && d.pat[3].length == 12 && d.pat[3].div == 1 && d.pat[3].swing == 60 && d.pat[3].gate == 30);
  CHECK(s5.kind == kStepChord && s5.degree == 5 && s5.inv == 1 && s5.octave == -1 && s5.dir == kDirUp && s5.map == 1 &&
        s5.bass == 2 && d.pat[0].step[15].degree == 1);
  // Fora da faixa: o passo vira pausa ou volta para a faixa; os campos também.
  auto wild = [](int, int s, int k) -> uint8_t {
    switch (s) {
      case 0: return k == 0 ? 3 : 0;                          // tipo 3: pausa
      case 1: return k == 0 ? (uint8_t)(kStepChord | 7 << 2) : 0;  // grau 7: pausa
      case 2: {                                              // oitava 9, inversão 7, direção 15, baixo 9
        const uint8_t st[4] = {(uint8_t)(kStepChord | 2 << 2 | 7 << 5), 9, 0x0F, 9};
        return st[k];
      }
      case 3: return k == 0 ? (uint8_t)kStepChord : k == 2 ? (uint8_t)(kDirUp | 9 << 4) : 0;  // modo 9
      default: return 0;
    }
  };
  auto wild_fields = [](int, int k) -> uint8_t { return (uint8_t)(k == 0 ? 0 : k == 1 ? 7 : k == 2 ? 90 : 0); };
  n = seq_blob(buf, 1, 4, 4, 4, 9, wild, wild_fields);
  SeqBank w;
  CHECK(seq_decode(buf, n, w));
  const Pattern& wp = w.pat[0];
  CHECK(w.active == 0 && wp.length == 1 && wp.div == kNumSeqDivs - 1 && wp.swing == kSeqSwingMax && wp.gate == kSeqGateMin);
  CHECK(wp.step[0].kind == kStepRest && wp.step[1].kind == kStepRest && wp.step[2].kind == kStepChord);
  CHECK(wp.step[2].octave == 3 && wp.step[2].inv == kMaxChordTones - 1 && wp.step[2].dir == kDirCenter &&
        wp.step[2].bass == -1);
  CHECK(wp.step[3].dir == kDirCenter && wp.step[3].map == kMapDefault);
  // Recusas: marca, versão 0 ou mais nova, tamanho, soma, contagens zeradas. O banco fica como estava.
  n = seq_encode(a, buf, sizeof buf);
  auto refused = [&](int at, uint8_t v, int len) {
    uint8_t t[512];
    memcpy(t, buf, n);
    if (at >= 0) t[at] = v;
    SeqBank k = a;
    bool ok = !seq_decode(t, len, k) && k.active == a.active && k.pat[0].length == a.pat[0].length &&
              same_step(k.pat[0].step[2], a.pat[0].step[2]);
    return ok;
  };
  CHECK(refused(0, 'X', n) && refused(4, 0, n) && refused(4, kSeqVersion + 1, n) && refused(-1, 0, n - 1));
  CHECK(refused(-1, 0, 0) && refused(30, buf[30] ^ 1, n) && refused(-1, 0, kSeqHeader + 7));
  n = seq_blob(buf, 0, 16, 4, 4, 0, full, fields);
  SeqBank z = a;
  CHECK(!seq_decode(buf, n, z) && z.active == a.active);
}

static void enter_seq(Bench& b) { b.with_red([&] { b.press(5); b.release(5); }); }

static Step chord_step(int degree, int dir = kDirCenter) {
  Step s;
  s.kind = (uint8_t)kStepChord;
  s.degree = (uint8_t)degree;
  s.dir = (uint8_t)dir;
  return s;
}

static Step mark_step(uint8_t kind) {
  Step s;
  s.kind = kind;
  return s;
}

// Põe o padrão A pelo caminho da memória (o mesmo da Device ao ligar), sem gravar na flash.
static void load_pattern(Bench& b, const Pattern& p) {
  SeqBank sb;
  sb.pat[0] = p;
  uint8_t buf[kSeqStoreSize];
  b.dev.engine_for_test().load_seq(buf, seq_encode(sb, buf, sizeof buf));
  b.run(1);
}

static const Pattern& active_pat(const EngineState& e) { return e.seq_bank.pat[e.seq_bank.active % kSeqPatterns]; }

// SEQ > item: MODO > seq entra na subpágina (nível 2), depois gira até o item.
static void seq_menu(Bench& b, int item) {
  b.menu_item(kPageMode, 6);
  if (item) b.turn(item);
}

// Horas distintas das mensagens status desde from: uma por passo que dispara (ou solta).
static int times_of(const Bench& b, uint8_t status, int from, uint32_t* at, int max) {
  int n = 0;
  for (int i = from; i < b.midi_n && n < max; i += midi_msg_len(b.midi[i]))
    if (b.midi[i] == status && (n == 0 || at[n - 1] != b.midi_t[i])) at[n++] = b.midi_t[i];
  return n;
}

static bool lit(const Device& d, int x, int y) {
  return (d.framebuffer()[(y >> 3) * Display::kW + x] >> (y & 7)) & 1;
}

static void test_seq_step_entry() {
  printf("seq: MODO + 6, passo a passo com acorde, liga, pausa e slash, cursor no MODO + girar (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  enter_seq(b);
  CHECK(e.mode == kModeSeq && e.style == kModeChord && e.seq == kSqStopped && e.seq_cursor == 0);
  // Padrão vazio: o clique entra no passo a passo.
  b.click_joy();
  CHECK(e.seq == kSqStep);
  // Cada tecla grava o acorde que soa no cursor, que avança.
  b.press(0);
  b.release(0);
  CHECK(p.step[0].kind == kStepChord && p.step[0].degree == 0 && p.step[0].dir == kDirCenter && e.seq_cursor == 1);
  b.press(4);
  b.joy(0, 1);  // G7: o joystick com a tecla segurada muda o mesmo passo
  b.release(4);
  b.joy(0, 0);
  char t[16];
  seq_step_text(e, 1, t, sizeof t);
  CHECK_STR(t, "G7");
  CHECK(e.seq_cursor == 2);
  // HOLD + clique: liga; SOM + clique: pausa; os dois avançam.
  b.with_fn(0, [&] { b.click_joy(); });
  b.with_fn(1, [&] { b.click_joy(); });
  CHECK(p.step[2].kind == kStepTie && p.step[3].kind == kStepRest && e.seq_cursor == 4);
  CHECK(!e.hold && e.seq == kSqStep);  // HOLD e SOM não alternaram nada
  // Slash: segurar 6 (A) e tocar 4 (F) grava F/A num passo só.
  b.press(5);
  b.press(3);
  b.release(5);
  b.release(3);
  seq_step_text(e, 4, t, sizeof t);
  CHECK_STR(t, "F/A");
  CHECK(e.seq_cursor == 5 && p.step[4].bass == 5 && p.length == 5);  // o padrão vazio cresce a cada passo
  // MODO + girar: o cursor, em volta pelos 5 passos e o passo novo, com o aviso do passo.
  b.with_red([&] { b.turn(-1); });
  CHECK(e.seq_cursor == 4 && e.mode == kModeSeq && e.overlay == kOvSeq && e.seq_msg == kSmCursor);
  b.with_red([&] { b.turn(3); });
  CHECK(e.seq_cursor == 1 && e.ov_arg == 1);
  // Uma tecla no cursor 2 regrava o G7 por cima.
  b.press(6);
  b.release(6);
  seq_step_text(e, 1, t, sizeof t);
  CHECK_STR(t, "Bdim");
  CHECK(e.seq_cursor == 2);
  // Fora da gravação, HOLD + clique só avisa.
  b.click_joy();
  CHECK(e.seq == kSqPlay);
  b.click_joy();
  CHECK(e.seq == kSqStopped);
  b.with_fn(0, [&] { b.click_joy(); });
  CHECK(e.overlay == kOvSeq && e.seq_msg == kSmRecOnly && p.step[2].kind == kStepTie);
}

static void test_seq_auto_length() {
  printf("seq: comprimento automático no passo a passo (1, 6, 4, 5 dá 4 passos; até 16) (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  enter_seq(b);
  // O padrão vazio começa com comprimento 1, mesmo com o comprimento do menu em 16.
  CHECK(p.length == 16);
  b.click_joy();
  CHECK(e.seq == kSqStep && p.length == 1 && e.seq_cursor == 0);
  const int keys[] = {0, 5, 3, 4};
  for (int k : keys) {
    b.press(k);
    b.release(k);
  }
  // Cada passo gravado no fim acrescenta um: o cursor fica no passo novo, depois do último.
  CHECK(p.length == 4 && e.seq_cursor == 4 && p.step[1].degree == 5 && p.step[3].degree == 4);
  char t[16];
  seq_step_text(e, 4, t, sizeof t);
  CHECK_STR(t, "novo");
  b.run(1500);  // sem aviso por cima
  to_frame(b);
  CHECK(screen_has(b.dev, "passo novo") && lit(b.dev, 4 * 8 + 1, 33));
  // Tocando, o passo novo não toca: a volta é de 4 passos.
  b.click_joy();
  int seen = 0;
  for (int t2 = 0; t2 < 600; t2++, b.run(1)) seen = e.seq_play > seen ? e.seq_play : seen;
  CHECK(seen == 3 && p.length == 4);
  b.click_joy();
  // Liga e pausa no fim também contam (HOLD + clique, SOM + clique).
  b.hold_joy(600);
  CHECK(e.seq == kSqStep && p.length == 4 && e.seq_cursor == 4);  // com acordes, não recomeça
  b.with_fn(0, [&] { b.click_joy(); });
  b.with_fn(1, [&] { b.click_joy(); });
  CHECK(p.length == 6 && p.step[4].kind == kStepTie && p.step[5].kind == kStepRest && e.seq_cursor == 6);
  // Num passo do meio, não cresce; o cursor só avança.
  b.with_red([&] { b.turn(-4); });
  CHECK(e.seq_cursor == 2);
  b.press(6);
  b.release(6);
  CHECK(p.length == 6 && e.seq_cursor == 3 && p.step[2].degree == 6);
  // Até 16: no último, o cursor volta ao 1, sem crescer.
  b.with_red([&] { b.turn(3); });
  for (int i = 0; i < 10; i++) {
    b.press(0);
    b.release(0);
  }
  CHECK(p.length == 16 && e.seq_cursor == 0);
  // Um padrão com passos guardados depois do comprimento: o passo novo começa como pausa.
  Bench c;
  const EngineState& ec = c.dev.engine();
  Pattern q;
  q.length = 2;
  q.step[0] = chord_step(0);
  q.step[2] = chord_step(3);  // guardado
  load_pattern(c, q);
  enter_seq(c);
  c.hold_joy(600);
  c.with_red([&] { c.turn(1); });
  c.with_fn(0, [&] { c.click_joy(); });  // liga no 2, o último: o cursor vai para o passo novo
  CHECK(active_pat(ec).length == 2 && ec.seq_cursor == 2);
  c.with_fn(1, [&] { c.click_joy(); });
  CHECK(active_pat(ec).length == 3 && active_pat(ec).step[2].kind == kStepRest && ec.seq_cursor == 3);
}

static void test_seq_joy_cursor() {
  printf("seq: ← e → segurados andam com o cursor no passo a passo; → no passo novo acrescenta (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  Pattern q;
  q.length = 4;
  for (int i = 0; i < 4; i++) q.step[i] = chord_step(i);
  load_pattern(b, q);
  enter_seq(b);
  b.hold_joy(600);
  CHECK(e.seq == kSqStep && e.seq_cursor == 0);
  // Toque rápido: nada.
  b.joy(1, 0);
  b.run(100);
  b.joy(0, 0);
  CHECK(e.seq_cursor == 0 && !(e.overlay == kOvSeq && e.seq_msg == kSmMove));
  // Segurar: o progresso a partir de 150 ms, com o destino; em 0,5 s, o passo.
  b.joy(1, 0);
  b.run(290);
  CHECK(e.overlay == kOvSeq && e.seq_msg == kSmMove && e.ov_arg == 1 && e.hold_press >= 50 && e.seq_cursor == 0);
  to_frame(b);
  CHECK(screen_has(b.dev, "SEGURE: CURSOR") && screen_has(b.dev, "PASSO 2", 2));
  b.run(220);
  CHECK(e.seq_cursor == 1 && e.seq_msg == kSmCursor);
  // Continuando segurado, mais um a cada 0,5 s.
  b.run(1000);
  CHECK(e.seq_cursor == 3);
  b.joy(0, 0);
  // → no último vai para o passo novo; no passo novo, acrescenta uma pausa.
  b.joy(1, 0);
  b.run(510);
  CHECK(e.seq_cursor == 4 && p.length == 4);
  b.run(300);
  to_frame(b);
  CHECK(e.seq_msg == kSmMove && e.ov_arg == -1 && screen_has(b.dev, "+ PAUSA", 2));
  b.run(200);
  CHECK(p.length == 5 && p.step[4].kind == kStepRest && e.seq_cursor == 5);
  b.joy(0, 0);
  // ←: de volta, e do 1 para o último lugar (o passo novo).
  b.joy(-1, 0);
  b.run(510);
  b.joy(0, 0);
  CHECK(e.seq_cursor == 4 && p.length == 5);
  b.with_red([&] { b.turn(2); });
  CHECK(e.seq_cursor == 0);
  b.joy(-1, 0);
  b.run(510);
  b.joy(0, 0);
  CHECK(e.seq_cursor == 5);
  // Com HOLD, o acorde que fica não muda de tipo pelo joystick sem tecla.
  b.with_red([&] { b.turn(-1); });
  b.tap_fn(0);
  b.press(0);
  b.release(0);
  CHECK(e.hold && e.chord_on && e.chord_dir == kDirCenter && e.seq_cursor == 5);
  b.joy(0, 1);
  b.run(600);
  b.joy(0, 0);
  CHECK(e.chord_dir == kDirCenter && e.seq_cursor == 5 && p.step[4].dir == kDirCenter);
  b.tap_fn(0);
  // Com tecla, a direção continua sendo o tipo e o cursor não anda.
  b.with_red([&] { b.turn(-2); });
  CHECK(e.seq_cursor == 3);
  b.press(1);
  b.joy(1, 0);
  b.run(600);
  b.release(1);
  b.joy(0, 0);
  CHECK(e.seq_cursor == 4 && p.step[3].degree == 1 && p.step[3].dir == kDirRight);
  // Fora do passo a passo, ← e → não mexem no cursor.
  b.hold_joy(600);
  CHECK(e.seq == kSqStopped);
  b.joy(1, 0);
  b.run(600);
  b.joy(0, 0);
  CHECK(e.seq_cursor == 4);
}

static void test_seq_timing() {
  printf("seq: tempo de cada divisão, swing, gate, liga e pausa (issue #8)\n");
  // Divisões a 120 BPM, gate 50: um passo a cada 125, 250 e 500 ms, soltando na metade.
  for (int d = 0; d < kNumSeqDivs; d++) {
    Bench b;
    Pattern p;
    p.div = (uint8_t)d;
    p.gate = 50;
    for (auto& st : p.step) st = chord_step(0);
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    b.run(3000);
    uint32_t on[64], off[64];
    int n = times_of(b, 0x90, mark, on, 64), m = times_of(b, 0x80, mark, off, 64);
    uint32_t step = 125u << d;
    bool even = n >= (int)(3000 / step), gate = m >= n - 1;
    for (int i = 1; i < n; i++) even = even && on[i] - on[i - 1] == step;
    for (int i = 0; i + 1 < n; i++) gate = gate && off[i] - on[i] == (step + 1) / 2;
    printf("  %s: %d passos em 3 s, %u ms cada, solta em %u ms\n", kSeqDivs[d].name, n, n > 1 ? on[1] - on[0] : 0,
           m ? off[0] - on[0] : 0);
    CHECK(even && gate);
  }
  {
    // Swing 60 em 1/16: o par de 250 ms vira 150 + 100, contado da barra.
    Bench b;
    Pattern p;
    p.swing = 60;
    for (auto& st : p.step) st = chord_step(0);
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    b.run(1000);
    uint32_t on[16];
    int n = times_of(b, 0x90, mark, on, 16);
    bool sw = n >= 7;
    for (int i = 1; i < n; i++) sw = sw && on[i] - on[i - 1] == (i % 2 ? 150u : 100u);
    CHECK(sw);
  }
  {
    // Gate 100: o acorde só solta quando o passo seguinte dispara (no mesmo ms).
    Bench b;
    Pattern p;
    p.gate = 100;
    for (int i = 0; i < kSeqSteps; i++) p.step[i] = chord_step(i % 2 ? 3 : 0);
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    b.run(600);
    uint32_t on[16], off[16];
    int n = times_of(b, 0x90, mark, on, 16), m = times_of(b, 0x80, mark, off, 16);
    bool legato = n >= 4 && m >= n - 1;
    for (int i = 0; i + 1 < n; i++) legato = legato && off[i] == on[i + 1];
    CHECK(legato);
  }
  {
    // Liga: o acorde do passo 1 atravessa os passos 2 e 3 sem redisparar e solta no gate do 3 (o 4 é
    // pausa); comprimento 4, então volta no passo 1 em 500 ms.
    Bench b;
    const EngineState& e = b.dev.engine();
    Pattern p;
    p.length = 4;
    p.step[0] = chord_step(0);
    p.step[1] = p.step[2] = mark_step(kStepTie);
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    b.run(300);
    CHECK(e.chord_on && e.seq_play == 2);
    b.run(700);
    uint32_t on[8], off[8];
    int n = times_of(b, 0x90, mark, on, 8), m = times_of(b, 0x80, mark, off, 8);
    printf("  liga: %d disparos em 1 s, soa %u ms\n", n, m ? off[0] - on[0] : 0);
    CHECK(n >= 2 && on[1] - on[0] == 500 && m >= 1 && off[0] - on[0] == 250 + 94);
  }
  {
    // Pausa com gate 100: solta no começo dela.
    Bench b;
    Pattern p;
    p.gate = 100;
    p.length = 2;
    p.step[0] = chord_step(0);
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    b.run(300);
    uint32_t on[8], off[8];
    int n = times_of(b, 0x90, mark, on, 8), m = times_of(b, 0x80, mark, off, 8);
    CHECK(n == 2 && m >= 1 && off[0] - on[0] == 125);
  }
}

static void test_seq_length() {
  printf("seq: comprimento (volta, cursor e menu) e o estilo do último modo (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  Pattern p;
  p.length = 3;
  p.step[0] = chord_step(0);
  p.step[1] = chord_step(3);
  p.step[2] = chord_step(4);
  p.step[3] = chord_step(5);  // depois do comprimento: guardado, não toca
  load_pattern(b, p);
  enter_seq(b);
  b.click_joy();
  int seen[8], n = 0, last = -2;
  for (int t = 0; t < 760 && n < 8; t++) {
    if (e.seq_play != last) seen[n++] = last = e.seq_play;
    b.run(1);
  }
  CHECK(n >= 7 && seen[0] == 0 && seen[1] == 1 && seen[2] == 2 && seen[3] == 0 && seen[4] == 1 && seen[5] == 2 &&
        seen[6] == 0);
  // O menu muda o comprimento tocando (a posição fica) e o cursor fica dentro dele.
  b.with_red([&] { b.turn(2); });
  CHECK(e.seq_cursor == 2);
  seq_menu(b, 8);  // comprimento
  b.click_enc();
  b.turn(-1);
  CHECK(active_pat(e).length == 2 && e.seq_cursor == 2 && e.seq == kSqPlay && e.seq_play < 2);  // no passo novo
  b.turn(20);
  CHECK(active_pat(e).length == 16);
  char v[16];
  Engine::menu_value(e, kMiSeqLength, v, sizeof v);
  CHECK_STR(v, "16");
  b.menu_close();
  b.click_joy();
  // O SEQ toca no estilo do último modo de acorde: do ARP, cada passo sai arpejado (uma nota por vez).
  Bench a;
  const EngineState& ea = a.dev.engine();
  Pattern q;
  q.div = 2;  // 1/4: cabe o arpejo
  for (auto& st : q.step) st = chord_step(0);
  load_pattern(a, q);
  a.with_red([&] { a.press(3); a.release(3); });  // ARP
  enter_seq(a);
  CHECK(ea.mode == kModeSeq && ea.style == kModeArp);
  int mark = a.midi_n;
  a.click_joy();
  a.run(480);
  uint32_t on[16];
  CHECK(times_of(a, 0x90, mark, on, 16) >= 3);
}

static void test_seq_transport() {
  printf("seq: o clique toca e para; segurar grava ao vivo ou entra no passo a passo; itens do menu (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  enter_seq(b);
  // Padrão vazio: clique e segurar entram no passo a passo e saem dele.
  b.click_joy();
  CHECK(e.seq == kSqStep);
  b.click_joy();
  CHECK(e.seq == kSqStopped);
  b.hold_joy(600);
  CHECK(e.seq == kSqStep);
  b.hold_joy(600);
  CHECK(e.seq == kSqStopped);
  Pattern p;
  p.step[0] = chord_step(0);
  p.step[8] = chord_step(3);
  load_pattern(b, p);
  // Vale ao soltar: segurando, nada muda; aos 300 ms aparece o segurar; soltar antes de 0,5 s é clique.
  int mark = b.midi_n;
  b.hal.set_joy_sw(true);
  b.run(100);
  CHECK(e.seq == kSqStopped && b.count(0x90, -1, mark) == 0);
  b.run(200);
  CHECK(e.overlay == kOvSeq && e.seq_msg == kSmHold && e.hold_press >= 50);
  b.hal.set_joy_sw(false);
  b.run(6);
  CHECK(e.seq == kSqPlay && e.seq_play == 0 && b.count(0x90, -1, mark) > 0 && e.overlay != kOvSeq);
  // Tocando: segurar liga a gravação ao vivo (o aviso diz GRAVA) e, de novo, volta a só tocar.
  b.hal.set_joy_sw(true);
  b.run(300);
  to_frame(b);
  CHECK(screen_has(b.dev, "SEGURE: SEQ") && screen_has(b.dev, "GRAVA", 2) && e.seq == kSqPlay);
  b.run(300);
  b.hal.set_joy_sw(false);
  b.run(6);
  CHECK(e.seq == kSqRec);
  b.hold_joy(600);
  CHECK(e.seq == kSqPlay);
  // O clique para, tocando ou gravando.
  b.click_joy();
  CHECK(e.seq == kSqStopped && e.seq_play == -1 && !e.chord_on);
  // Parado com acordes: segurar entra no passo a passo (o aviso, em 1x, diz PASSO A PASSO); o clique
  // ali toca do passo 1.
  b.hal.set_joy_sw(true);
  b.run(300);
  to_frame(b);
  CHECK(screen_has(b.dev, "PASSO A PASSO"));
  b.run(300);
  b.hal.set_joy_sw(false);
  b.run(6);
  CHECK(e.seq == kSqStep);
  b.click_joy();
  CHECK(e.seq == kSqPlay && e.seq_play == 0);
  b.hold_joy(600);
  CHECK(e.seq == kSqRec);
  b.click_joy();
  CHECK(e.seq == kSqStopped);
  // Cada atalho tem item: transporte, parar, gravar passo (o MODO + girar é SEQ > passo).
  seq_menu(b, 0);
  CHECK(e.menu_page == kPageSeq && kMenuPages[kPageSeq].parent == kPageMode);
  char v[16];
  Engine::menu_value(e, kMiSeqTransport, v, sizeof v);
  CHECK_STR(v, "parado");
  b.click_enc();
  CHECK(e.seq == kSqPlay && e.overlay == kOvSeq && e.seq_msg == kSmState);
  b.turn(1);
  b.click_enc();  // parar
  CHECK(e.seq == kSqStopped);
  b.turn(1);
  b.click_enc();  // gravar passo
  Engine::menu_value(e, kMiSeqStepRec, v, sizeof v);
  CHECK(e.seq == kSqStep && strcmp(v, "ligado") == 0);
  b.click_enc();
  CHECK(e.seq == kSqStopped);
  b.turn(1);
  b.click_enc();  // passo: nível 3, girar move o cursor
  b.turn(3);
  Engine::menu_value(e, kMiSeqCursor, v, sizeof v);
  CHECK(e.seq_cursor == 3 && strcmp(v, "4 pausa") == 0);
  b.menu_close();
  // A raiz do menu continua com 10 páginas; o SEQ é subpágina da MODO.
  int roots = 0;
  for (int i = 0; i < kNumMenuPages; i++) roots += kMenuPages[i].parent == kNoParent;
  CHECK(roots == 10);
}

static void test_seq_live_rec() {
  printf("seq: gravando ao vivo, no passo mais perto, com liga segurando e pausa no SOM (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  Pattern q;
  q.length = 4;
  q.step[0] = chord_step(0);
  load_pattern(b, q);
  enter_seq(b);
  int mark = b.midi_n;
  b.click_joy();
  uint32_t t0 = b.midi_t[b.find(0x90, -1, mark)];
  b.hold_joy(600);  // tocando, segurar grava ao vivo
  CHECK(e.seq == kSqRec);
  t0 += 1000;  // duas voltas de 500 ms depois: o segurar já terminou
  // No começo do passo 3 (250 ms), a tecla 4 grava ali e, segurada até o 4, escreve a liga nele.
  b.run((int)(t0 + 255 - b.dev.now_ms()));
  b.hal.set_key(3, true);
  b.run((int)(t0 + 440 - b.dev.now_ms()));
  b.hal.set_key(3, false);
  b.run(6);
  CHECK(p.step[2].kind == kStepChord && p.step[2].degree == 3 && p.step[3].kind == kStepTie);
  CHECK(p.step[0].kind == kStepChord && p.step[0].degree == 0 && p.step[1].kind == kStepRest);
  // Tecla no fim do passo 2 (na segunda metade): vai para o passo 3, o mais perto.
  b.run((int)(t0 + 500 + 125 + 100 - b.dev.now_ms()));
  b.press(4);
  b.release(4);
  CHECK(p.step[2].degree == 4 && p.step[1].kind == kStepRest);
  // SOM + clique: pausa no passo mais perto (o 1 da volta seguinte, a 20 ms dele).
  b.run((int)(t0 + 1000 - 20 - Bench::kLate - b.dev.now_ms()));
  b.with_fn(1, [&] { b.click_joy(); });
  CHECK(p.step[0].kind == kStepRest && e.seq == kSqRec);
  // De volta ao TOCANDO, a tecla só toca.
  b.hold_joy(600);
  b.press(1);
  b.release(1);
  CHECK(e.seq == kSqPlay && p.step[1].kind == kStepRest && p.step[0].kind == kStepRest);
}

static void test_seq_menu_edit() {
  printf("seq: trava, pausa, liga, copiar e apagar com confirmação pelo menu (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  Pattern q;
  q.step[0] = chord_step(0);
  q.step[1] = chord_step(3);
  load_pattern(b, q);
  enter_seq(b);
  b.run(1500);
  char v[16], t[16];
  // SEQ > passo trava: as direções do modo do joystick no passo do cursor.
  seq_menu(b, 4);
  b.click_enc();
  b.turn(1);
  Engine::menu_value(e, kMiSeqLock, v, sizeof v);
  seq_step_text(e, 0, t, sizeof t);
  CHECK_STR(v, "7");
  CHECK_STR(t, "Cmaj7");
  CHECK(p.step[0].dir == kDirUp);
  b.click_enc(520);  // volta ao nível 2
  // Tocando, o passo sai com a trava.
  b.click_joy();
  CHECK_STR(e.chord_name, "Cmaj7");
  b.click_joy();
  // SEQ > copiar passo: o 1 vai para o 2 e o cursor vai junto.
  b.turn(3);  // copiar passo
  b.click_enc();
  seq_step_text(e, 1, t, sizeof t);
  CHECK_STR(t, "Cmaj7");
  CHECK(e.seq_cursor == 1 && e.overlay == kOvSeq && e.seq_msg == kSmCopied);
  // SEQ > pausa e liga gravam no cursor e avançam.
  b.turn(-2);  // pausa
  b.click_enc();
  b.turn(1);  // liga
  b.click_enc();
  CHECK(p.step[1].kind == kStepRest && p.step[2].kind == kStepTie && e.seq_cursor == 3);
  // Num passo que não é acorde, a trava não muda.
  b.turn(-2);  // passo trava (o cursor está no 4, uma pausa)
  b.click_enc();
  b.turn(1);
  Engine::menu_value(e, kMiSeqLock, v, sizeof v);
  CHECK_STR(v, "pausa");
  b.click_enc(520);
  // SEQ > apagar passo pede o segundo clique; girar cancela; uma pausa só avisa.
  b.with_red([&] { b.turn(-3); });  // cursor no 1
  b.turn(10);  // apagar passo
  b.click_enc();
  CHECK(e.confirm && p.step[0].kind == kStepChord);
  to_frame(b);
  CHECK(screen_has(b.dev, "APAGAR O PASSO 1") && screen_has(b.dev, "Cmaj7", 2) && screen_has(b.dev, "clique: apaga"));
  b.turn(1);
  CHECK(!e.confirm && p.step[0].kind == kStepChord && e.menu_item == 14);
  b.click_enc();
  b.click_enc();
  CHECK(!e.confirm && p.step[0].kind == kStepRest && e.overlay == kOvSeq && e.seq_msg == kSmCleared);
  b.click_enc();
  CHECK(!e.confirm && e.seq_msg == kSmEmpty);
  // SEQ > apagar padrão: com o SEQ tocando, confirma, para e esvazia; comprimento e ajustes ficam.
  q.length = 8;
  q.gate = 40;
  load_pattern(b, q);
  b.click_joy();
  CHECK(e.seq == kSqPlay);
  b.turn(1);  // apagar padrão
  b.click_enc();
  to_frame(b);
  CHECK(e.confirm && screen_has(b.dev, "APAGAR O PADRAO A") && screen_has(b.dev, "2 PASSOS", 2));
  b.click_enc();
  CHECK(e.seq == kSqStopped && !seq_has_chords(p) && p.length == 8 && p.gate == 40 && e.seq_msg == kSmCleared);
  b.click_enc();
  CHECK(!e.confirm && e.seq_msg == kSmEmpty);
  b.menu_close();
}

static void test_seq_trim() {
  printf("seq: SEQ > aparar corta as pausas do fim, tocando também (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  Pattern q;
  q.length = 8;
  q.step[0] = chord_step(0);
  q.step[2] = chord_step(3);
  q.step[3] = mark_step(kStepTie);  // a liga fica
  q.step[9] = chord_step(4);        // guardado depois do comprimento: não conta
  load_pattern(b, q);
  enter_seq(b);
  b.with_red([&] { b.turn(7); });  // cursor no 8
  b.click_joy();
  CHECK(e.seq == kSqPlay);
  seq_menu(b, 9);  // aparar
  CHECK(kMenuPages[kPageSeq].items[e.menu_item] == kMiSeqTrim);
  char v[16];
  Engine::menu_value(e, kMiSeqTrim, v, sizeof v);
  CHECK_STR(v, "8>4");
  b.click_enc();
  to_frame(b);
  CHECK(p.length == 4 && e.seq == kSqPlay && e.seq_play < 4 && e.seq_cursor == 4);  // o cursor no passo novo
  CHECK(e.overlay == kOvSeq && e.seq_msg == kSmTrimmed && screen_has(b.dev, "APARADO") &&
        screen_has(b.dev, "4 PASSOS", 2));
  // Sem pausas no fim, só avisa.
  b.click_enc();
  Engine::menu_value(e, kMiSeqTrim, v, sizeof v);
  CHECK(p.length == 4 && e.seq_msg == kSmTrimmed && e.ov_arg == -1 && strcmp(v, "4") == 0);
  // Um padrão só de pausas fica com 1 passo.
  b.menu_close();
  b.click_joy();
  load_pattern(b, Pattern{});
  seq_menu(b, 9);
  b.click_enc();
  CHECK(p.length == 1);
  b.menu_close();
}

static void test_seq_hold_clear() {
  printf("seq: SOM + clique é pausa ao soltar; segurado 0,5 s apaga o padrão (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  const Pattern& p = active_pat(e);
  Pattern q;
  q.length = 6;
  q.gate = 40;
  for (int i = 0; i < 6; i++) q.step[i] = chord_step(i);
  load_pattern(b, q);
  enter_seq(b);
  b.hold_joy(600);
  CHECK(e.seq == kSqStep);
  // Toque rápido: a pausa no cursor, que avança (ao soltar).
  b.with_fn(1, [&] { b.click_joy(); });
  CHECK(p.step[0].kind == kStepRest && e.seq_cursor == 1 && e.seq == kSqStep);
  // Segurando: nada gravado no aperto; o progresso a partir de 150 ms; em 0,5 s, apaga.
  int snd = e.sound[kLayerChord];
  b.hal.set_fn(1, true);
  b.run(Bench::kLate);
  b.hal.set_joy_sw(true);
  b.run(300);
  to_frame(b);
  CHECK(p.step[1].kind == kStepChord && e.seq_cursor == 1 && e.overlay == kOvSeq && e.seq_msg == kSmHoldClear);
  CHECK(screen_has(b.dev, "SEGURE: APAGA") && screen_has(b.dev, "PADRAO A", 2));
  b.run(250);
  CHECK(!seq_has_chords(p) && p.length == 6 && p.gate == 40 && e.seq == kSqStopped && e.seq_msg == kSmCleared);
  b.hal.set_joy_sw(false);
  b.run(6);
  b.hal.set_fn(1, false);
  b.run(6);
  CHECK(p.step[1].kind == kStepRest && e.seq == kSqStopped && e.sound[kLayerChord] == snd);  // o SOM não trocou o som
  // Tocando, para e apaga; vazio, só avisa.
  load_pattern(b, q);
  b.click_joy();
  CHECK(e.seq == kSqPlay);
  b.with_fn(1, [&] { b.hold_joy(600); });
  CHECK(e.seq == kSqStopped && !seq_has_chords(p) && !e.chord_on);
  b.with_fn(1, [&] { b.hold_joy(600); });
  CHECK(e.overlay == kOvSeq && e.seq_msg == kSmEmpty);
}

static void test_seq_midi() {
  printf("seq: MIDI clock no start e no stop do SEQ, notas no canal do acorde (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  Engine& en = b.dev.engine_for_test();
  Pattern p;
  for (int i = 0; i < kSeqSteps; i += 4) p.step[i] = chord_step(i / 4);
  load_pattern(b, p);
  enter_seq(b);
  en.set_clock_out(true);
  b.run(500);
  int mark = b.midi_n;
  b.click_joy();
  int st = b.find(kMidiStart, -1, mark);
  CHECK(st >= 0 && b.midi[st + 1] == kMidiClock && b.find(0x90, -1, mark) > st);
  uint32_t t0 = b.midi_t[st];
  // Dois compassos a 120 BPM: 192 pulsos depois do primeiro, sem escorregar.
  b.run((int)(t0 + 4000 - b.dev.now_ms()));
  int clocks = b.count(kMidiClock, -1, st);
  printf("  %d pulsos em 4 s desde o start\n", clocks);
  CHECK(clocks == 192);  // os pulsos 0 a 191; o 192 cai no ms seguinte
  CHECK(b.count(0x90, -1, mark) > 0 && b.count(0x91, -1, mark) == 0 && b.count(0x81, -1, mark) == 0);
  // Parar manda o stop; o clock segue livre no BPM.
  mark = b.midi_n;
  b.click_joy();
  CHECK(e.seq == kSqStopped && b.count(kMidiStop, -1, mark) == 1);
  mark = b.midi_n;
  b.run(1000);
  CHECK(b.count(kMidiClock, -1, mark) >= 47 && b.count(kMidiClock, -1, mark) <= 49);
  // Ligar o clock com o SEQ tocando: o start espera a próxima barra dele.
  en.set_clock_out(false);
  b.run(10);
  mark = b.midi_n;
  b.click_joy();
  t0 = b.midi_t[b.find(0x90, -1, mark)];
  b.run(500);
  mark = b.midi_n;
  en.set_clock_out(true);
  b.run(1);
  CHECK(b.find(kMidiStart, -1, mark) < 0 && b.count(kMidiClock, -1, mark) == 0);
  b.run((int)(t0 + 2010 - b.dev.now_ms()));
  st = b.find(kMidiStart, -1, mark);
  CHECK(st >= 0 && b.midi_t[st] == t0 + 2000);
  b.click_joy();
}

static void test_seq_with_loop() {
  printf("seq com o looper: na barra, um esperando o outro, e presos juntos (issue #8)\n");
  Pattern p;
  for (int i = 0; i < kSeqSteps; i += 4) p.step[i] = chord_step(i / 4);
  {
    // SEQ tocando, loop armado: começa a gravar na barra seguinte do SEQ (não na nota do SEQ).
    Bench b;
    b.audio = true;
    const EngineState& e = b.dev.engine();
    load_pattern(b, p);
    enter_seq(b);
    int mark = b.midi_n;
    b.click_joy();
    uint32_t t0 = b.midi_t[b.find(0x90, -1, mark)];
    b.run(300);
    enter_loop(b);
    b.click_joy();
    CHECK(e.loop == kLoopArmed && e.seq == kSqPlay);
    b.run(600);  // passa pelo passo 5, que toca um acorde
    CHECK(e.loop == kLoopArmed);
    while (e.loop == kLoopArmed && b.dev.now_ms() < t0 + 5000) b.run(1);
    uint32_t t_rec = b.dev.now_ms() - 1;
    printf("  loop armado: grava %u ms depois do passo 1\n", t_rec - t0);
    CHECK(e.loop == kLoopRec && t_rec - t0 >= 2000 && t_rec - t0 <= 2002);
    // Fecha em 1 compasso; dez voltas depois, cada volta do loop começa no passo 1.
    b.run((int)(t0 + 4300 - b.dev.now_ms()));
    b.click_joy();
    b.run(20000);
    CHECK(e.loop == kLoopPlay && e.loop_len == 96000 && e.seq == kSqPlay);
    uint32_t before = e.loop_pos;
    int guard = 0;
    while (e.loop_pos >= before && guard++ < 3000) {
      before = e.loop_pos;
      b.run(1);
    }
    CHECK(e.seq_play == 0);
    // Loop parado com o SEQ tocando: tocar espera a barra do SEQ ("espera").
    b.hold_joy(600);
    CHECK(e.loop == kLoopStopped && e.seq == kSqPlay);
    b.click_joy();
    char v[16];
    Engine::menu_value(e, kMiLoopTransport, v, sizeof v);
    CHECK(e.loop == kLoopStopped && e.loop_cue && strcmp(v, "espera") == 0);
    to_frame(b);
    CHECK(screen_has(b.dev, "ESPERA", 2));
    guard = 0;
    while (e.loop == kLoopStopped && guard++ < 2100) b.run(1);
    b.run(2);
    CHECK(e.loop == kLoopPlay && !e.loop_cue && e.seq_play == 0);
    // Parar o SEQ deixa o loop tocando.
    enter_seq(b);
    b.click_joy();
    CHECK(e.seq == kSqStopped && e.loop == kLoopPlay);
  }
  {
    // Loop tocando, SEQ começa: ESPERA até a barra seguinte do loop, e começa com ela. O MIDI clock
    // passa do loop ao SEQ e volta, sem stop nem start no meio.
    Bench b;
    b.audio = true;
    const EngineState& e = b.dev.engine();
    load_pattern(b, p);
    b.dev.engine_for_test().set_clock_out(true);
    b.run(1);
    enter_loop(b);
    loop_take(b, 0, 300, 2400);
    CHECK(e.loop == kLoopPlay && e.loop_len == 96000);
    enter_seq(b);
    b.run(1500);  // o aviso do modo some
    int mark = b.midi_n;
    uint32_t t_mark = b.dev.now_ms();
    b.click_joy();
    CHECK(e.seq == kSqWait);
    to_frame(b);
    CHECK(screen_has(b.dev, "ESPERA"));
    int guard = 0;
    while (e.seq == kSqWait && guard++ < 2100) b.run(1);
    printf("  SEQ na espera: começa com o loop em %u de %u quadros\n", e.loop_pos, e.loop_len);
    CHECK(e.seq == kSqPlay && e.seq_play == 0 && (e.loop_pos < 48 * 3 || e.loop_pos > e.loop_len - 48 * 3));
    b.run(3000);
    b.click_joy();
    b.run(1000);
    int clocks = b.count(kMidiClock, -1, mark), expect = (int)((b.dev.now_ms() - t_mark) * 48 / 1000);
    printf("  clock do loop ao SEQ e de volta: %d pulsos (esperado ~%d)\n", clocks, expect);
    CHECK(e.seq == kSqStopped && e.loop == kLoopPlay && b.count(kMidiStart, -1, mark) == 0 &&
          b.count(kMidiStop, -1, mark) == 0 && clocks >= expect - 2 && clocks <= expect + 2);
    // Clique na ESPERA desiste.
    b.run(500);
    b.click_joy();
    CHECK(e.seq == kSqWait);
    b.click_joy();
    CHECK(e.seq == kSqStopped);
  }
  {
    // Os dois parados, loop armado: o passo 1 do SEQ começa a gravação, mesmo sendo uma pausa.
    Bench b;
    b.audio = true;
    const EngineState& e = b.dev.engine();
    Pattern q;
    q.step[1] = chord_step(0);
    load_pattern(b, q);
    enter_loop(b);
    b.click_joy();
    CHECK(e.loop == kLoopArmed);
    enter_seq(b);
    b.click_joy();
    CHECK(e.seq == kSqPlay && e.seq_play == 0 && e.loop == kLoopRec);
  }
}

static void test_seq_store() {
  printf("seq: padrões na memória (bloco à parte), religar e bloco ruim (issue #8)\n");
  Bench b;
  const EngineState& e = b.dev.engine();
  auto reboot = [&] {
    b.dev.init(&b.hal, b.cfg);
    b.run(20);
    b.render_peak(1);
  };
  uint32_t preset_writes = b.hal.store_writes(kStorePresets), sound_writes = b.hal.store_writes(kStoreSounds);
  enter_seq(b);
  b.click_joy();
  b.press(0);
  b.release(0);
  b.press(4);
  b.joy(0, 1);
  b.release(4);
  b.joy(0, 0);
  b.with_fn(1, [&] { b.click_joy(); });
  b.press(5);
  b.release(5);
  b.click_joy();  // toca
  CHECK(e.seq == kSqPlay && b.hal.store_writes(kStoreSeq) > 0);
  uint32_t w = b.hal.store_writes(kStoreSeq);
  // Tocando não grava: a mudança espera o SEQ parar.
  b.hold_joy(600);  // tocando, segurar grava ao vivo
  b.run(300);
  b.with_fn(1, [&] { b.click_joy(); });
  b.run(500);
  CHECK(b.hal.store_writes(kStoreSeq) == w);
  b.click_joy();
  CHECK(b.hal.store_writes(kStoreSeq) == w + 1);
  CHECK(b.hal.store_writes(kStorePresets) == preset_writes && b.hal.store_writes(kStoreSounds) == sound_writes);
  CHECK(b.hal.store_len(kStoreSeq) == kSeqStoreSize);
  SeqBank saved = e.seq_bank;
  reboot();
  bool same = true;
  for (int i = 0; i < kSeqSteps; i++) {
    const Step &x = saved.pat[0].step[i], &y = active_pat(e).step[i];
    same = same && x.kind == y.kind && x.degree == y.degree && x.dir == y.dir && x.octave == y.octave && x.bass == y.bass;
  }
  char t[16];
  seq_step_text(e, 1, t, sizeof t);
  CHECK(same && strcmp(t, "G7") == 0 && e.seq == kSqStopped && e.seq_cursor == 0 && e.mode == kModeChord);
  CHECK(b.hal.store_writes(kStoreSeq) == w + 1);  // ligar não grava
  // Bloco corrompido, de versão nova ou cortado: os padrões vazios, sem gravar por cima.
  uint8_t good[kSeqStoreSize];
  memcpy(good, b.hal.store_data(kStoreSeq), kSeqStoreSize);
  b.hal.store_data(kStoreSeq)[40] ^= 0x5A;
  reboot();
  CHECK(!seq_has_chords(active_pat(e)) && b.hal.store_writes(kStoreSeq) == w + 1);
  memcpy(b.hal.store_data(kStoreSeq), good, kSeqStoreSize);
  b.hal.store_data(kStoreSeq)[4] = kSeqVersion + 1;
  reboot();
  CHECK(!seq_has_chords(active_pat(e)));
  memcpy(b.hal.store_data(kStoreSeq), good, kSeqStoreSize);
  b.hal.set_store_len(20, kStoreSeq);
  reboot();
  CHECK(!seq_has_chords(active_pat(e)));
  b.hal.set_store_len(kSeqStoreSize, kStoreSeq);
  reboot();
  CHECK(seq_has_chords(active_pat(e)));
  // Sem o bloco (um aparelho de antes do SEQ): vazio, e os outros blocos seguem lidos.
  b.hal.set_store_len(0, kStoreSeq);
  reboot();
  CHECK(!seq_has_chords(active_pat(e)) && e.seq_bank.active == 0 && active_pat(e).length == kSeqSteps);
}

static void test_seq_power_and_screen() {
  printf("seq: o repouso espera o SEQ parar; a tela dos passos (issue #8)\n");
  {
    Bench b;
    const EngineState& e = b.dev.engine();
    short_times(b);
    Pattern p;
    p.gate = 10;
    p.step[0] = chord_step(0);
    load_pattern(b, p);
    enter_seq(b);
    b.click_joy();
    b.run(70000);
    CHECK(e.seq == kSqPlay && b.dev.power_state() != kPowerSleep && (b.dev.power().blocks() & kBlockTransport));
    b.click_joy();
    b.run(61000);
    CHECK(b.dev.power_state() == kPowerSleep);
  }
  {
    // O passo a passo também segura o repouso.
    Bench b;
    short_times(b);
    enter_seq(b);
    b.click_joy();
    b.run(70000);
    CHECK(b.dev.engine().seq == kSqStep && b.dev.power_state() != kPowerSleep);
  }
  Bench b;
  const EngineState& e = b.dev.engine();
  enter_seq(b);
  b.run(1500);
  to_frame(b);
  CHECK(screen_has(b.dev, "PARADO") && screen_has(b.dev, "A 1/16") && screen_has(b.dev, "clique: passo a passo"));
  CHECK(screen_has(b.dev, "passo 1/16"));
  Pattern p;
  p.swing = 60;
  p.step[0] = chord_step(0);
  p.step[1] = mark_step(kStepTie);
  p.step[4] = chord_step(5, kDirUp);
  load_pattern(b, p);
  b.with_red([&] { b.turn(4); });
  b.run(1500);
  to_frame(b);
  const Device& d = b.dev;
  // Acorde: célula cheia; liga: traço de 8 px; pausa: ponto; cursor embaixo do passo 5.
  CHECK(lit(d, 1, 24) && lit(d, 6, 30) && lit(d, 8, 27) && lit(d, 15, 27) && !lit(d, 9, 24));
  CHECK(lit(d, 19, 27) && !lit(d, 17, 27) && !lit(d, 17, 24));
  CHECK(lit(d, 33, 33) && !lit(d, 1, 33) && !lit(d, 1, 21));
  CHECK(screen_has(d, "Am7") && screen_has(d, "A 1/16 sw") && screen_has(d, "passo 5/16"));
  // Tocando: a marca em cima do passo que toca e o acorde que soa.
  b.click_joy();
  b.run(10);
  to_frame(b);
  CHECK(e.seq_play == 0 && screen_has(d, "TOCANDO") && lit(d, 1, 21) && !lit(d, 9, 21) && screen_has(d, "C"));
  // Comprimento 4: só 4 células.
  b.click_joy();
  p.length = 4;
  load_pattern(b, p);
  b.run(1500);
  to_frame(b);
  CHECK(lit(d, 19, 27) && !lit(d, 35, 27) && !lit(d, 43, 27));
  // Cabe: o estado mais largo ao lado do padrão; o nome mais largo de passo (1x na tela, 2x no apagar).
  bool fits = true;
  for (int s = 0; s <= kSqRec; s++) fits = fits && Display::text_width(seq_state_name(s)) + 6 + Display::text_width("D 1/16 sw") <= 128;
  EngineState probe;
  Pattern& pp = probe.seq_bank.pat[0];
  int widest = 0;
  char t[24], wt[24] = "";
  for (int key = 0; key < 12; key++)
    for (int sc = 0; sc < kNumScales; sc++)
      for (int deg = 0; deg < 7; deg++)
        for (int dir = 0; dir < kDirCount; dir++)
          for (int map = 0; map < kNumJoyMaps; map++)
            for (int bass = -1; bass < 7; bass++) {
              probe.key = (int8_t)key;
              probe.scale = (int8_t)sc;
              pp.step[0] = chord_step(deg, dir);
              pp.step[0].map = (uint8_t)map;
              pp.step[0].bass = (int8_t)bass;
              seq_step_text(probe, 0, t, sizeof t);
              int w = Display::text_width(t);
              if (w > widest) {
                widest = w;
                memcpy(wt, t, sizeof t);
              }
            }
  printf("  passo mais largo: \"%s\", %d px\n", wt, widest);
  // No apagar, o nome em 2x se couber na caixa (116 px), senão em 1x.
  CHECK(fits && widest <= 116 && Display::text_width("16 PASSOS", 2) <= 116);
  // No menu, SEQ > passo com o nome mais largo: sem o baixo do slash, cabe na linha.
  pp.step[0] = chord_step(0);
  probe.seq_cursor = 15;
  probe.seq_bank.pat[0].step[15] = pp.step[0];
  probe.key = 3;
  probe.scale = 0;
  for (int deg = 0; deg < 7; deg++)
    for (int dir = 0; dir < kDirCount; dir++)
      for (int map = 0; map < kNumJoyMaps; map++)
        for (int bass = -1; bass < 7; bass++)
          for (int sc = 0; sc < kNumScales; sc++) {
            Step& st = probe.seq_bank.pat[0].step[15];
            st = chord_step(deg, dir);
            st.map = (uint8_t)map;
            st.bass = (int8_t)bass;
            probe.scale = (int8_t)sc;
            Engine::menu_value(probe, kMiSeqCursor, t, sizeof t);
            fits = fits && 2 + Display::text_width(menu_item_name(kMiSeqCursor)) + 6 + Display::text_width(t) <= 126;
          }
  CHECK(fits);
}

static void test_seq_hints_and_modes() {
  printf("seq: legendas no simulador e os outros modos com o SEQ (issue #8)\n");
  const char* click = control_hint(kHintJoyClick, kModeSeq);
  CHECK(strstr(click, "toca e para") && strstr(click, "segurar 0,5 s: tocando, grava ao vivo") &&
        strstr(click, "HOLD + clique: liga") && strstr(click, "SOM + clique: pausa") &&
        strstr(click, "apaga o padrão") && strstr(click, "segurar ← →: o cursor"));
  CHECK(strstr(control_hint(kHintModo, kModeSeq), "passo do SEQ"));
  CHECK(!strstr(control_hint(kHintJoyClick, kModeChord), "SEQ"));
  Bench b;
  const EngineState& e = b.dev.engine();
  // ACORDE com o SEQ parado: o clique é STOP; HOLD + clique não grava passo.
  b.press(0);
  b.release(0);
  b.click_joy();
  CHECK(e.overlay == kOvStop && e.seq == kSqStopped);
  b.with_fn(0, [&] { b.click_joy(); });
  CHECK(!seq_has_chords(active_pat(e)) && active_pat(e).step[0].kind == kStepRest);
  // Sair do SEQ no passo a passo volta ao parado; tocando, ele segue nos outros modos.
  enter_seq(b);
  b.click_joy();
  CHECK(e.seq == kSqStep);
  b.with_red([&] { b.press(0); b.release(0); });
  CHECK(e.mode == kModeChord && e.seq == kSqStopped);
  Pattern p;
  p.gate = 100;
  for (auto& st : p.step) st = chord_step(0);
  load_pattern(b, p);
  enter_seq(b);
  b.click_joy();
  b.with_red([&] { b.press(0); b.release(0); });
  CHECK(e.mode == kModeChord && e.seq == kSqPlay);
  // A tecla manda por cima: segurada, o SEQ não redispara; solta, ele volta no passo seguinte.
  b.run(30);
  b.press(3);
  int mark = b.midi_n;
  b.run(400);
  CHECK(b.count(0x90, -1, mark) == 0 && strcmp(e.chord_name, "F") == 0);
  b.release(3);
  b.run(130);
  CHECK(b.count(0x90, -1, mark) > 0 && strcmp(e.chord_name, "C") == 0);
  // O clique no ACORDE é STOP do acorde; o SEQ segue.
  b.click_joy();
  CHECK(e.seq == kSqPlay);
  b.run(130);
  CHECK(e.chord_on);
  // Atalhos do SEQ fora dele: MODO + girar é o parâmetro do modo, não o cursor.
  int bpm = e.bpm;
  b.with_red([&] { b.turn(1); });
  CHECK(e.seq_cursor == 0 && e.bpm == bpm);
  enter_seq(b);
  b.click_joy();
  CHECK(e.seq == kSqStopped);
}

// SEQ tocando com o pior caso do looper: o mesmo da medida do looper (8 + 8 vozes FM, todos os efeitos,
// 4 trilhas tocando e uma somando), com a camada do acorde trocando as 8 notas a cada 1/16 a 300 BPM
// (50 ms), o SEQ mais rápido.
static void test_seq_render_cost() {
  printf("custo do áudio: SEQ tocando + pior caso do looper\n");
  Sound s = kFactory[1];
  s.v[kSpWave2] = kWaveFm;
  s.v[kSpLevel2] = 50;
  s.v[kSpChorus] = 50;
  s.v[kSpLfoDepth] = 30;
  s.v[kSpSustain] = 100;
  s = all_fx(s);
  CHECK(g_syn.loop_alloc(8));
  syn_prep(s, kLayerChord);
  g_syn.post_sound(kLayerNote, s);
  for (int l = 0; l < kNumLayers; l++)
    for (int v = 0; v < kVoicesPerLayer; v++) syn_on(l, 48 + 3 * v + l);
  g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpRec, 1});
  syn_run(2001);
  for (int t = 1; t < kLoopTracks; t++) {
    g_syn.post(SynthCmd{kCmdLoop, (uint8_t)t, kLoopOpDub, 0});
    syn_run(2000);
    g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpPunchOut, 0});
  }
  g_syn.post(SynthCmd{kCmdLoop, 0, kLoopOpDub, 0});
  syn_run(1);
  const Looper& lp = g_syn.looper();
  CHECK(lp.state() == kLoopDub && lp.content() == 15);
  float L[48], R[48];
  double best = 1e9;
  int base = 48;
  for (int rep = 0; rep < 5; rep++) {
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < 2000; i++) {
      if (i % 50 == 0) {  // um passo: solta o acorde e toca o seguinte
        for (int v = 0; v < kVoicesPerLayer; v++) syn_off(kLayerChord, base + 3 * v);
        base = base == 48 ? 50 : 48;
        for (int v = 0; v < kVoicesPerLayer; v++) syn_on(kLayerChord, base + 3 * v);
      }
      g_syn.render(L, R, 48);
    }
    double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / 2000;
    best = us < best ? us : best;
  }
  printf("  SEQ a 1/16 em 300 BPM + todos os efeitos e o looper: %.2f us por bloco de 1 ms (%.1f%% de um núcleo deste computador)\n",
         best, best / 10.0);
  CHECK(lp.state() == kLoopDub && g_syn.active_voices(kLayerChord) == 8 && g_syn.active_voices(kLayerNote) == 8);
  CHECK(best < 100.0);
  g_syn.init();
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
  test_joy_maps_theory();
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
  test_joy_maps();
  test_function_shift();
  test_v2_order();
  test_v2_taps();
  test_v2_encoder_and_favorites();
  test_v2_menu();
  test_14_keys();
  test_waveforms();
  test_envelope();
  test_glide();
  test_lfo();
  test_stereo();
  test_sound_editor();
  test_user_slots();
  test_factory_presets();
  test_delay();
  test_delay_in_synth();
  test_drive();
  test_tape();
  test_flanger();
  test_fx_bypass_and_silence();
  test_fx_menu();
  test_store_v1();
  test_presets();
  test_preset_store();
  test_joy_map_presets();
  test_power_idle();
  test_power_blocks();
  test_battery_levels();
  test_critical_shutdown();
  test_critical_message();
  test_system_menu();
  test_voice_budget();
  test_render_cost();
  test_display();
  test_loop_bars();
  test_loop_take();
  test_loop_overdub_undo();
  test_loop_mixer();
  test_loop_transport();
  test_loop_menu();
  test_loop_tempo_clock();
  test_loop_power_and_screen();
  test_loop_no_memory();
  test_loop_hints();
  test_loop_render_cost();
  test_seq_codec();
  test_seq_step_entry();
  test_seq_auto_length();
  test_seq_joy_cursor();
  test_seq_trim();
  test_seq_hold_clear();
  test_seq_timing();
  test_seq_length();
  test_seq_transport();
  test_seq_live_rec();
  test_seq_menu_edit();
  test_seq_midi();
  test_seq_with_loop();
  test_seq_store();
  test_seq_power_and_screen();
  test_seq_hints_and_modes();
  test_seq_render_cost();
  printf("%d verificações, %d falhas\n", g_checks, g_fail);
  return g_fail ? 1 : 0;
}
