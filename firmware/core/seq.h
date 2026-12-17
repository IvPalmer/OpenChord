// Sequenciador de 16 passos de acorde (issue #8): o passo, o padrão, as contas do tempo e o formato
// gravado. O modo SEQ (transporte no clique do joystick, gestos, menu, tela) fica na Engine; aqui só o
// que não depende dela.
//
// Um passo guarda o acorde do jeito que uma tecla o toca: grau, oitava da tecla, inversão, tipo (a
// direção e o modo do joystick) e o baixo do slash. Tom, escala, oitava do acorde, condução, baixo e
// som ficam fora do passo: girar o encoder transpõe o padrão inteiro.
#pragma once
#include <stdint.h>

namespace openchord {

constexpr int kSeqSteps = 16;
constexpr int kSeqPatterns = 4;  // A–D

// Pausa: silêncio (um padrão novo é só pausas). Liga: o acorde de antes continua, sem redisparar.
enum StepKind : uint8_t { kStepRest, kStepTie, kStepChord };

struct Step {
  uint8_t kind = kStepRest;
  uint8_t degree = 0;  // grau 0..6
  int8_t octave = 0;   // oitava da tecla com o ajuste dela (KeyDef::octave + key_oct), -3..3
  uint8_t inv = 0;     // inversão da tecla (0: fundamental, ou a condução escolhe)
  uint8_t dir = 0;     // JoyDir: o tipo (centro: a tríade da escala)
  uint8_t map = 0;     // JoyMap em que dir vale
  int8_t bass = -1;    // grau da tecla de baixo do slash (-1: nenhum)
};

// Divisões do passo, em pulsos (96 por semínima, o kPpq da Engine).
struct SeqDiv {
  const char* name;
  uint8_t pulses;
};
constexpr int kNumSeqDivs = 3;
extern const SeqDiv kSeqDivs[kNumSeqDivs];  // 1/16, 1/8, 1/4
constexpr int kSeqSwingMin = 50, kSeqSwingMax = 75;
constexpr int kSeqGateMin = 10, kSeqGateMax = 100;

struct Pattern {
  uint8_t length = kSeqSteps;  // 1..16; os passos depois dele ficam guardados
  uint8_t div = 0;             // índice em kSeqDivs: 1/16
  uint8_t swing = 50;          // quanto do par de passos o primeiro leva, em % (50: reto)
  uint8_t gate = 75;           // quanto do passo o acorde soa, em %
  Step step[kSeqSteps] = {};
};

struct SeqBank {
  Pattern pat[kSeqPatterns] = {};
  uint8_t active = 0;  // o padrão escolhido
};

// Tempo, na unidade do relógio da Engine: pulsos × 60 000. Um ms anda bpm × 96 unidades e um quadro
// de áudio (48 kHz) anda 2 × bpm, então o SEQ e o loop medem a mesma coisa sem arredondar.
constexpr uint32_t kSeqPulseUnits = 60000;
constexpr uint32_t kSeqMidiUnits = 4 * kSeqPulseUnits;        // um pulso do MIDI clock (24 por semínima)
constexpr uint64_t kSeqBarUnits = 4ull * 96 * kSeqPulseUnits;  // um compasso de 4/4
// Onde está a posição u (unidades desde o passo 1, que cai numa barra): o passo contado desde o começo
// (count, sem dar a volta no comprimento), quanto dele já passou (phase) e quanto ele dura (len). Com
// swing, contado da barra, o passo par fica mais longo e o ímpar começa atrasado.
void seq_locate(const Pattern& p, uint64_t u, uint32_t& count, uint32_t& phase, uint32_t& len);
bool seq_has_chords(const Pattern& p);  // algum acorde nos passos do comprimento
// Os lugares do cursor: os passos do comprimento e, abaixo de 16, o passo novo logo depois do último
// (gravar nele acrescenta o passo ao padrão).
int seq_slots(const Pattern& p);
int seq_trimmed(const Pattern& p);  // o comprimento sem as pausas do fim (SEQ > aparar), no mínimo 1

// Formato gravado (versão 1), num bloco próprio, separado dos sons e dos presets, em little-endian:
//   0  "OCSQ"                         marca
//   4  u16 versão                     1
//   6  u16 tamanho                    bytes depois do cabeçalho
//   8  u32 soma                       FNV-1a de 32 bits dos bytes depois do cabeçalho
//  12  u8 padrões, u8 passos por padrão, u8 bytes por passo, u8 campos por padrão
//  16  u8 padrão escolhido, 3 bytes reservados
//  20  cada padrão: os campos (comprimento, divisão, swing, gate) e os passos, 4 bytes cada:
//        tipo (bits 0–1), grau (2–4), inversão (5–7); oitava (i8); direção (0–3) e modo do joystick
//        (4–7); grau do baixo + 1 (0: sem slash)
// Quem lê aceita menos padrões, passos, bytes e campos do que conhece e completa com o padrão, e pula
// os a mais. Um passo fora da faixa vira pausa; um campo fora da faixa volta para dentro dela. Versão
// mais nova que esta: recusado.
constexpr uint32_t kSeqMagic = 0x5153434Fu;  // "OCSQ" nos 4 primeiros bytes
constexpr uint16_t kSeqVersion = 1;
constexpr int kSeqHeader = 12;
constexpr int kSeqFields = 4;
constexpr int kSeqStepBytes = 4;
constexpr int kSeqStoreSize = kSeqHeader + 8 + kSeqPatterns * (kSeqFields + kSeqSteps * kSeqStepBytes);
// Escreve o bloco em out; devolve o tamanho (0 se não couber).
int seq_encode(const SeqBank& b, uint8_t* out, int max);
// Lê o bloco. Sem dados, marca ou versão desconhecida, tamanho ou soma que não batem: devolve false e
// deixa b como estava.
bool seq_decode(const uint8_t* in, int n, SeqBank& b);

}  // namespace openchord
