A v2h com capas maiores: passo de 22,86 (9 furos, 1,2u) e fileiras 2,54 mais fundas, a mesma tampa (alto-falante em cima à esquerda, funções e OLED numa fileira atrás do bloco, encoder na coluna da esquerda, 3 teclas atrás de 4), com a Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5) e as regras da v2i (folga de 1,5 a 2,0, porcas M2 presas).

# Variante v2l-mx-espaco

Externo: 143.8 × 116.9 × 32.4 mm (sem capas/joystick acima da tampa)
Cavidade: 139.8 × 112.9 × 28.4 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 48.4 mm do fundo externo

## v2l: a v2h com capas maiores e margem em volta do bloco

- **Caixa:** externo **143,78 × 116,91 × 32,4** (L × P × A); cavidade 139,78 × 112,91 × 28,4; L/P = 1,23 (v2h: 127 × 110,5 × 32,4; +16,78 de largura, +6,41 de fundo, a mesma altura).
  - Largura: joystick + 2,0 + placa perfurada (95,66); a parede da direita vem da RJ45, que fica à direita da tecla 6 (1,97 de lado da carcaça de baixo dela, 2,0 na diagonal), com a DEV-KIT e as portas a 0,5 da parede, como na v2h.
  - Fundo: torres da frente do bloco a 2,0 da parede; bloco 60,36; atrás dele, as torres de trás (Ø7,4, 2,0 de cada lado) e a fileira das funções com 4 de fiação até a parede.
  - Altura: a da v2h; a RJ45 saiu de baixo da tecla 6 (abaixo).
- **Chave:** Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5), como na v2i; capas, placa das chaves (PETG preto) e um poço só, como na v2h.

### Teclas: v2h × v2l

| | v2h | v2l |
| --- | --- | --- |
| Passo entre as hastes da frente | 20,32 (8 furos, 1,07u) | 22,86 (9 furos, 1,2u) |
| Entre as fileiras (haste a haste) | 27,94 (11 furos) | 30,48 (12 furos) |
| Capa da frente (1-3-5-7) | 19,72 × 32,74 | 22,26 × 34,53 |
| Capas de trás largas (2, 6) | 29,88 × 21,94 | 32,42 × 25,23 |
| Capa de trás do meio (4) | 19,72 × 21,94 | 24,8 × 25,23 |
| Proporção frente : trás (fundo) | 1,49:1 | 1,37:1 |
| Bloco (capas) | 80,68 × 55,28 | 90,84 × 60,36 |
| Poço da tampa | 81,88 × 56,48 | 92,04 × 61,56 |
| Canto mais longe da haste (2u comum: 20,73) | 19,11 (frente) | 20,54 (frente e trás largas) |
| Placa perfurada | 85,5 × 63,28 | 95,66 × 68,36 (cabe na 8 × 12, deitada) |

- **Largura:** a placa perfurada manda: as hastes andam de furo em furo (2,54). O passo seguinte ao da v2h é o de 9 furos, 22,86 = 1,2u: +2,54 por tecla, o bloco +10,16. Os +3 a 4 sugeridos não caem na grade; 10 furos (+5,08 por tecla) deixariam o bloco 20,3 mais largo que o da v2h, o dobro.
- **Fundo:** as fileiras ficam a 12 furos (v2h: 11), +2,54. A divisão frente/trás deixa a capa da frente e as de trás largas com o mesmo canto até a haste, 20,54, abaixo do de uma 2u (20,73), onde a Cherry põe nivelador. Com +2,54 em cada fileira (35,28 / 24,48), o canto da frente iria a 20,86, além do de uma 2u.
- **Risco:** 99,09 % do canto de uma 2u (v2h: 92,19 %). A v2h descartou 98 % por pedir nivelador: imprimir uma capa da frente e uma de trás larga e apertar no canto antes de fechar o resto. Se travar, a saída sem nivelador é voltar as fileiras para 11 furos com o passo novo (frente 22,26 × 32,74, canto 19,82; a caixa 2,54 menos funda).
- **Grade:** passo de 9 furos; a 2 e a 6 com a haste no centro a 2 e a 25 furos da 1; a 4 a 13,5 furos (meio furo em X: o terminal (−3,81; 2,54) dela cai num furo e o (2,54; 5,08) entre dois, o contrário das outras). A 6 continua girada 90°, como na v2h. Pull-ups a 4 furos à frente e 6 atrás da haste (no meio entre as carcaças das fileiras); resistores da borda da frente e 33 Ω na grade.

