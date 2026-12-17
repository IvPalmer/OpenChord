// O aparelho inteiro, sem hardware: entrada → lógica → síntese, MIDI e tela.
// As camadas de plataforma (simulador web e ESP-IDF) só chamam isto:
//   init()          uma vez, com a HAL e a configuração
//   control_tick()  a cada 1 ms (tarefa de controle)
//   render()        quando o áudio pede amostras (tarefa de áudio)
//   midi_pop()      bytes MIDI para a UART ou o Web MIDI
//   framebuffer()   os 1024 bytes da tela, quando frame_id() muda
// Os dados do usuário (slots de som e favoritos; presets e os tempos do SISTEMA; os padrões do SEQ, cada
// um num bloco à parte) são
// lidos da HAL no init() e gravados pelo control_tick() quando mudam, fora da edição de um valor no
// menu. A energia (power.h) é decidida aqui e a plataforma age conforme power_state():
//   kPowerDim       contraste baixo no OLED
//   kPowerSleep     OLED desligado, amplificador desligado, render() pode parar (audio_active())
//   kPowerShutdown  o aviso de bateria crítica na tela; o áudio já desce sozinho
//   kPowerOff       desligar (placa: deep sleep; simulador: tela apagada)
#pragma once
#include <stdint.h>

#include "config.h"
#include "display.h"
#include "engine.h"
#include "hal.h"
#include "input.h"
#include "midi.h"
#include "power.h"
#include "preset.h"
#include "synth.h"

namespace openchord {

class Device {
 public:
  void init(Hal* hal, const Config& cfg);
  void control_tick();
  void render(float* L, float* R, int n) { synth_.render(L, R, n); }
  int midi_pop(uint8_t* out, int max) { return midi_.pop(out, max); }

  const uint8_t* framebuffer() const { return display_.buffer(); }
  uint32_t frame_id() const { return frame_id_; }
  uint32_t now_ms() const { return ms_; }
  // O alto-falante da placa fica mudo com o fone conectado.
  bool speaker_enabled() const { return !input_.state().jack_inserted; }
  // Energia: o estado e se o áudio precisa rodar (no repouso e desligado, não).
  PowerState power_state() const { return power_.state(); }
  bool audio_active() const { return power_.state() < kPowerSleep; }
  const Power& power() const { return power_; }

  const Config& config() const { return cfg_; }
  const InputState& input() const { return input_.state(); }
  const EngineState& engine() const { return engine_.state(); }
  Engine& engine_for_test() { return engine_; }  // ajustes diretos nos testes, sem o menu
  const Synth& synth() const { return synth_; }
  const MidiOut& midi() const { return midi_; }
  const EventList& last_events() const { return events_; }

 private:
  void sync_power();

  Config cfg_;
  Hal* hal_ = nullptr;
  Input input_;
  Engine engine_;
  Power power_;
  Synth synth_;
  MidiOut midi_;
  Display display_;
  EventList events_;
  uint32_t ms_ = 0;
  uint32_t frame_id_ = 0;
  uint32_t frame_hash_ = 0;
  uint8_t store_buf_[kPresetStoreMax > kStoreMax ? kPresetStoreMax : kStoreMax] = {};
};

}  // namespace openchord
