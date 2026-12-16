# Base: v2l (7 teclas MX Redragon, folga de 1,5 a 2,0, fixação M2)

Externo: 143.78 × 116.91 × 32.40 mm (sem capas/joystick acima da tampa)
Cavidade: 139.78 × 112.91 × 28.40 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 46.4 mm do fundo externo

## Checagem de folgas
Interferência entre peças, exclusões (plugues, cabos, canais de fios) e gabinete; folga mínima entre corpos 1,5 (alvo 2,0), salvo as exceções da tabela de folgas; pinagem da proposta do firmware contra a imagem "Pin Definitions".
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão funcao_1.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_2.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_3.hdr_dupont × casco: 38.7 mm³
- exclusão oled.hdr_dupont × devkit [fpc, pcb]: 61.6 mm³
- exclusão devkit.hdr40_dupont × funcao_2 [hdr_pino]: 2.1 mm³
- exclusão devkit.hdr40_dupont × funcao_3 [hdr_pino]: 6.2 mm³
- exclusão devkit.hdr40_dupont × oled [pcb, vidro]: 140.0 mm³
- exclusão tda1308.fios_entrada × ky023 [pcb]: 11.5 mm³
- exclusão tda1308.fios_saida × placa_teclas [placa, r100k, terminal]: 45.2 mm³
- exclusão pcm5102.hdr_dupont × ky023 [pcb, pot_x]: 280.2 mm³
- interferência pcm5102 [hdr_pinos] × casco: 3.4 mm³

## Caixa

- Externo **143,78 × 116,91 × 32,4** (L × P × A); cavidade 139,78 × 112,91 × 28,4.
- Largura: joystick + 2,0 + placa perfurada (95,66); a parede da direita vem da RJ45, à direita da tecla 6 (1,97 de lado da carcaça de baixo dela, 2,0 na diagonal), com a DEV-KIT e as portas a 0,5 da parede.
- Fundo: torres da frente do bloco a 2,0 da parede; bloco de capas 60,36; atrás dele, as torres de trás do bloco (Ø7,4, 2,0 de cada lado) e a fileira das funções com 4 de fiação até a parede.
- Altura: placa perfurada a 18,2 (0,35 acima do topo da RJ45, que fica ao lado da tecla 6, não embaixo), a chave MX e a capa: topo da tampa a 30,4 do chão interno.

## Teclas: bloco MX (arranjo v2l)

| Grau | Capa (L × P) | Haste (x, y) | Giro da chave | Topo acima da tampa |
| --- | --- | --- | --- | --- |
| 1 | 22,26 × 34,53 | 45,13, 28,66 | 0° | 5,5 |
| 2 | 32,42 × 25,23 | 50,21, 59,15 | 0° | 4,5 |
| 3 | 22,26 × 34,53 | 67,99, 28,66 | 0° | 5,5 |
| 4 | 24,8 × 25,23 | 79,42, 59,15 | 0° | 4,5 |
| 5 | 22,26 × 34,53 | 90,85, 28,66 | 0° | 5,5 |
| 6 | 32,42 × 25,23 | 108,63, 59,15 | 90° | 4,5 |
| 7 | 22,26 × 34,53 | 113,71, 28,66 | 0° | 5,5 |

- **Grade:** passo de 22,86 (9 furos, 1,2u) entre as hastes da frente; 30,48 (12 furos) entre as fileiras: as duas fileiras caem na grade de 2,54 da placa perfurada (a base anterior tinha as fileiras a 22,0, fora dela). A 2 e a 6 têm a haste no centro, a 2 e a 25 furos da 1; a 4, a 13,5 furos (meio furo em X). Os dois terminais de uma MX ficam a 6,35 (2,5 furos) um do outro, então em cada chave um deles cai entre dois furos (na 4, o outro), e o pino central (Ø3,85) pede furo de 4,0: a placa é furada para as chaves. Os resistores ficam na grade.
- **Canto até a haste:** 20,54 na capa da frente e nas de trás largas, abaixo do de uma 2u comum (20,73), onde a Cherry põe nivelador: 99,1 %. **Risco:** imprimir uma capa da frente e uma de trás larga e apertar no canto antes das 7.
- Capas com 0,6 entre vizinhas num poço só da tampa; placa das chaves de 1,5 em PETG preto; placa perfurada de 95,66 × 68,36, cortada de uma 8 × 12 (deitada), com recorte sobre a RJ45 e as USB-A a 2,0.
- 9 pull-ups de 10 kΩ deitados entre as carcaças das fileiras (4 furos à frente e 6 atrás de cada haste da frente: 7 teclas e o contato do jack nº 1; o 9º, do clique do joystick, 4 furos atrás da haste da 1); 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente; o 33 Ω 3 W por baixo, sobre o multiplexador.

