Como a v2c (fileira de trás da largura do bloco, 1,5 / 1 / 1,5 passo), com chaves MX (Gateron Red) no centro de cada capa e as teclas da frente mais fundas que as de trás; caixa 1,9 mais alta que a v2 para a tecla 6 passar por cima da RJ45.

# Variante v2h-mx-largo

Externo: 127.0 × 110.5 × 32.4 mm (sem capas/joystick acima da tampa)
Cavidade: 123.0 × 106.5 × 28.4 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 48.4 mm do fundo externo

## Teclas MX na fileira de trás larga (v2h)

- **Caixa:** externo 127 × 110,5 × **32,4** de altura (v2: 30,5; +1,9). Do fundo externo ao topo das teclas da frente: 37,9. Topo da tampa em 30,4.
- **Tampa:** um poço só, retangular, do tamanho do bloco mais 0,6 por lado; nenhuma tira de tampa entre as teclas; entre as capas só o vão de 0,6; embaixo, a placa das chaves (o quadro-guia em PETG preto) em 23,2, que é o que aparece pelos vãos.
- **Alturas:** placa perfurada em 18,2 (0,3 acima da RJ45), placa das chaves em 23,2, topo da haste em 33,4. Teclas em repouso: frente 35,9 (5,5 acima da tampa), trás 34,9 (4,5); no fundo (−4): 31,9 (1,5) e 30,9 (0,5).
- **Por que +1,9:** com a 6 centrada (x 98,24), a carcaça de baixo dela vai até x 105,24, sobre a RJ45 (x ≥ 100,8, z até 17,9): a base dela, que é a face da placa perfurada, tem de ficar acima de 17,9. O novo arranjo não muda isso: a haste de trás anda 2,7 para trás e a carcaça continua sobre a RJ45 em Y (46,1–62,3).

### Proporção frente : trás

O bloco continua com 55,28 de fundo: frente + trás = 54,68. Fundo mínimo da capa de trás: carcaça de cima 15,7 + 2 paredes de 1,2 + 0,25 por lado = 18,6.

- **2:1 — 36,45 / 18,23: capa de trás com 15,83 por dentro para a carcaça de 15,7 (0,06 por lado); a da frente com 1,95u e canto a 20,72 da haste.** Descartada: a capa de trás não cabe (precisa de 18,6); e a da frente fica com o canto de uma 2u (20,73), onde a Cherry põe nivelador.
- **1,9:1 — 35,82 / 18,86: capa de trás com 16,46 por dentro para a carcaça de 15,7 (0,38 por lado); a da frente com 1,91u e canto a 20,45 da haste.** Descartada: a de trás cabe, mas a da frente fica a 98 % do canto de uma 2u: precisaria de nivelador nas 4 da frente, que cairia nas faixas dos pull-ups, e a Cherry não cota a altura da carcaça do nivelador sob a placa (a pilha não dá para conferir).
- **1,67:1 — 34,2 / 20,48: capa de trás com 18,08 por dentro para a carcaça de 15,7 (1,19 por lado); a da frente com 1,83u e canto a 19,74 da haste.** Descartada: entre 1,75u (sem nivelador em qualquer teclado) e 2u (com); sem referência para isso, só com teste físico.
- **Escolhida, 1,49:1 — 32,74 / 21,94: capa de trás com 19,54 por dentro para a carcaça de 15,7 (1,92 por lado); a da frente com 1,75u e canto a 19,11 da haste.** A da frente tem o passo de uma 1,75u (33,34 = 1,75 × 19,05), a de trás do meio fica quase quadrada (19,72 × 21,94) e as largas, retângulos de 29,88 × 21,94 (1,36:1). Se uma capa de teste de 36 de fundo não travar apertada no canto, é um número só (`mx_largo.FUNDO_FRENTE`).

### Hastes no centro e grade

