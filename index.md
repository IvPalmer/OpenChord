# HiChord: pesquisa inicial

Pesquisa de 2026-12-15 em fontes públicas. Não havia material anterior do Palmer sobre o HiChord
(disco, Notas, Gmail, Drive, sessões anteriores e GitHub dele foram consultados, sem resultado).

## O original (Pocket Audio HiChord)

| Área | Especificação |
| --- | --- |
| Controles | 7 botões de acorde (graus da escala do tom escolhido), joystick de 8 direções com clique que muda a qualidade do acorde (7ª, sus, dim…), 3 botões de menu (Key cinza, Sound amarelo, Mode vermelho), roda de volume, chave de liga/desliga |
| Tela | OLED pequeno (cerca de 64×32, segundo o resumo do manual) |
| Som | 12 osciladores, polifonia de 6 notas, 28 instrumentos, 5 motores (analógico, FM, sample, ruído, híbrido) |
| Efeitos | Reverb, delay, chorus, flanger, tremolo, drive, tape e filtro; o manual cita também vocoder e LFO |
| Bateria eletrônica | 7 kits, 56 padrões (7 gêneros × 8 variações) |
| Looper | 6 faixas sincronizadas (cerca de 20 s cada), 40–300 BPM |
| Conexões | USB-C (MIDI + áudio class-compliant 48 kHz estéreo), fone 3,5 mm, saída MIDI TRS tipo A (só a partir do lote 4), alto-falante mono |
| Alimentação | LiPo de 2400 mAh (lotes 1–3 tinham 1000 mAh), 8–10 h |
| Tamanho | 100 × 71 × 29 mm |
| Preço | Cerca de US$ 320 (edição padrão); edições em alumínio custam mais |
| Processador | STM32H750 (Cortex-M7) |
| Firmware | Rev 3.0. Atualização pelo navegador em updater.hichord.shop: segurar cinza+amarelo+vermelho por 5 s para entrar em DFU e escolher "Daisy Bootloader" |
| Parâmetros | Expostos por MIDI CC e SysEx (o manual menciona "developer docs", que não foram lidos) |

**Inferência, não confirmada pelo fabricante:** o STM32H750 somado ao "Daisy Bootloader" indica que
o aparelho usa um Electrosmith Daisy Seed (ou o mesmo chip com o bootloader do Daisy). Nesse caso,
a biblioteca de áudio seria a libDaisy/DaisySP.

**Conflitos entre as fontes:** taxa de amostragem (48 kHz no site e no manual, 96 kHz na Synth
Anatomy), clock (400 MHz no site, 480 MHz no resumo do manual), kits de bateria (7 ou 3) e
contagem de acordes (35.000+ combinações no site; 882 acordes e 6.048 voicings na Synth Anatomy).

## Recriações públicas

| Repo | Plataforma | Licença | Observação |
| --- | --- | --- | --- |
| [kiwifruit0/LoChord](https://github.com/kiwifruit0/LoChord) | ESP32-P4, KiCad + PlatformIO, codec ES8388, TFT 2,79", Choc v1, joystick de Switch | não declarada | Hardware próprio, ainda só controlador MIDI. O `CLAUDE.md` tem uma tabela de diferenças em relação ao HiChord e explica a troca do ESP32-S3 pelo P4 |
| [michaeltietjen/brickchord](https://github.com/michaeltietjen/brickchord) | TrimUI Brick (Python) | MIT | O mais completo: síntese VA/FM, 15 estilos de toque, bateria com 27 batidas, looper e modo song |
| [myldy20/BRKCHRD](https://github.com/myldy20/BRKCHRD) | TrimUI Brick (C++) | GPL-3.0 | Versão 1.0 fechada, sem novos recursos planejados; boa documentação de arquitetura |
| [NishBuilds/PiChord](https://github.com/NishBuilds/PiChord) | RP2040 + CircuitPython, SSD1306 | não declarada | Controlador MIDI simples, com ragas indianos como escalas |

## Caminhos possíveis

| Caminho | Prós | Contras |
| --- | --- | --- |
| Daisy Seed + Choc + joystick + OLED | Mesmo chip do original; DaisySP já tem osciladores, filtros e efeitos; dá para fazer protoboard antes da PCB | Daisy Seed custa cerca de US$ 30; ainda é preciso desenhar carga de LiPo, alto-falante e PCB |
| ESP32-P4 (como o LoChord) | Muita RAM, muitos GPIOs, tela grande | O síntese de áudio fica por sua conta; o Arduino para P4 está menos maduro |
| RP2040/RP2350 | Barato e simples | Pouco poder de DSP para 6 vozes com efeitos |
| Só software (web ou TrimUI Brick) | Valida o modelo de interação em dias, sem comprar nada | Não é um aparelho próprio |

## Fontes

- [hichord.shop](https://hichord.shop/)
- [Manual](https://updater.hichord.shop/manual/) (lido parcialmente)
- [Updater](https://updater.hichord.shop/)
- [Synth Anatomy, out/2025](https://synthanatomy.com/2025/10/pocket-audio-hichord-a-pocket-sized-chord-machine.html)
- [MusicTech: Kickstarter](https://musictech.com/news/gear/hichord/)
- [Perfect Circuit](https://perfectcircuit.com/pocket-audio-hichord-standard.html)
- [Chicago Music Exchange](https://www.chicagomusicexchange.com/en-ca/products/hichord-pocket-chord-synthesizer-limited-blue-aluminum-2537838)
