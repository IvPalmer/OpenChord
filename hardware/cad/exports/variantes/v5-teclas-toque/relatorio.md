Acordes de toque (MPR121) no arranjo da v4 (coluna alinhada, caixa 6 mais larga); topo da tampa em 27 (base 28,5).

# Variante v5-teclas-toque

Externo: 133.0 × 110.5 × 29.0 mm (sem capas/joystick acima da tampa)
Cavidade: 129.0 × 106.5 × 25.0 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 45.0 mm do fundo externo

## Teclas de toque

- **Detecção: MPR121 (opção A).** Um módulo de 12 canais no I²C que já existe (GPIO7/8, com o OLED): 2 fios de sinal até a DEV-KIT, limiar e linha de base por canal ajustáveis no firmware, 5 canais de sobra. Fica sob a tampa, junto dos eletrodos: os 7 fios de eletrodo são curtos e não se mexem quando a caixa abre (fio que se mexe muda a capacitância de base); só alimentação e I²C descem para o fundo.
- **Opção B (7× TTP223B), não modelada:** 7 placas com 3 fios cada até o multiplexador (C0–C6), sensibilidade fixa por um capacitor em cada placa e calibração só ao ligar (dedo na tecla ao ligar = tecla presa).
- **Marca tátil: rebaixo de 0,5** na área de cada tecla, com a borda em rampa de 1. Ele mesmo afina a tampa para 1,5 sobre o eletrodo, e a borda guia o dedo sem nada acima da tampa. A borda elevada precisaria de suporte (a tampa imprime de cabeça para baixo, face de cima na mesa) e pega sujeira; o rebaixo também sai com o fundo em ponte nessa posição: imprimir uma tampa de teste.
- **Material:** tampa em PETG (ou PLA), sem carga condutiva (nada de fibra de carbono nem metálico); eletrodo de fita de cobre com adesivo condutivo, porque aceita solda do fio direto na fita (a de alumínio não aceita).
- **Sai:** SK3350, capas, quadro-guia, placa das teclas e o CD74HC4067 (o divisor da bateria vai direto num ADC, GPIO20 ou 22).

### Módulo MPR121, 12 canais capacitivos em I²C (SmartKits, R$ 27,90)

Fontes: [smartkits] SmartKits, R$ 27,90: a loja não publica medidas; [adafruit] Adafruit 1982 (MPR121 breakout): 'Dimensions: 33mm x 19mm x 2mm', na Core Electronics (https://core-electronics.com.au/adafruit-12-key-capacitive-touch-sensor-breakout-mpr121.html); [projeto] envelope de projeto

| Parâmetro | Valor | Fonte | Como | Estado |
| --- | --- | --- | --- | --- |
| `mpr121.PCB_L` | 33 mm | adafruit | 33 do Adafruit 1982; o da SmartKits não tem cota | **não verificado** |
| `mpr121.PCB_W` | 22 mm | projeto | 22: cobre os 19 do Adafruit e o envelope de ≈30 × 22 | **não verificado** |
| `mpr121.PCB_T` | 1.6 mm | projeto | espessura não publicada | **não verificado** |
| `mpr121.COMP_H` | 1.5 mm | projeto | componentes SMD sob a PCB (envelope) | **não verificado** |
| `mpr121.FITA` | 1 mm | projeto | fita dupla-face de espuma até a tampa | ok |
| `mpr121.PAD_BORDA` | 1.3 mm | adafruit | fileiras de pads a ≈1,3 das arestas longas, passo 2,54 (foto) | **não verificado** |

### Teclas de toque: rebaixo na tampa e eletrodo de fita de cobre por baixo

Fontes: [projeto] parâmetros de projeto; [fita] fita de cobre com adesivo condutivo (0,05–0,1 de espessura nas listagens comuns; a comprar)

| Parâmetro | Valor | Fonte | Como | Estado |
| --- | --- | --- | --- | --- |
| `toque.ELETRODO_T` | 0.1 mm | fita | cobre e adesivo: envelope de 0,1 | **não verificado** |
| `toque.ELETRODO_RECUO` | 1 mm | projeto | 1 para dentro da borda da tecla (sob o fundo do rebaixo): 4 entre eletrodos vizinhos | ok |
| `toque.REBAIXO` | 0.5 mm | projeto | rebaixo na face de cima: a tampa de 2 fica com 1,5 sobre o eletrodo | ok |
| `toque.RAMPA` | 1 mm | projeto | borda do rebaixo em rampa de 1 (≈27°): o fundo tem o tamanho do eletrodo | ok |
| `toque.FIO_D` | 1.6 mm | projeto | fio de 26–28 AWG com isolamento, colado sob a tampa (envelope) | ok |
| `toque.SOLDA_H` | 1.5 mm | projeto | solda do fio na fita: envelope 3 × 3 × 1,5 | ok |
| `toque.BUS_Y` | 0.1 mm | projeto | feixe dos fios logo atrás da fileira de trás (0,1 além da borda da tecla) | ok |

## Checagem de folgas
- nenhuma interferência ou exclusão violada

## Peças (caixa envolvente na cavidade)
- devkit: x[40.1, 128.5] y[43.2, 100.0] z[0.7, 20.8]
- lipo: x[53.5, 120.5] y[1.5, 41.5] z[-0.0, 12.0]
- ky023: x[3.0, 30.0] y[4.5, 46.5] z[9.0, 41.0]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[3.0, 23.0] y[28.0, 48.0] z[0.0, 8.6]
- mhcd42: x[35.5, 52.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[1.5, 33.1] y[48.5, 67.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[9.0, 20.5] y[93.1, 112.0] z[2.0, 12.0]
- jack_midi: x[21.5, 33.0] y[93.1, 112.0] z[2.0, 12.0]
- funcao_1: x[37.5, 52.5] y[75.2, 100.0] z[17.1, 29.5]
- funcao_2: x[53.4, 68.4] y[75.2, 100.0] z[17.1, 29.5]
- funcao_3: x[69.4, 84.4] y[75.2, 100.0] z[17.1, 29.5]
- oled: x[84.3, 119.8] y[66.1, 99.6] z[13.6, 24.9]
- alto_falante: x[6.4, 26.4] y[68.0, 106.0] z[17.9, 24.7]
- ky040: x[5.9, 37.9] y[48.5, 67.5] z[16.9, 43.0]
- eletrodos: x[39.5, 116.8] y[9.0, 48.5] z[24.9, 25.0]
- mpr121: x[46.6, 79.7] y[51.7, 73.7] z[20.9, 25.0]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
- Acordes de toque: rebaixo de 0,5 na tampa (fica 1,5 sobre o eletrodo), fita de cobre colada por baixo, MPR121 sob a tampa atrás das teclas, no I²C do OLED (GPIO7/8).
- Sem a placa das teclas: os 7 pull-ups saem; 10 kΩ do jack, divisor da bateria (direto num ADC), 10 Ω, 5,1 kΩ e 33 Ω 3 W vão em linha nos fios, com termorretrátil (fios não são modelados).
