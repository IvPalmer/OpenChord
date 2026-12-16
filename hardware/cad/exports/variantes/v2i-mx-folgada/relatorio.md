Como a v2h com a Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5) (as mesmas teclas MX, a fileira de trás larga, 32,74 / 21,94, um poço só, a placa das chaves preta), com folga mínima de 1,5 entre corpos (alvo 2,0), nada sobre conectores e montagem à mão: a DEV-KIT sai de baixo do bloco para a direita, com um canal de fios de 10 entre os dois.

# Variante v2i-mx-folgada

Externo: 207.7 × 112.0 × 32.4 mm (sem capas/joystick acima da tampa)
Cavidade: 203.7 × 108.0 × 28.4 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 48.4 mm do fundo externo

## v2i: o arranjo da v2h com folga para montar à mão

- **Caixa:** externo **207,66 × 112 × 32,4**; cavidade 203,66 × 108 × 28,4 (v2h: 127 × 110,5 × 32,4; cavidade 123 × 106,5 × 28,4).
  - X +80,66: 8 para afastar o bloco do joystick e do encoder; o resto é a DEV-KIT de lado (56 de PCB, girada 90°), o canal de fios de 10 e 2 de folga de cada lado.
  - Y +1,5: o alto-falante, atrás do encoder, ficava a 0,5 dele e não tinha para onde ir.
  - Z igual à v2h: com a LiPo sob a fileira da frente, a placa perfurada em 18,2 deixa 2,0 entre o que desce dela (cabeças dos M2 e terminais) e a reserva de inchaço; mais alto não ganha nada.
- **Chave:** Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5). As teclas como na v2h: fileira de trás larga (1,5 / 1 / 1,5), frente 32,74 / trás 21,94, hastes no centro, um poço só na tampa, nenhuma tampa entre as teclas, só o vão de 0,6 entre as capas e a placa das chaves preta embaixo. A única mudança nelas: a saia da capa ficou 1,7 mais curta (por dentro do poço), desenhada para parar 2,0 acima da placa com 4,0 de curso (na v2h, 0,3); com os 3,5 da Redragon sobra mais (abaixo).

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

### O que mudou

- **DEV-KIT:** sai de baixo do bloco. Girada 90°, à direita: USB-A e RJ45 para a parede de trás, o header de 40 pinos virado para o canal. Nenhuma tecla, chave ou placa fica sobre um conector dela; a placa perfurada perdeu o recorte da RJ45.
- **Canal de fios:** x 132,88–142,88, y 9–99, do fundo até 0,5 da tampa (exclusão na checagem: nada entra nele). Passam ali os fios da placa das teclas e da tampa até o header de 40 pinos, com folga para abrir a tampa.
- **Multiplexador:** sai de baixo da placa perfurada (cobria as soldas da tecla 1) e vai para o fundo, sob a fileira de trás, colado com fita de espuma, CI para cima.
- **TDA1308:** sai de baixo do joystick (ficava a 1,1 da HW-189) para o fundo, ao lado da PCM5102.
- **Fixação do bloco:** os postes viram 4 torres da tampa (Ø7,4, a 2,0 das capas: esquerda, direita e 2 atrás), com a porca presa dentro; o M2 × 10 entra por baixo da placa perfurada e passa pelo espaçador e pela placa das chaves. Nenhuma cabeça de parafuso aparece na tampa perto das teclas. Os 2 espaçadores da frente saíram: as 7 chaves já prendem uma placa na outra.
- **Funções e OLED:** 2,5 entre os módulos (v2h: 0,95 entre as capas e 0,3 até o OLED).
- **Jacks:** 2,0 entre eles e da torre de trás. **LiPo:** 2,0 do MH-CD42 e da parede da frente.
- **Furos:** sem entalhes; nenhum furo a menos de 1 de uma aresta: os M2 do bloco a 1,8 da borda da placa perfurada e 2,8 da placa das chaves; os furos das chaves e dos resistores a 2,8 ou mais; os sextavados das porcas deixam 1,07 de parede nas torres dos cantos (Ø7) e 1,27 nas torres da tampa e nos pilares (Ø7,4).

