# Base: v2l (7 teclas MX Redragon, folga de 1,5 a 2,0, fixação M2)

Externo: 146.78 × 116.91 × 32.40 mm (sem capas/joystick acima da tampa)
Cavidade: 142.78 × 112.91 × 28.40 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 50.4 mm do fundo externo

## Checagem de folgas
Interferência entre peças, exclusões (plugues, cabos, canais de fios) e gabinete; folga mínima entre corpos 1,5 (alvo 2,0), salvo as exceções da tabela de folgas; pinagem da proposta do firmware contra a imagem "Pin Definitions".
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão funcao_1.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_2.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_3.hdr_dupont × casco: 38.7 mm³
- exclusão oled.hdr_dupont × devkit [fpc, pcb]: 43.4 mm³
- exclusão devkit.hdr40_dupont × funcao_2 [hdr_pino]: 6.2 mm³
- exclusão devkit.hdr40_dupont × funcao_3 [hdr_pino]: 6.2 mm³
- exclusão devkit.hdr40_dupont × oled [pcb, vidro]: 79.0 mm³
- exclusão devkit.hdr40_dupont × bandeja_funcoes [corpo]: 406.6 mm³
- exclusão devkit.hdr40_dupont × moldura_oled [corpo]: 126.3 mm³
- exclusão devkit.hdr40_dupont × tampa: 204.3 mm³
- exclusão tda1308.fios_entrada × quadro_teclas [quadro]: 62.7 mm³
- exclusão tda1308.fios_entrada × resistores_teclas [r100k, terminal]: 7.5 mm³
- exclusão tda1308.fios_entrada × tampa: 4.3 mm³
- exclusão tda1308.fios_saida × quadro_teclas [quadro]: 5.4 mm³
- exclusão tda1308.fios_5v × quadro_teclas [quadro]: 19.4 mm³

## Caixa

- Externo **146,78 × 116,91 × 32,4** (L × P × A); cavidade 142,78 × 112,91 × 28,4.
- Largura: joystick + 2,0 + bloco das teclas com a saída dos fios (95,66); a parede da direita vem da RJ45, à direita da tecla 6 (1,97 de lado da carcaça de baixo dela, 2,0 na diagonal), com a DEV-KIT e as portas a 0,5 da parede.
- Fundo: torres da frente do bloco a 2,0 da parede; bloco de capas 60,36; atrás dele, as torres de trás do bloco (Ø7,4, 2,0 de cada lado) e a fileira das funções com 4 de fiação até a parede.
- Altura: base das chaves a 18,2 (0,35 acima do topo da RJ45, que fica ao lado da tecla 6, não embaixo), a chave MX e a capa: topo da tampa a 30,4 do chão interno.

## Teclas: bloco MX (arranjo v2l)

| Grau | Capa (L × P) | Haste (x, y) | Giro da chave | Topo acima da tampa |
| --- | --- | --- | --- | --- |
| 1 | 22,26 × 34,53 | 48,13, 28,66 | 0° | 5,5 |
| 2 | 32,42 × 25,23 | 53,21, 59,15 | 0° | 4,5 |
| 3 | 22,26 × 34,53 | 70,99, 28,66 | 0° | 5,5 |
| 4 | 24,8 × 25,23 | 82,42, 59,15 | 0° | 4,5 |
| 5 | 22,26 × 34,53 | 93,85, 28,66 | 0° | 5,5 |
| 6 | 32,42 × 25,23 | 111,63, 59,15 | 90° | 4,5 |
| 7 | 22,26 × 34,53 | 116,71, 28,66 | 0° | 5,5 |