### Margens na tampa (do poço das teclas)

| Até | v2h | v2l |
| --- | --- | --- |
| Frente | 9,4 | 12,8 |
| Direita | 11,22 | 16,34 |
| Atrás | 10,02 | 10,4 |
| Esquerda | 9,7 | 11,2 |

Frente e direita: até a borda externa. Atrás: até o furo da função ou a janela da OLED mais perto. Esquerda: até o furo do joystick ou do encoder.

### RJ45: o defeito da v2h

Na v2h a carcaça de baixo da tecla 6 ficava 0,35 acima da RJ45 (topo em 17,85). Duas saídas:

| Saída | Folga 1,5 | Folga 2,0 |
| --- | --- | --- |
| Subir a caixa (a RJ45 continua sob a tecla 6) | +1,15 → 33,55 | +1,65 → 34,05 |
| Tirar a RJ45 de baixo da tecla 6 (v2l) | +0 → 32,4 | +0 → **32,4** |

Escolhida a que não sobe: a DEV-KIT continua deitada com as portas na parede da direita, e a RJ45 fica 1,97 à direita da carcaça da tecla 6 (2,0 na diagonal, ela está 0,35 abaixo). Custa largura: a DEV-KIT anda com a parede. A placa perfurada tem o recorte da RJ45 e das USB-A a 2,0; a parede da direita tem as aberturas delas (a v2h não tinha).

Largura: subindo, a cavidade poderia ter uns 135,9 (o fundo: berço da HW-189, PCM5102, LiPo e a torre, com 2,0 entre si; conta, não montada) em vez de 139,78: a v2l troca 3,9 de largura por 1,65 de altura.

### Conectores da DEV-KIT: o que fica acima de cada um

| Conector | Acima dele (em planta) | Folga na vertical |
| --- | --- | --- |
| rj45 | `quadro_teclas.quadro` | 3,85 |
| usb_a | nada | — |
| hdr40 | `funcao_2.hdr_pino` | 9,98 |
| usbc | `chaves_teclas.poste` | 8 |
| fpc | `chaves_teclas.terminal` | 4,87 |
| poe | `placa_teclas.placa` | 3,55 |
| jmp | `oled.pcb` | 12,65 |
| spk | `oled.pcb` | 16,25 |
| sh4 | `placa_teclas.placa` | 7,8 |
| sh2 | `placa_teclas.cabeca_parafuso` | 6,2 |
| microsd | `placa_teclas.cabeca_parafuso` | 12 |

### Folgas críticas (menor folga entre corpos)

| Par | v2h | v2l |
| --- | --- | --- |
| RJ45 | 0,35 (`chaves_teclas.corpo`) | 2 (`placa_teclas.placa`) |
| USB-A | 1,17 (`quadro_teclas.quadro`) | 2 (`quadro_teclas.quadro`) |
| DEV-KIT (P4) | 0,35 (`chaves_teclas.corpo`) | 2 (`quadro_teclas.quadro`) |
| Carcaças das chaves | 0,35 (`devkit.rj45`) | 2 (`devkit.rj45`) |
| Placa perfurada | 0,5 (`devkit.rj45`) | 2 (`lipo_reserva.inchaco`) |
| LiPo (célula) | 0,5 (`paredes.paredes`) | 2 (`paredes.paredes`) |
| LiPo (reserva de inchaço) | 0,5 (`paredes.paredes`) | 1,5 (`paredes.paredes`) |
| Multiplexador | 0,5 (`chaves_teclas.terminal`) | 2 (`pcm5102.pcb`) |
| Jacks | 1 (`jack_midi.corpo`) | 2 (`jack_midi.corpo`) |
| Joystick | 0,75 (`placa_teclas.placa`) | 1,6 (`paredes.paredes`) |
| Encoder | 0,5 (`alto_falante.corpo`) | 2 (`alto_falante.corpo`) |
| OLED | 0,3 (`funcao_3.capa`) | 2,02 (`funcao_3.capa`) |

Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes e tampa entram como corpos.

### Pares abaixo de 2 na v2l