### Folgas críticas (menor folga entre corpos, v2h → v2i)

| Par | v2h | v2i |
| --- | --- | --- |
| RJ45 | 0,35 (`chaves_teclas.corpo`) | 9,03 (`tampa.tampa`) |
| DEV-KIT (P4) | 0,35 (`chaves_teclas.corpo`) | 7,64 (`tampa.tampa`) |
| LiPo (célula) | 0,5 (`paredes.paredes`) | 2,5 (`paredes.paredes`) |
| LiPo (reserva de inchaço) | 0,5 (`paredes.paredes`) | 1,5 (`paredes.paredes`) |
| Multiplexador | 0,5 (`chaves_teclas.terminal`) | 2 (`lipo_reserva.inchaco`) |
| Jacks | 1 (`jack_midi.corpo`) | 2 (`jack_midi.corpo`) |
| Encoder | 0,5 (`alto_falante.corpo`) | 2 (`alto_falante.corpo`) |
| OLED | 0,3 (`funcao_3.capa`) | 2,52 (`funcao_3.capa`) |

Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo. Paredes e tampa entram como corpos; o que é montado um no outro (chave na placa, capa na haste, peça na parede ou na tampa) fica de fora.

### Pares abaixo de 2 na v2i

| Par | Folga | Por quê |
| --- | --- | --- |
| `alto_falante.cabo` × `paredes.paredes` | 0,45 | é o fio do alto-falante (no modelo, um toco reto de 8 atrás do corpo); ele dobra. O corpo fica a 8,45 da parede |
| `tecla_3.capa` × `tecla_5.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_5.capa` × `tecla_7.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_6.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_1.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_3.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_5.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_7.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_1.capa` × `tecla_2.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_2.capa` × `tecla_3.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_2.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_3.capa` × `tecla_4.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_4.capa` × `tecla_5.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_4.capa` × `tampa.tampa` | 0,6 | capa no poço: 0,6 até a borda, o arranjo pedido |
| `tecla_5.capa` × `tecla_6.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_6.capa` × `tecla_7.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_1.capa` × `tecla_3.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_2.capa` × `tecla_4.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `tecla_4.capa` × `tecla_6.capa` | 0,6 | vão de 0,6 entre capas: o arranjo pedido |
| `paredes.paredes` × `lipo_reserva.inchaco` | 1,5 | é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede |
| `ky023.hdr_pino` × `paredes.paredes` | 1,6 | entre 1,5 e 2,0 |
| `mhcd42.pcb` × `lipo_reserva.inchaco` | 2 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `paredes.paredes` | 2 | entre 1,5 e 2,0 |
| `pcm5102.pcb` × `paredes.paredes` | 2 | entre 1,5 e 2,0 |

### Montagem à mão

- **Soldas sob a placa perfurada:** nada colado por baixo; o mais perto de um terminal é terminal de chave × r33_3w, a 2.
- **Chave de fenda (distância do eixo do parafuso até o que está mais perto no caminho da chave; cantos com a tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo). Passa uma haste de diâmetro até o dobro desse número:**
  - canto_1 (x 4,5, y 4,5): 15 até `ky023.tampa_saia`
  - canto_2 (x 199,16, y 4,5): 78,15 até `tecla_7.capa`
  - canto_3 (x 4,5, y 104,5): 38,14 até `funcao_1.capa`
  - canto_4 (x 199,16, y 104,5): 88,75 até `tecla_6.capa`
  - bloco_1 (x 34,8, y 35): 42,77 até `placa_teclas.terminal`
  - bloco_2 (x 48,5, y 68,98): 20,27 até `placa_teclas.terminal`
  - bloco_3 (x 64,5, y 68,98): 6,7 até `placa_teclas.r33_3w`
  - bloco_4 (x 126,88, y 38): 45,13 até `placa_teclas.terminal`
  - devkit_1 (x 197,38, y 13,68): 3,54 até `devkit.usbc_uart`
  - devkit_2 (x 197,38, y 71,67): 3,46 até `devkit.poe_plastico`
  - devkit_3 (x 148,38, y 13,68): 3,6 até `devkit.hdr40_plastico`
  - devkit_4 (x 148,38, y 71,67): 3,6 até `devkit.hdr40_plastico`
- **LiPo:** sai e entra por cima com a tampa aberta (o bloco vai com a tampa). Reserva de inchaço em x 56,5–123,5, y 1,5–43,5; as folgas dela estão na tabela acima.

### Parafusos e porcas (só M2 do kit)

Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø4,0 × 1,6) e porca sextavada M2 (ISO 4032 / DIN 934: s = 4,0, m = 1,6; passo 0,4, ISO 261). Cada porca fica num sextavado impresso de 4,2 com rasgo de lado: entra de lado com pinça, não gira e não cai; entre ela e a peça presa ficam 1,2 a 1,6 de plástico, que seguram o aperto.

| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |
| --- | --- | --- | --- | --- | --- | --- |
| M2 × 8 | 4 | torre do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,6 | 1,6 (a porca inteira) | 1,8 (4,5 fios) |
| M2 × 10 | 4 | bloco das teclas na torre da tampa | de baixo | placa perfurada 1,6 + espaçador 3,5 + placa das chaves 1,5 + base da torre 1,2 | 1,6 (a porca inteira) | 0,6 (1,5 fios) |
| M2 × 6 | 4 | DEV-KIT no pilar | de cima | PCB da DEV-KIT 1,55 + topo do pilar 1,2 | 1,6 (a porca inteira) | 1,65 (4,1 fios) |

**Kit:** M2 × 6: 4 de 10; M2 × 8: 4 de 10; M2 × 10: 4 de 10; M2 × 12: 0 de 10; porcas: 12 de 50.

**Sem M2 (ou sem parafuso):**

- DEV-KIT: os furos são Ø3,0 (desenho da Waveshare, para M2,5). O M2 passa com 0,5 de folga por lado e a cabeça de Ø4,0 apoia num anel de 0,5 em volta do furo: segura a placa parada; uma arruela M2 (fora do kit) daria mais apoio.
- Encoder KY-040: preso pela porca da própria bucha, que vem com ele. Jacks PJ-324: porca M6 de cada jack. Gangorra: encaixe de pressão.
- Joystick (furos Ø3,2, para M3), OLED (Ø2,5), funções, HW-189, PCM5102, TDA1308 e MH-CD42: berço impresso ou fita, como na base (berços ainda não modelados); fora da conta do kit. O M2 passa nos furos do joystick e do OLED, se um dia forem parafusados.
- Multiplexador: fita de espuma. Placa das chaves e placa perfurada: as 7 chaves prendem uma na outra; os 4 M2 do bloco passam pelas duas.

### Ordem de montagem

1. Imprimir caixa, tampa (com as 4 torres do bloco), placa das chaves (PETG preto), 4 espaçadores e as 7 capas.
2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres dos cantos e 4 nos pilares da DEV-KIT (caixa aberta), 4 nas torres da tampa.
3. Placa perfurada: soldar os resistores (pull-ups de 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo).
4. Encaixar as 7 chaves na placa das chaves (recorte 14,0); pôr os 4 espaçadores; descer a perfurada com os 3 pinos de cada chave (pino central e 2 terminais) nos furos; virar e soldar os terminais por baixo.
5. Soldar na perfurada os fios das teclas (7 sinais, GND e 3,3 V), compridos o bastante para o canal.
6. Fundo: DEV-KIT nos pilares (4 × M2 × 6, de cima), HW-189 no berço, gangorra e jacks nas paredes, MH-CD42, PCM5102, TDA1308 e o multiplexador com fita; fios do fundo até o header de 40 pinos pelo canal.
7. Tampa de cabeça para baixo: joystick, encoder, alto-falante, funções e OLED; o bloco, também de cabeça para baixo, sobre as 4 torres; 4 × M2 × 10 pela placa perfurada até as porcas.
8. Fios da tampa até o header, com a tampa em pé ao lado da caixa; LiPo no lugar e o conector no MH-CD42.
9. Fechar a tampa (os fios descem pelo canal), 4 × M2 × 8 nos cantos, de cima; encaixar as capas nas hastes.

### Não verificado

- Medidas dos módulos sem desenho: multiplexador (≈ 40,5 × 17,6), TDA1308 (20 × 20 de um anúncio parecido), MH-CD42 e HW-189; as folgas deles valem para esses envelopes.
- Comprimento dos fios entre a tampa e o fundo (folga de serviço no canal): a definir na montagem.
- As outras pendências da chave e da capa são as da v2h (abaixo).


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
- devkit: x[144.9, 201.7] y[9.8, 98.2] z[0.7, 20.8]
- lipo: x[56.5, 123.5] y[2.5, 42.5] z[-0.0, 12.0]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[12.4, 44.4]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[36.1, 56.1] y[45.5, 65.5] z[0.0, 8.6]
- mhcd42: x[37.5, 54.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[2.0, 33.6] y[48.5, 67.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[10.0, 21.5] y[94.6, 113.5] z[2.0, 12.0]
- jack_midi: x[23.5, 35.0] y[94.6, 113.5] z[2.0, 12.0]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[20.3, 46.4]
- funcao_1: x[39.5, 54.5] y[76.8, 101.5] z[20.5, 32.9]
- funcao_2: x[57.0, 72.0] y[76.8, 101.5] z[20.5, 32.9]
- funcao_3: x[74.5, 89.5] y[76.8, 101.5] z[20.5, 32.9]
- oled: x[92.0, 127.4] y[67.6, 101.1] z[17.0, 28.2]
- alto_falante: x[5.0, 25.0] y[69.5, 107.5] z[21.3, 28.1]
- tecla_1: x[40.5, 60.2] y[8.0, 40.7] z[29.2, 35.9]
- tecla_2: x[40.5, 70.4] y[41.3, 63.3] z[29.2, 34.9]
- tecla_3: x[60.8, 80.5] y[8.0, 40.7] z[29.2, 35.9]
- tecla_4: x[71.0, 90.7] y[41.3, 63.3] z[29.2, 34.9]
- tecla_5: x[81.1, 100.9] y[8.0, 40.7] z[29.2, 35.9]
- tecla_6: x[91.3, 121.2] y[41.3, 63.3] z[29.2, 34.9]
- tecla_7: x[101.5, 121.2] y[8.0, 40.7] z[29.2, 35.9]
- quadro_teclas: x[30.8, 130.9] y[2.0, 73.0] z[18.2, 23.2]
- chaves_teclas: x[42.4, 119.3] y[16.5, 60.3] z[15.1, 33.4]
- placa_teclas: x[31.8, 129.9] y[2.0, 72.0] z[11.1, 20.8]
- mux: x[60.1, 100.6] y[45.5, 63.1] z[0.0, 7.6]
- porcas_tampa: x[32.5, 129.2] y[33.0, 71.0] z[24.4, 26.0]
- porcas_fundo: x[2.2, 201.5] y[2.5, 106.5] z[0.2, 24.6]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; parafusos M2 da tampa até porcas sob a placa perfurada.
- Multiplexador no fundo (fita de espuma), sob a fileira de trás; a placa das teclas não tem nada colado por baixo.
- DEV-KIT girada 90°, à direita, com o header de 40 pinos virado para o canal de fios; USB-A e RJ45 para a parede de trás, sem nada por cima.
