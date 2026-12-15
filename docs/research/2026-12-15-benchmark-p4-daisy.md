# Benchmark de DSP sem hardware: ESP32-P4 contra Daisy Seed

Pergunta (issue #1): o ESP32-P4 aguenta tudo o que o Daisy Seed faz no HiChord? Medimos a carga
completa (12 osciladores a 48 kHz, efeitos, bateria e looper ao mesmo tempo) sem placa nenhuma:
contamos as instruções de cada chip num emulador, estimamos os ciclos com modelos de pipeline e
calibramos o modelo do P4 com ciclos publicados pela Espressif.

## Resultado

- **Num núcleo só, o P4 a 400 MHz rende menos que o Daisy a 480 MHz.** Para a mesma carga, ele
  usa de 1,0 a 1,8 vez a fração de CPU que o Daisy usa. Contra o Daisy no clock padrão do libDaisy
  (400 MHz), vai de um pouco à frente a 1,5 vez atrás.
- **Com os dois núcleos, o P4 vai do empate a 1,8 vez a folga do Daisy, nos nossos cenários.** Com
  as vozes num núcleo e os efeitos no outro, o núcleo mais carregado fica com 0,56 a 1,0 da carga
  do Daisy a 480 MHz. O Daisy tem um núcleo só e não tem essa saída.
- **A vantagem dos dois núcleos depende da mistura da carga.** Nos nossos cenários, as vozes FM
  custam de 39% a 45% do total no P4, o que deixa os dois núcleos parecidos. Só nos efeitos, o P4
  precisa de 1,1 a 1,9 vez a fração do Daisy. Se o firmware real for bem mais pesado em efeitos que
  o nosso, o núcleo dos efeitos vira o gargalo, e é preciso repartir os efeitos entre os núcleos.
- **Conclusão:** nos cenários medidos, o P4 aguenta a carga do Daisy se o firmware dividir o áudio
  entre os dois núcleos, mas a margem pode ser zero. Num núcleo só, não aguenta: uma carga que
  satura o Daisy (o manual mostra que a do HiChord satura) satura o P4 antes. Dizer que o P4 aguenta
  o firmware do HiChord em si é hipótese, porque não conhecemos a composição da carga dele.
- **Memória:** o looper de 6 trilhas × 20 s em mono de 16 bits (11,5 MB) cabe nos 32 MB de PSRAM
  do P4. O caso estéreo em float (~46 MB) só cabe no Daisy.

Carga de CPU por cenário, em % de um núcleo:

| Cenário | Daisy 480 MHz | Daisy 400 MHz | P4 400 MHz, 1 núcleo | P4 360 MHz, 1 núcleo | P4 400 MHz, 2 núcleos (o mais carregado) |
| --- | --- | --- | --- | --- | --- |
| A: máximo que o HiChord aceita | 30–41% | 36–49% | 42–53% | 47–59% | 23–28% |
| B: tudo ligado (o HiChord recusa) | 32–43% | 38–52% | 45–56% | 50–62% | 26–31% |
| C: com vocoder | 34–48% | 41–57% | 48–60% | 54–66% | 30–34% |

As porcentagens absolutas valem para o nosso DSP, que é mais leve que o do HiChord (o HiChord
satura o Daisy; o nosso cenário A ocupa de 30% a 41% dele). As faixas vêm dos parâmetros que os
dados publicados não fixam (ver Método); a razão entre os chips muda de módulo para módulo. Por
isso elas valem para estes cenários, não como propriedade dos chips.

## Cenários

Pela cadeia e pelas exclusões do manual (`docs/research/2026-12-15-manual-rev3.md`):

- **A, máximo que o HiChord aceita:** 12 osciladores, filtro, tremolo, chorus, trance gate, drive,
  tape, bateria (6 peças), reverb, looper (6 trilhas tocando e 1 gravando) e saída. O reverb não
  liga com delay, flanger ou drum loop, então eles ficam de fora.
- **B, tudo ligado:** A mais delay e flanger. O HiChord recusa essa combinação ("FX LIMIT").
- **C, com vocoder:** o vocoder de 16 bandas no lugar de chorus, flanger e delay, como o
  firmware faz.

Os 12 osciladores usam o motor mais pesado que medimos, o FM de 2 operadores. Ele custa 2,6 vezes
a serra no P4.

## Método

1. **DSP próprio** (`bench/dsp/dsp.h`), escrito do zero, sem libm e sem alocação. Ele compila
   igual para Mac, Cortex-M7 e RISC-V. Inclui:
   - **vozes:** serra com PolyBLEP, FM de 2 operadores e sample com interpolação linear, cada uma
     com ADSR, vibrato e pan;
   - **efeitos:** SVF estéreo, delay estéreo de 1,36 s com tempo suavizado, chorus de 2 vozes por
     canal, flanger, tremolo, trance gate, drive com tanh racional e tape (wow, flutter, saturação,
     chiado e lo-fi);
   - **reverb:** 8 linhas realimentadas com leitura modulada e interpolação cúbica, na mesma
     classe de custo do ReverbSc;
   - **vocoder:** 16 bandas de biquads;
   - **bateria e looper:** bateria de 6 vozes de sample e looper em int16.
2. **Mac:** `host_bench` mede o tempo de cada módulo e de cada cenário, compilado sem vetorização,
   e grava 6 s do cenário A em WAV. Isso prova que a carga é áudio de verdade (sem NaN, com
   checksum) e dá o peso relativo dos módulos. No M1 Max o cenário A gasta 165 ns por amostra
   (0,79% do tempo real). Esse número não se transfere para os MCUs.
3. **Instruções por amostra:** o mesmo código é compilado com clang 23 `-O2` para Cortex-M7
   (`thumbv7em`, `fpv5-d16`) e para RV32IMAFC. As duas imagens rodam no emulador Unicorn 2.1.4,
   que registra o traço de instruções de cada bloco de 48 amostras.
4. **Ciclos do P4:** um modelo de núcleo em ordem que emite 1 instrução por ciclo e espera as
   dependências.
   - **Latência do FPU:** 3 ciclos. É o único valor que reproduz os 15,03 ciclos por amostra do
     biquad em assembly do esp-dsp (11 instruções por amostra).
   - **Load e desvio:** load de 1 ciclo e desvio previsto sem custo. São os valores que fazem o
     modelo bater com os ciclos publicados das versões ANSI (tabela abaixo).
   - **Conversões e comparações de float** (`fcvt`, `flt`, `fle`, `feq`): os kernels de
     calibração não as executam, e os cenários executam ~240 a 260 delas por amostra. O perfil
     calibrado supõe 3 ciclos; o conservador, 6.
   - **Perfil conservador:** load de 2 ciclos, desvio tomado de 1 ciclo, conversões de 6 ciclos e
     divisões mais lentas. Só a latência das conversões, de 3 para 6, leva o cenário A de 3494 para
     ~4150 ciclos por amostra.
5. **Ciclos do Daisy (Cortex-M7):** não achamos ciclos publicados de float no M7 para calibrar.
   Por isso o Daisy aparece como faixa:
   - **Limite pessimista:** o modelo de pipeline do Cortex-M7 que vem no `llvm-mca`. Ele parece
     pessimista: dá 7,25 ciclos por multiplicação-soma no dot product, quando a cadeia do
     acumulador permitiria ~3.
   - **Limite otimista:** um modelo de dupla emissão com latência 3 no FPU e 2 no load.
6. **Orçamento:** ciclos disponíveis por amostra = clock / 48 000. São 10 000 no Daisy a 480 MHz e
   8 333 por núcleo no P4 a 400 MHz.

### Calibração do modelo do P4

Ciclos publicados no P4: tabela do esp-dsp, coluna "ANSI Risc-V", `-O2`. Os laços são os mesmos,
recompilados por nós.

| Kernel | Instruções (nosso clang) | Modelo | Publicado | Erro |
| --- | --- | --- | --- | --- |
| dot product, 256 pontos (por ponto) | 6,10 | 6,10 | 6,11 | −0,1% |
| FIR 256 taps (por amostra) | 1570 | 1570 | 1569 | +0,1% |
| biquad (por amostra) | 19,0 | 24,0 | 21,0 | +14% |

O modelo erra para cima no biquad, que é só cadeia de dependências. Então, se houver viés, o P4
está superestimado.

### Ciclos por amostra de cada módulo

| Módulo | P4 (calibrado–conservador) | M7 (otimista–llvm-mca) |
| --- | --- | --- |
| 12 osciladores FM 2-op | 1572–2116 | 1510–2004 |
| 12 osciladores sample | 807–1038 | 668–888 |
| 12 osciladores serra | 596–830 | 538–761 |
| vocoder 16 bandas | 854–955 | 659–1043 |
| reverb | 754–828 | 533–797 |
| chorus | 327–414 | 240–334 |
| bateria (6 peças) | 271–345 | 245–311 |
| tape | 212–269 | 172–218 |
| drive | 121–155 | 114–122 |
| flanger | 125–149 | 104–143 |
| looper (6 + 1) | 111–124 | 88–129 |
| delay | 101–113 | 86–106 |
| tremolo | 66–85 | 50–73 |
| saída | 50–69 | 35–44 |
| filtro | 44–49 | 35–57 |
| trance gate | 32–38 | 18–23 |

No cenário A, o P4 executa 2232 instruções por amostra e o M7 2499. A diferença por ciclo vem de
o M7 emitir duas instruções por ciclo e o P4 uma.

### Conferência com o CoreMark

Para código inteiro (interface, lógica de controle), o H750 faz 2424 CoreMark a 480 MHz. O P4 faz
6,92 CoreMark/MHz nos dois núcleos, ou ~1384 por núcleo a 400 MHz, se a escala for linear (conta
nossa). Ou seja, em código inteiro um núcleo do P4 vale ~0,57 do Daisy. Em float ele fica entre 0,56 e 0,97, igual ou
melhor, porque a latência de 3 ciclos do FPU compensa a emissão simples. Colocar a interface
no segundo núcleo custa pouco.

## O que só se confirma com a placa na mão

1. **Ciclos reais dos dois chips.**
   - No Daisy, a faixa é larga (30–41% no cenário A a 480 MHz) porque não há ciclos de float
     publicados para calibrar.
   - No P4, o modelo bateu com 3 kernels, mas a nossa carga é maior que eles.
   - Basta medir o cenário A com o contador de ciclos (DWT no M7, `mcycle`/`esp_cpu_get_cycle_count`
     no P4).
2. **Clock e revisão do chip na placa comprada.** Chip v3.x roda a 400 MHz; v1.x, a 360 MHz. A
   Waveshare não informa qual usa.
3. **Memória.** O modelo supõe cache sempre acertando. Ficaram de fora:
   - as faltas nas linhas de atraso (SDRAM no Daisy; L2MEM/PSRAM no P4);
   - o looper em PSRAM;
   - a disputa entre os dois núcleos do P4.
   Pela nossa conta, cada uma custa poucos por cento, mas é estimativa.
4. **Compilador.** O firmware real sai do GCC (ESP-IDF e libDaisy), não do clang. As extensões da
   Espressif ficaram de fora: o laço por hardware (`esp.lp.setup`) tira o custo dos desvios, e o
   SIMD do P4 é só inteiro.
5. **Números subnormais.** O RISC-V não tem modo flush-to-zero. Se o FPU do P4 tratar subnormais
   devagar, o fim de cauda do reverb pode custar caro. O M7 tem modo FZ.
6. **Custo de dividir o áudio em dois núcleos:**
   - a sincronização entre as tarefas do FreeRTOS;
   - a latência extra de um bloco se as vozes forem calculadas um bloco à frente;
   - as interrupções de I2S/DMA, USB e tela.
7. **Latências que a calibração não fixa no P4:** conversões e comparações de float (3 a 6 ciclos
   nos perfis) e divisão (`fdiv`, `div`; o perfil conservador supõe 20 e 34). Elas explicam boa
   parte da largura da faixa do P4.
8. **Fora da CPU:**
   - a qualidade e a latência do codec (ES8311 nas placas do P4 contra o codec estéreo do Daisy);
   - o consumo de bateria.

## Como repetir

```bash
bench/dsp/build.sh                              # Mac + imagens M7 e P4 em build/bench
build/bench/host_bench x build/bench/cenario_A.wav
python3 -m venv build/venv && build/venv/bin/pip install unicorn
build/venv/bin/python bench/dsp/trace.py m7
build/venv/bin/python bench/dsp/trace.py p4
build/venv/bin/python bench/dsp/timing.py       # grava build/bench/timing.json
```

Ferramentas: o clang do Xcode, o LLVM do Homebrew (clang 23, `llvm-objdump`, `llvm-mca`), o
`rust-lld` do rustup como linker ELF e o Unicorn num venv dentro de `build/` (fora do git).

## Fontes

- Ciclos do esp-dsp no P4 e as fontes ANSI e assembly dos kernels:
  https://github.com/espressif/esp-dsp/blob/master/docs/en/esp-dsp-benchmarks.rst
- Clock por revisão do P4 (360 → 400 MHz no v3.x):
  https://documentation.espressif.com/esp32-p4-chip-revision-v3.x_user_guide_en.html
- Datasheet do P4 (caches, L2MEM, PSRAM, 6,92 CoreMark/MHz):
  https://documentation.espressif.com/esp32-p4_datasheet_en.html
- STM32H750, 2424 CoreMark a 480 MHz:
  https://www.st.com/en/microcontrollers-microprocessors/stm32h750-value-line.html
- Daisy a 400 MHz por padrão e 480 MHz com boost; cargas de módulos do DaisySP medidas no fórum:
  https://community.daisy.audio/t/optimizing-performance/5366
