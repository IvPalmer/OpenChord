// Lógica do instrumento: modos, hold, tom, escala, tempo, sons e o que vai para a síntese e para o
// MIDI. Recebe eventos da entrada; não sabe nada de pinos nem de áudio.
//
// Controles, mapa v2 (issue #8):
//   7 teclas            graus 1–7 (acorde ou nota, conforme o modo); duas teclas nos modos de
//                       acorde: a de baixo dá o baixo, a de cima o acorde (slash)
//   joystick            só expressão: o acorde, pelo modo do joystick (JoyMap, theory.h: PADRAO,
//                       EMPRESTIMO, TENSOES; no EXPRESSAO, bend, vibrato e filtro no acorde); no
//                       modo nota, bend (←→) e vibrato (↑)
//   clique do joystick  STOP. Com uma tecla de acorde apertada: trava nela o que o modo do joystick
//                       produz (no centro, destrava). Com o vermelho apertado: tap tempo. No LOOP e no
//                       SEQ: o transporte (o clique vale ao soltar; segurar 0,5 s para); no SEQ
//                       gravando, HOLD + clique grava uma liga e SOM + clique uma pausa
//   encoder             sempre, com ou sem tecla e em qualquer modo: girar = tom; apertar e girar
//                       = escala; clique = menu; segurar parado 0,5 s = volta um nível
// Os botões têm nome de função, porque as cores vão ser configuráveis: HOLD (fn 0, hoje cinza),
// SOM (fn 1, amarelo) e MODO (fn 2, vermelho).
//   tecla e depois botão  ajusta a tecla segurada (com duas, a de cima): HOLD oitava −1, MODO
//                       oitava +1, SOM próxima inversão. Segurar o HOLD 0,5 s: liga/desliga o
//                       HOLD, sem mexer na oitava
//   botão e depois tecla  a tecla escolhe: HOLD + 1–4 preset, SOM + 1–7 favorito, MODO + 1–7
//                       modo (ACORDE, NOTA, STRUM, ARP, REPEAT, SEQ, LOOP)
//   botão + girar       HOLD volume, SOM brilho, MODO parâmetro do modo
//   toque sozinho       HOLD liga/desliga o HOLD, SOM próximo som, MODO próximo modo
// O editor de som fica na página SOM do menu: cada parâmetro de sound.h (os efeitos do som também),
// ouvido na hora, e gravar num dos 8 slots do usuário (por cima de um ocupado, pede confirmação). A
// página EFEITOS tem o que vale para os dois sons: ligar e desligar tudo, o delay (divisão no BPM,
// retorno, cor) e o reverb. A JOYSTICK escolhe o modo do joystick. A página PRESET grava e carrega
// P1–P4 (preset.h; gravar por cima pede confirmação), e a SISTEMA tem os tempos de escurecer e dormir,
// a bateria e a USB (power.h). A LOOP tem o transporte, a trilha, o mixer e apagar (looper.h). A MODO
// abre a subpágina SEQ (seq.h): transporte, cursor, pausa, liga, trava do passo, comprimento, divisão,
// swing, gate, padrão e apagar.
// Os toques disparam ao soltar; giro, combinação ou pressão longa (0,5 s) consomem o toque. Tecla
// e botão a até 30 ms um do outro valem como tocar: a tecla soa na hora e o atalho não vale.
//
// Os modos STRUM, ARP e REPEAT tocam o acorde como o ACORDE (slash, inversão, trava, condução);
// só muda como as notas dele saem.
#pragma once
#include <stdint.h>

#include "config.h"
#include "input.h"
#include "midi.h"
#include "power.h"
#include "preset.h"
#include "seq.h"
#include "synth.h"
#include "theory.h"