- **Grade:** passo de 22,86 (1,2u) entre as hastes da frente; 30,48 entre as fileiras. A 2 e a 6 têm a haste no centro da capa.
- **Canto até a haste:** 20,54 na capa da frente e nas de trás largas, abaixo do de uma 2u comum (20,73), onde a Cherry põe nivelador: 99,1 %. **Risco:** imprimir uma capa da frente e uma de trás larga e apertar no canto antes das 7.
- Capas com 0,6 entre vizinhas num poço só da tampa; placa das chaves de 1,5 em PLA, numa peça só com as nervuras de 4,9, os espaçadores Ø5 dos 4 parafusos, a canaleta de 5,8 para os 7 fios e os berços dos resistores. Imprime com a face de cima na mesa.
- **Sem placa de circuito:** cada tecla tem um fio direto até o multiplexador e um fio de GND passa pelas 7 chaves. Não há resistor nas teclas nem no clique do joystick (pull-up interno do SIG, ligado pelo firmware). Os 4 que ficam no meio de fios, 2× 100 kΩ (bateria), 10 Ω e 33 Ω (MIDI), encaixam nos berços da borda da frente.

## Furos dos controles na tampa (centro, nas coordenadas da cavidade)

Pelo recorte de cada controle: x da parede da esquerda, y da parede da frente, em mm (as mesmas da lista de peças). O teste `firmware/tests/alinhamento.py` compara o desenho do simulador com estes centros.

- furo ky023: centro x 18.00 y 31.00; furo Ø 31.57 (joystick)
- furo ky040: centro x 18.00 y 58.05; furo Ø 7.50 (encoder)
- furo alto_falante: centro x 18.40 y 85.55; grade 13.60 × 22.60 (alto-falante (grade))
- furo funcao_1: centro x 47.50 y 91.91; janela 13.50 × 13.50 (botão cinza)
- furo funcao_2: centro x 64.50 y 91.91; janela 13.50 × 13.50 (botão amarelo)
- furo funcao_3: centro x 81.50 y 91.91; janela 13.50 × 13.50 (botão vermelho)
- furo oled: centro x 115.50 y 91.91; janela 33.02 × 18.30 (janela do OLED)

## Chave: Redragon Tiger A118L-PC

- Compra ainda não confirmada pelo operador.
- **Do vendedor (Amazon B0FQYZDMXK, não verificado):** haste em cruz MX, linear, 3 pinos (sem pinos plásticos de fixação), POM, lente difusora para LED SMD, 50 ± 5 gf (60 gf no fim), curso total 3,5 ± 0,3, pré-curso 2,0 ± 0,5.
- **Fixação:** placa de 1,5 com recorte de 14, o padrão MX (Cherry e Gateron). Os 2 terminais recebem os fios direto; o pino central fica solto.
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
| usb_a | `moldura_oled.corpo` | 1,64 |
| hdr40 | `bandeja_funcoes.corpo` | 4,45 |
| usbc | `chaves_teclas.poste` | 8 |
| fpc | `chaves_teclas.terminal` | 4,67 |
| poe | `chaves_teclas.corpo` | 5,15 |
| jmp | `moldura_oled.corpo` | 9,55 |
| spk | `oled.pcb` | 16,25 |
| sh4 | `bandeja_funcoes.corpo` | 8,7 |
| sh2 | `quadro_teclas.cabeca_parafuso` | 6,2 |
| microsd | `quadro_teclas.cabeca_parafuso` | 12 |

A tabela só olha as peças; do casco, só a torre suspensa passa sobre um conector (a USB-A de trás, 2,0 acima; seção seguinte).

## Torres e parafusos

- **Tampa:** 4 M2 de cima, nos cantos, com o centro a 4,5 das paredes de dentro, direto no plástico das torres do casco.
- **Torre suspensa (canto 4, x 138,28, y 108,41):** o canto fica sobre a USB-A de trás e o canto da DEV-KIT. Uma torre do fundo ali, a 2,0 das USB-A e do canto da PCB, pediria 119,31 de fundo na cavidade (+6,4). A torre é só a parte de cima: a torre Ø7 e o quadrante até as duas paredes, de z 22,76 a 26,2 (3,44), fundida nelas. A face de baixo fica 1,58 acima de `moldura_oled.corpo` (topo das USB-A em z 20,76).
  - Furo-piloto passante. Parafuso **M2 × 6**: 2,7 de rosca no plástico, a ponta 0,44 acima da face de baixo da torre: não sai dela. Um M2 × 8 desceria a 0,44 das USB-A.
  - Imprimir com suporte só embaixo dela (balanço de 8 × 8 preso em duas paredes; o fundo da caixa fica livre ali). Não cabe rampa de 45°: logo abaixo estão a USB-A e a abertura dela na parede.
