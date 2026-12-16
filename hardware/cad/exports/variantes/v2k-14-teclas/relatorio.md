A v2i com 14 teclas: um segundo bloco de 7 Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5) (fileira de trás larga, 32,74 / 21,94, poço próprio, placa das chaves preta) à direita do primeiro, sobre a DEV-KIT. A DEV-KIT fica girada 90° como na v2i, com as portas atrás do segundo bloco, abertas na parede de trás, e o header de 40 pinos sob o canal de fios entre os dois blocos.

# Variante v2k-14-teclas

Externo: 221.2 × 112.7 × 32.4 mm (sem capas/joystick acima da tampa)
Cavidade: 217.2 × 108.7 × 28.4 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 48.4 mm do fundo externo

## v2k: 14 teclas, o 2º bloco sobre a DEV-KIT

- **Caixa:** externo **221,2 × 112,7 × 32,4** (L × P × A); cavidade 217,2 × 108,7 × 28,4; L/P = 1,96 (v2i: 207,66 × 112 × 32,4).
  - Largura: joystick + 2 + bloco 1 (placa perfurada 85,5) + 2 + canal de 9,7 sobre o header + 2 + bloco 2 (85,5) + 2 da parede. Os blocos perderam as torres dos lados (ficaram 2 na frente e 2 atrás em cada um).
  - Profundidade: a da v2i (108) + 0,7: os blocos foram 3,4 para trás para as torres da frente caberem, e a fiação atrás das funções (4) chega na parede.
  - Altura: a da v2i. O 2º bloco fica sobre a DEV-KIT, mas a USB-A, a RJ45 e o header ficam fora dele (conta na seção seguinte); embaixo dele só há peças baixas: a menor folga na vertical é 6,3 (`chaves_teclas_2.terminal` sobre `devkit.sh4_i3c`).
- **Chave:** Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5), nos dois blocos; teclas, capas e placa das chaves iguais às da v2i (fileira de trás larga, 32,74 / 21,94, um poço por bloco, vão de 0,6, placa preta).

### Altura se o 2º bloco ficasse sobre as portas

O que desce mais no bloco são os terminais das chaves, em 15,1 (a placa perfurada fica em 16,6). Para passar sobre cada peça:

| Sobre | Topo | A caixa sobe (1,5 / 2,0 de folga) | Altura externa (1,5 / 2,0) |
| --- | --- | --- | --- |
| USB-A (topo) | 20,76 | 7,16 / 7,66 | 39,56 / 40,06 |
| RJ45 (topo) | 17,85 | 4,25 / 4,75 | 36,65 / 37,15 |
| fiação soldada no header (ponta do pino + folga da solda) | 17,05 | 3,45 / 3,95 | 35,85 / 36,35 |
| **v2k (portas atrás do bloco, header no canal)** | — | 0 | **32,4** |

Com o bloco sobre as USB-A, a caixa iria a cerca de 40. A estimativa de ~34 (1,6 a mais) só vale para o que tiver até 14,7 de topo sob o bloco: não passa sobre nenhuma das três. Por isso a alternativa: a DEV-KIT fica girada 90° como na v2i, mas com as portas a 0,5 da parede de trás, atrás do 2º bloco (a placa perfurada a 14,68 das USB-A e a 17,84 da RJ45), e o header de 40 pinos sob o canal entre os blocos, 2,0 em planta da placa perfurada do 2º bloco.

### Arranjo

- **DEV-KIT:** girada 90° (portas para a parede de trás, header virado para o 1º bloco), x 121,66–177,66, y 20,2–108,2. Na v2i as portas ficavam 9,8 para dentro da parede de trás, sem abertura; agora ficam a 0,5, com aberturas do tamanho de cada porta + 0,25 por lado e a exclusão dos plugues para fora.
- **2º bloco:** tecla 8 em x 133,2, y 11,4; as teclas na mesma linha das do 1º. A placa perfurada e a placa das chaves têm um recorte na frente à direita, para a torre do canto (como na v2j).
- **Tampa:** joystick e encoder na coluna da esquerda, alto-falante atrás do encoder (como na v2i); 3 funções e OLED numa fileira atrás do 1º bloco, com as capas no eixo da área visível. Atrás do 2º bloco a tampa fica sem módulo: na faixa das portas, nada passa a 2 da USB-A (topo em 20,76) abaixo da tampa (28,4).
- **Fundo:** LiPo sob a fileira da frente do 1º bloco; TDA1308 atrás dela, sob o 33 Ω; multiplexador sob a fileira de trás, com a ponta direita sob a descida dos fios; HW-189, MH-CD42 e gangorra na coluna da esquerda; jacks na parede de trás; PCM5102 sob o 2º bloco, à direita da DEV-KIT.