namespace openchord {

// Na ordem do vermelho e de vermelho + tecla 1–7. Um modo que ainda não existe mostraria "em breve"
// e o modo não mudaria (mode_ready); hoje todos existem. O SEQ e o LOOP tocam acordes no último estilo
// de acorde, e o clique do joystick é o transporte deles; sem memória para o looper, o LOOP não entra.
enum Mode : uint8_t {
  kModeChord, kModeNote, kModeStrum, kModeArp, kModeRepeat, kModeSeq, kModeLoop, kNumModes
};
const char* mode_name(int m);  // "ACORDE", "NOTA", "STRUM", "ARP", "REPEAT", "SEQ", "LOOP"
bool mode_ready(int m);

enum Overlay : uint8_t {
  kOvNone, kOvVolume, kOvBright, kOvSound, kOvScale, kOvKey, kOvOctave, kOvChordOctave,
  kOvMode, kOvHold, kOvStop, kOvJack, kOvInversion, kOvKeyOctave, kOvLock, kOvLocksCleared,
  kOvBpm, kOvTap, kOvModeParam, kOvSoon, kOvFav, kOvHoldPress, kOvSaved,
  kOvPreset, kOvPresetEmpty, kOvPresetSaved, kOvBattery, kOvResumed, kOvLoop, kOvSeq,
};

// Avisos do looper (kOvLoop): qual, em EngineState::loop_msg.
enum LoopMsg : uint8_t {
  kLmState,        // o estado novo (clique com o menu aberto)
  kLmTrack,        // trilha escolhida (MODO + girar)
  kLmRecTrack,     // gravando: a trilha não muda
  kLmLimit,        // a primeira gravação fechou no fim da memória
  kLmTempoLocked,  // com loop, o BPM não muda
  kLmNoMemory,     // sem PSRAM: o looper está desligado
  kLmUndo,         // desfeito (ov_arg: a trilha; -1: o loop inteiro)
  kLmNothing,      // nada a desfazer
  kLmCleared,      // apagado (ov_arg: a trilha; -1: o loop inteiro)
  kLmEmptyTrack,   // apagar uma trilha vazia
  kLmHoldStop,     // segurando o clique: o progresso até parar
};
const char* loop_state_name(int st);  // "VAZIO", "ESPERA", "GRAVANDO", "TOCANDO", "SOMANDO", "PARADO"

// Sequenciador (seq.h). PASSO: gravando passo a passo, parado. ESPERA: esperando a barra do loop para
// começar. GRAVANDO: tocando e gravando ao vivo.
enum SeqState : uint8_t { kSqStopped, kSqStep, kSqWait, kSqPlay, kSqRec };
const char* seq_state_name(int st);  // "PARADO", "PASSO", "ESPERA", "TOCANDO", "GRAVANDO"
// Avisos do SEQ (kOvSeq): qual, em EngineState::seq_msg.
enum SeqMsg : uint8_t {
  kSmState,    // o estado novo (clique com o menu aberto)
  kSmCursor,   // o cursor (MODO + girar; ov_arg: o passo)
  kSmHold,     // segurando o clique: o progresso
  kSmHoldClear,  // segurando SOM + clique: o progresso do apagar o padrão
  kSmRecOnly,  // liga e pausa só gravando
  kSmCleared,  // apagado (ov_arg: o passo; -1: o padrão)
  kSmEmpty,    // apagar o que já está vazio (idem)
  kSmCopied,   // copiado (ov_arg: o passo de destino)
  kSmTrimmed,  // aparado (ov_arg: o comprimento novo; -1: sem pausas no fim)
  kSmMove,     // ← ou → segurado no passo a passo: o progresso (ov_arg: o passo de destino; -1: + pausa)
};

// Legendas do clique do joystick e do MODO no modo m, para o simulador (o painel mostra ao passar o
// mouse).
enum HintControl : uint8_t { kHintJoyClick, kHintModo, kNumHints };
const char* control_hint(int control, int m);

// O que ainda não existe e mostra "em breve" (kOvSoon): um modo (hoje, nenhum).
enum Soon : uint8_t { kSoonMode };

// Sons favoritos: SOM + tecla 1–7 põe o favorito na camada do modo. Apontam para sons de fábrica ou
// do usuário (ids de sound.h) e ficam gravados junto com os slots.
constexpr int kNumFavs = kStoreFavs;

// Tempo (issue #8).
constexpr int kBpmMin = 40, kBpmMax = 300;
constexpr int kPpq = 96;  // pulsos por semínima do relógio interno; o MIDI clock sai a 24
enum ArpPattern : uint8_t { kArpUp, kArpDown, kArpUpDown, kArpRandom, kArpChord, kNumArpPatterns };
const char* arp_pattern_name(int p);  // "sobe", "desce", "vaivem", "aleatorio", "+acorde"
// Divisões do arpejo e do repeat, da mais lenta à mais rápida.
struct Division {
  const char* name;  // "1/4", "1/8t"...
  uint8_t pulses;    // em kPpq por semínima
};
constexpr int kNumDivisions = 6;
extern const Division kDivisions[kNumDivisions];
constexpr int kStrumMsMin = 5, kStrumMsMax = 250;

// Baixo do acorde: nenhum, a fundamental, ou a nota de baixo da inversão (C/E).
enum BassMode : uint8_t { kBassOff, kBassRoot, kBassInversion, kBassCount };

// Menu do encoder: clique abre e entra; girar navega ou muda; segurar 0,5 s volta um nível. Todo
// atalho tem um item aqui. As páginas seguem a ordem do mapa v2 (TOCAR, ACORDE, MODO, LOOP, TEMPO,
// SOM, EFEITOS, JOYSTICK, PRESET, SISTEMA); só existem as que já têm itens (a LOOP, com o looper).
// A página SOM tem subpáginas (OSC, ENVELOPE, FILTRO, LFO, VOZ, EFEITOS do som, FAVORITOS), e a MODO
// tem a SEQ: um item com ">" entra nela, e segurar 0,5 s volta para a de cima. Elas não aparecem na
// lista da raiz.
enum MenuItemId : uint8_t {
  kMiKey, kMiScale, kMiMode, kMiHold, kMiVolume, kMiChordOct, kMiNoteOct,       // TOCAR
  kMiLead, kMiBass, kMiTwoKeys, kMiEditKey, kMiKeyOct, kMiKeyInv, kMiKeyLock,
  kMiClearLocks,                                                                // ACORDE
  kMiStrumMs, kMiStrumDir, kMiArpPattern, kMiArpDiv, kMiRepDiv, kMiRepGate,     // MODO
  kMiLoopTransport, kMiLoopStop, kMiLoopTrack, kMiLoopLevel, kMiLoopMute, kMiLoopPan,
  kMiLoopMaster, kMiLoopBars, kMiLoopUndo, kMiLoopClear, kMiLoopClearAll,       // LOOP
  kMiBpm, kMiTap, kMiClockOut,                                                  // TEMPO
  kMiSoundChord, kMiSoundNote, kMiBrightChord, kMiBrightNote, kMiFav1,          // SOM, e os
  kMiFavLast = kMiFav1 + kNumFavs - 1,                                          // 7 favoritos
  kMiEditLayer,  // qual camada o editor ajusta
  kMiSave,       // gravar o som da camada num slot do usuário
  kMiFxOn, kMiDlyDiv, kMiDlyFb, kMiDlyTone, kMiReverb,                         // EFEITOS
  kMiJoyMap,                                                                    // JOYSTICK
  kMiPresetLoad, kMiPresetSave,                                                 // PRESET
  kMiDimTime, kMiSleepTime, kMiBattery, kMiUsb,                                 // SISTEMA
  kMiSeqTransport, kMiSeqStop, kMiSeqStepRec, kMiSeqCursor, kMiSeqLock, kMiSeqRest, kMiSeqTie,
  kMiSeqCopy, kMiSeqLength, kMiSeqTrim, kMiSeqDiv, kMiSeqSwing, kMiSeqGate, kMiSeqPattern, kMiSeqClear,
  kMiSeqClearAll,                                                               // SEQ (da MODO)
  kMiSubOsc, kMiSubEnv, kMiSubFilter, kMiSubLfo, kMiSubVoice, kMiSubFx,
  kMiSubFavs, kMiSubSeq,                                                        // subpáginas
  kMiParam1,     // um item por parâmetro do som, na ordem de SoundParam
  kMiParamLast = kMiParam1 + kNumSoundParams - 1,
};
constexpr uint8_t kNoParent = 0xFF;
struct MenuPage {
  const char* name;
  uint8_t n;
  uint8_t items[16];
  uint8_t parent;  // página de onde se entra (kNoParent nas da raiz)
};
constexpr int kNumRootPages = 10;  // TOCAR, ACORDE, MODO, LOOP, TEMPO, SOM, EFEITOS, JOYSTICK, PRESET, SISTEMA
constexpr int kPageMode = 2;
constexpr int kPageLoop = 3;
constexpr int kPageTempo = 4;
constexpr int kPageSound = 5;
constexpr int kPageFx = 6;
constexpr int kPageJoy = 7;
constexpr int kPagePreset = 8;
constexpr int kPageSystem = 9;
constexpr int kPageSeq = 17;
constexpr int kNumMenuPages = 18;  // as da raiz, as 7 subpáginas da SOM e a SEQ da MODO
extern const MenuPage kMenuPages[kNumMenuPages];
const char* menu_item_name(int id);
bool menu_item_is_action(int id);
int menu_submenu(int id);  // página que o item abre, ou -1

constexpr int kMaxChordNotes = kMaxChordTones + 1;  // + baixo

struct EngineState {
  Mode mode = kModeChord;
  Mode style = kModeChord;  // como o acorde sai: o último modo de acorde (no NOTA, o acorde em
                            // hold continua no estilo de antes, e as notas tocam por cima)
  bool hold = false;
  int8_t key = 0;           // 0..11, 0 = dó
  int8_t scale = 0;         // índice em kScales
  int8_t note_octave = 0;   // -2..+2
  int8_t chord_octave = 0;  // -2..+2
  uint8_t volume = 80;      // 0..100
  uint8_t bright[kNumLayers] = {60, 60};
  uint8_t sound[kNumLayers] = {0, 5};  // ids de sound.h: NUVEM no acorde, RAIO nas notas
  // NUVEM, VIDRO, GOTA, TUBO, SINO, RAIO, GRAVE: pad, teclado, pluck, órgão, sino, lead e baixo.
  uint8_t fav[kNumFavs] = {0, 1, 2, 3, 4, 5, 6};
  JoyDir joy = kDirCenter;
  uint8_t joy_map = kMapDefault;  // modo do joystick (JoyMap), da página JOYSTICK

