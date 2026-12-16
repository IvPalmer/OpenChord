// O som editável (issue #8): dois osciladores por voz, filtro, envelope, LFO, glide, estéreo e os
// efeitos do som (chorus, drive, tape, flanger e o envio ao delay). Todos os parâmetros são inteiros
// em unidades de gente (ms, Hz, cents, %), para o menu, o formato gravado e a síntese usarem a mesma
// tabela (kParams). A síntese converte para float quando um muda.
//
// Ids de som: 0..kNumFactory-1 são os de fábrica; kSoundUser + 0..7 são os slots do usuário. A base
// fixa deixa os favoritos gravados valerem mesmo se entrarem sons de fábrica novos.
#pragma once
#include <stdint.h>

namespace openchord {

// Formas de onda de cada oscilador. Serra, pulso e triângulo são do analógico virtual (PolyBLEP e
// PolyBLAMP); FM é um par de 2 operadores; onda é a tabela em loop (4 harmônicos, tipo órgão).
enum Wave : uint8_t { kWaveSaw, kWavePulse, kWaveTri, kWaveSine, kWaveFm, kWaveLoop, kNumWaves };
const char* wave_name(int w);  // "serra", "pulso", "triangulo", "seno", "fm", "onda"

// Destino do LFO: altura (vibrato), corte do filtro ou largura do pulso.
enum LfoDest : uint8_t { kLfoPitch, kLfoFilter, kLfoPw, kNumLfoDest };

enum SoundParam : uint8_t {
  kSpWave1, kSpSemi1, kSpFine1, kSpLevel1,  // oscilador 1: onda, semitons, cents, nível
  kSpWave2, kSpSemi2, kSpFine2, kSpLevel2,  // oscilador 2
  kSpDetune,    // cents entre os dois (metade para cada lado)
  kSpPw,        // largura do pulso, %
  kSpFmRatio,   // razão do modulador FM, em centésimos
  kSpFmIndex,   // índice FM, 0..100 (100 = 2,5 ciclos)
  kSpAttack, kSpDecay, kSpSustain, kSpRelease,  // ms, ms, %, ms (decay e release até -60 dB)
  kSpCutoff,    // Hz, antes do brilho da camada
  kSpReso,      // 0..100 (Q de 0,5 a 8)
  kSpLfoRate,   // décimos de Hz
  kSpLfoDepth,  // 0..100: ±1 semitom, ±2 oitavas no corte, ±45% no pulso
  kSpLfoDest,   // LfoDest
  kSpGlide,     // ms para chegar à nota (0 = desligado)
  kSpWidth,     // estéreo no fone, 0..100
  kSpChorus,    // mistura do chorus da camada, 0..100 (0 = desligado)
  kSpLevel,     // nível do som, 0..100
  // Efeitos do som (PR 3b), depois dos 25 da versão 1 do formato gravado: um som antigo os recebe
  // desligados.
  kSpDrive,     // drive, 0..100 (0 = desligado)
  kSpTape,      // fita (wow, flutter, saturação e corte), 0..100 (0 = desligado)
  kSpFlanger,   // mistura do flanger, 0..100 (0 = desligado)
  kSpFlgRate,   // velocidade do flanger, décimos de Hz
  kSpFlgDepth,  // profundidade do flanger, 0..100
  kSpFlgFb,     // retorno do flanger, 0..80
  kSpDelay,     // envio ao delay, 0..100 (0 = desligado); tempo, retorno e cor ficam na página EFEITOS
  kNumSoundParams
};
constexpr int kNumSoundParamsV1 = kSpLevel + 1;  // os 25 da versão 1

constexpr int kSoundName = 10;  // até 9 letras e o zero
struct Sound {
  char name[kSoundName];
  int16_t v[kNumSoundParams];
};

// Como o encoder anda e como o valor aparece.
enum ParamKind : uint8_t {
  kPkWave,   // lista de formas de onda, em ciclo
  kPkDest,   // lista de destinos do LFO, em ciclo
  kPkSemi,   // semitons, de 1 em 1
  kPkCents,  // cents, de 1 em 1
  kPkPct,    // %, de 5 em 5
  kPkAmount, // %, de 5 em 5; 0 aparece como "deslig" (a quantidade de um efeito)
  kPkTime,   // ms, pela tabela de tempos
  kPkHz,     // Hz, pela tabela de cortes
  kPkRate,   // décimos de Hz, pela tabela de velocidades
  kPkRatio,  // centésimos, pela tabela de razões
};
struct ParamDef {
  const char* name;  // item do menu: ASCII minúsculo
  int16_t min, max, def;
  uint8_t kind;      // ParamKind
};
extern const ParamDef kParams[kNumSoundParams];
// Valor depois de d cliques do encoder, dentro da faixa.
int param_step(int p, int v, int d);
// Valor como aparece no menu: "350 ms", "1.2 kHz", "serra", "+12", "-5 ct", "80%".
void param_text(int p, int v, char* out, int max);
// Põe cada parâmetro na faixa dele (o que vem da memória pode estar fora).
void sound_clamp(Sound& s);

constexpr int kNumFactory = 11;
extern const Sound kFactory[kNumFactory];
constexpr uint8_t kSoundUser = 64;
constexpr int kNumUserSlots = 8;
inline bool is_user_sound(int id) { return id >= kSoundUser && id < kSoundUser + kNumUserSlots; }

// Dados do usuário que sobrevivem ao desligar: os 8 slots e os 7 favoritos.
constexpr int kStoreFavs = 7;
struct UserBank {
  Sound slot[kNumUserSlots];  // name[0] == 0: slot vazio
  uint8_t fav[kStoreFavs];
};

// Formato gravado (versão 2), em little-endian:
//   0  "OCSN"                       marca
//   4  u16 versão                   2 (lê também a 1)
//   6  u16 tamanho                  bytes depois do cabeçalho
//   8  u32 soma                     FNV-1a de 32 bits dos bytes depois do cabeçalho
//  12  u8 slots, u8 parâmetros por som, u8 favoritos, u8 reservado
//  16  favoritos (1 byte cada)
//      cada slot: u8 ocupado, nome (kSoundName bytes), parâmetros (i16 cada)
// Quem lê aceita menos parâmetros do que conhece e completa com o padrão de cada um. A versão 2
// acrescentou os 7 parâmetros dos efeitos (PR 3b) no fim de cada som; um bloco da versão 1 (25 por
// som) é lido com os efeitos desligados, sem perder os slots. Versão mais nova que esta: recusado.
constexpr uint32_t kStoreMagic = 0x4E53434Fu;  // "OCSN" nos 4 primeiros bytes
constexpr uint16_t kStoreVersion = 2;
constexpr uint16_t kStoreVersionMin = 1;
constexpr int kStoreHeader = 12;
constexpr int kStoreMax = 1024;
// Escreve o banco em out; devolve o tamanho (0 se não couber).
int store_encode(const UserBank& b, uint8_t* out, int max);
// Lê o banco (versão 1 ou 2). Sem dados, marca ou versão desconhecida, tamanho ou soma que não batem:
// devolve false e deixa b como estava. Parâmetros fora da faixa voltam para dentro dela.
bool store_decode(const uint8_t* in, int n, UserBank& b);

}  // namespace openchord