## Furos dos controles na tampa (centro, nas coordenadas da cavidade)

Pelo recorte de cada controle: x da parede da esquerda, y da parede da frente, em mm (as mesmas da lista de peças). O teste `firmware/tests/alinhamento.py` compara o desenho do simulador com estes centros.

- furo ky023: centro x 15.00 y 31.00; furo Ø 14.39 (joystick)
- furo ky040: centro x 15.00 y 58.05; furo Ø 7.50 (encoder)
- furo alto_falante: centro x 15.00 y 84.55; grade 13.60 × 22.60 (alto-falante (grade))
- furo funcao_1: centro x 40.91 y 91.91; janela 13.50 × 13.50 (botão cinza)
- furo funcao_2: centro x 57.91 y 91.91; janela 13.50 × 13.50 (botão amarelo)
- furo funcao_3: centro x 74.91 y 91.91; janela 13.50 × 13.50 (botão vermelho)
- furo oled: centro x 102.11 y 91.91; janela 33.02 × 18.30 (janela do OLED)

## Chave: Redragon Tiger A118L-PC

- Compra ainda não confirmada pelo operador.
- **Do vendedor (Amazon B0FQYZDMXK, não verificado):** haste em cruz MX, linear, 3 pinos (sem pinos plásticos de fixação), POM, lente difusora para LED SMD, 50 ± 5 gf (60 gf no fim), curso total 3,5 ± 0,3, pré-curso 2,0 ± 0,5.
- **Fixação:** placa de 1,5 com recorte de 14, o padrão MX (Cherry e Gateron). Os 3 pinos (pino central e 2 terminais) entram na placa perfurada nas posições do padrão MX.
- **Fim do curso (medido nas capas do modelo):** a capa é desenhada para 4; com 3,5 ela para mais alto:

| Curso | Capa até a placa das chaves | Topo da frente acima da tampa | Topo de trás acima da tampa |
| --- | --- | --- | --- |
| 3,2 | 2,8 | 2,3 | 1,3 |
| 3,5 (nominal) | 2,5 | 2 | 1 |
| 3,8 | 2,2 | 1,7 | 0,7 |
| 4 (padrão MX, para comparar) | 2 | 1,5 | 0,5 |

- **Medidas da chave:** as do padrão MX (desenhos da Cherry e da Gateron; tabela `chave_mx` do plano). A Redragon não publica desenho: não medido; medir na peça quando chegar. A posição dos 3 pinos: não verificado; segue o padrão MX pela descrição do vendedor.

## DEV-KIT e portas

- RJ45 e as duas USB-A nas aberturas da parede da direita (corpo de cada porta + 0,25 por lado); USB-C de dados e carga pela HW-189 na parede da esquerda; UART, microSD e o SH1.0 de 5 V por dentro (tampa aberta).
- O que fica acima de cada conector da DEV-KIT (em planta) e a folga na vertical:

| Conector | Acima dele | Folga na vertical |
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

A tabela só olha as peças; do casco, só a torre suspensa passa sobre um conector (a USB-A de trás, 2,0 acima; seção seguinte).

## Torres e parafusos

- **Tampa:** 4 M2 de cima, nos cantos, com o centro a 4,5 das paredes de dentro, até porcas presas nas torres do casco.
- **Torre suspensa (canto 4, x 135,28, y 108,41):** o canto fica sobre a USB-A de trás e o canto da DEV-KIT. Uma torre do fundo ali, a 2,0 das USB-A e do canto da PCB, pediria 119,31 de fundo na cavidade (+6,4). A torre é só a parte de cima: a torre Ø7 e o quadrante até as duas paredes, de z 22,76 a 26,2 (3,44), fundida nelas. A face de baixo fica 2 acima de `devkit.usb_a_1` (topo das USB-A em z 20,76).
  - Porca num sextavado com piso de 0,6 e rasgo para dentro da caixa; entre a porca e o topo da torre, 1,04 de plástico (nas outras torres, 1,5). Parafuso **M2 × 6**: rosca dentro da porca 1,6 (a porca inteira, 4 fios), a ponta 0,26 abaixo da porca e 0,44 acima da face de baixo da torre: não sai dela. Um M2 × 8 desceria a 0,44 das USB-A.
  - Imprimir com suporte só embaixo dela (balanço de 8 × 8 preso em duas paredes; o fundo da caixa fica livre ali). Não cabe rampa de 45°: logo abaixo estão a USB-A e a abertura dela na parede.