  // Sons (issue #8). edit é o som de cada camada como está agora: o editor mexe nele e a síntese
  // ouve na hora; edited diz se mudou desde que foi escolhido. user são os 8 slots (nome vazio:
  // livre).
  Sound edit[kNumLayers] = {};
  bool edited[kNumLayers] = {};
  uint8_t edit_layer = kLayerChord;  // camada das subpáginas do editor
  Sound user[kNumUserSlots] = {};
  uint8_t save_slot = 0;             // slot do item "gravar em" (0..7)
  bool confirm = false;              // gravar por cima ou apagar: esperando o segundo clique

  // Acorde.
  bool chord_on = false;       // há acorde soando (segurado ou em hold)
  bool chord_latched = false;  // soando só por causa do hold
  int8_t chord_key = -1;       // tecla que segura o acorde (-1 = nenhuma)
  int8_t chord_src = -1;       // tecla de onde veio o acorde que soa (continua no hold)
  JoyDir chord_dir = kDirCenter;
  uint8_t chord_map = kMapDefault;  // modo do joystick em que chord_dir vale (o da trava, se travado)
  bool chord_locked = false;   // o tipo veio da trava da tecla
  int8_t chord_pos = 0;        // posição das vozes (ver voice_position)
  int8_t slash_key = -1;       // tecla que dá o baixo, com duas teclas
  Chord chord{};
  uint8_t chord_notes[kMaxChordNotes] = {};
  uint8_t chord_n = 0;
  char chord_name[20] = "";
  char chord_roman[12] = "";  // "subV/vii" no EMPRESTIMO