| Par | Folga | Por quê |
| --- | --- | --- |
| capa × capa e capa × poço da tampa (20 pares) | 0,6 | o vão de 0,6 do arranjo pedido |
| `paredes.paredes` × `lipo_reserva.inchaco` | 1,5 | é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede |
| `ky023.hdr_pino` × `paredes.paredes` | 1,6 | entre 1,5 e 2,0 |
| `devkit.usb_a_0` × `quadro_teclas.quadro` | 2 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `usb_a.usb_a_0` | 2 | entre 1,5 e 2,0 |
| `placa_teclas.cabeca_parafuso` × `lipo_reserva.inchaco` | 2 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `paredes.paredes` | 2 | entre 1,5 e 2,0 |

### Fios

Fio 26 AWG de silicone, Ø1,4 (valor típico; não verificado), 1,54 mm²; ocupação do feixe 0,5 (não verificado).

| Feixe | Fios | Área pedida | Onde passa | Área livre |
| --- | --- | --- | --- | --- |
| Teclas → multiplexador (7 sinais, GND, 3,3 V) | 9 | 27,7 mm² | descida atrás da placa perfurada, x 31,48–49,08, sobre o multiplexador | 70 mm² em planta |
| Tampa → header (OLED 4, funções 5, encoder 5, alto-falante 2) | 16 | 49,3 mm² | faixa atrás da descida, x 30,5–58,38, y 87–112,41, z 14–20,3 | 160 mm² de seção |

As duas são exclusões na checagem (`fios_bloco_descida`, `fios_tampa_faixa`). Os 7 fios do multiplexador ao header vão pelo fundo, por cima da borda esquerda da DEV-KIT. Nenhum canal precisou alargar a caixa: a descida cabe entre a placa perfurada e a fileira da tampa, e a faixa, sob as funções.

### Maiores vazios internos

Caixas vazias numa grade de 1 mm sobre as caixas envolventes de cada sólido e de cada exclusão; a de cima não conta na de baixo.

| # | Volume | Tamanho (x × y × z) | Onde | Por que existe |
| --- | --- | --- | --- | --- |
| 1 | 12,8 cm³ | 58 × 22 × 10 (x 59–117, y 81–103, z 10–20) | sobre a DEV-KIT, sob as funções e a OLED | a fileira fica na tampa (funções a partir de 20,5, OLED de 17,0); embaixo, fora do header e das portas, a DEV-KIT só tem peças baixas (até 10,2) |
| 2 | 11,7 cm³ | 10 × 45 × 26 (x 130–140, y 8–53, z 0–26) | no fundo, entre módulos | área do fundo que sobra |
| 3 | 11,7 cm³ | 57 × 41 × 5 (x 1–58, y 23–64, z 7–12) | sobre o MH-CD42, a PCM5102 e o multiplexador | os módulos do fundo são baixos (4 a 7,6); em cima, o joystick desce até 12,4 e a placa perfurada (terminais) até 15,1 |

Nenhum diminui a caixa se for preenchido: a largura vem do bloco e da RJ45 ao lado dele, o fundo do bloco e da fileira da tampa, a altura da v2h.

### Torres da tampa

- 4 parafusos nos cantos, todos a 4,5 / 4,5 das paredes de dentro. O canto de trás à direita fica sobre a USB-A de trás e o canto da DEV-KIT (a PCB a 3,36 da parede de trás): uma torre do fundo ali, a 2,0 das USB-A e do canto da PCB, pediria a cavidade com 119,31 de fundo (+6,4). Por isso a torre desse canto é **suspensa**: a torre Ø7 e o quadrante até as duas paredes, só de z 22,76 a 26,2 (3,44 de altura), fundida nas paredes de trás e da direita; a face de baixo fica 2 acima de `devkit.usb_a_1` (topo das USB-A em z 20,76) e a PCB da DEV-KIT 18,21 abaixo dela.
  - Porca M2 num sextavado com piso de 0,6 (3 camadas) e rasgo para a esquerda (para dentro da caixa); entre a porca e o topo da torre, 1,04 de plástico (o que segura o aperto; nas outras torres, 1,5). Parafuso **M2 × 6** de cima: rosca dentro da porca 1,6 (a porca inteira, 4 fios), a ponta 0,26 abaixo da porca e 0,44 acima da face de baixo da torre: não sai dela (2,44 acima das USB-A). Um M2 × 8 passaria 0,44 acima das USB-A.
  - Imprimir: a face de baixo da torre suspensa é um balanço de 8 × 8 preso em duas paredes: suporte só embaixo dela (o fundo da caixa fica livre ali). Não há espaço para rampa de 45°: logo abaixo estão a USB-A e a parede da direita com a abertura dela.
  - A torre do meio da parede da direita (y 48,05, a da v2l anterior) saiu: com os 4 cantos presos ela não segura nada a mais; a parede da direita fica como a da esquerda, um parafuso em cada ponta.
