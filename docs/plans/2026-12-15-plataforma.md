# Escolha de plataforma: comparação e recomendação

2026-12-15, Claude (sessão da issue #1). **Status: proposta. A decisão é do Palmer.** A base é a
leitura do manual (`docs/research/2026-12-15-manual-rev3.md`), do código do site
(`docs/research/2026-12-15-site-e-simulador.md`) e dos clones (`docs/research/2026-12-15-clones.md`).

## O que precisamos sustentar

Partindo do que o HiChord faz, o núcleo que define o instrumento é:

- **Entrada:** 7 botões de acorde, um joystick de 8 direções com clique, 3 botões de menu e uma
  roda de volume.
- **Som:** síntese de 6 vozes em pares estéreo (12 osciladores) com baixo, envelope, filtro e
  pelo menos reverb, delay e chorus. Latência baixa, abaixo de ~10 ms do botão ao som.
- **Looper:** algumas trilhas de ~20 s. Seis trilhas de 20 s a 48 kHz em mono, 16 bits, somam
  ~11,5 MB; em estéreo com float 32, ~46 MB. Isso exige RAM externa.
- **Conexões e alimentação:** USB MIDI (de preferência áudio USB também), bateria, alto-falante,
  jack de fone e uma tela pequena.

O próprio HiChord mostra o custo desse conjunto: o STM32H750 a 480 MHz chega ao limite e o
firmware recusa ou desliga efeitos ("FX LIMIT", "CPU LIMIT").

## Opções

| Critério | Daisy Seed (STM32H750) | ESP32-P4 | RP2350 (Pico 2) | Só software (web) |
| --- | --- | --- | --- | --- |
| CPU para DSP | Cortex-M7 a 480 MHz, FPU, o mesmo chip do original | RISC-V dual a 400 MHz, FPU; desempenho de áudio pouco documentado | Cortex-M33 dual a 150 MHz, FPU simples; não comporta o conjunto completo | O computador sobra |
| RAM para o looper | 64 MB de SDRAM na placa (versão 65 MB) | 32 MB de PSRAM em módulos comuns | 520 KB; PSRAM só em placas específicas (~8 MB) | Sobra |
| Bibliotecas de áudio | libDaisy (MIT) e DaisySP (MIT); reverb ReverbSc e Moog ladder ficam no DaisySP-LGPL | ESP-IDF e `esp_codec_dev`; nada equivalente ao DaisySP | Pico SDK; I2S por PIO; síntese por conta própria | Web Audio e AudioWorklet |
| USB MIDI | libDaisy tem USB MIDI device | TinyUSB; no LoChord ainda não foi testado no P4 | TinyUSB nativo | Web MIDI |
| Áudio USB (UAC) | Não está no libDaisy. TinyUSB tem UAC2 e driver para o USB do STM32 (dwc2), e o HiChord prova que dá para fazer | TinyUSB, não verificado no P4 | TinyUSB (UAC2), pouca folga de CPU | Não se aplica |
| Codec | Codec estéreo na placa | Placas de desenvolvimento usam ES8311 (mono); o LoChord usou ES8388 | Externo (PCM5102A ou similar) | Não se aplica |
| Preço da placa | ~US$ 21–25 nos EUA, mais caro fora (£35, €47) | Módulo nu ~US$ 10; placas com áudio ~US$ 20–55 | ~US$ 5 | Zero |
| Prova de viabilidade | O HiChord comercial roda no Daisy (confirmado no código do updater) | LoChord (hardware desenhado, sem som) | PiChord (só controlador MIDI) | Simulador da home do HiChord, brickchord |
| Risco principal | CPU no limite com todos os efeitos; o USB de áudio dá trabalho | Ecossistema de áudio imaturo; ~1 A de consumo | Escopo reduzido (menos vozes, efeitos e loop) | Não vira aparelho |

Preços: pesquisa rápida em 2026-12-15 em lojas (Stompboxparts, Elevator Sound, Schneidersladen,
Waveshare/Core Electronics, SparkFun). Confirmar na hora da compra.

## Recomendação

**Duas fases, com um núcleo de código comum.**

1. **Fase 0, software (dias, custo zero):**
   - Escrever o núcleo em C++ portável: teoria (graus, escalas, modos do joystick, inversões,
     voice leading), alocação de vozes e síntese.
   - Compilar para WebAssembly e rodar num simulador web (AudioWorklet + Web MIDI), tocando pelo
     teclado do computador ou por um gamepad com stick analógico. O gamepad dá a sensação real do
     joystick.
   - Isso valida a interação e o timbre antes de comprar qualquer coisa. O simulador também fica
     como ferramenta permanente, como o próprio HiChord fez.
2. **Fase 1, hardware: Daisy Seed:**
   - É o único caminho em que o conjunto completo já foi provado: mesmo chip, SDRAM para o looper,
     bibliotecas de áudio maduras e latência de poucos milissegundos.
   - O mesmo núcleo C++ roda nele.
   - O firmware completo não cabe na flash interna do H750 (128 KB). O caminho é o bootloader do
     Daisy: o app fica na QSPI e roda na SRAM, como faz o HiChord.
   - O primeiro protótipo é de protoboard: Seed, 7 chaves mecânicas, joystick analógico, OLED
     128×64 I²C, amplificador classe D pequeno e alto-falante, alimentado por USB.
   - Bateria, carregador e PCB própria só depois que a interação estiver validada.

As outras opções ficam como alternativas, não como recomendação:
- **ESP32-P4:** só se quisermos uma tela grande ou mais RAM. O LoChord mostra o custo de ser
  pioneiro nele.
- **RP2350:** só se aceitarmos uma versão reduzida e barata: 6 vozes simples, 1 ou 2 efeitos,
  loop curto.

## Decisões abertas

1. A plataforma em si (esta proposta).
2. **Escopo do MVP:** sugestão de Play, Strum e Arp, o joystick Default, 3 a 5 sons, reverb e
   delay, um looper de 2 a 4 trilhas, USB MIDI. Ficam fora jogos, vocoder, IA e nuvem.
3. **Botões:** chaves mecânicas (Choc ou MX) ou sensíveis à pressão. Pressão daria velocity, que o
   HiChord não tem.
4. **Licença e nome**, se um dia for público: o nome não pode ser HiChord.
5. **ReverbSc e Moog ladder:** usá-los traz a LGPL para o firmware (com link estático é preciso
   permitir religar), ou escrevemos os nossos.

Depois da decisão, o próximo passo é a lista de componentes com links e preços (sem compra) e o
esqueleto do núcleo C++ com testes.