  // Expressão do acorde (issue #8).
  bool lead = false;              // condução de vozes
  uint8_t bass = kBassRoot;       // BassMode
  bool two_key_slash = true;      // duas teclas: slash (false: a última manda, sem baixo)
  int8_t key_inv[kMaxKeys] = {};  // inversão por tecla (0 = fundamental, ou a condução decide)
  int8_t key_oct[kMaxKeys] = {};  // oitava por tecla, -2..+2
  JoyDir key_lock[kMaxKeys] = {}; // tipo travado por tecla (centro = sem trava)
  uint8_t key_lock_map[kMaxKeys] = {};  // modo do joystick de cada trava: ela toca o mesmo acorde
                                        // em qualquer modo ativo
  int8_t edit_key = 0;            // tecla do último ajuste de inversão, oitava ou trava (tela e
                                  // menu ACORDE, onde o item "tecla" a escolhe)

  // Tempo e modos (issue #8).
  uint16_t bpm = 120;
  bool clock_out = false;            // MIDI clock, 24 por semínima, com start e stop
  uint8_t strum_ms = 40;             // intervalo entre as notas do strum
  bool strum_down = false;           // baixo primeiro, depois de cima para baixo
  uint8_t arp_pattern = kArpUp;      // ArpPattern
  uint8_t arp_div = 3;               // índice em kDivisions: 1/16
  uint8_t rep_div = 1;               // 1/8
  uint8_t rep_gate = 50;             // duração do pulso do repeat, % da divisão

  // Efeitos, o que vale para os dois sons (página EFEITOS). Os de cada som ficam no som (sound.h).
  bool fx_on = true;                      // false: tudo desligado, o som seco
  uint8_t dly_div = kDelayDivDefault;     // índice em kDelayDivs: 1/8 pontuada
  uint8_t dly_fb = 40;                    // retorno do delay, 0..90%
  uint8_t dly_tone = 60;                  // cor dos ecos, 0..100% (escuro a claro)
  uint8_t reverb = 25;                    // mistura do reverb, 0..100%

  // Looper (looper.h). loop é o estado do transporte (LoopState; a ESPERA só existe aqui); o resto
  // vem do áudio a cada tique. Nada disso vai para os presets nem para a flash.
  bool loop_ok = false;             // há memória para o looper
  uint8_t loop = kLoopEmpty;        // LoopState
  uint8_t loop_track = 0;           // trilha escolhida (MODO + girar, LOOP > trilha), 0..3
  uint8_t loop_rec = 0;             // trilha gravando (GRAVANDO, SOMANDO)
  uint8_t loop_content = 0;         // bit por trilha com conteúdo
  bool loop_undo = false;           // há o que desfazer
  uint32_t loop_len = 0;            // quadros do loop (na primeira gravação, onde fecha; 0 aberta)
  uint32_t loop_pos = 0;            // quadro da volta (na primeira gravação aberta, quadros gravados)
  uint8_t loop_bars = 0;            // LOOP > compassos: 0 livre, 1..8
  uint8_t loop_level[kLoopTracks] = {100, 100, 100, 100};
  bool loop_mute[kLoopTracks] = {};
  int8_t loop_pan[kLoopTracks] = {};  // -50..50
  uint8_t loop_master = 100;
  uint8_t loop_msg = kLmState;      // kOvLoop: qual aviso
  bool loop_cue = false;            // tocar do PARADO com o SEQ andando: começa na barra do SEQ