- **Bloco:** 4 torres Ø7,4 na tampa: 2 na frente (x 18,5 e 72,3 do bloco, entre os resistores da borda) e 2 atrás (x 24 e 44, à direita da descida dos fios e à esquerda da OLED); M2 × 10 de baixo, pela placa perfurada e pela placa das chaves.
- **DEV-KIT:** 4 pilares Ø7,4 de 3, com a porca por baixo; M2 × 6 de cima.

### Parafusos e porcas (só M2 do kit)

Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø4 × 1,6) e porca sextavada M2 (ISO 4032: s = 4, m = 1,6; passo 0,4, ISO 261). Cada porca fica num sextavado impresso de 4,2 com rasgo de lado: entra de lado com pinça, não gira e não cai.

| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |
| --- | --- | --- | --- | --- | --- | --- |
| M2 × 8 | 3 | torre do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,6 | 1,6 (a porca inteira) | 1,8 (4,5 fios) |
| M2 × 6 | 1 | torre suspensa do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 + topo da torre 1,14 | 1,6 (a porca inteira) | 0,26 (0,7 fios) |
| M2 × 10 | 4 | bloco das teclas na torre da tampa | de baixo | placa perfurada 1,6 + espaçador 3,5 + placa das chaves 1,5 + base da torre 1,2 | 1,6 (a porca inteira) | 0,6 (1,5 fios) |
| M2 × 6 | 4 | DEV-KIT no pilar | de cima | PCB da DEV-KIT 1,55 + topo do pilar 1,2 | 1,6 (a porca inteira) | 1,65 (4,1 fios) |

**Kit:** M2 × 6: 5 de 10; M2 × 8: 3 de 10; M2 × 10: 4 de 10; M2 × 12: 0 de 10; porcas: 12 de 50.

Sem M2: DEV-KIT com furos Ø3,0 (para M2,5): o M2 passa com 0,5 de folga por lado e a cabeça apoia num anel de 0,5 (uma arruela M2, fora do kit, daria mais apoio). Encoder e jacks pelas porcas das próprias buchas; gangorra de pressão; joystick, OLED, funções, HW-189, PCM5102, TDA1308 e MH-CD42 em berço impresso ou fita (berços ainda não modelados, salvo o da HW-189); multiplexador com fita de espuma.

### Montagem à mão

- **Soldas sob a placa perfurada:** o mais perto de um terminal é terminal de chave × r33_3w, a 2.
- **Chave de fenda** (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo):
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

## Folgas entre corpos

Mínima 1,5, alvo 2,0; medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes, tampa, torres dos cantos, torres da tampa, reserva de inchaço da LiPo, RJ45 e USB-A entram como corpos à parte. Pares abaixo do alvo:

| Par | Folga | Por quê |
| --- | --- | --- |
| capa × capa e capa × poço da tampa (18 pares) | 0,6 | vão de 0,6 entre capas: o arranjo do bloco |
| `paredes.paredes` × `lipo_reserva.inchaco` | 1,5 | é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede |
| `ky023.hdr_pino` × `paredes.paredes` | 1,6 | entre 1,5 e 2,0 |
| `ky023.hdr_pino` × `torres_canto.torre` | 1,6 | entre 1,5 e 2,0 |
| `devkit.usb_a_0` × `quadro_teclas.quadro` | 2,0 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `usb_a.usb_a_0` | 2,0 | entre 1,5 e 2,0 |
| `placa_teclas.cabeca_parafuso` × `lipo_reserva.inchaco` | 2,0 | entre 1,5 e 2,0 |
| `tecla_1.capa` × `torres_tampa.torre` | 2,0 (tecla no fundo) | entre 1,5 e 2,0 |
| `tecla_7.capa` × `torres_tampa.torre` | 2,0 (tecla no fundo) | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `paredes.paredes` | 2,0 | entre 1,5 e 2,0 |

## Fios

Fio 26 AWG de silicone, Ø1,4 (não verificado), 1,54 mm²; ocupação do feixe 0,5 (não verificado). Os três canais são exclusões na checagem.