- **Bloco:** 4 torres Ø7,4 na tampa: 2 na frente (x 18,5 e 72,3 do bloco) e 2 atrás (x 24 e 44, à direita da descida dos fios e à esquerda da OLED); M2 × 10 de baixo, pelos espaçadores da placa das chaves.
- **DEV-KIT:** 4 pilares Ø7,4 de 3, M2 × 6 de cima.

### Parafusos (só M2, direto no plástico)

Parafuso M2 cabeça panela Phillips (cabeça Ø4 × 1,6), autoatarraxante para plástico ou M2 comum. Ele abre a rosca num furo-piloto de 1,8; a boca do furo tem 2,4 nos primeiros 0,3. Nenhuma porca M2.

| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça ao plástico) | Rosca no plástico | Maior que cabe |
| --- | --- | --- | --- | --- | --- | --- |
| M2 × 8 | 3 | torre do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 | 4,7 | M2 × 8 |
| M2 × 6 | 1 | torre suspensa do canto | de cima | tampa 0,8 sob a cabeça + ressalto da tampa 2 + folga 0,2 | 2,7 | M2 × 6 |
| M2 × 10 | 4 | bloco das teclas na torre da tampa | de baixo | espaçador 5,1 + placa das chaves 1,5 | 3,1 | M2 × 10 |
| M2 × 6 | 4 | DEV-KIT no pilar | de cima | PCB da DEV-KIT 1,55 | 4,15 | M2 × 6 |
| M2 × 8 | 4 | KY-023 no poste do fundo | de cima | PCB 1,6 | 6,1 | M2 × 12 |
| M2 × 6 | 1 | trava do USB-C e do MH-CD42 | de cima | trava 2,4 + folga 0,2 | 3,1 | M2 × 8 |
| M2 × 6 | 1 | trava do PCM5102 | de cima | trava 2,4 + folga 0,2 | 3,1 | M2 × 8 |
| M2 × 6 | 1 | trava do TDA1308 (furo alongado) | de cima | trava 2,4 + folga 0,2 | 3,1 | M2 × 8 |
| M2 × 6 | 2 | multiplexador no poste (furo alongado) | de cima | PCB 1,6 | 4,1 | M2 × 6 |
| M2 × 8 | 2 | trava da LiPo | de cima | trava 2,4 | 5,3 | M2 × 12 |
| M2 × 8 | 4 | bandeja das funções na torre da tampa | de baixo | bandeja 3 | 4,7 | M2 × 10 |
| M2 × 6 | 2 | moldura do OLED na torre da tampa | de baixo | moldura 3 | 2,7 | M2 × 6 |
| M2 × 8 | 2 | travessa do alto-falante na torre da tampa | de baixo | travessa 3 | 4,7 | M2 × 8 |

**Total:** 12 de M2 × 6; 15 de M2 × 8; 4 de M2 × 10.

Sem M2: DEV-KIT com furos Ø3,0 (para M2,5): o M2 passa com 0,5 de folga por lado e a cabeça apoia num anel de 0,5 (uma arruela M2 daria mais apoio). Encoder e jacks pelas porcas das próprias buchas; gangorra de pressão. HW-189, MH-CD42, PCM5102 e TDA1308 entram sob um ressalto do fundo e levam uma trava impressa; joystick e multiplexador, parafuso nos furos da própria placa; LiPo numa baia com duas travas; funções, OLED e alto-falante, molduras aparafusadas na tampa (`suportes.py`). Nenhuma peça usa fita nem cola.

### Montagem à mão