  // Sequenciador (seq.h). Os padrões vão para a flash num bloco próprio; o estado, não.
  SeqBank seq_bank = {};
  uint8_t seq = kSqStopped;  // SeqState
  uint8_t seq_cursor = 0;    // passo do cursor (MODO + girar, SEQ > passo): no comprimento ou no passo novo
  int8_t seq_play = -1;      // passo que toca (-1: parado)
  uint8_t seq_msg = kSmState;  // kOvSeq: qual aviso

  // Presets P1–P4 (preset.h). preset_sel: o do item da página PRESET.
  Preset preset[kNumPresets] = {};
  uint8_t preset_sel = 0;

  // Energia (power.h). Os tempos são da página SISTEMA e ficam no bloco dos presets; o resto a Device
  // mede e decide a cada tique (set_power), para a tela e o menu.
  uint8_t dim_time = kDimTimeDefault;      // índice em kDimTimes
  uint8_t sleep_time = kSleepTimeDefault;  // índice em kSleepTimes
  uint8_t power = kPowerAwake;             // PowerState
  uint8_t battery = kBatteryOk;            // BatteryLevel
  uint16_t battery_mv = 0;
  uint8_t battery_pct = 0;
  bool usb = false;
  bool blink = true;                       // fase do pisca do ícone com a bateria baixa

  // Notas.
  bool note_down[kMaxKeys] = {};
  uint8_t note_of_key[kMaxKeys] = {};
  int16_t last_note = -1;
  int16_t bend = 0;        // -8192..8191, no NOTA (notas) ou no EXPRESSAO (acorde)
  uint8_t vibrato = 0;     // 0..100, idem
  uint8_t darken = 0;      // 0..100: o filtro fechando no EXPRESSAO (joystick para baixo)

  // Menu do encoder.
  uint8_t menu_level = 0;  // 0 fechado, 1 páginas, 2 itens, 3 mudando o valor do item
  uint8_t menu_page = 0, menu_item = 0;
  uint32_t menu_until = 0;  // fecha sozinho sem uso

