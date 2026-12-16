Como a v2a (fileira de trás com 3 teclas a meio passo), com chaves mecânicas MX (Gateron Red): o quadro-guia vira a placa, as chaves soldam na placa perfurada, as capas impressas encaixam na cruz. Caixa igual à da v2; as teclas sobem mais acima da tampa (4 de curso).

# Variante v2e-mx

Externo: 127.0 × 110.5 × 30.5 mm (sem capas/joystick acima da tampa)
Cavidade: 123.0 × 106.5 × 26.5 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 46.5 mm do fundo externo

## Teclas MX (Gateron Red)

- **Caixa:** igual à da v2, externo 127 × 110,5 × 30,5 (altura); com as teclas, 36 do fundo externo ao topo das da frente (o joystick continua sendo o ponto mais alto). Topo da tampa em 28,5. O que muda são as alturas sob a tampa: placa perfurada em 16,3 (era 17,0), placa das chaves (quadro) em 21,3, topo da haste em 31,5.
- **Topo das teclas:** frente 34 (5,5 acima da tampa), trás 33 (4,5 acima). No fundo (−4): frente 30 (1,5 acima), trás 29 (0,5 acima): o dedo não chega na borda do poço.
- **Fixação:** o quadro-guia vira a placa das chaves (recorte 14,0, placa 1,5, as duas medidas da Cherry e da Gateron) e os terminais soldam na placa perfurada, 5,0 abaixo da face de cima da placa (Cherry 0,197 pol). As 2 placas mais os 4 postes formam um sanduíche: os pull-ups já estão na placa perfurada e não há fio por chave.
- **Grade de 2,54 (centro da chave num furo):** pino central (0; 0) na grade, furar Ø4,0; terminal (2,54; 5,08) na grade, alargar para Ø1,5; terminal (−3,81; 2,54) a meio passo em X (1,27 fora): furo de Ø1,5 entre 2 furos da placa (une os 2 pads; nenhum deles é usado); pinos plásticos (±5,08; 0) na grade, mas cortados (modo 3 pinos), porque a placa das chaves já alinha. A fileira de trás vai girada 180° (terminais para a frente), longe do conector PoE da DEV-KIT.
- **Capa:** 19,72 × 27,34, mesmo chapéu do bloco (raio 1,5, cone de 4°, borda de 0,6); parede de 1,2 que desce até 25,6 (4,3 acima da placa, 0,3 no fundo); teto de 2,5 (frente) e 1,5 (trás) sobre a haste; haste Ø5,5 com encaixe em cruz de 4,1 × 1,2 e 1,4 × 4,1, 3,4 de fundo (cruz da Gateron 4,00 × 1,10 / 1,30 ± 0,04; folga de 0,1 por medida, a acertar numa capa de teste: FDM costuma fechar furos). Imprime de cabeça para baixo (topo na mesa, STL já virado).
- **Balanço e travamento (frente e trás, 1 passo):** a capa só toca a haste, sem guia no quadro: não há gaveta para travar. Para encostar na vizinha a capa teria de inclinar 5,23° (vão de 0,6 mais o recuo do cone, 0,59 no topo, girando 3 acima da placa, dentro da carcaça: estimativa); a folga da haste não está em nenhum desenho, então isso fica para conferir com as chaves na mão. O canto fica a 16,85 da haste (a aresta de trás a 13,67), abaixo do limite em que a Cherry põe nivelador (kits só de 1×2 para cima, tabela 'Leveling mechanism kits').

### Teclas largas da v2c com MX (não modelada)