| Feixe | Fios | Área pedida | Onde passa | Área livre |
| --- | --- | --- | --- | --- |
| Joystick → placa perfurada (VRx, VRy, SW, 3V3, GND) | 5 | 15,4 mm² | pinos para a frente, junto da parede (`fios_joystick`), x 21,35–36,5, y 0,5–5,4, z 10,6–15, acima do TDA1308 | 21,6 mm² de seção |
| Placa perfurada → multiplexador (7 teclas e o clique em C0–C6 e C15, 3V3, GND, VRx e VRy) | 12 | 36,9 mm² | descida atrás da placa perfurada (`fios_bloco_descida`), x 31,48–49,08, sobre o multiplexador | 70 mm² em planta |
| Tampa → header (OLED 4, funções 5, encoder 5, alto-falante 2) | 16 | 49,3 mm² | faixa sob as funções (`fios_tampa_faixa`), x 30,5–58,38, y 87–112,41, z 14–20,3 | 160 mm² de seção |
| Multiplexador → header (S0–S3, SIG, 3V3, GND, VRx, VRy) | 9 | 27,7 mm² | pelo fundo, por cima da borda esquerda da DEV-KIT (sem canal modelado) | — |

Os 5 fios do joystick vão à placa perfurada, 2,0 ao lado dele, e não entram na faixa da tampa. O clique vai ao C15 do multiplexador com o pull-up de 10 kΩ na placa perfurada (sem o pull-up interno do GPIO atrás do multiplexador); os eixos descem com o feixe da placa e seguem com os fios do multiplexador até os pinos 11 e 12.

## Pinagem (header de 40 pinos)