  // Tela.
  Overlay overlay = kOvNone;
  uint32_t overlay_until = 0;
  uint8_t soon = kSoonMode;  // kOvSoon: o que ainda não existe
  int8_t ov_arg = 0;         // kOvSoon, kOvFav, kOvPreset...: o modo, o preset ou o favorito (base 0)
  uint8_t hold_press = 0;    // kOvHoldPress: quanto do 0,5 s do cinza já passou, 0..100
  bool jack = false;
};

// Sons por id: os de fábrica e os slots ocupados do usuário.
bool sound_valid(const EngineState& e, int id);
const Sound& sound_of(const EngineState& e, int id);  // id inválido: o primeiro de fábrica
const char* sound_name(const EngineState& e, int id);
// O próximo som d passos adiante: os de fábrica e depois os slots ocupados, em ciclo.
int next_sound(const EngineState& e, int id, int d);
// Nome do som da camada, com "*" se foi mexido no editor.
void sound_label(const EngineState& e, int layer, char* out, int max);
// Valor do item "gravar em": "U3 vazio" ou o nome do que está no slot.
void slot_text(const EngineState& e, int slot, char* out, int max);
// Valor dos itens da página PRESET: "P2 vazio" ou "P2 " + o som da camada do modo do preset.
void preset_text(const EngineState& e, int p, char* out, int max);
// O passo i do padrão escolhido: o nome do acorde ("Am7", "F/A"), "liga" ou "pausa".
void seq_step_text(const EngineState& e, int i, char* out, int max);

class Engine {
 public:
  void init(const Config& cfg, Synth* synth, MidiOut* midi);
  void handle(const Event& ev, uint32_t now_ms);
  void tick(const InputState& in, uint32_t now_ms);
  void set_jack(bool inserted);  // estado inicial, sem aviso na tela
  // Ajustes do acorde (menu ACORDE).
  void set_lead(bool on) { s_.lead = on; }
  void set_bass(int mode) { s_.bass = (uint8_t)(mode < 0 || mode >= kBassCount ? kBassRoot : mode); revoice(); }
  void set_two_key_slash(bool on) { s_.two_key_slash = on; }
  void clear_locks();
  // Modo do joystick (página JOYSTICK). O acorde que soa não muda; o próximo movimento usa o novo.
  void set_joy_map(int m);
  // Tempo e modos (menus TEMPO e MODO).
  void set_mode(int m);
  void set_bpm(int bpm);
  void set_clock_out(bool on);
  void set_strum(int ms, bool down);
  void set_arp(int pattern, int div);
  void set_repeat(int div, int gate);
  // Efeitos gerais (página EFEITOS): p é um FxParam de synth.h.
  void set_fx(int p, int v);
  static void menu_value(const EngineState& e, int id, char* out, int max);  // "" nas ações
  // Sons e slots do usuário (menu SOM). set_param recebe o valor na unidade de kParams.
  void set_sound(int layer, int id);
  void set_param(int layer, int p, int v);
  void save_user(int slot);
  // Memória: o banco do usuário (slots e favoritos) no formato de sound.h. store_dirty avisa que
  // mudou; a Device grava pela HAL fora do nível 3 do menu e chama store_saved.
  int save_store(uint8_t* out, int max);
  void load_store(const uint8_t* in, int n);
  bool store_dirty() const { return store_dirty_; }
  void store_saved() { store_dirty_ = false; }
  // Presets P1–P4: HOLD + 1–4 e a página PRESET. Um vazio só avisa, e nada muda.
  void load_preset(int p);
  void save_preset(int p);
  // O bloco dos presets (preset.h), com a sessão salva e os tempos do SISTEMA; gravado como o dos
  // sons. Ao carregar, uma sessão salva na bateria crítica volta (uma vez só).
  int save_presets(uint8_t* out, int max);
  void load_presets(const uint8_t* in, int n);
  bool presets_dirty() const { return presets_dirty_; }
  void presets_saved() { presets_dirty_ = false; }
  // Energia. sleep_blocks: o que a lógica impede (kBlockSound, kBlockRunning, kBlockTransport,
  // kBlockClock); set_times: os índices da página SISTEMA; set_power: o que a Device decidiu e mediu.
  uint8_t sleep_blocks() const;
  // O looper gravando, tocando ou somando; o SEQ tocando (ou esperando a barra) ou gravando, inclusive
  // passo a passo: não dorme.
  bool loop_running() const { return s_.loop == kLoopRec || s_.loop == kLoopPlay || s_.loop == kLoopDub; }
  bool seq_playing() const { return s_.seq == kSqPlay || s_.seq == kSqRec; }
  bool transport_active() const { return loop_running() || s_.seq != kSqStopped; }
  // Bloqueado pelo looper: com loop (ou gravando o primeiro) o BPM não muda.
  bool tempo_locked() const { return s_.loop != kLoopEmpty && s_.loop != kLoopArmed; }
  // Os padrões do SEQ (seq.h), num bloco à parte. seq_dirty só avisa fora do que tocaria mal: com o
  // SEQ tocando (gravar na flash para o cache) ou uma tecla gravando um passo, espera.
  int save_seq(uint8_t* out, int max) const { return seq_encode(s_.seq_bank, out, max); }
  void load_seq(const uint8_t* in, int n);
  bool seq_dirty() const { return seq_dirty_ && !seq_playing() && s_.seq != kSqWait && !keys_down_; }
  void seq_saved() { seq_dirty_ = false; }
  void set_times(int dim, int sleep);
  uint32_t dim_ms() const { return 1000u * kDimTimes[s_.dim_time]; }
  uint32_t sleep_ms() const { return 1000u * kSleepTimes[s_.sleep_time]; }
  void set_power(uint8_t state, uint8_t battery, uint16_t mv, uint8_t pct, bool usb, bool blink);
  void battery_low();  // entrou em bateria baixa: o aviso
  // Bateria crítica: salva a sessão (volta no próximo boot), para tudo (o clock manda o stop) e baixa
  // o volume da síntese em 300 ms, sem degrau. O volume do usuário (s_.volume) não muda.
  void shutdown();
  const EngineState& state() const { return s_; }
  bool flats() const { return key_uses_flats(s_.key, s_.scale); }
  int active_layer() const { return s_.mode == kModeNote ? kLayerNote : kLayerChord; }