- As hastes ficam no centro de cada capa, nos dois sentidos. A distância entre as fileiras é frente/2 + 0,6 + trás/2 = 27,94 = 11 furos para qualquer proporção: as duas fileiras continuam na grade e só andam 2,7 para trás em relação à v2c.
- Em X: passo de 20,32 (8 furos); a 4 a meio passo (4 furos); a 2 e a 6 centradas, a 5,08 (2 furos) das 1 e 7.
- O defeito da base (fileiras a 22,0 = 8,66 furos) não existe no bloco: aqui são 27,94. Nesta variante também os pull-ups (4 furos à frente e 6 atrás da haste; 6 atrás para não pegar o espaçador do multiplexador), os 4 resistores da borda da frente (7 furos à frente da fileira, a −1, 7, 12 e 17 furos da tecla 1) e o 33 Ω (11; 15 furos) caem nos furos.
- Fica fora da grade só o que é da chave: o terminal (−3,81; 2,54), a meio passo, como na v2e. A 6 vai girada 90° (terminais para −x): assim nada dela desce sobre a RJ45; o pino central fica a 0,6 da borda dela.

### Nivelador (estabilizador)

A guia da haste da MX não está em nenhum desenho, então a regra da gaveta (e ≤ L / 2μ) não dá um número absoluto. Ela foi calibrada pela prática: capas de 1u a 1,75u funcionam sem nivelador e a Cherry só vende kits de 1×2 para cima. Distância do canto até a haste (capas comuns com 18,2 de base, não verificado):

| Capa | Tamanho | Canto até a haste | Nivelador |
| --- | --- | --- | --- |
| 1u comum | 18,2 × 18,2 | 12,87 | não |
| 1,5u comum | 27,73 × 18,2 | 16,58 | não |
| 1,75u comum | 32,49 × 18,2 | 18,62 | não |
| 2u comum | 37,25 × 18,2 | 20,73 | sim (Cherry, kit 1×2, 0,94 pol) |
| Frente (1-3-5-7) | 19,72 × 32,74 | 19,11 | não: 0,49 acima da 1,75u (é 1,52 mais larga), 1,62 abaixo da 2u |
| Trás larga (2, 6) | 29,88 × 21,94 | 18,53 | não: abaixo da 1,75u |
| Trás do meio (4) | 19,72 × 21,94 | 14,75 | não |

Nenhuma tecla leva nivelador; o que fica para testar é a capa da frente apertada no canto (a primeira capa impressa serve). Com a frente de 36, o canto iria a 20,52 (99 % de uma 2u) e o nivelador de placa da Cherry (furos a 23,9 em Y) entraria nas 4 da frente, sobre a LiPo e o multiplexador, não sobre a RJ45.

- **Balanço:** a capa só toca a haste. Para encostar na vizinha teria de inclinar 5,23° (vão de 0,6 mais o recuo do cone, 0,59 no topo; giro estimado 3 acima da placa). A folga da haste não está em desenho.
- **Capas:** mesmo chapéu da v2e (raio 1,5, cone de 4°, borda de 0,6, parede de 1,2, teto 2,5 / 1,5), encaixe em cruz de 4,1 × 1,2 e 1,4 × 4,1 com 3,4 de fundo; a da 6 tem a cruz girada 90°. STLs: uma por tipo (frente; trás 2, 4 e 6).

### Folgas (medidas no modelo, em repouso salvo indicação)