### Conectores da DEV-KIT: o que fica acima de cada um

| Conector | Acima dele (em planta) | Folga na vertical |
| --- | --- | --- |
| rj45 | nada | — |
| usb_a | nada | — |
| hdr40 | nada | — |
| usbc | `placa_teclas_2.terminal` | 7,6 |
| fpc | `placa_teclas_2.placa` | 6,37 |
| poe | nada | — |
| jmp | nada | — |
| spk | nada | — |
| sh4 | `chaves_teclas_2.terminal` | 6,3 |
| sh2 | `placa_teclas_2.placa` | 7,8 |
| microsd | `chaves_teclas_2.terminal` | 12,1 |

### Elétrica: canais do multiplexador (CD74HC4067)

No modelo (`parts/teclas.py`): C0–C6 = graus 1–7 do 1º bloco, C9 = divisor da bateria; livres: C7, C8, C10–C15.

| Teclas | Canais |
| --- | --- |
| 1–7 (1º bloco) | C0–C6 |
| 8–14 (2º bloco) | C7, C8, C10, C11, C12, C13, C14 |
| divisor da bateria | C9 |
| livre | C15 |

Cada tecla do 2º bloco fecha o seu canal para o GND, com um pull-up de 10 kΩ na 2ª placa perfurada (7 no total). O firmware pula o C9 na varredura das teclas.

### Folgas críticas (menor folga entre corpos)

| Par | v2i | v2k |
| --- | --- | --- |
| RJ45 | 9,03 (`tampa.tampa`) | 8,55 (`tampa.tampa`) |
| USB-A | 7,64 (`tampa.tampa`) | 5,64 (`tampa.tampa`) |
| DEV-KIT (P4) | 7,64 (`tampa.tampa`) | 2,04 (`mux.mux_pcb`) |
| LiPo (célula) | 2,5 (`paredes.paredes`) | 2,5 (`paredes.paredes`) |
| LiPo (reserva de inchaço) | 1,5 (`paredes.paredes`) | 1,5 (`paredes.paredes`) |
| Multiplexador | 2 (`lipo_reserva.inchaco`) | 2 (`lipo_reserva.inchaco`) |
| Jacks | 2 (`jack_midi.corpo`) | 2 (`jack_midi.corpo`) |
| Encoder | 2 (`alto_falante.corpo`) | 2 (`alto_falante.corpo`) |
| OLED | 2,52 (`funcao_3.capa`) | 2,02 (`funcao_3.capa`) |
| Placa perfurada do 2º bloco | — | 2 (`paredes.paredes`) |

Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes e tampa entram como corpos.

### Pares abaixo de 2 na v2k

| Par | Folga | Por quê |
| --- | --- | --- |
| capa × capa e capa × poço da tampa (36 pares, nos 2 blocos) | 0,6 | o vão de 0,6 do arranjo pedido |
| `alto_falante.cabo` × `paredes.paredes` | 1,15 | é o fio do alto-falante (no modelo, um toco reto de 8 atrás do corpo); ele dobra. O corpo fica 8 mais longe da parede |
| `paredes.paredes` × `lipo_reserva.inchaco` | 1,5 | é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede |
| `ky023.hdr_pino` × `paredes.paredes` | 1,6 | entre 1,5 e 2,0 |
| `tda1308.pcb` × `lipo_reserva.inchaco` | 2 | entre 1,5 e 2,0 |
| `placa_teclas.cabeca_parafuso` × `lipo_reserva.inchaco` | 2 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `paredes.paredes` | 2 | entre 1,5 e 2,0 |
| `quadro_teclas_2.quadro` × `paredes.paredes` | 2 | entre 1,5 e 2,0 |

### Canal e fios

- **Canal:** entre os blocos, sobre o header: x 118–127,7 (9,7 de largura), y 25,3–80,1, z 17,05–27,9 (da fiação soldada no header até 0,5 da tampa; exclusão na checagem).
- **Descida dos fios das teclas:** os 9 de cada bloco cruzam o canal e descem entre a 1ª placa perfurada e a DEV-KIT até o multiplexador: x 116,5–121,16, y 45,5–63,1 (exclusões `fios_blocos_travessa` e `fios_blocos_descida`).
- **Fios da tampa para o fundo:** OLED 4, funções 5, encoder 5, alto-falante 2 (até o header) e 9 + 9 dos blocos (até o multiplexador): **34 fios**.
- **Cálculo:** fio 26 AWG de silicone, Ø1,4 (valor típico; não verificado), 1,54 mm²; ocupação 0,5 (não verificado) → 34 × 1,54 / 0,5 = **104,7 mm²**. Altura livre no canal 10,85 → largura **9,65**, arredondada para 9,7 (o header com 2,0 de cada lado pediria 9,08).
- **Descida:** os 18 fios das teclas pedem 55,4 mm²; a descida tem 82 mm² em planta.