- **Soldas nos terminais das chaves:** a 4,63 do plástico impresso mais próximo.
- **Chave de fenda** (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo):
  - canto_1 (x 4,5, y 4,5): 16,46 até `ky023.tampa`
  - canto_2 (x 138,28, y 4,5): 13,19 até `tecla_7.capa`
  - canto_3 (x 4,5, y 108,41): 37,45 até `funcao_1.capa`
  - canto_4 (x 138,28, y 108,41): 38,51 até `tecla_6.capa`
  - bloco_1 (x 55,5, y 5,7): 27,35 até `chaves_teclas.terminal`
  - bloco_2 (x 109,3, y 5,7): 25,26 até `chaves_teclas.terminal`
  - bloco_3 (x 61, y 77,46): 13,74 até `chaves_teclas.terminal`
  - bloco_4 (x 81, y 77,46): 13,31 até `chaves_teclas.terminal`
  - devkit_1 (x 57,78, y 57,05): 3,54 até `devkit.usbc_uart`
  - devkit_2 (x 115,78, y 57,05): 3,46 até `devkit.poe_plastico`
  - devkit_3 (x 57,78, y 106,05): 3,6 até `devkit.hdr40_plastico`
  - devkit_4 (x 115,78, y 106,05): 3,6 até `devkit.hdr40_plastico`
  - joystick_1 (x 8, y 16): 3,68 até `ky023.hdr_plastico`
  - joystick_2 (x 28, y 16): 3,68 até `ky023.hdr_plastico`
  - joystick_3 (x 8, y 43): 3 até `ky023.tampa`
  - joystick_4 (x 28, y 43): 3 até `ky023.tampa`
  - trava_usb_carga (x 18, y 49,1): 15,69 até `pcm5102.hdr_pinos`
  - trava_pcm (x 39,9, y 52,45): 7,76 até `pcm5102.hdr_pinos`
  - trava_tda (x 36,5, y 27,3): 5,25 até `ky023.pot_x`
  - mux_1 (x 49,58, y 59,5): 6,74 até `devkit.botao`
  - mux_2 (x 49,58, y 95): 5,8 até `mux.cap100n`
  - trava_lipo_1 (x 60,88, y 9): 3 até `trava_lipo_1.corpo`
  - trava_lipo_2 (x 139,53, y 30): 3 até `trava_lipo_2.corpo`
  - bandeja_1 (x 55,3, y 107,26): 42,54 até `chaves_teclas.terminal`
  - bandeja_2 (x 72,3, y 107,26): 44,36 até `chaves_teclas.terminal`
  - bandeja_3 (x 34,65, y 86,11): 28,03 até `chaves_teclas.terminal`
  - bandeja_4 (x 92,95, y 86,11): 22,8 até `chaves_teclas.terminal`
  - moldura_1 (x 93,75, y 97,21): 4,8 até `bandeja_funcoes.corpo`
  - moldura_2 (x 137,25, y 69,46): 8,29 até `quadro_teclas.quadro`
  - travessa_1 (x 4,15, y 95,55): 40,03 até `quadro_teclas.quadro`
  - travessa_2 (x 32,65, y 95,55): 23,76 até `quadro_teclas.quadro`

## Folgas entre corpos

Mínima 1,5, alvo 2,0; medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes, tampa, torres dos cantos, torres da tampa, reserva de inchaço da LiPo, RJ45 e USB-A entram como corpos à parte. Pares abaixo do alvo:

| Par | Folga | Por quê |
| --- | --- | --- |
| capa × capa e capa × poço da tampa (18 pares) | 0,6 | vão de 0,6 entre capas: o arranjo do bloco |
| `travessa_som.corpo` × `paredes.paredes` | 0,45 | suporte impresso, parado: mínima 0,4 |
| `paredes.paredes` × `torres_travessa.torre` | 0,45 | suporte impresso, parado: mínima 0,4 |
| `pcm5102.pcb` × `sup_joystick.suporte` | 0,7 | suporte impresso, parado: mínima 0,4 |
| `mhcd42.pcb` × `sup_usb.suporte` | 0,9 | suporte impresso, parado: mínima 0,4 |
| `funcao_3.capa` × `torres_moldura.torre` | 1,09 | suporte impresso, parado: mínima 0,4 |
| `oled.pcb` × `torres_bandeja.torre` | 1,15 | suporte impresso, parado: mínima 0,4 |
| `moldura_oled.corpo` × `torres_bandeja.torre` | 1,15 | suporte impresso, parado: mínima 0,4 |
| `quadro_teclas.quadro` × `moldura_oled.corpo` | 1,16 | suporte impresso, parado: mínima 0,4 |
| `mhcd42.pcb` × `paredes.paredes` | 1,19 | suporte impresso, parado: mínima 0,4 |
| `pcm5102.pcb` × `trava_tda.corpo` | 1,2 | suporte impresso, parado: mínima 0,4 |
| `pcm5102.pcb` × `sup_tda.suporte` | 1,2 | suporte impresso, parado: mínima 0,4 |
| `bandeja_funcoes.corpo` × `moldura_oled.corpo` | 1,21 | suporte impresso, parado: mínima 0,4 |
| `mux.mux_pcb` × `trava_pcm.corpo` | 1,35 | suporte impresso, parado: mínima 0,4 |
| `mux.mux_pcb` × `sup_pcm.suporte` | 1,35 | suporte impresso, parado: mínima 0,4 |
| `moldura_oled.corpo` × `sup_funcoes.suporte` | 1,45 | suporte impresso, parado: mínima 0,4 |
| `paredes.paredes` × `lipo_reserva.inchaco` | 1,49 | é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede |
| `oled.pcb` × `torres_canto.suspensa` | 1,58 | entre 1,5 e 2,0 |
| `moldura_oled.corpo` × `torres_canto.suspensa` | 1,58 | suporte impresso, parado: mínima 0,4 |
| `bandeja_funcoes.corpo` × `travessa_som.corpo` | 1,64 | suporte impresso, parado: mínima 0,4 |
| `devkit.usb_a_0` × `moldura_oled.corpo` | 1,64 | suporte impresso, parado: mínima 0,4 |
| `moldura_oled.corpo` × `usb_a.usb_a_0` | 1,64 | suporte impresso, parado: mínima 0,4 |
| `devkit.pcb` × `sup_mux.suporte` | 1,65 | suporte impresso, parado: mínima 0,4 |
| `quadro_teclas.quadro` × `bandeja_funcoes.corpo` | 1,66 | suporte impresso, parado: mínima 0,4 |
| `lipo.pcm` × `sup_pcm.suporte` | 1,68 | suporte impresso, parado: mínima 0,4 |
| `lipo_reserva.inchaco` × `sup_pcm.suporte` | 1,68 | suporte impresso, parado: mínima 0,4 |
| `travessa_som.corpo` × `torres_bandeja.torre` | 1,75 | suporte impresso, parado: mínima 0,4 |
| `tecla_6.capa` × `sup_oled.suporte` | 1,75 (tecla no fundo) | suporte impresso, parado: mínima 0,4 |
| `pcm5102.pcb` × `lipo_reserva.inchaco` | 1,78 | entre 1,5 e 2,0 |
| `tda1308.pcb` × `sup_joystick.suporte` | 1,8 | suporte impresso, parado: mínima 0,4 |
| `pcm5102.pcb` × `lipo.pcm` | 1,81 | entre 1,5 e 2,0 |
| `paredes.paredes` × `torres_moldura.torre` | 1,83 | suporte impresso, parado: mínima 0,4 |
| `funcao_3.capa` × `moldura_oled.corpo` | 1,83 | suporte impresso, parado: mínima 0,4 |
| `moldura_oled.corpo` × `paredes.paredes` | 1,88 | suporte impresso, parado: mínima 0,4 |
| `devkit.botao` × `mux.mux_pcb` | 1,88 | entre 1,5 e 2,0 |
| `chaves_teclas.terminal` × `lipo_reserva.inchaco` | 1,9 | entre 1,5 e 2,0 |
| `paredes.paredes` × `torres_bandeja.torre` | 1,95 | suporte impresso, parado: mínima 0,4 |
| `tda1308.pcb` × `paredes.paredes` | 1,99 | entre 1,5 e 2,0 |
| `devkit.usb_a_0` × `quadro_teclas.quadro` | 2,0 | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `usb_a.usb_a_0` | 2,0 | entre 1,5 e 2,0 |
| `quadro_teclas.cabeca_parafuso` × `lipo_reserva.inchaco` | 2,0 | entre 1,5 e 2,0 |
| `tecla_1.capa` × `torres_tampa.torre` | 2,0 (tecla no fundo) | entre 1,5 e 2,0 |
| `tecla_7.capa` × `torres_tampa.torre` | 2,0 (tecla no fundo) | entre 1,5 e 2,0 |
| `quadro_teclas.quadro` × `paredes.paredes` | 2,0 | entre 1,5 e 2,0 |