- **LiPo:** o mais baixo sobre ela é `placa_teclas.porca`, 2,0 acima da reserva de inchaço (z 13,0), 3,0 acima da célula.
- **RJ45 (z até 17,9):** a carcaça de baixo da tecla 6 passa por cima dele (até x 105,2); por cima, o mais baixo é `chaves_teclas.corpo`, 0,3 acima (a placa perfurada tem o recorte da RJ45, 0,5 afastado dela); com a tecla 6 no fundo, a capa fica 5,6 acima.
- **DEV-KIT (P4) sob a fileira de trás:** o mais baixo das chaves (`chaves_teclas.poste`) fica 2,4 acima de `poe_pinos`; o que pende da placa perfurada (porcas, 33 Ω, multiplexador) fica 3,2 acima de `fpc` (`placa_teclas.terminal`).
- **Abaixo da folga do projeto:** a carcaça de baixo da 6 fica 0,3 acima da RJ45 (0,5 é a folga mínima do projeto). A RJ45 tem 13,3 acima da PCB da DEV-KIT (desenho da Waveshare), sobre pilares de 3,0. Com 0,5, a caixa subiria 2,1 em vez de 1,9.
- **Furo do pino central da 6:** Ø4,0 em x 98,24 vai até x 100,24; o recorte da RJ45 na placa perfurada começa em x 100,3: sobram 0,06. Fazer como entalhe aberto para o recorte (a chave fica presa na placa das chaves; o pino só centra).

### Cherry × Gateron, item a item

| Item | Cherry (2007 / MX2A) | Gateron G PRO 3.0 | Usado |
| --- | --- | --- | --- |
| Topo da carcaça acima da base | 0,46 pol = 11,7 | 11,60 | 11,6 |
| Placa à base da carcaça (PCB) | 0,197 +0,012 pol = 5,0 +0,3 | 5,00 | 5,0 |
| Haste acima da base | 0,60 pol = 15,2 | não cotada (≈ 15,2 na escala) | 15,2 |
| Terminais abaixo da base | 0,13 pol = 3,3 | não cotados (pino central 2,70) | 3,3, cortados a 3,1 |
| Recorte da placa | 0,551 ± 0,002 pol = 14,0 | 14,00 +0,05/−0,02 | 14,0 |
| Espessura da placa | 0,06 ± 0,004 pol = 1,5 | 1,50 +0,01/−0,05 | 1,5 |
| Curso total | 0,16 −0,015 pol = 4,0; MX2A 4 | 4,0 | 4,0 |
| Pré-curso | 0,08 ± 0,024 pol = 2,0; MX2A 2 | 2,0 ± 0,6 | — |
| Força | MX2A Red 45 cN | Red 45 ± 15 gf (loja; o desenho é da Black, 60) | — |
| Lado da carcaça de cima | MX2A 15,63 | 15,90 × 15,70 | 15,9 × 15,7 |
| Altura total | MX2A 18,5 (= 15,2 + 3,3) | 11,60 + 2,70 + haste | — |
| Layout da PCB | (−3,81; 2,54), (2,54; 5,08), centro Ø4 (grade de 0,05 pol) | o mesmo, grade de 1,27; furos Ø1,5, Ø1,7, Ø4,0 | igual |
| Cruz | não cotada | 4,00 × 1,10 / 1,30 | Gateron |

Concordam em tudo o que os dois desenhos cotam. Só a Cherry cota a haste e os terminais; só a Gateron cota a cruz, os furos e a carcaça de cima.

### Lista de peças: o que muda

- **Sai:** 7 SK3350 (chave tátil 12 × 12).
- **Entra:** 7 Gateron Red (MX, linear; compra ainda não confirmada pelo operador); 7 capas impressas (4 brancas, 3 pretas); o quadro-guia vira placa de 1,5 com 7 recortes de 14,0 (PETG preto); 5 espaçadores de 3,5 (impressos ou de náilon M2); parafusos M2 × 16 (até 15,4 do topo da tampa à porca).
- **Ficam:** os 7 pull-ups de 10 kΩ (a MX fecha para o GND como a SK3350), o multiplexador e a placa perfurada (furada para as chaves).

### Chave mecânica MX (Gateron Red; Cherry MX Red como referência) presa no quadro-guia, que vira a placa (plate)