### Maiores vazios internos

Caixas vazias numa grade de 1 mm sobre as caixas envolventes de cada sólido e de cada exclusão; a de cima não conta na de baixo.

| # | Volume | Tamanho (x × y × z) | Onde | Por que existe |
| --- | --- | --- | --- | --- |
| 1 | 42,2 cm³ | 64 × 33 × 20 (x 54–118, y 76–109, z 0–20) | no fundo, atrás do 1º bloco, sob as funções e a OLED | a profundidade vem da tampa (bloco + fileira OLED/funções atrás dele; alto-falante atrás do encoder); no fundo, atrás do bloco, só os jacks |
| 2 | 30,2 cm³ | 90 × 56 × 6 (x 128–218, y 8–64, z 9–15) | sob o 2º bloco, sobre a DEV-KIT | a altura do 2º bloco é a do 1º (mesma tampa), que fica sobre a LiPo; sob ele, os componentes da DEV-KIT são baixos (FPC até 10,2) |
| 3 | 27 cm³ | 31 × 30 × 29 (x 178–209, y 77–107, z 0–29) | atrás do 2º bloco, à direita da DEV-KIT, do fundo à tampa | o 2º bloco (85,5) é mais largo que a DEV-KIT (56): à direita dela, atrás do bloco, nada precisa de lugar; na tampa, ao lado da faixa das portas |

Nenhum diminui a caixa se for preenchido: a largura vem do joystick + 2 blocos + canal, a profundidade do bloco + fileira OLED/funções, a altura do 1º bloco sobre a LiPo (o 2º acompanha, na mesma tampa).

### Montagem à mão

- **Soldas sob as placas perfuradas:** o mais perto de um terminal é terminal de chave × r33_3w, a 2 (1º bloco) e terminal de resistor × cabeca_parafuso, a 9,88 (2º bloco).
- **Chave de fenda (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, DEV-KIT com a tampa aberta, blocos com a tampa de cabeça para baixo):**
  - canto_1 (x 4,5, y 4,5): 15 até `ky023.tampa_saia`
  - canto_2 (x 212,7, y 4,5): 7,01 até `tecla_14.capa`
  - canto_3 (x 4,5, y 104,2): 25,4 até `funcao_1.capa`
  - canto_4 (x 212,7, y 104,2): 37,56 até `tecla_13.capa`
  - bloco_1 (x 51,5, y 5,7): 57,42 até `placa_teclas.r33_3w`
  - bloco_2 (x 104, y 5,7): 77,39 até `placa_teclas.r33_3w`
  - bloco_3 (x 42, y 72,38): 3,76 até `placa_teclas.r33_3w`
  - bloco_4 (x 58, y 72,38): 6,99 até `placa_teclas.r33_3w`
  - devkit_1 (x 174,16, y 23,7): 3,54 até `devkit.usbc_uart`
  - devkit_2 (x 174,16, y 81,7): 3,46 até `devkit.poe_plastico`
  - devkit_3 (x 125,16, y 23,7): 3,6 até `devkit.hdr40_plastico`
  - devkit_4 (x 125,16, y 81,7): 3,6 até `devkit.hdr40_plastico`
  - bloco2_1 (x 150,7, y 5,7): livre
  - bloco2_2 (x 203,2, y 5,7): livre
  - bloco2_3 (x 141,2, y 72,38): 87 até `placa_teclas.terminal`
  - bloco2_4 (x 211,2, y 72,38): livre
- **LiPo:** sai por cima com a tampa aberta. Reserva de inchaço em x 30,5–97,5, y 1,5–43,5.

### Parafusos e porcas (só M2 do kit)

Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø4,0 × 1,6) e porca sextavada M2 (ISO 4032 / DIN 934: s = 4,0, m = 1,6; passo 0,4, ISO 261). Cada porca fica num sextavado impresso de 4,2 com rasgo de lado: entra de lado com pinça, não gira e não cai; entre ela e a peça presa ficam 1,2 a 1,6 de plástico, que seguram o aperto.

| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |
| --- | --- | --- | --- | --- | --- | --- |
| M2 × 8 | 4 | torre do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,6 | 1,6 (a porca inteira) | 1,8 (4,5 fios) |
| M2 × 10 | 4 | bloco das teclas na torre da tampa | de baixo | placa perfurada 1,6 + espaçador 3,5 + placa das chaves 1,5 + base da torre 1,2 | 1,6 (a porca inteira) | 0,6 (1,5 fios) |
| M2 × 6 | 4 | DEV-KIT no pilar | de cima | PCB da DEV-KIT 1,55 + topo do pilar 1,2 | 1,6 (a porca inteira) | 1,65 (4,1 fios) |
| M2 × 10 | 4 | 2º bloco na torre da tampa | de baixo | placa perfurada 1,6 + espaçador 3,5 + placa das chaves 1,5 + base da torre 1,2 | 1,6 (a porca inteira) | 0,6 (1,5 fios) |

**Kit:** M2 × 6: 4 de 10; M2 × 8: 4 de 10; M2 × 10: 8 de 10; M2 × 12: 0 de 10; porcas: 16 de 50.

**Sem M2 (ou sem parafuso):**

- DEV-KIT: os furos são Ø3,0 (desenho da Waveshare, para M2,5). O M2 passa com 0,5 de folga por lado e a cabeça de Ø4,0 apoia num anel de 0,5 em volta do furo: segura a placa parada; uma arruela M2 (fora do kit) daria mais apoio.
- Encoder KY-040: preso pela porca da própria bucha, que vem com ele. Jacks PJ-324: porca M6 de cada jack. Gangorra: encaixe de pressão.
- Joystick (furos Ø3,2, para M3), OLED (Ø2,5), funções, HW-189, PCM5102, TDA1308 e MH-CD42: berço impresso ou fita, como na base (berços ainda não modelados); fora da conta do kit. O M2 passa nos furos do joystick e do OLED, se um dia forem parafusados.
- Multiplexador: fita de espuma. Placa das chaves e placa perfurada: as 7 chaves prendem uma na outra; os 4 M2 do bloco passam pelas duas.

### Lista de peças: o que entra em relação à v2i

- 7 Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5) a mais (14 no total).
- 7 capas impressas a mais (4 brancas, 3 pretas; os mesmos STLs das capas).
- 7 resistores de 10 kΩ 1/4 W (pull-ups do 2º bloco).
- 1 placa perfurada 8 × 12 a mais: a placa de um bloco (85,5 × 63,3) não cabe duas vezes na mesma.
- 1 placa das chaves a mais (PETG preto, `placa_chaves_mx_2.stl`, com o recorte da torre do canto).
- 9 fios do 2º bloco ao multiplexador (7 sinais, GND, 3,3 V), uns 15 cm cada com a folga para abrir a tampa (estimativa; medir na montagem).
- 4 parafusos M2 × 10 e 4 porcas M2 a mais, do kit.

### Ordem de montagem

1. Imprimir caixa, tampa (com as 8 torres dos blocos), as 2 placas das chaves (PETG preto) e as 14 capas.
2. Porcas M2 nos sextavados, de lado, com pinça: 4 nos cantos, 4 nos pilares da DEV-KIT, 8 nas torres da tampa.
3. Placa perfurada 1: 8 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo. Placa 2: 7 × 10 kΩ.
4. Em cada bloco: chaves na placa das chaves, descer a perfurada com os 3 pinos de cada chave nos furos, virar e soldar; soldar os 9 fios (compridos, até o multiplexador).
5. Fundo: HW-189 no berço, MH-CD42, LiPo (sem ligar), TDA1308, multiplexador com fita, PCM5102; gangorra e jacks com as porcas.
6. DEV-KIT de cima nos pilares (4 × M2 × 6), portas contra as aberturas da parede de trás; 7 fios do multiplexador ao header pelo fundo.
7. Tampa de cabeça para baixo: encoder, alto-falante, funções e OLED; os 2 blocos nas torres, 8 × M2 × 10 pelas placas perfuradas.
8. Tampa em pé atrás da caixa: os fios da tampa descem pelo canal até o header; os 18 das teclas cruzam o canal e descem ao lado da DEV-KIT até o multiplexador; LiPo no MH-CD42.
9. Fechar a tampa, 4 × M2 × 8 nos cantos; encaixar as capas.

### Não verificado

- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102).
- Diâmetro do fio (1,4) e ocupação do feixe (0,5).
- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.
- As pendências da chave e da capa são as da v2h (abaixo).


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
- **Entra:** 7 Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5); 7 capas impressas (4 brancas, 3 pretas); o quadro-guia vira placa de 1,5 com 7 recortes de 14,0 (PETG preto); 4 espaçadores de 3,5 (impressos ou de náilon M2); 4 parafusos M2 × 10 de baixo até as porcas presas nas torres da tampa (tabela de parafusos acima).
- **Ficam:** os 7 pull-ups de 10 kΩ (a MX fecha para o GND como a SK3350), o multiplexador e a placa perfurada (furada para as chaves).