- Bloco: 4 torres na tampa, como na v2k: 2 na frente (x 18,5 e 72,3 do bloco, entre os resistores da borda) e 2 atrás (x 24 e 44, à direita da descida dos fios e à esquerda da OLED).

### Montagem à mão

- **Soldas sob a placa perfurada:** o mais perto de um terminal é terminal de chave × r33_3w, a 2.
- **Chave de fenda (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo):**
  - canto_1 (x 4,5, y 4,5): 15 até `ky023.tampa_saia`
  - canto_2 (x 135,28, y 4,5): 13,19 até `tecla_7.capa`
  - canto_3 (x 4,5, y 108,41): 31,24 até `funcao_1.capa`
  - canto_4 (x 135,28, y 108,41): 38,51 até `tecla_6.capa`
  - bloco_1 (x 52,5, y 5,7): 60,86 até `placa_teclas.r33_3w`
  - bloco_2 (x 106,3, y 5,7): 80,65 até `placa_teclas.r33_3w`
  - bloco_3 (x 58, y 77,46): 7,11 até `placa_teclas.r33_3w`
  - bloco_4 (x 78, y 77,46): 23,7 até `placa_teclas.terminal`
  - devkit_1 (x 54,78, y 57,05): 3,54 até `devkit.usbc_uart`
  - devkit_2 (x 112,78, y 57,05): 3,46 até `devkit.poe_plastico`
  - devkit_3 (x 54,78, y 106,05): 3,6 até `devkit.hdr40_plastico`
  - devkit_4 (x 112,78, y 106,05): 3,6 até `devkit.hdr40_plastico`
- **LiPo:** sai por cima com a tampa aberta. Reserva de inchaço em x 62,78–129,78, y 1,5–43,5.

### Parafusos e porcas (só M2 do kit)

Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø4,0 × 1,6) e porca sextavada M2 (ISO 4032 / DIN 934: s = 4,0, m = 1,6; passo 0,4, ISO 261). Cada porca fica num sextavado impresso de 4,2 com rasgo de lado: entra de lado com pinça, não gira e não cai; entre ela e a peça presa ficam 1,2 a 1,6 de plástico, que seguram o aperto.

| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |
| --- | --- | --- | --- | --- | --- | --- |
| M2 × 8 | 3 | torre do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,6 | 1,6 (a porca inteira) | 1,8 (4,5 fios) |
| M2 × 6 | 1 | torre suspensa do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,14 | 1,6 (a porca inteira) | 0,26 (0,7 fios) |
| M2 × 10 | 4 | bloco das teclas na torre da tampa | de baixo | placa perfurada 1,6 + espaçador 3,5 + placa das chaves 1,5 + base da torre 1,2 | 1,6 (a porca inteira) | 0,6 (1,5 fios) |
| M2 × 6 | 4 | DEV-KIT no pilar | de cima | PCB da DEV-KIT 1,55 + topo do pilar 1,2 | 1,6 (a porca inteira) | 1,65 (4,1 fios) |

**Kit:** M2 × 6: 5 de 10; M2 × 8: 3 de 10; M2 × 10: 4 de 10; M2 × 12: 0 de 10; porcas: 12 de 50.

**Sem M2 (ou sem parafuso):**

- DEV-KIT: os furos são Ø3,0 (desenho da Waveshare, para M2,5). O M2 passa com 0,5 de folga por lado e a cabeça de Ø4,0 apoia num anel de 0,5 em volta do furo: segura a placa parada; uma arruela M2 (fora do kit) daria mais apoio.
- Encoder KY-040: preso pela porca da própria bucha, que vem com ele. Jacks PJ-324: porca M6 de cada jack. Gangorra: encaixe de pressão.
- Joystick (furos Ø3,2, para M3), OLED (Ø2,5), funções, HW-189, PCM5102, TDA1308 e MH-CD42: berço impresso ou fita, como na base (berços ainda não modelados); fora da conta do kit. O M2 passa nos furos do joystick e do OLED, se um dia forem parafusados.
- Multiplexador: fita de espuma. Placa das chaves e placa perfurada: as 7 chaves prendem uma na outra; os 4 M2 do bloco passam pelas duas.

