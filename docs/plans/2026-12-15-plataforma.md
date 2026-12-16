# Escolha de plataforma: comparação e recomendação

2026-12-15, Claude (sessão da issue #1). A base é a leitura do manual
(`docs/research/2026-12-15-manual-rev3.md`), do código do site
(`docs/research/2026-12-15-site-e-simulador.md`) e dos clones (`docs/research/2026-12-15-clones.md`).

**Decisão (2026-12-16): ESP32-P4.**
- O Palmer escolheu e comprou a Waveshare ESP32-P4-Module-DEV-KIT, em vez do Daisy Seed que esta
  proposta recomendava.
- O ponto fraco do P4 aqui é a RAM: 32 MB contra 64 MB, o que cabe o looper em mono de 16 bits mas
  não o estéreo em float.
- A carga de DSP precisa dos dois núcleos para empatar com o Daisy (benchmark da #1). O firmware já
  separa controle e áudio em núcleos diferentes.
- A fase 0 (núcleo portátil + simulador web) foi feita como proposto: `docs/plans/2026-12-16-firmware.md`.
- O texto abaixo é a proposta original, mantida como registro.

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
| CPU para DSP | Cortex-M7 a 480 MHz, FPU, o mesmo chip do original | RISC-V dual a 400 MHz (360 no chip v1.x), FPU de precisão simples. Benchmark sem hardware: um núcleo rende de 1,0 a 1,8 vez menos que o Daisy a 480 MHz; com os dois núcleos, do empate a 1,8 vez a folga (`docs/research/2026-12-15-benchmark-p4-daisy.md`) | Cortex-M33 dual a 150 MHz, FPU de precisão simples; hipótese (sem benchmark): não comporta o conjunto completo | O computador sobra |
| RAM para o looper | 64 MB de SDRAM na placa (versão 65 MB): cabe até o caso estéreo em float (~46 MB) | 32 MB de PSRAM nos módulos comuns: cabe o caso mono de 16 bits (~11,5 MB), não o estéreo em float | 520 KB; PSRAM só em placas específicas (~8 MB): não cabe nem o caso mono de 6 × 20 s | Sobra |
| Bibliotecas de áudio | libDaisy (MIT) e DaisySP (MIT); reverb ReverbSc e Moog ladder ficam no DaisySP-LGPL | ESP-IDF e `esp_codec_dev`; nada equivalente ao DaisySP | Pico SDK; I2S por PIO; síntese por conta própria | Web Audio e AudioWorklet |
| USB MIDI | libDaisy tem USB MIDI device | TinyUSB; no LoChord ainda não foi testado no P4 | TinyUSB nativo | Web MIDI |
| Áudio USB (UAC) | Não está no libDaisy. TinyUSB tem UAC2 e driver para o USB do STM32 (dwc2), e o HiChord prova que dá para fazer | A Espressif mantém um componente UAC sobre TinyUSB (esp-iot-solution); não testado por nós | TinyUSB (UAC2); a folga de CPU é a dúvida | Não se aplica |
| Codec | Codec estéreo na placa | Placas de desenvolvimento usam ES8311 (mono); o LoChord usou ES8388 | Externo (PCM5102A ou similar) | Não se aplica |
| Preço da placa | ~US$ 21–25 nos EUA, mais caro fora (£35, €47) | Módulo nu ~US$ 10; placas com áudio ~US$ 20–55 | ~US$ 5 | Zero |
| Prova de viabilidade | O HiChord comercial roda num H750 com o bootloader do Daisy (código do updater); a placa exata (Seed, Seed2 DFM, Patch SM ou própria) não é conhecida | LoChord (hardware desenhado, sem som) | PiChord (só controlador MIDI) | Simulador da home do HiChord, brickchord |
| Risco principal | CPU no limite com todos os efeitos; o USB de áudio dá trabalho | Ecossistema de áudio imaturo; o LoChord dimensiona a alimentação para ~1 A pela especificação do módulo (não é consumo medido) | Escopo reduzido (menos vozes, efeitos e loop) | Não vira aparelho |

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
   - É o caminho em que já existe um produto com o conjunto completo: mesmo chip e mesmo
     bootloader do HiChord, SDRAM para o looper e bibliotecas de áudio maduras. O desempenho e a
     latência do nosso firmware ainda precisam ser medidos no protótipo.
   - O mesmo núcleo C++ roda nele.
   - O firmware completo não cabe na flash interna do H750 (128 KB). O caminho é o bootloader do
     Daisy: o app fica na QSPI e roda na SRAM, como faz o HiChord.
   - O primeiro protótipo é de protoboard: Seed, 7 chaves mecânicas, joystick analógico, OLED
     128×64 I²C, amplificador classe D pequeno e alto-falante, alimentado por USB.
   - Bateria, carregador e PCB própria só depois que a interação estiver validada.

As outras opções ficam como alternativas, não como recomendação:
- **ESP32-P4:** só se quisermos uma tela grande (MIPI-DSI) ou o ecossistema da Espressif. Ele não
  tem mais RAM que o Seed (32 MB contra 64 MB), e o LoChord mostra o custo de ser pioneiro nele.
  Pelo benchmark sem hardware, ele só alcança a carga do Daisy dividindo o áudio entre os dois
  núcleos.
- **RP2350:** só se aceitarmos uma versão reduzida e barata, com poucas vozes simples, 1 ou 2
  efeitos e loop curto. A RAM certamente não comporta o looper completo; a falta de CPU é hipótese
  sem benchmark.

## Decisões abertas

1. A plataforma em si: decidida em 2026-12-16, ESP32-P4.
2. **Escopo do MVP:** sugestão de Play, Strum e Arp, o joystick Default, 3 a 5 sons, reverb e
   delay, um looper de 2 a 4 trilhas, USB MIDI. Ficam fora jogos, vocoder, IA e nuvem.
3. **Botões:** chaves mecânicas (Choc ou MX) ou sensíveis à pressão. Pressão daria velocity, que o
   HiChord não tem.
4. **Licença e nome**, se um dia for público: o nome não pode ser HiChord.
5. **ReverbSc e Moog ladder:** usá-los traz a LGPL para o firmware (com link estático é preciso
   permitir religar), ou escrevemos os nossos.

Depois da decisão, o próximo passo é a lista de componentes com links e preços (sem compra) e o
esqueleto do núcleo C++ com testes.