### Medidas do padrão MX usadas para a Redragon Tiger A118L-PC (desenhos da Cherry e da Gateron)

Para a Redragon, todas as medidas de chave desta tabela vêm do padrão MX: não medidas; medir na peça quando chegar. A posição dos 3 pinos: não verificado; segue o padrão MX pela descrição do vendedor. Placa de 1,5 e recorte de 14,0: padrão MX (desenho da Cherry).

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
- devkit: x[121.7, 178.4] y[19.9, 108.2] z[0.7, 20.8]
- lipo: x[30.5, 97.5] y[2.5, 42.5] z[-0.0, 12.0]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[12.4, 44.4]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[30.5, 50.5] y[45.5, 65.5] z[0.0, 8.6]
- mhcd42: x[2.0, 19.0] y[29.4, 54.4] z[0.0, 4.0]
- pcm5102: x[180.4, 212.0] y[45.5, 64.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[64.4, 80.7] z[2.3, 18.6]
- jack_audio: x[28.5, 40.0] y[95.3, 114.2] z[2.0, 12.0]
- jack_midi: x[42.0, 53.5] y[95.3, 114.2] z[2.0, 12.0]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[20.3, 46.4]
- funcao_1: x[27.0, 42.0] y[79.8, 104.6] z[20.5, 32.9]
- funcao_2: x[44.0, 59.0] y[79.8, 104.6] z[20.5, 32.9]
- funcao_3: x[61.0, 76.0] y[79.8, 104.6] z[20.5, 32.9]
- oled: x[78.0, 113.4] y[70.7, 104.2] z[17.0, 28.2]
- alto_falante: x[5.0, 25.0] y[69.5, 107.5] z[21.3, 28.1]
- tecla_1: x[34.0, 53.7] y[11.4, 44.1] z[29.2, 35.9]
- tecla_2: x[34.0, 63.9] y[44.7, 66.7] z[29.2, 34.9]
- tecla_3: x[54.3, 74.0] y[11.4, 44.1] z[29.2, 35.9]
- tecla_4: x[64.5, 84.2] y[44.7, 66.7] z[29.2, 34.9]
- tecla_5: x[74.6, 94.4] y[11.4, 44.1] z[29.2, 35.9]
- tecla_6: x[84.8, 114.7] y[44.7, 66.7] z[29.2, 34.9]
- tecla_7: x[95.0, 114.7] y[11.4, 44.1] z[29.2, 35.9]
- quadro_teclas: x[32.8, 115.9] y[2.0, 76.1] z[18.2, 23.2]
- chaves_teclas: x[35.9, 112.8] y[19.9, 63.7] z[15.1, 33.4]
- placa_teclas: x[30.5, 116.0] y[2.7, 75.4] z[11.1, 20.8]
- tecla_8: x[133.2, 152.9] y[11.4, 44.1] z[29.2, 35.9]
- tecla_9: x[133.2, 163.1] y[44.7, 66.7] z[29.2, 34.9]
- tecla_10: x[153.5, 173.2] y[11.4, 44.1] z[29.2, 35.9]
- tecla_11: x[163.7, 183.4] y[44.7, 66.7] z[29.2, 34.9]
- tecla_12: x[173.8, 193.6] y[11.4, 44.1] z[29.2, 35.9]
- tecla_13: x[184.0, 213.9] y[44.7, 66.7] z[29.2, 34.9]
- tecla_14: x[194.2, 213.9] y[11.4, 44.1] z[29.2, 35.9]
- quadro_teclas_2: x[132.0, 215.2] y[2.0, 76.1] z[18.2, 23.2]
- chaves_teclas_2: x[135.1, 212.0] y[19.9, 63.7] z[15.1, 33.4]
- placa_teclas_2: x[129.7, 215.2] y[2.7, 75.4] z[15.0, 20.8]
- mux: x[79.2, 119.7] y[45.5, 63.1] z[0.0, 7.6]
- porcas_tampa: x[39.7, 213.5] y[3.7, 74.4] z[24.4, 26.0]
- porcas_fundo: x[2.2, 215.0] y[2.5, 106.2] z[0.2, 24.6]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; parafusos M2 da tampa até porcas sob a placa perfurada.
- Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira atrás do 1º bloco.
- DEV-KIT girada 90° como na v2i, sob o 2º bloco: USB-A e RJ45 na parede de trás, atrás do bloco; o header de 40 pinos sob o canal de fios entre os blocos.