### Lista de peças: o que muda

- Em relação à v2h: as 7 chaves passam a ser a Redragon (como na v2i); capas maiores (os 4 STLs novos); a placa das chaves maior (`placa_chaves_mx.stl`); a placa perfurada de 95,66 × 68,36, ainda cortada de uma 8 × 12; caixa e tampa novas (`caixa.stl`, `tampa.stl`).
- Parafusos e porcas M2 do kit (tabela acima); nada novo a comprar.

### Ordem de montagem

1. Imprimir caixa, tampa (com as 4 torres do bloco), a placa das chaves (PETG preto) e as 7 capas; antes, uma capa da frente e uma de trás larga para o teste do canto.
2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres da caixa (a do canto de trás à direita na torre suspensa, entrando pela esquerda), 4 nos pilares da DEV-KIT, 4 nas torres da tampa.
3. Placa perfurada: 8 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo; chaves na placa das chaves, descer a perfurada, virar e soldar; soldar os 9 fios (compridos, até o multiplexador).
4. Fundo: HW-189 no berço, MH-CD42, TDA1308, PCM5102, LiPo (sem ligar), multiplexador com fita; gangorra e jacks com as porcas.
5. DEV-KIT de cima nos pilares (4 × M2 × 6), portas nas aberturas da parede da direita; fios do multiplexador ao header.
6. Tampa de cabeça para baixo: encoder, alto-falante, funções e OLED; o bloco nas torres, 4 × M2 × 10 pela placa perfurada.
7. Tampa em pé atrás da caixa: fios da tampa pela faixa até o header; os do bloco descem atrás da placa até o multiplexador; LiPo no MH-CD42.
8. Fechar a tampa: 3 × M2 × 8 nos cantos e 1 × M2 × 6 no de trás à direita (o mais curto; um M2 × 8 ali desce até 0,44 das USB-A); encaixar as capas.

### Não verificado

- O canto das capas (20,54, 99 % de uma 2u): teste com a capa impressa (acima).
- Torre suspensa: o piso de 0,6 sob a porca e o balanço impressos com suporte; o aperto do M2 × 6 sobre 1,04 de plástico (conferir na primeira caixa).
- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102).
- Diâmetro do fio (1,4) e ocupação do feixe (0,5).
- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.
- As pendências da chave e da capa são as da v2h (abaixo).

### Chave: Redragon Tiger A118L-PC

- **Do vendedor (Amazon B0FQYZDMXK, não verificado):** haste em cruz MX, linear, 3 pinos (sem pinos plásticos de fixação), POM, lente difusora para LED SMD, 50 ± 5 gf (60 gf no fim), curso total 3,5 ± 0,3, pré-curso 2,0 ± 0,5. A Gateron Red sai da compra.
- **Fixação:** placa de 1,5 com recorte de 14,0, o padrão MX do desenho da Cherry (0,06 ± 0,004 pol e 0,551 ± 0,002 pol; a Gateron cota o mesmo). Os 3 pinos (pino central e 2 terminais) entram nos furos da placa perfurada nas posições do padrão MX; sem pinos plásticos, não há furo para eles.
- **Fim do curso (medido nas capas do modelo):** a capa é a mesma desenhada para 4,0; com 3,5 ela para mais alto:

| Curso | Saia da capa até a placa das chaves | Topo da frente acima da tampa | Topo de trás acima da tampa |
| --- | --- | --- | --- |
| 3,2 | 2,8 | 2,3 | 1,3 |
| 3,5 (nominal) | 2,5 | 2 | 1 |
| 3,8 | 2,2 | 1,7 | 0,7 |
| 4 (Gateron, para comparar) | 2 | 1,5 | 0,5 |

- **Medidas que vêm do padrão MX, não da Redragon** (a Redragon não publica desenho): não medidas; medir na peça quando chegar. Os desenhos da Cherry e da Gateron continuam como fonte do padrão MX (tabela Cherry × Gateron abaixo).