 private:
  void key_down(int k);
  void key_up(int k);
  void fn_down(int f);
  void fn_up(int f);
  void fn_tap(int f);
  void fn_long(uint32_t now_ms);
  void key_edit(int f, int k);
  void shortcut(int f, int k);
  void key_octave(int k, int d);
  void key_inversion(int k, int d);
  void set_key_lock(int k, JoyDir dir, int map);
  JoyDir type_dir() const { return joy_map_types(s_.joy_map) ? s_.joy : kDirCenter; }
  void modulate(const InputState& in, uint32_t now_ms);
  void send_bright(int layer);
  void revoice_key(int k);
  int key_chord_n(int k) const;
  void set_hold(bool on);
  void set_volume(int v);
  void set_bright(int layer, int v);
  void default_save_slot();
  void step_mode(int d);
  void capture(Preset& p) const;
  void apply(const Preset& p);
  void soon(Soon what, int arg);
  // Looper: o clique do joystick no LOOP (e LOOP > transporte), segurar (LOOP > parar), a primeira
  // nota na ESPERA, a trilha e o mixer. loop_cmd manda e conta o comando; loop_sync lê o áudio.
  void loop_click();
  void loop_stop();
  void loop_begin();
  void loop_select(int d);
  void loop_clear(int t);
  void loop_clear_all();
  void loop_undo();
  void loop_set(int op, int t, int v);
  void loop_cmd(uint8_t op, uint8_t track, int value);
  void loop_notice(LoopMsg m, int arg = 0);
  void loop_sync();
  void loop_clock_start(uint32_t pulse);
  void seq_clock_start(uint32_t pulse);
  void clock_resume();
  void loop_clock_stop();
  uint32_t loop_pulse() const;
  void joy_hold(uint32_t now_ms);
  void loop_play_now();
  // Sequenciador: o clique e o segurar no SEQ (e os itens do menu), as gravações, o relógio e o
  // acorde do passo pela mesma máquina das teclas.
  Pattern& pat() { return s_.seq_bank.pat[s_.seq_bank.active]; }
  void seq_notice(SeqMsg m, int arg = 0);
  void seq_click();
  void seq_hold();
  void seq_enter_step();
  void seq_begin();
  void seq_start(bool lock, int64_t off);
  void seq_stop();
  void seq_bar(uint64_t bar);
  void seq_run(uint32_t now_ms);
  void seq_fire(uint32_t count);
  void seq_key_start();
  void seq_capture();
  void seq_mark(uint8_t kind);
  void seq_write(int i, const Step& st);
  void seq_cursor_write(const Step& st);
  int seq_cursor_take();
  void seq_move(int d);
  void seq_dir_start();
  void seq_dir_tick(uint32_t now_ms);
  int seq_dir_target() const;
  void seq_copy();
  void seq_clear(int i);
  void seq_clear_all();
  void seq_set(int item, int d);
  uint32_t seq_nearest() const;
  uint64_t loop_units() const;
  void play_step(const Step& st);
  int pos_for(int inv, int oct);
  void enc_turn(int d);
  void enc_click();
  void menu_turn(int d);
  void menu_back();
  void menu_confirm();
  void play_chord(int k, bool retrigger);
  void voice_current(bool retrigger);
  int choose_pos(int k);
  int slash_below(int k) const;
  void revoice();
  void set_chord_notes(const uint8_t* notes, int n, bool retrigger);
  void start_output(bool retrigger);
  void update_output();
  void held_set(const uint8_t* notes, int n, bool retrigger);
  void held_on(uint8_t note);
  void arp_on(uint8_t note);
  void arp_off();
  int strum_index(int i) const;
  void strum_run();
  void seq_start();
  void seq_step();
  void seq_gate_off();
  uint32_t seq_len() const;
  uint32_t seq_gate() const;
  void run_tempo(uint32_t now_ms);
  void tap();
  void mode_param(int d);
  void release_chord();
  void stop_all();
  void show(Overlay o);
  void send(uint8_t type, uint8_t layer, uint8_t note, int value);
  uint8_t midi_ch(int layer) const;

