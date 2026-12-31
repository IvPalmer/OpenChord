# OpenChord: índice do projeto

Construção da nossa própria versão de um sintetizador de acordes de bolso, com o Pocket Audio
HiChord como referência de interação. Pesquisa iniciada em 2026-12-15; revisada no mesmo dia com
a leitura completa do manual, do código do site e dos clones (issue #1).

Apresentação e links do projeto: [README](README.md). Site: https://openchord.grooveops.dev.

**Estado:**
- A pesquisa está concluída e revisada.
- Plataforma decidida em 2026-12-16: ESP32-P4, na placa Waveshare ESP32-P4-Module-DEV-KIT
  (comprada).
- O firmware roda no simulador web e compila para a placa (issue #5); ainda não foi testado no
  hardware.
- USB-C da caixa composta (issue #7): serial com logs e atualização (com rollback), áudio UAC2 de
  48 kHz e MIDI ao lado do TRS; testada só no host e no simulador.

**Próximo passo: montar o primeiro aparelho.** A ordem, os testes de bancada e o que falta estão na
[issue #66](https://github.com/IvPalmer/OpenChord/issues/66). Nada foi impresso nem soldado até 2026-12-31.

## Mapa

| Arquivo | Conteúdo |
| --- | --- |
| `docs/research/2026-12-15-manual-rev3.md` | Manual Rev 3.0 inteiro, resumido: controles, acordes, os 5 modos do joystick, som, efeitos, modos, looper, MIDI, hardware |
| `docs/research/2026-12-15-site-e-simulador.md` | Código do simulador da home, do Companion App e do updater |
| `docs/research/2026-12-15-clones.md` | LoChord, brickchord, BRKCHRD e PiChord: o que cada um ensina e o que a licença permite |
| `docs/research/2026-12-15-benchmark-p4-daisy.md` | Benchmark de DSP sem hardware: carga completa no ESP32-P4 contra o Daisy Seed (código em `bench/dsp/`) |
| `docs/plans/2026-12-16-firmware.md` | Firmware: núcleo portátil em C++, simulador web (WASM) com painel de depuração, camada ESP-IDF, presets P1–P4, energia (escurecer, repouso, bateria), modos do joystick (empréstimo, tensões, expressão), looper de 4 trilhas com mixer, sequenciador de 16 passos de acorde, USB composta (serial, áudio, MIDI, atualização e partições), pinos e o que conferir na placa |
| `firmware/` | Código do firmware; `make sim` gera o simulador, `make test` roda os testes, `make esp` compila para a placa, `make update PORT=...` atualiza pela USB-C da caixa |
| `docs/plans/2026-12-15-plataforma.md` | Comparação de plataformas; decisão de 2026-12-16 pelo ESP32-P4 |
| `docs/impressao.md` | Impressão na Bambu Lab A1 em PLA: projeto pronto, placa de teste de encaixes, ajustes e o que medir antes da caixa. |
| `docs/plans/2026-12-15-modelo-3d.md` | Modelo 3D paramétrico (CadQuery): lista de peças, cotas com fonte, achados, decisões e pendências do gabinete. Arranjo v2l (escolhido em 2026-12-16): acordes em 7 chaves MX Redragon num bloco (1-3-5-7 na frente, 2-4-6 atrás), funções e OLED numa fileira atrás do bloco, encoder atrás do joystick; folga mínima de 1,5 entre corpos; só parafusos M2 avulsos, 4 na tampa (torre suspensa no canto de trás à direita); pinagem do header conferida contra a imagem "Pin Definitions"; áudio PCM5102 → TDA1308, energia MH-CD42 sem OR; caixa 146,78 × 116,91 × 32,4 |
| `hardware/cad/` | Código do modelo; `exports/visualizador.html` abre o 3D interativo no navegador |
| `site/manual/` | Manual ilustrado de montagem (pt/en), na aba Build do site: texto em `conteudo.py`, cenas 3D em `cenas.json`, e como gerar as imagens de novo em `README.md`. A montagem animada em 3D (`passo-a-passo.html`) está em `site/manual/passo/` |
| `docs/compras.md` | O que foi comprado, onde, e o que falta comprar |
| `docs/medicoes.md` | O que medir nas peças quando chegarem: o valor que o modelo 3D usa, a tolerância e o parâmetro que muda; testes elétricos e o gabarito de alcance |
| `refs/` (fora do git) | Clones rasos dos quatro repos; recriar com o comando abaixo |

```bash
mkdir -p refs && cd refs && for r in kiwifruit0/LoChord michaeltietjen/brickchord myldy20/BRKCHRD NishBuilds/PiChord; do git clone --depth 1 https://github.com/$r.git; done
```

## O original em uma tabela

| Área | Especificação (manual Rev 3.0, salvo indicação) |
| --- | --- |
| Controles | 7 botões de acorde (graus da escala), joystick de 8 direções com clique, 3 botões de menu (cinza Key, amarelo Sound, vermelho Mode), roda de volume, chave liga/desliga |
| Tela | OLED 64×32 |
| Processador | STM32H750, Cortex-M7, 480 MHz |
| Som | 12 osciladores = 6 vozes (fundamental, 3ª, 5ª, baixo, 2 extensões) × 2 camadas L/R; 5 motores no manual (analógico, FM de 2 operadores, sample, ruído, híbrido), 4 no protocolo (o híbrido é a mistura entre osciladores); 28 instrumentos |
| Acordes | 12 tons, 10 escalas, 5 modos de joystick (Default, Extended, Chromatic, Borrow, OG), inversões, voice leading, chord lock, slash chords |
| Efeitos | Reverb, delay, chorus, flanger, drive, tape, tremolo, LFO (vibrato), filtro, vocoder (lote 4+) e trance gate; algumas combinações são recusadas por falta de CPU |
| Modos | 14: Play, Strum, Lead, Drone, Arp, Repeat, Seq, Drums, Beat, Chord Hiro, Trainer, Tuner, Mic, Mixer |
| Bateria eletrônica | 6 kits distintos + User Kit opcional; 56 loops (7 estilos × 8 variações) |
| Looper | 6 trilhas de ~20 s em SDRAM, 40–300 BPM |
| Conexões | USB-C composto (MIDI + áudio class-compliant 48 kHz estéreo, ou só MIDI), fone 3,5 mm, alto-falante mono, MIDI TRS tipo A e microfone (lote 4+) |
| Alimentação | LiPo LP703478 de 2400 mAh no lote 4+ (8–10 h); LP503450 de 1000 mAh nos lotes 1–3 (3–5 h); carregador TP4056 |
| Tamanho | 100 × 71 × 29 mm (página do produto) |
| Preço | US$ 320 no site em 2026-12-15, para a Aluminum Edition nas três cores (verde, preto, prata) |
| Firmware | Rev 3.0. Atualização pelo navegador em updater.hichord.shop; DFU segurando cinza + amarelo + vermelho por 5 s |
| Parâmetros | ~90 MIDI CCs (handshake CC 127 = 1) e SysEx com ID `0x7D`; o mapa vive no código do Companion App (app.hichord.shop), sem documentação pública |

**Plataforma: Daisy, confirmado pelo código público do updater** (não por declaração do
fabricante; detalhes em `docs/research/2026-12-15-site-e-simulador.md`):
- o `firmware-verify.js` chama o binário de "SRAM-linked Daisy app";
- o DFU usa o dispositivo "Daisy Bootloader" (`0483:DF11`) e grava o app na QSPI em `0x90040000`,
  depois dos 256 KiB do bootloader;
- o clock aparece como 400 MHz (página do produto) e 480 MHz (manual), justamente os dois modos
  da libDaisy (`FREQ_400MHZ` padrão e `Boost()` para 480 MHz, em `src/sys/system.h`).

O bootloader do Daisy roda no Seed, no Seed2 DFM e no Patch SM; o código não diz qual placa (ou
desenho próprio com o H750) o HiChord usa.

## Conflitos entre fontes

| Ponto | Fontes | Conclusão |
| --- | --- | --- |
| Clock | 400 MHz (site) × 480 MHz (manual) | Os dois são modos do H750 na libDaisy; o manual, mais detalhado, diz 480 MHz. O código não informa o clock |
| Taxa de amostragem | 48 kHz (site, manual, USB) × 96 kHz (Synth Anatomy) | 48 kHz: manual, USB e o código do app ("65.536 amostras ≈ 1,36 s a 48 kHz") |
| Kits de bateria | 7 × 3 | 6 kits distintos; o botão 7 volta ao primeiro. O User Kit aparece quando há samples enviados |
| Número de acordes | 35.000+ (site) × 882 acordes / 6.048 voicings (Synth Anatomy) × 26 tipos / 84.000+ voicings (manual Rev 3.0) | Números de marketing que mudam com a versão; o manual atual diz 26 tipos |

## Fontes

- [hichord.shop](https://hichord.shop/) e o simulador da seção `#play`
- [Manual Rev 3.0](https://updater.hichord.shop/manual/) (lido inteiro)
- [Updater](https://updater.hichord.shop/)
- [Companion App](https://app.hichord.shop/)
- [Synth Anatomy, out/2025](https://synthanatomy.com/2025/10/pocket-audio-hichord-a-pocket-sized-chord-machine.html)
- [MusicTech: Kickstarter](https://musictech.com/news/gear/hichord/)
- [Perfect Circuit](https://perfectcircuit.com/pocket-audio-hichord-standard.html)
- [Chicago Music Exchange](https://www.chicagomusicexchange.com/en-ca/products/hichord-pocket-chord-synthesizer-limited-blue-aluminum-2537838)
- [libDaisy](https://github.com/electro-smith/libDaisy) (MIT), [DaisySP](https://github.com/electro-smith/DaisySP) (MIT), [DaisySP-LGPL](https://github.com/electro-smith/DaisySP-LGPL)