| Medida | Valor | Fonte do padrão | Estado |
| --- | --- | --- | --- |
| Topo da haste acima da placa | 10,2 | Cherry 0,60 − 0,197 pol | não medido; medir na peça quando chegar |
| Topo da carcaça acima da placa | 6,6 | Gateron 11,60 − 5,00 | não medido; medir na peça quando chegar |
| Placa à base da carcaça (face da placa perfurada) | 5 | Cherry 0,197 pol; Gateron 5,00 | não medido; medir na peça quando chegar |
| Terminais abaixo da base | 3,3 | Cherry 0,13 pol | não medido; medir na peça quando chegar |
| Pino central abaixo da base / diâmetro | 2,7 / Ø3,85 | Gateron | não medido; medir na peça quando chegar |
| Carcaça de cima | 15,9 × 15,7 | Gateron (MX2A: 15,63) | não medido; medir na peça quando chegar |
| Carcaça de baixo / travas | 14 / 14,9 | Gateron | não medido; medir na peça quando chegar |
| Cruz / barras | 4 / 1,1 e 1,3 | Gateron | não medido; medir na peça quando chegar |
| Posição dos 3 pinos (centro Ø4, T1 −3,81; 2,54, T2 2,54; 5,08) | padrão MX | Cherry e Gateron | não verificado; segue o padrão MX pela descrição do vendedor |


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
- devkit: x[50.9, 139.3] y[52.8, 109.5] z[0.7, 20.8]
- lipo: x[62.8, 129.8] y[2.5, 42.5] z[-0.0, 12.0]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[12.4, 44.4]
- usbc_painel: x[0.3, 22.8] y[10.0, 28.0] z[2.0, 6.9]
- tda1308: x[25.3, 45.3] y[2.0, 22.0] z[0.0, 8.6]
- mhcd42: x[2.0, 19.0] y[30.4, 55.4] z[0.0, 4.0]
- pcm5102: x[25.3, 56.9] y[24.0, 42.5] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[65.4, 81.7] z[2.3, 18.6]
- jack_audio: x[10.0, 21.5] y[99.5, 118.4] z[2.0, 12.0]
- jack_midi: x[23.5, 35.0] y[99.5, 118.4] z[2.0, 12.0]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[20.3, 46.4]
- funcao_1: x[33.4, 48.4] y[84.1, 108.9] z[20.5, 32.9]
- funcao_2: x[50.4, 65.4] y[84.1, 108.9] z[20.5, 32.9]
- funcao_3: x[67.4, 82.4] y[84.1, 108.9] z[20.5, 32.9]
- oled: x[84.4, 119.8] y[75.0, 108.5] z[17.0, 28.2]
- alto_falante: x[5.0, 25.0] y[69.5, 107.5] z[21.3, 28.1]
- tecla_1: x[34.0, 56.3] y[11.4, 45.9] z[29.2, 35.9]
- tecla_2: x[34.0, 66.4] y[46.5, 71.8] z[29.2, 34.9]
- tecla_3: x[56.9, 79.1] y[11.4, 45.9] z[29.2, 35.9]
- tecla_4: x[67.0, 91.8] y[46.5, 71.8] z[29.2, 34.9]
- tecla_5: x[79.7, 102.0] y[11.4, 45.9] z[29.2, 35.9]
- tecla_6: x[92.4, 124.8] y[46.5, 71.8] z[29.2, 34.9]
- tecla_7: x[102.6, 124.8] y[11.4, 45.9] z[29.2, 35.9]
- quadro_teclas: x[32.8, 126.0] y[2.0, 81.2] z[18.2, 23.2]
- chaves_teclas: x[37.2, 121.7] y[20.8, 67.1] z[15.1, 33.4]
- placa_teclas: x[30.5, 126.2] y[2.7, 80.5] z[11.1, 20.8]
- mux: x[31.5, 49.1] y[44.5, 85.0] z[0.0, 7.6]
- porcas_tampa: x[50.2, 108.6] y[3.7, 79.5] z[24.4, 26.0]
- porcas_fundo: x[2.2, 137.6] y[2.5, 110.4] z[0.2, 25.1]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; parafusos M2 da tampa até porcas sob a placa perfurada.
- Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira atrás do bloco.
- DEV-KIT como na v2h (deitada, portas na parede da direita), agora com as aberturas da RJ45 e das USB-A; a RJ45 fica à direita da tecla 6, não embaixo dela.