  const Config* cfg_ = nullptr;
  Synth* synth_ = nullptr;
  MidiOut* midi_ = nullptr;
  EngineState s_;
  int8_t stack_[kMaxKeys] = {};  // teclas de acorde apertadas, a última no topo
  int stack_n_ = 0;
  Mode key_mode_[kMaxKeys] = {};  // modo em que cada tecla foi apertada
  uint16_t keys_down_ = 0;        // bit por tecla apertada (qualquer modo, atalhos também)
  uint32_t key_at_ = 0;           // hora da última tecla apertada
  // Botões de função. used: o toque já foi consumido (giro, combinação, pressão longa ou atalho).
  // first: apertado sem tecla nenhuma, então a próxima tecla é uma escolha numerada. key: tecla de
  // acorde segurada antes dele, que o toque ajusta (-1 = nenhuma).
  bool fn_down_[kNumFn] = {}, fn_used_[kNumFn] = {}, fn_first_[kNumFn] = {};
  int8_t fn_key_[kNumFn] = {};
  uint32_t fn_at_[kNumFn] = {};
  bool enc_down_ = false, enc_used_ = false, enc_long_ = false;
  uint32_t enc_down_at_ = 0;
  // Volta do joystick ao centro com a tecla apertada: espera um pouco, porque soltar a tecla e o
  // joystick juntos não pode desfazer o acorde escolhido.
  bool center_pending_ = false;
  uint32_t center_at_ = 0;
  // Soltar uma de duas teclas também espera: soltar as duas juntas mantém o acorde (com o slash)
  // em vez de voltar à tecla que ficou ou de tirar o baixo.
  enum Pending : uint8_t { kPendNone, kPendReturn, kPendUnslash };
  Pending pending_ = kPendNone;
  uint32_t pending_at_ = 0;
  uint8_t upper_[kMaxChordTones] = {};  // vozes de cima do último acorde, para a condução
  int upper_n_ = 0;
  bool chord_bass_ = false;  // chord_notes[0] é o baixo, fora das vozes de cima
  bool key_shift_[kMaxKeys] = {};  // tecla usada como escolha de um botão (atalho): o soltar não toca
  // O que soa na camada do acorde: as notas sustentadas (acorde, strum, pulso do repeat, acorde
  // do "+acorde") e a nota do arpejo, que é uma só.
  uint8_t held_[kMaxChordNotes] = {};
  int held_n_ = 0;
  int16_t arp_note_ = -1;
  // Strum: quantas notas já saíram e quando sai a próxima.
  int strum_i_ = 0;
  uint32_t strum_at_ = 0;
  // Sequenciador. units: a posição desde o passo 1, em pulsos × 60 000 (no relógio dele, ou a do
  // loop + off quando os dois andam juntos: lock); count: o passo que toca, contado desde o começo;
  // phase e len: quanto dele passou e quanto dura; gate: este passo solta no gate. owns: o acorde que
  // soa veio do SEQ (cur). edit: o passo que a tecla gravando escreve (count: em que passo, ao vivo).
  uint64_t sq_units_ = 0, sq_wait_bar_ = 0;
  int64_t sq_off_ = 0;
  bool sq_lock_ = false;
  uint32_t sq_ms_ = 0, sq_count_ = 0, sq_phase_ = 0, sq_len_ = 1;
  bool sq_gate_ = false, seq_owns_ = false, seq_dirty_ = false;
  Step sq_cur_ = {};
  int sq_edit_ = -1;
  uint32_t sq_edit_count_ = 0;
  // ← ou → segurado no passo a passo, sem tecla: a direção (-1, 0, 1) e desde quando.
  int8_t sq_dir_ = 0;
  uint32_t sq_dir_at_ = 0;
  Mode joy_mode_ = kModeChord;  // o modo em que o clique do joystick foi apertado
  // Passos do arpejo e do repeat: quanto do passo já passou, em pulsos (kPpq) × 60 000, inteiro.
  uint32_t seq_ms_ = 0, seq_pos_ = 0;
  uint32_t seq_idx_ = 0;
  bool seq_gate_on_ = false;
  int seq_last_ = -1;    // última nota do aleatório (índice), para não repetir
  uint32_t rng_ = 0x2545F491u;
  // MIDI clock: acumulador inteiro (bpm × 24 contra 60 000 ms), sem escorregar. Com o loop andando,
  // os pulsos seguem a posição dele (clk_next_: o próximo pulso, contado desde o começo do loop).
  uint32_t clk_ms_ = 0, clk_acc_ = 0;
  bool clk_loop_ = false;       // os pulsos vêm do loop
  bool clk_wait_ = false;       // clock ligado com o loop tocando: o start sai na próxima volta
  bool clk_seq_ = false;        // os pulsos vêm do SEQ (andando junto com o loop, também)
  bool clk_seq_wait_ = false;   // clock ligado com o SEQ tocando: o start sai na próxima barra dele
  uint32_t clk_cycle_ = 0;      // a volta em que ligou
  uint32_t clk_next_ = 0;
  // Looper: comandos mandados (comparados com os aplicados pelo áudio), o clique do joystick no LOOP e
  // no SEQ (apertado, quando, se já virou pressão longa) e quantos limites o áudio já avisou.
  uint32_t loop_sent_ = 0, loop_limits_ = 0, loop_played_ = 0;
  bool loop_synced_ = true;     // o estado publicado já inclui o último comando mandado
  bool joy_down_ = false, joy_long_ = false;
  bool joy_rest_ = false;  // SOM + clique no SEQ: ao soltar, pausa; segurado, apaga o padrão
  uint32_t joy_at_ = 0;
  // Tap tempo: hora do último toque e os últimos intervalos.
  static constexpr int kTapIntervals = 4;
  uint32_t tap_last_ = 0;
  uint16_t tap_iv_[kTapIntervals] = {};
  int tap_n_ = 0;
  uint32_t now_ = 0;
  bool store_dirty_ = false;
  UserBank io_ = {};  // rascunho de save_store e load_store
  bool presets_dirty_ = false;
  Preset resume_ = {};     // a sessão do bloco dos presets
  PresetBank pio_ = {};    // rascunho de save_presets e load_presets
  bool fading_ = false;    // shutdown(): o volume descendo
  uint32_t fade_at_ = 0;
  int fade_sent_ = -1;
  // Joystick contínuo (NOTA e EXPRESSAO): a camada que ele modula e o que já foi mandado.
  int8_t mod_layer_ = kLayerNote;
  int16_t bend_sent_ = 0;
  uint8_t vib_sent_ = 0, dark_sent_ = 0;
  uint32_t last_mod_ms_ = 0;
};

}  // namespace openchord