## Fios

Fio 26 AWG de silicone, Ø1,4 (não verificado), 1,54 mm²; ocupação do feixe 0,5 (não verificado). Os três canais são exclusões na checagem.

| Feixe | Fios | Área pedida | Onde passa | Área livre |
| --- | --- | --- | --- | --- |
| Joystick → header e multiplexador (VRx, VRy, SW, 3V3, GND) | 5 | 15,4 mm² | pinos para a frente, junto da parede (`fios_joystick`), x 24,35–39,5, y 0,5–5,4, z 7,95–14,8, acima do TDA1308 | 33,6 mm² de seção |
| Bloco das teclas → caixa (7 teclas em C0–C6, GND, bateria 2, MIDI 4) | 14 | 43,1 mm² | descida atrás do bloco das teclas (`fios_bloco_descida`), x 34,48–52,08, sobre o multiplexador | 70 mm² em planta |
| Tampa → header (OLED 4, funções 5, encoder 5, alto-falante 2) | 16 | 49,3 mm² | faixa sob as funções (`fios_tampa_faixa`), x 28,5–61,38, y 81,16–112,41, z 14–15,7 | 53 mm² de seção |
| Multiplexador → header (S0–S3, SIG, 3V3, GND, VRx, VRy) | 9 | 27,7 mm² | pelo fundo, por cima da borda esquerda da DEV-KIT (sem canal modelado) | — |

Os 5 fios do joystick passam ao lado do bloco e não entram na faixa da tampa. O clique vai ao C15 do multiplexador sem resistor: o firmware liga o pull-up interno do SIG ao ler as teclas e o clique, e desliga ao ler a bateria (C9).

## Pinagem (header de 40 pinos)