Fontes: [cherry] Cherry, página 'MX Series Key Switch' de 22/01/2007 (cherrycorp.com/english/switches/key/mx.htm; cópia em media.onlinecomponents.com/productfiles/mf-che/cherry%20mx%20series%20key%20switch.pdf): alturas, placa, layout da PCB, recorte do nivelador; [mx2a] Cherry MX2A-L1NA (MX2A Red), datasheet em pim.cherry-world.net/datasheet/23121: curso 4, pré-curso 2, 45 cN, altura 18,5, 15,63 de lado (sem desenho); [gateron] Gateron G PRO 3.0 Black, KS-9A10B060NW-Y51, desenho de 30/04/2023 (gateron.com/pages/product-specification). A G PRO 3.0 Red não tem desenho publicado: mesma série e carcaça, outra mola (45 gf); [projeto] parâmetro de projeto (escolha nossa); [comunidade] convenção das capas MX comerciais, sem desenho oficial

| Parâmetro | Valor | Fonte | Como | Estado |
| --- | --- | --- | --- | --- |
| `chave_mx.HASTE` | 10.2 mm | cherry | topo da haste acima da face de cima da placa: 0,60 pol da PCB menos 0,197 pol da PCB à placa (a Gateron não cota; na escala do desenho dá o mesmo) | ok |
| `chave_mx.CARCACA_TOPO` | 6.6 mm | gateron | 11,60 (topo da carcaça acima da base) − 5,00; Cherry: 0,46 − 0,197 pol | ok |
| `chave_mx.PLACA_A_PCB` | 5 mm | gateron | 5,00 da face de cima da placa à base da carcaça, que assenta na PCB; Cherry: 0,197 +0,012 pol | ok |
| `chave_mx.TERMINAIS` | 3.3 mm | cherry | 0,13 pol abaixo da base; cortados a 1,5 abaixo da placa perfurada, como o resto do projeto | ok |
| `chave_mx.POSTE` | 2.7 mm | gateron | pino central 2,70 abaixo da base | ok |
| `chave_mx.POSTE_D` | 3.85 mm | gateron | pino central Ø3,85; furo Ø4,00 ± 0,10 | ok |
| `chave_mx.RECORTE` | 14 mm | gateron | recorte da placa 14,00 +0,05/−0,02; Cherry: 0,551 ± 0,002 pol, raio 0,3 máx. | ok |
| `chave_mx.PLACA_T` | 1.5 mm | gateron | placa de 1,50 +0,01/−0,05; Cherry: 0,06 ± 0,004 pol | ok |
| `chave_mx.CURSO` | 4 mm | gateron | curso total 4,0; Cherry 0,16 −0,015 pol; MX2A: 4 | ok |
| `chave_mx.PRE_CURSO` | 2 mm | gateron | 2,0 ± 0,6; Cherry 0,08 ± 0,024 pol; MX2A: 2 | ok |
| `chave_mx.CARCACA_X` | 15.9 mm | gateron | carcaça de cima 15,90 × 15,70 na base; MX2A: 15,63 | ok |
| `chave_mx.CARCACA_Y` | 15.7 mm | gateron | idem | ok |
| `chave_mx.CORPO` | 14 mm | gateron | carcaça de baixo 14,00 ± 0,05 (passa no recorte) | ok |
| `chave_mx.TRAVAS` | 14.9 mm | gateron | travas sob a placa: 14,90 | ok |
| `chave_mx.CRUZ` | 4 mm | gateron | cruz 4,00 +0,05/−0,1 nos dois sentidos | ok |
| `chave_mx.CRUZ_BARRA_Y` | 1.3 mm | gateron | barra no sentido Y: 1,30 ± 0,04 de largura | ok |
| `chave_mx.CRUZ_BARRA_X` | 1.1 mm | gateron | barra no sentido X: 1,10 ± 0,04 de espessura | ok |
| `chave_mx.CARCACA_TOPO_W` | 11 mm | projeto | largura do topo da carcaça, só para a vista (o desenho não cota) | **não verificado** |
| `chave_mx.ABERTURA` | 6 mm | comunidade | abertura no topo da carcaça por onde a haste da capa desce no fim do curso (não cotada) | **não verificado** |
| `chave_mx.HASTE_CAPA_D` | 5.5 mm | comunidade | haste da capa Ø5,5 em volta da cruz | **não verificado** |
| `chave_mx.ENCAIXE_PROF` | 3.4 mm | projeto | encaixe de 3,4: a haste da capa fica 0,2 acima da carcaça em repouso (a cruz sobe 3,6) | ok |
| `chave_mx.ENCAIXE_FOLGA` | 0.1 mm | projeto | encaixe 0,10 maior que a cruz em cada medida (4,10 × 1,20 e 1,40 × 4,10); ajustar com uma capa de teste | **não verificado** |
| `chave_mx.TETO_FRENTE` | 2.5 mm | projeto | teto das capas da frente sobre a haste: 1 a mais que as de trás, mesmo degrau de 1 entre as fileiras | ok |
| `chave_mx.TETO_TRAS` | 1.5 mm | projeto | teto das capas de trás | ok |
| `chave_mx.FOLGA_FUNDO` | 0.3 mm | projeto | parede da capa 0,3 acima da placa com a tecla no fundo | ok |
| `chave_mx.PLACA_PERF` | 16.3 mm | projeto | face de cima da placa perfurada (era 17,0): pontas dos terminais 0,2 e porcas 0,1 acima da reserva de inchaço da LiPo (13,0) | ok |