Proposta do firmware (PR #6, `board_pins.h`), conferida pino a pino contra a imagem "Pin Definitions" da DEV-KIT (`pinagem.py`; a checagem acusa o que não bater). Conferir a serigrafia da placa antes de soldar.

| Módulo | Sinal | No header | Pino | Nota |
| --- | --- | --- | --- | --- |
| CD74HC4067 | S0, S1, S2, S3 | GPIO0, GPIO1, GPIO36, GPIO2 | 23, 22, 24, 21 | GPIO36 é de strapping: só saída |
| CD74HC4067 | SIG | GPIO20 | 13 | ADC; C0–C6 teclas, C9 bateria, C15 clique do joystick |
| KY-023 | VRx, VRy | GPIO21, GPIO22 | 11, 12 | ADC; o clique (SW) vai ao C15 do multiplexador |
| KY-040 | CLK, DT, SW | GPIO47, GPIO48, GPIO23 | 37, 33, 7 |  |
| Funções | cinza, amarela, vermelha | GPIO3, GPIO4, GPIO5 | 19, 18, 16 | pull-up de 10 kΩ no módulo |
| GY-PCM5102 | BCK, LCK, DIN | GPIO32, GPIO33, GPIO24 | 26, 29, 27 | DIN no GPIO24 (issue #7) |
| PJ-324 nº 2 (MIDI) | TX | GPIO25 | 28 | pelo 10 Ω na ponta; 33 Ω do 3V3 no anel; GPIO25 (issue #7) |
| PJ-324 nº 1 | contato de chave | GPIO46 | 36 | pull-up de 10 kΩ na placa perfurada |
| OLED + codec | SDA, SCL | GPIO7, GPIO8 | 3, 5 | I²C do codec da placa |
| HW-189 | D−, D+ | GPIO26, GPIO27 | 31, 38 | USB OTG Full-Speed (issue #7); os GPIO24/25 são do USB Serial/JTAG |
| MH-CD42 (pela gangorra) | OUT | 5V | 2, 4 | conferir com multímetro antes de ligar |
| todos | GND | GND | 6, 9, 14, 20, 25, 30, 34, 39 |  |
| KY-023, KY-040, funções, OLED, multiplexador, placa perfurada | VCC | 3V3 | 1, 17 | 3V3, não 5 V: os pull-ups ficam no VCC de cada módulo e os GPIOs do P4 não toleram 5 V (OLED: o SH1106 aceita VDD1 de 1,65 a 3,5 V e VDD2 de 3,0 a 4,2 V; conferir na bancada) |

## Ordem de montagem

1. Imprimir caixa (suporte só sob a torre suspensa), tampa, placa das chaves (PETG preto), as 7 capas e 4 espaçadores (`espacador.stl`: Ø4,6 × 3,5, furo 2,2, entre a placa perfurada e a placa das chaves) e o knob do encoder (`knob_encoder.stl`: Ø13 × 10,5, de cabeça para baixo, sem suporte); antes, uma capa da frente e uma de trás larga para o teste do canto, e o knob para testar o encaixe no eixo.
2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres da caixa (a da torre suspensa entra pela esquerda, por dentro), 4 nos pilares da DEV-KIT, 4 nas torres da tampa.
3. Placa perfurada: 9 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo; chaves na placa das chaves, descer a perfurada, virar e soldar; soldar os 12 fios que descem (compridos, até o multiplexador) e os 5 do joystick.
4. Fundo: HW-189 no berço, MH-CD42, TDA1308, PCM5102, LiPo (sem ligar), multiplexador com fita; gangorra e jacks com as porcas.
5. DEV-KIT de cima nos pilares (4 × M2 × 6), portas nas aberturas da parede da direita; os 9 fios do multiplexador ao header (pinagem acima). Joystick, encoder, funções, OLED, multiplexador e placa perfurada no 3V3 (pino 1 ou 17), nunca no 5 V.
6. Cortar 3,5 da ponta do eixo do encoder (fica 12,5 acima da tampa; conferir antes a altura real do eixo, `docs/medicoes.md`). Tampa de cabeça para baixo: encoder (com a porca da bucha por cima da tampa), alto-falante, funções e OLED; o bloco nas torres, 4 × M2 × 10 pela placa perfurada.
7. Tampa em pé atrás da caixa: fios da tampa pela faixa até o header; os do bloco descem atrás da placa até o multiplexador; LiPo no MH-CD42.
8. Fechar a tampa: 3 × M2 × 8 nos cantos e 1 × M2 × 6 no canto 4 (torre suspensa); encaixar as capas e o knob, com a saia a 1,5 da porca do encoder (o clique desce até 0,8).

## Não verificado

- O canto das capas (99 % do de uma 2u): teste com a capa impressa.
- Torre suspensa: o balanço e o piso de 0,6 impressos com suporte; o aperto do parafuso sobre pouco mais de 1 de plástico (conferir na primeira caixa).
- Medidas da Redragon: as do padrão MX, não medidas; medir na peça quando chegar.
- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102), o diâmetro do fio e a ocupação do feixe.
- Pinagem: os números de pino seguem a imagem "Pin Definitions"; conferir na serigrafia, e o 5 V com multímetro.
- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.
- A lista inteira está na tabela gerada do plano (`docs/plans/2026-12-15-modelo-3d.md`).

## Peças (caixa envolvente na cavidade)
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[12.4, 44.4]
- funcao_1: x[33.4, 48.4] y[84.1, 108.9] z[20.5, 32.9]
- funcao_2: x[50.4, 65.4] y[84.1, 108.9] z[20.5, 32.9]
- funcao_3: x[67.4, 82.4] y[84.1, 108.9] z[20.5, 32.9]
- oled: x[84.4, 119.8] y[75.0, 108.5] z[17.0, 28.2]
- devkit: x[50.9, 139.3] y[52.8, 109.5] z[0.7, 20.8]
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
- usbc_painel: x[0.3, 22.8] y[10.0, 28.0] z[2.0, 6.9]
- mhcd42: x[2.0, 19.0] y[30.4, 55.4] z[0.0, 4.0]
- chave: x[-6.0, 18.5] y[65.4, 81.7] z[2.3, 18.6]
- jack_audio: x[10.0, 21.5] y[99.5, 118.4] z[2.0, 12.0]
- jack_midi: x[23.5, 35.0] y[99.5, 118.4] z[2.0, 12.0]
- tda1308: x[25.3, 45.3] y[2.0, 22.0] z[0.0, 8.6]
- pcm5102: x[25.3, 56.9] y[24.0, 42.5] z[-1.4, 10.1]
- lipo: x[62.8, 129.8] y[2.5, 42.5] z[-0.0, 12.0]
- mux: x[31.5, 49.1] y[44.5, 85.0] z[0.0, 7.6]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[20.3, 42.9]
- knob_encoder: x[8.5, 21.5] y[51.5, 64.6] z[30.4, 44.4]
- alto_falante: x[5.0, 25.0] y[69.5, 107.5] z[21.3, 28.1]
- porcas_tampa: x[50.2, 108.6] y[3.7, 79.5] z[24.4, 26.0]
- porcas_fundo: x[2.2, 137.6] y[2.5, 110.4] z[0.2, 25.1]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; a placa das chaves (PETG preto) segura as chaves, que soldam na placa perfurada 5,0 abaixo; 4 M2 × 10 de baixo até porcas nas torres da tampa.
- Resistores de 1/4 W deitados sobre a placa perfurada (9 × 10 kΩ entre as fileiras; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W por baixo, sobre o multiplexador.
- Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira atrás do bloco.
- DEV-KIT deitada, portas nas aberturas da parede da direita; a RJ45 fica à direita da tecla 6, não embaixo dela.
- Tampa presa por 4 M2 nos cantos; a torre do canto de trás à direita é suspensa (as USB-A passam embaixo).