- **Centradas (sem nivelador):** 29,88 × 27,34 = 1,57 × 1,44 unidades de 19,05: abaixo do 1×2 da Cherry, não precisam de nivelador. A 2 cabe; a 6 centrada (x 98,24) põe a carcaça de baixo até x 105,2 sobre a RJ45 (x ≥ 100,8, z até 17,9): a base dela teria de subir a 18,2, 1,9 acima da placa perfurada desta variante.
- **Chave 5,08 para dentro (onde está na v2c), sem nivelador:** aresta de fora a 20,02 da haste, mais que a meia largura de uma tecla 2u (19,05): pela regra da Cherry precisa de nivelador; sem ele, apertar na aresta de fora faz a capa girar na haste (a conta de travamento pede o comprimento da guia da haste, que nenhum desenho dá).
- **Com nivelador de placa (Cherry, kit 1×2, A = 0,94 pol = 23,9 entre os furos, recorte 0,262 × 0,53 pol):** na 6, o furo da direita cai em x 106,9–113,5, sobre a RJ45, e a carcaça do nivelador desce abaixo da placa (o desenho não cota quanto): de novo a placa perfurada teria de subir ~1,9.
- **Resultado:** a fileira de trás larga funciona com MX só com tudo 1,9 mais alto (teclas 7,4 / 6,4 acima da tampa, ou a caixa 1,9 mais alta mantendo 5,5 / 4,5). Por isso esta variante sai da v2a.

### Folgas (medidas no modelo, em repouso salvo indicação)

- **LiPo:** o mais baixo sobre ela é `placa_teclas.porca`, 0,1 acima da reserva de inchaço (z 13,0), 1,1 acima da célula.
- **RJ45 (z até 17,9):** a carcaça de baixo da tecla 6 termina em x 100,2, 0,7 antes dele; por cima, o mais baixo é `quadro_teclas.quadro`, 1,9 acima (a placa perfurada tem o recorte da RJ45, 0,5 afastado dela); com a tecla 6 no fundo, a capa fica 3,8 acima.
- **DEV-KIT (P4) sob a fileira de trás:** o mais baixo das chaves (`chaves_teclas.terminal`) fica 3,0 acima de `fpc`; o que pende da placa perfurada (porcas, 33 Ω, multiplexador) fica 1,3 acima de `fpc` (`placa_teclas.terminal`).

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
- **Entra:** 7 Gateron Red (MX, linear; compra ainda não confirmada pelo operador); 7 capas impressas (4 brancas, 3 pretas); o quadro-guia vira placa de 1,5 com 7 recortes de 14,0 (PETG preto); 4 espaçadores de 3,5 (impressos ou de náilon M2); parafusos M2 × 16 (até 15,4 do topo da tampa à porca).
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
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[10.5, 42.5]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[3.0, 23.0] y[28.0, 48.0] z[0.0, 8.6]
- mhcd42: x[29.5, 46.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[1.5, 33.1] y[48.5, 67.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[9.0, 20.5] y[93.1, 112.0] z[2.0, 12.0]
- jack_midi: x[21.5, 33.0] y[93.1, 112.0] z[2.0, 12.0]
- ky040: x[4.5, 36.5] y[48.5, 67.5] z[18.4, 44.5]
- funcao_1: x[31.5, 46.5] y[75.2, 100.0] z[18.6, 31.0]
- funcao_2: x[47.4, 62.4] y[75.2, 100.0] z[18.6, 31.0]
- funcao_3: x[63.4, 78.4] y[75.2, 100.0] z[18.6, 31.0]
- oled: x[78.3, 113.8] y[66.1, 99.6] z[15.1, 26.4]
- alto_falante: x[5.0, 25.0] y[68.0, 106.0] z[19.4, 26.2]
- tecla_1: x[32.5, 52.2] y[8.0, 35.3] z[25.6, 34.0]
- tecla_2: x[42.7, 62.4] y[35.9, 63.3] z[25.6, 33.0]
- tecla_3: x[52.8, 72.5] y[8.0, 35.3] z[25.6, 34.0]
- tecla_4: x[63.0, 82.7] y[35.9, 63.3] z[25.6, 33.0]
- tecla_5: x[73.1, 92.9] y[8.0, 35.3] z[25.6, 34.0]
- tecla_6: x[83.3, 103.0] y[35.9, 63.3] z[25.6, 33.0]
- tecla_7: x[93.5, 113.2] y[8.0, 35.3] z[25.6, 34.0]
- quadro_teclas: x[31.3, 114.4] y[2.0, 64.5] z[16.3, 26.5]
- chaves_teclas: x[34.4, 111.3] y[13.8, 57.5] z[13.2, 31.5]
- mux: x[29.3, 46.9] y[2.2, 42.8] z[6.1, 14.7]
- placa_teclas: x[29.0, 114.5] y[2.0, 66.0] z[9.2, 18.9]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; parafusos M2 da tampa até porcas sob a placa perfurada.