## Checagem de folgas
- nenhuma interferência ou exclusão violada

## Peças (caixa envolvente na cavidade)
- devkit: x[34.1, 122.5] y[43.2, 100.0] z[0.7, 20.8]
- lipo: x[47.5, 114.5] y[1.5, 41.5] z[-0.0, 12.0]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[12.4, 44.4]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[3.0, 23.0] y[28.0, 48.0] z[0.0, 8.6]
- mhcd42: x[29.5, 46.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[1.5, 33.1] y[48.5, 67.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[9.0, 20.5] y[93.1, 112.0] z[2.0, 12.0]
- jack_midi: x[21.5, 33.0] y[93.1, 112.0] z[2.0, 12.0]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[20.3, 46.4]
- funcao_1: x[31.5, 46.5] y[75.2, 100.0] z[20.5, 32.9]
- funcao_2: x[47.4, 62.4] y[75.2, 100.0] z[20.5, 32.9]
- funcao_3: x[63.4, 78.4] y[75.2, 100.0] z[20.5, 32.9]
- oled: x[78.3, 113.8] y[66.1, 99.6] z[17.0, 28.2]
- alto_falante: x[5.0, 25.0] y[68.0, 106.0] z[21.3, 28.1]
- tecla_1: x[32.5, 52.2] y[8.0, 40.7] z[27.5, 35.9]
- tecla_2: x[32.5, 62.4] y[41.3, 63.3] z[27.5, 34.9]
- tecla_3: x[52.8, 72.5] y[8.0, 40.7] z[27.5, 35.9]
- tecla_4: x[63.0, 82.7] y[41.3, 63.3] z[27.5, 34.9]
- tecla_5: x[73.1, 92.9] y[8.0, 40.7] z[27.5, 35.9]
- tecla_6: x[83.3, 113.2] y[41.3, 63.3] z[27.5, 34.9]
- tecla_7: x[93.5, 113.2] y[8.0, 40.7] z[27.5, 35.9]
- quadro_teclas: x[31.3, 119.8] y[2.0, 69.6] z[18.2, 28.4]
- chaves_teclas: x[34.4, 111.3] y[16.5, 60.3] z[15.1, 33.4]
- mux: x[29.3, 46.9] y[2.2, 42.8] z[8.0, 16.6]
- placa_teclas: x[29.0, 119.8] y[2.0, 69.6] z[11.1, 20.8]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; parafusos M2 da tampa até porcas sob a placa perfurada.
- Encoder sem o header em ângulo reto: os 5 fios saem por baixo da PCB, junto da aresta (a placa das teclas tem um recorte ali).
