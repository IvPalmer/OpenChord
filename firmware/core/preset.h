// Presets de performance P1–P4 (issue #8): HOLD + tecla 1–4 chama um; a página PRESET do menu grava
// e carrega. Um preset guarda o jeito de tocar inteiro:
//   - tom e escala; modo (e o estilo do acorde por baixo do NOTA) e os parâmetros dos modos; BPM;
//   - o som de cada camada, por valor (o som inteiro, editado ou não) e com o id de onde veio;
//   - o brilho de cada camada; as oitavas globais; a oitava, a inversão e a trava de cada tecla;
//   - condução, baixo e 2 teclas (slash); os ajustes da página EFEITOS.
// Ficam de fora o volume (é o nível de escuta: um preset não pode estourar o fone), o HOLD e o acorde
// que soa (o momento, não o ajuste) e o clock out (roteamento do MIDI).
//
// O som vai por valor porque um slot do usuário pode ser regravado ou apagado depois, e um som de
// fábrica pode mudar numa versão nova: o preset tem de soar como quando foi gravado. O id serve para
// o nome na tela e para o SOM seguir dali; se o som do id não for mais igual ao gravado, a camada
// fica com o "*" de editado.
#pragma once
#include <stdint.h>

#include "config.h"
#include "sound.h"
#include "synth.h"

namespace openchord {

constexpr int kNumPresets = 4;

struct Preset {
  bool used;
  int8_t key, scale;
  uint8_t mode, style;  // Mode de engine.h
  uint16_t bpm;
  uint8_t strum_ms;
  bool strum_down;
  uint8_t arp_pattern, arp_div, rep_div, rep_gate;
  uint8_t bright[kNumLayers];
  int8_t chord_octave, note_octave;
  bool lead;
  uint8_t bass;
  bool two_key_slash;
  bool fx_on;
  uint8_t dly_div, dly_fb, dly_tone, reverb;
  int8_t key_oct[kMaxKeys], key_inv[kMaxKeys];
  uint8_t key_lock[kMaxKeys];  // JoyDir
  uint8_t sound_id[kNumLayers];
  Sound sound[kNumLayers];
};

// O que fica no bloco dos presets: P1–P4, a sessão salva na bateria crítica (resume.used: volta no
// próximo boot, uma vez) e os tempos da página SISTEMA.
struct PresetBank {
  Preset preset[kNumPresets];
  Preset resume;
  uint8_t dim_time, sleep_time;  // índices em kDimTimes e kSleepTimes (power.h)
};

// Formato gravado (versão 1), num bloco próprio, separado do dos sons, em little-endian:
//   0  "OCPR"                         marca
//   4  u16 versão                     1
//   6  u16 tamanho                    bytes depois do cabeçalho
//   8  u32 soma                       FNV-1a de 32 bits dos bytes depois do cabeçalho
//  12  u8 registros, u8 teclas por registro, u8 parâmetros por som, u8 reservado
//  16  u8 escurecer, u8 dormir, u16 reservado
//  20  cada registro (P1–P4 e a sessão): u8 usado, kPresetFields bytes de campos (ordem de Preset),
//      teclas × (oitava, inversão, trava), e cada camada: u8 id, nome (kSoundName), parâmetros (i16)
// Quem lê aceita menos teclas e menos parâmetros do que conhece e completa com o padrão; valores fora
// da faixa voltam para dentro dela. Versão mais nova que esta: recusado.
constexpr uint32_t kPresetMagic = 0x5250434Fu;  // "OCPR" nos 4 primeiros bytes
constexpr uint16_t kPresetVersion = 1;
constexpr int kPresetHeader = 12;
constexpr int kPresetFields = 24;
constexpr int kPresetRecords = kNumPresets + 1;
constexpr int kPresetStoreMax = 1536;
// Escreve o bloco em out; devolve o tamanho (0 se não couber).
int preset_encode(const PresetBank& b, uint8_t* out, int max);
// Lê o bloco. Sem dados, marca ou versão desconhecida, tamanho ou soma que não batem: devolve false e
// deixa b como estava.
bool preset_decode(const uint8_t* in, int n, PresetBank& b);

}  // namespace openchord