Proposta do firmware (PR #6, `board_pins.h`), conferida pino a pino contra a imagem "Pin Definitions" da DEV-KIT (`pinagem.py`; a checagem acusa o que não bater). Conferir a serigrafia da placa antes de soldar.

| Módulo | Sinal | No header | Pino | Nota |
| --- | --- | --- | --- | --- |
| CD74HC4067 | S0, S1, S2, S3 | GPIO0, GPIO1, GPIO36, GPIO2 | 23, 22, 24, 21 | GPIO36 é de strapping: só saída |
| CD74HC4067 | SIG | GPIO20 | 13 | ADC; C0–C6 teclas, C9 bateria, C15 clique do joystick |
| KY-023 | VRx, VRy | GPIO21, GPIO22 | 11, 12 | ADC; o clique (SW) vai ao C15 do multiplexador |
| KY-040 | CLK, DT, SW | GPIO47, GPIO48, GPIO23 | 37, 33, 7 |  |
| Funções | cinza, amarela, vermelha | GPIO3, GPIO4, GPIO5 | 19, 18, 16 | nível alto quando apertado; pull-down interno do GPIO |
| GY-PCM5102 | BCK, LCK, DIN | GPIO32, GPIO33, GPIO24 | 26, 29, 27 | DIN no GPIO24 (issue #7) |
| PJ-324 nº 2 (MIDI) | TX | GPIO25 | 28 | pelo 10 Ω na ponta; 33 Ω do 3V3 no anel; GPIO25 (issue #7) |
| PJ-324 nº 1 | contato de chave | GPIO46 | 36 | pull-up interno do GPIO |
| OLED + codec | SDA, SCL | GPIO7, GPIO8 | 3, 5 | I²C do codec da placa |
| HW-189 | D−, D+ | GPIO26, GPIO27 | 31, 38 | USB OTG Full-Speed (issue #7); os GPIO24/25 são do USB Serial/JTAG |
| MH-CD42 (pela gangorra) | OUT | 5V | 2, 4 | conferir com multímetro antes de ligar |
| todos | GND | GND | 6, 9, 14, 20, 25, 30, 34, 39 |  |
| KY-023, KY-040, funções, OLED, multiplexador | VCC | 3V3 | 1, 17 | 3V3, não 5 V: o nível alto dos módulos é o VCC deles e os GPIOs do P4 não toleram 5 V (OLED: o SH1106 aceita VDD1 de 1,65 a 3,5 V e VDD2 de 3,0 a 4,2 V; conferir na bancada) |

## Ordem de montagem

1. Imprimir caixa (suporte só sob a torre suspensa), tampa, placa das chaves (PLA, face de cima na mesa), as 7 capas e o knob do encoder (`knob_encoder.stl`: Ø13 × 14,5, de cabeça para baixo, sem suporte); antes, uma capa da frente e uma de trás larga para o teste do canto, e o knob para testar o encaixe no eixo.
2. Bloco: chaves na placa das chaves, virar; o fio de GND pelos 7 terminais de fora e um fio por tecla no outro terminal, pela canaleta; os 4 resistores já emendados nos fios, com termo-retrátil, apertados nos berços. 14 fios saem do bloco.
3. Fundo, cada peça com os fios já soldados: HW-189 e MH-CD42 sob os ressaltos e a `trava_usb_carga` sobre os dois (M2 × 6); TDA1308 e `trava_tda` (M2 × 6, a trava corre ±1,5 até encostar na placa); PCM5102 e `trava_pcm` (M2 × 6); multiplexador nos dois postes (2 × M2 × 6); joystick nos quatro postes, por cima do USB-C e do MH-CD42 (4 × M2 × 8); LiPo na baia, sem ligar, e as duas `trava_lipo` (2 × M2 × 8); gangorra e jacks com as porcas.
4. DEV-KIT de cima nos pilares (4 × M2 × 6), portas nas aberturas da parede da direita; os 9 fios do multiplexador ao header (pinagem acima). Joystick, encoder, funções, OLED e multiplexador no 3V3 (pino 1 ou 17), nunca no 5 V.
5. Tampa de cabeça para baixo: encoder no encaixe, com a porca da bucha por cima da tampa (o eixo fica inteiro); alto-falante entre as cantoneiras e a `travessa_som` (2 × M2 × 8); as três funções com as teclas e a `bandeja_funcoes` (4 × M2 × 8); OLED e a `moldura_oled` (2 × M2 × 6); o bloco nas torres, 4 × M2 × 10 pelos espaçadores.
6. Tampa em pé atrás da caixa: fios da tampa pela faixa até o header; os do bloco descem atrás dele até o multiplexador; LiPo no MH-CD42.
7. Fechar a tampa: 3 × M2 × 8 nos cantos e 1 × M2 × 6 no canto 4 (torre suspensa); encaixar as capas e o knob, com a saia a 1,5 da porca do encoder (o clique desce até 0,8).

## Não verificado

- O canto das capas (99 % do de uma 2u): teste com a capa impressa.
- Torre suspensa: o balanço impresso com suporte (conferir na primeira caixa).
- Furo-piloto de 1,8: testar o parafuso comprado na placa de teste antes de imprimir a caixa.
- Medidas da Redragon: as do padrão MX, não medidas; medir na peça quando chegar.
- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102), o diâmetro do fio e a ocupação do feixe.
- Pinagem: os números de pino seguem a imagem "Pin Definitions"; conferir na serigrafia, e o 5 V com multímetro.
- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.
- A lista inteira está na tabela gerada do plano (`docs/plans/2026-12-15-modelo-3d.md`).

## Peças (caixa envolvente na cavidade)
- ky023: x[4.5, 31.5] y[4.5, 46.5] z[12.4, 44.4]
- funcao_1: x[40.0, 55.0] y[84.1, 108.9] z[20.5, 32.9]
- funcao_2: x[57.0, 72.0] y[84.1, 108.9] z[20.5, 32.9]
- funcao_3: x[74.0, 89.0] y[84.1, 108.9] z[20.5, 32.9]
- oled: x[97.8, 133.2] y[75.0, 108.5] z[17.0, 28.2]
- devkit: x[53.9, 142.3] y[52.8, 109.5] z[0.7, 20.8]
- tecla_1: x[37.0, 59.3] y[11.4, 45.9] z[29.2, 35.9]
- tecla_2: x[37.0, 69.4] y[46.5, 71.8] z[29.2, 34.9]
- tecla_3: x[59.9, 82.1] y[11.4, 45.9] z[29.2, 35.9]
- tecla_4: x[70.0, 94.8] y[46.5, 71.8] z[29.2, 34.9]
- tecla_5: x[82.7, 105.0] y[11.4, 45.9] z[29.2, 35.9]
- tecla_6: x[95.4, 127.8] y[46.5, 71.8] z[29.2, 34.9]
- tecla_7: x[105.6, 127.8] y[11.4, 45.9] z[29.2, 35.9]
- quadro_teclas: x[35.8, 129.0] y[2.0, 81.2] z[15.0, 23.2]
- chaves_teclas: x[40.2, 124.7] y[20.8, 67.1] z[14.9, 33.4]
- resistores_teclas: x[43.1, 104.3] y[10.2, 17.9] z[16.2, 21.7]
- usbc_painel: x[0.3, 22.8] y[20.5, 38.5] z[2.6, 7.5]
- mhcd42: x[1.2, 26.2] y[52.5, 69.5] z[3.0, 7.0]
- chave: x[-6.0, 18.5] y[73.5, 89.8] z[2.3, 18.6]
- jack_audio: x[10.0, 21.5] y[99.5, 118.4] z[2.0, 12.0]
- jack_midi: x[23.5, 35.0] y[99.5, 118.4] z[2.0, 12.0]
- tda1308: x[33.5, 53.5] y[2.0, 22.0] z[2.6, 6.0]
- pcm5102: x[32.4, 64.0] y[30.5, 49.0] z[1.2, 12.7]
- lipo: x[65.8, 132.8] y[2.5, 42.5] z[-0.0, 12.0]
- mux: x[34.5, 52.1] y[57.0, 97.5] z[2.6, 9.2]
- ky040: x[2.5, 28.5] y[48.5, 67.5] z[18.8, 46.9]
- knob_encoder: x[11.5, 24.5] y[51.5, 64.5] z[30.4, 48.4]
- alto_falante: x[8.4, 28.4] y[70.5, 108.5] z[21.3, 28.1]
- trava_usb_carga: x[14.0, 22.0] y[36.9, 55.1] z[4.2, 6.6]
- trava_pcm: x[35.9, 43.9] y[47.4, 55.7] z[4.2, 6.6]
- trava_tda: x[32.5, 40.5] y[20.8, 30.8] z[3.0, 6.6]
- trava_lipo_1: x[57.6, 72.3] y[5.0, 13.0] z[9.0, 14.6]
- trava_lipo_2: x[128.3, 142.8] y[26.0, 34.0] z[9.0, 14.6]
- bandeja_funcoes: x[30.9, 96.7] y[82.3, 110.8] z[17.5, 21.9]
- moldura_oled: x[90.0, 140.9] y[65.8, 108.5] z[22.4, 25.4]
- travessa_som: x[0.4, 36.4] y[91.5, 99.5] z[18.2, 21.2]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; a placa das chaves (PLA) segura as chaves, sem placa de circuito: os fios soldam nos terminais; 4 M2 × 10 de baixo, direto nas torres da tampa.
- Os 4 resistores do meio dos fios (2× 100 kΩ, 10 Ω e 33 Ω 3 W) ficam nos berços da borda da frente da placa das chaves; as teclas usam o pull-up interno do SIG do multiplexador.
- Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira atrás do bloco.
- DEV-KIT deitada, portas nas aberturas da parede da direita; a RJ45 fica à direita da tecla 6, não embaixo dela.
- Tampa presa por 4 M2 nos cantos; a torre do canto de trás à direita é suspensa (as USB-A passam embaixo).
