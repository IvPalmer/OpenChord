# Medições pendentes (peças na mão)

O que o modelo 3D ainda não conseguiu fechar pela fonte e depende da peça física. Criado em
2026-12-16 (issue #8), a partir do registro de dimensões de `hardware/cad/parts/` e das pendências do
plano (`docs/plans/2026-12-15-modelo-3d.md`).

**Como usar:**

1. **Medir:** com paquímetro (ou multímetro, na parte elétrica) e anotar o valor medido nesta página.
2. **Se a medida sair da tolerância:** trocar o valor no arquivo indicado e passar o `ok=False` para
   uma fonte de medição. Depois rodar `../../build/venv/bin/python build.py` e `build.py --doc` em
   `hardware/cad`.
3. **Se ficar dentro da tolerância:** basta registrar a medição. A folga mínima de 1,5 entre corpos
   absorve diferenças de até 0,3 nas cotas de corpo. Encaixes, furos e a chave MX pedem ± 0,1.

## Elétrica (antes de ligar)

| Peça | O que medir | Como | Esperado | Por quê |
| --- | --- | --- | --- | --- |
| DEV-KIT | 5 V nos pinos 2 e 4 do header | multímetro, com a placa alimentada pela USB | ≈ 5 V; pinos 2 e 4 em curto entre si | O esquemático põe os dois na rede `VCC_5V` (Pendências 1). |
| DEV-KIT | Se o 5 V do header volta para o VBUS das USB-C | com a placa sem USB, ligar 5 V no pino 2 e medir o VBUS das duas USB-C | 0 V no VBUS | Se aparecer tensão, não ligar o MH-CD42 e uma USB ao mesmo tempo. |
| DEV-KIT | GPIO24/25 do header na USB-C "USB1.1" | continuidade do pino 27 ao D− e do 28 ao D+ dessa USB-C | continuidade | O esquemático dá as mesmas redes `USB1P1_N/P`; com o firmware rodando, essa porta para de servir. |
| HW-189 | Resistores de CC | ohmímetro de CC1 e de CC2 ao GND, sem nada ligado | ≈ 5,1 kΩ em cada | Sem eles, um carregador C–C não liga o 5 V. Se faltarem, soldar dois 5,1 kΩ da compra (Pendências 6). |
| OLED 1,3" | Funciona em 3,3 V | ligar o VCC no 3V3 (pino 1) e rodar o teste de tela; medir o VDD no módulo | acende; VDD ≥ 3,0 V | SH1106: VDD1 de 1,65 a 3,5 V e VDD2 de 3,0 a 4,2 V (datasheet V2.2). O regulador do módulo, se houver, tira um pouco. |
| OLED 1,3" | Controlador | olhar a serigrafia e testar o driver | SH1106 | Alguns módulos de 1,3" trazem SSD1306. |
| Alto-falante do kit | Variante | contar os pinos do conector e medir a espessura | 2 pinos e 6,8 (tipo B) | A placa usa um conector MX1.25 de 2 pinos; o kit não diz qual vem. |

## Eixo do encoder (antes de imprimir o knob e a tampa)

| O que medir | Valor no modelo | Tolerância | Parâmetro |
| --- | --- | --- | --- |
| Ø do eixo | 6,0 (ALPS EC11) | ± 0,05 | `ky040.SHAFT_D` (`parts/ky040.py`) |
| Medida na face chata (da chata ao lado oposto) | 4,5 | ± 0,05 | `ky040.SHAFT_FLAT` |
| Comprimento da face chata, da ponta para baixo | 10 (no desenho do `ky040.py`) | ± 0,5 | trecho em D dentro do knob (`knob_encoder.medidas`) |
| Altura da ponta do eixo acima da face de cima da PCB | 26,5 (eixo de 20 acima do corpo, medido na foto da loja; a loja publica 32 × 19 × 30) | ± 0,3 | `ky040.SHAFT_TOP`; muda a altura do knob |
| Altura do corpo do encoder acima da PCB | 6,5 | ± 0,2 | `ky040.ENC_BODY_H` |
| Comprimento da bucha roscada M7 | 7,0 | ± 0,3 | `ky040.BUSH_L`; muda o rebaixo do knob |
| Curso do clique | 0,5 ± 0,3 | até 0,8 | `knob.CURSO_CLIQUE`; a saia fica 1,5 acima da porca |
| Espessura da porca M7 da bucha | 2,0 | ± 0,3 | `knob.PORCA_T` (`parts/knob_encoder.py`); sobe ou desce o knob |
| Porca M7: medida entre faces | 9,0 | até 10,5 | `knob.PORCA_S`; só o desenho (a saia fica acima dela) |

O eixo não é cortado: se a altura for outra, muda-se `ky040.SHAFT_TOP` e o knob sai do tamanho certo (hoje 14,5 de altura,
topo 18 acima da tampa).

## Furos e bordas usados pelos suportes (antes de imprimir a caixa)

| Peça | O que medir | No modelo | O que o suporte aceita |
| --- | --- | --- | --- |
| KY-023 | centros dos 4 furos | 27 × 20 | só isso: furo de 2,2 na PCB de 3 |
| CD74HC4067 | centros dos 2 furos, do lado das 8 vias | `teclas.MUX_FURO_X/Y`, medidos na foto | ± 1 no comprimento |
| TDA1308 | lado da placa | 20 × 20 (estimado) | de 18,5 a 21,5 |
| HW-189 e MH-CD42 | largura, altura e espessura da placa | 22 × 18 e 25 × 16 | ± 0,4; a trava cobre 1,6 de cada borda |
| PCM5102 | largura e terminais sem uso na borda de trás | 32 × 17 | ± 0,4 |
| OLED | placa e posição do vidro | `oled.py` | a moldura cobre as bordas |
| LiPo | 12 × 40 × 65 | idem | 1,0 de folga acima da célula |


## Teste impresso

| O que | Como | Esperado | Parâmetro |
| --- | --- | --- | --- |
| Alcance dos botões (mapa de controles v2) | imprimir `hardware/cad/exports/base/gabarito_tampa_a4.pdf` em A4 a 100 % (a régua tem de dar 100 mm), segurar uma tecla da frente e alcançar HOLD, SOM e MODO | alcança sem soltar a tecla | posição da fileira das funções (`montagem.py`, `FIOS_FUNCOES` e o arranjo v2l) |
| Capa MX da frente e uma de trás larga | imprimir `capa_mx_frente_1-3-5-7.stl` e `capa_mx_tras_2.stl` e pôr na Redragon | entra sem folga lateral perceptível e sem forçar | `chave_mx.ENCAIXE_FOLGA`, `teclas.VAO` |
| Knob do encoder no eixo do KY-040 | imprimir `knob_encoder.stl` (de cabeça para baixo) e encaixar no eixo, antes de cortar | entra com leve pressão e não gira em falso | `knob.FOLGA_EIXO` (`parts/knob_encoder.py`) |
| Torre suspensa do canto de trás à direita | imprimir o casco com suporte só sob ela e apertar o M2 × 6 | a porca não gira e o plástico acima dela não trinca | `gabinete.TORRE_SUSPENSA_PISO` |

## Cotas (paquímetro)

A tabela sai do registro (`ok=False`), com 110 cotas, sem as 2 da USB-C fechadas em 2026-12-16. A folga do furo do knob (`knob.FOLGA_EIXO`) fica no teste impresso, e a porca do encoder (`knob.PORCA_T`, `knob.PORCA_S`) na seção do eixo.

- **Tolerância:** quanto a medida pode diferir do valor do modelo sem precisar mexer nele.
- **Fontes de vendedor:** o que já foi procurado e não fechou está nas pendências do plano. Exemplos:
  - KY-023: 27 × 20 em dois vendedores, furo M3 ou M3,5;
  - TDA1308: 20 × 20 em dois anúncios;
  - GY-PCM5102: vendedores dão de 16 a 24 de largura.
- **Divergências já conhecidas:**
  - 100 nF: o máximo do Kemet C320 tem 6,6 de altura;
  - placa perfurada: outro vendedor dá 1,5 de espessura e furo de Ø0,9;
  - fio 26 AWG: de 1,4 a 1,52 conforme a marca;
  - MH-CD42: vendedores dão 25 × 16.

| Peça | Parâmetro | Medida | Valor no modelo | Tolerância | Arquivo |
| --- | --- | --- | --- | --- | --- |
| Plugues e cabos | `cabos.P2_OMBRO_D` | plugue P2: Ø máx. logo atrás do ombro (plugue fino) para passar pela parede; conferir com o cabo usado | 6 mm | ± 0,3 | `hardware/cad/parts/cabos.py` |
| Plugues e cabos | `cabos.SH_PLUG_H` | housing SHR + fios saindo para cima, envelope | 6 mm | ± 0,3 | `hardware/cad/parts/cabos.py` |
| MH-CD42 | `mhcd42.PCB_T` | espessura não publicada | 1,2 mm | ± 0,3 | `hardware/cad/parts/energia.py` |
| MH-CD42 | `mhcd42.PAD_X` | 6 pads na aresta curta, a ≈1,8 da borda | 1,8 mm | ± 0,3 | `hardware/cad/parts/energia.py` |
| MH-CD42 | `mhcd42.BTN_X` | botão lateral na aresta +Y, centro X≈20, sai ≈1 | 20 mm | ± 0,3 | `hardware/cad/parts/energia.py` |
| LiPo Rontek 12×40×65 | `lipo.RONTEK_IGUAL_DNK` | dimensões da Rontek não conferidas | 1 | sim/não | `hardware/cad/parts/energia.py` |
| LiPo Rontek 12×40×65 | `lipo.FOLGA_INCHACO` | folga reservada para inchaço/tolerância (parâmetro de projeto) | 1 mm | ± 0,1 | `hardware/cad/parts/energia.py` |
| GY-PCM5102 | `pcm5102.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/gy_pcm5102.py` |
| GY-PCM5102 | `pcm5102.JACK_X0` | corpo 24,0–28,7 no footprint; foto sugere 24,1–30,5 | 24 mm | ± 0,3 | `hardware/cad/parts/gy_pcm5102.py` |
| GY-PCM5102 | `pcm5102.JACK_W` | largura do corpo: 4,7 (footprint) × 6,4 (foto) | 6 mm | ± 0,3 | `hardware/cad/parts/gy_pcm5102.py` |
| GY-PCM5102 | `pcm5102.JACK_H` | altura do corpo do jack acima da PCB | 5 mm | ± 0,3 | `hardware/cad/parts/gy_pcm5102.py` |
| GY-PCM5102 | `pcm5102.SAIDA_FIOS` | saída L/G/R para o TDA1308: fios soldados nos terminais de trás do jack (pads de saída do módulo não conferidos) | 4 mm | ± 0,3 | `hardware/cad/parts/gy_pcm5102.py` |
| KY-023 | `ky023.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.HOLE_DX` | 27 ao longo dos 34 (uma fonte) | 27 mm | ± 0,1 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.HOLE_DY` | 20 ao longo dos 26 (uma fonte) | 20 mm | ± 0,1 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.HOLE_D` | M3; outras fontes dizem M3,5/M4 | 3,2 mm | ± 0,1 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.BODY_H` | corpo metálico 12 acima da PCB (leitura da seta) | 12 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.BODY_L` | corpo ≈17–18 quadrado | 17,5 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.STEM_H` | haste 7 acima do corpo | 7 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.CAP_D` | tampa Ø27 na saia | 27 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.CAP_Z0` | base da tampa acima da face de baixo da PCB (derivado: total 32, tampa ≈12) | 20 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.STICK_CX` | eixo do stick em X | 18,5 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.TILT` | inclinação máxima da haste (graus) — sem fonte | 25 ° | ± 2° | `hardware/cad/parts/ky023.py` |
| KY-023 | `ky023.PIVOT_Z` | altura do pivô acima da face de baixo da PCB — sem fonte | 9 mm | ± 0,3 | `hardware/cad/parts/ky023.py` |
| KY-040 | `ky040.PCB_L` | 26 (estimativa; listagens: 32 com pinos) | 26 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.HOLE_D` | Ø2,75 (um vendedor) | 2,75 mm | ± 0,1 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.HOLE_PITCH` | passo 13,75 (um vendedor) | 13,75 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.ENC_BODY_H` | altura do corpo com a chave: leitura do desenho incerta (4,5 de base + suporte da chave) | 6,5 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.BUSH_L` | comprimento da rosca ≈7 (desenho pequeno) | 7 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.HDR_OUT` | pinos ≈6 além da PCB | 6 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| KY-040 | `ky040.ENC_CX` | eixo do encoder em X (centro da área sem header) | 15,5 mm | ± 0,3 | `hardware/cad/parts/ky040.py` |
| OLED 1,3" | `oled13.VA_FROM_TOP` | A/A a 2,1 da borda oposta ao FPC (desenho rotacionado) | 2,1 mm | ± 0,3 | `hardware/cad/parts/oled13.py` |
| OLED 1,3" | `oled13.GLASS_Y0` | borda inferior do vidro acima da aresta inferior da PCB | 4 mm | ± 0,3 | `hardware/cad/parts/oled13.py` |
| OLED 1,3" | `oled13.HOLE_DX` | furos 30 × 28 | 30 mm | ± 0,1 | `hardware/cad/parts/oled13.py` |
| OLED 1,3" | `oled13.HOLE_DY` | idem | 28 mm | ± 0,1 | `hardware/cad/parts/oled13.py` |
| OLED 1,3" | `oled13.HOLE_D` | Ø≈2,3–2,5 | 2,5 mm | ± 0,1 | `hardware/cad/parts/oled13.py` |
| OLED 1,3" | `oled13.HDR_BACK` | pinos do header saem pelas costas (pré-soldado?) | 1 | sim/não | `hardware/cad/parts/oled13.py` |
| Gangorra SK4829 (ou SK5093) | `rocker.RECORTE_D` | recorte não publicado para a SK4829 | 15 mm | ± 0,1 | `hardware/cad/parts/painel.py` |
| Gangorra SK4829 (ou SK5093) | `rocker.FLANGE_T` | espessura do flange | 2 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| Placa perfurada 8×12 | `perfboard.T` | espessura não publicada; 1,6 é o FR-4 comum | 1,6 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| Placa perfurada 8×12 | `perfboard.FUROS_X` | 42 furos ao longo dos 120 (campo de 41 × 2,54 = 104,1, centrado); a listagem SmartKits não diz | 42 | exato | `hardware/cad/parts/painel.py` |
| Placa perfurada 8×12 | `perfboard.FURO_D` | furo não publicado; ≈1,0 é o comum | 1 mm | ± 0,1 | `hardware/cad/parts/painel.py` |
| Resistor 33 Ω 3 W (SK6060) | `resistor_3w.CORPO_L` | CFR-3WS no máximo (15,5 + 1,0); o SK6060 (OEM) não publica medidas | 16,5 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| Resistor 33 Ω 3 W (SK6060) | `resistor_3w.CORPO_D` | CFR-3WS no máximo (5,0 + 0,5); idem | 5,5 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| Resistor 33 Ω 3 W (SK6060) | `resistor_3w.TERMINAL_D` | CFR-3WS no máximo (0,8 + 0,05); idem | 0,85 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| PJ-324 | `pj324.EIXO_ALTURA` | altura do eixo no corpo: não cotada, assumida no meio dos 6,00 | 3 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| PJ-324 | `pj324.PORCA_S` | porca: medida entre faces não cotada | 8 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| PJ-324 | `pj324.PAINEL` | parede afinada a 1,2 no jack: a rosca de 3,55 com porca de 3,5 não pega em parede de 2 | 1,2 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.PCB_L` | ≈22 (texto 'aprox.'; foto: 21,8) | 22 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.PCB_W` | ≈18 (texto 'aprox.'; foto: 17,2) | 18 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.USBC_W` | receptáculo montado por cima, centrado na aresta curta | 8,94 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.USBC_H` | idem | 3,26 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.USBC_L` | profundidade do receptáculo | 7,35 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| HW-189 | `hw189.USBC_OUT` | boca passa um pouco da aresta | 0,5 mm | ± 0,3 | `hardware/cad/parts/painel.py` |
| Alto-falante 2030 do kit | `alto_falante.R_CANTO` | raio dos cantos: desenhado, sem cota | 2,5 mm | ± 0,3 | `hardware/cad/parts/speaker_2030.py` |
| Alto-falante 2030 do kit | `alto_falante.MODELO_NO_KIT` | o kit não diz se é o tipo B (6,8) ou o padrão de 4 pinos (5,5) | 1 | sim/não | `hardware/cad/parts/speaker_2030.py` |
| Alto-falante 2030 do kit | `alto_falante.ABERTURA_L` | elipse da membrana, medida na imagem | 26 mm | ± 0,3 | `hardware/cad/parts/speaker_2030.py` |
| Módulo 12×12 com capa | `tact12.PCB_L` | ≈19,3 | 19,3 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.PCB_W` | ≈13,4 | 13,4 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.SW_X0` | corpo da chave em X 5,5–17,6 | 5,5 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.CAP_D` | capa vendida avulsa (11,5 × 8,3); a do módulo não tem cota | 11,5 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.CAP_H` | altura da capa avulsa; com o total de 13 da listagem, a capa do módulo teria ~6,8: conflito | 8,3 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.CAP_GAP` | folga entre a saia da capa e o corpo da chave | 0,3 mm | ± 0,1 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.EMBOLO` | êmbolo quadrado 3,8 (tipo projetado; o plano tem Ø7,1): variante do módulo não confirmada | 3,8 mm | ± 0,1 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.HDR_X` | fileira dos pinos a ≈2,2 da aresta esquerda | 2,2 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| Módulo 12×12 com capa | `tact12.HDR_OUT` | pontas saem ≈5,5 além da aresta esquerda | 5,5 mm | ± 0,3 | `hardware/cad/parts/tact12_module.py` |
| TDA1308 | `tda1308.PCB_L` | 20 × 20 pelo título de um anúncio parecido; o do Mercado Livre não foi lido | 20 mm | ± 0,3 | `hardware/cad/parts/tda1308.py` |
| TDA1308 | `tda1308.PCB_W` | idem | 20 mm | ± 0,3 | `hardware/cad/parts/tda1308.py` |
| TDA1308 | `tda1308.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/tda1308.py` |
| TDA1308 | `tda1308.COMP_H` | envelope dos componentes acima da PCB (eletrolíticos de saída, se houver) | 7 mm | ± 0,3 | `hardware/cad/parts/tda1308.py` |
| TDA1308 | `tda1308.PAD_BORDA` | fileiras de pads a 1,5 da aresta, passo 2,54 (entrada, saída e alimentação) | 1,5 mm | ± 0,3 | `hardware/cad/parts/tda1308.py` |
| Tecla impressa das funções | `tecla.ENCAIXE` | êmbolo quadrado 3,8 (variante do módulo não confirmada) | 3,8 mm | ± 0,1 | `hardware/cad/parts/tecla_impressa.py` |
| Tecla impressa das funções | `tecla.FOLGA_ENCAIXE` | folga por lado no encaixe (testar na impressora) | 0,1 mm | ± 0,1 | `hardware/cad/parts/tecla_impressa.py` |
| Capas MX impressas | `teclas.VAO` | entre capas vizinhas (0,3 por lado) e entre o bloco e a borda do poço; conferir com duas capas impressas | 0,6 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Capas MX impressas | `teclas.CAPA_1U` | base de uma capa MX de 1u, para comparar o canto com o de uma 2u | 18,2 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.HASTE` | topo da haste acima da face de cima da placa: 0,60 pol da PCB menos 0,197 pol da PCB à placa; Redragon: não medido; medir na peça quando chegar | 10,2 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CARCACA_TOPO` | 11,60 (topo da carcaça acima da base) − 5,00; Cherry: 0,46 − 0,197 pol; Redragon: não medido; medir na peça quando chegar | 6,6 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.PLACA_A_PCB` | 5,00 da face de cima da placa à base da carcaça, que assenta na placa perfurada; Cherry: 0,197 +0,012 pol; Redragon: não medido; medir na peça quando chegar | 5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.TERMINAIS` | 0,13 pol abaixo da base; cortados a 1,5 abaixo da placa perfurada; Redragon: não medido; medir na peça quando chegar | 3,3 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.POSTE` | pino central 2,70 abaixo da base; Redragon: não medido; medir na peça quando chegar | 2,7 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.POSTE_D` | pino central Ø3,85; furo Ø4,00 ± 0,10; Redragon: não medido; medir na peça quando chegar | 3,85 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.RECORTE` | recorte da placa 14,00 +0,05/−0,02; Cherry: 0,551 ± 0,002 pol; Redragon: não medido; medir na peça quando chegar | 14 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.PLACA_T` | placa de 1,50 +0,01/−0,05; Cherry: 0,06 ± 0,004 pol; Redragon: não medido; medir na peça quando chegar | 1,5 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CURSO_MX` | curso total do padrão MX, 4,0 (Cherry 0,16 −0,015 pol): a capa é desenhada para ele; Redragon: não medido; medir na peça quando chegar | 4 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CARCACA_X` | carcaça de cima 15,90 × 15,70 na base; MX2A: 15,63; Redragon: não medido; medir na peça quando chegar | 15,9 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CARCACA_Y` | idem; Redragon: não medido; medir na peça quando chegar | 15,7 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CORPO` | carcaça de baixo 14,00 ± 0,05 (passa no recorte); Redragon: não medido; medir na peça quando chegar | 14 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.TRAVAS` | travas sob a placa: 14,90; Redragon: não medido; medir na peça quando chegar | 14,9 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CRUZ` | cruz 4,00 +0,05/−0,1 nos dois sentidos; Redragon: não medido; medir na peça quando chegar | 4 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CRUZ_BARRA_Y` | barra no sentido Y: 1,30 ± 0,04 de largura; Redragon: não medido; medir na peça quando chegar | 1,3 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CRUZ_BARRA_X` | barra no sentido X: 1,10 ± 0,04 de espessura; Redragon: não medido; medir na peça quando chegar | 1,1 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CURSO` | curso total 3,5 ± 0,3; pré-curso 2,0 ± 0,5; 50 ± 5 gf | 3,5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.CARCACA_TOPO_W` | largura do topo da carcaça, só para a vista (o desenho não cota) | 11 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.ABERTURA` | abertura no topo da carcaça por onde a haste da capa desce no fim do curso (não cotada) | 6 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.HASTE_CAPA_D` | haste da capa Ø5,5 em volta da cruz | 5,5 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| Redragon A118L-PC | `chave_mx.ENCAIXE_FOLGA` | encaixe 0,10 maior que a cruz em cada medida (4,10 × 1,20 e 1,40 × 4,10); ajustar com uma capa de teste | 0,1 mm | ± 0,1 | `hardware/cad/parts/teclas.py` |
| CD74HC4067 (SK3048) | `cd74hc4067.PCB_L` | ≈40,5 ('aproximadamente') | 40,5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| CD74HC4067 (SK3048) | `cd74hc4067.PCB_W` | ≈17,6 ('aproximadamente') | 17,6 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| CD74HC4067 (SK3048) | `cd74hc4067.PCB_T` | espessura não publicada | 1,6 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| CD74HC4067 (SK3048) | `cd74hc4067.CI_H` | CI SSOP-24 ≈8,2 × 5,3 × 2 | 2 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Capacitor 100 nF | `cap100n.W` | envelope 5 × 2,5 × 5 | 5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Capacitor 100 nF | `cap100n.T` | idem | 2,5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| Capacitor 100 nF | `cap100n.H` | idem | 5 mm | ± 0,3 | `hardware/cad/parts/teclas.py` |
| DEV-KIT | `devkit.MOD_PCB_T` | placa do módulo: presente a z=0,3 e ausente a z=1,0; valor exato entre os dois | 0,8 mm | ± 0,3 | `hardware/cad/parts/waveshare_p4_devkit.py` |
| DEV-KIT | `devkit.SPK_PLUG_DIR` | lado de entrada do plugue (−X): inferido da seção (a base avança para −X) | -1 | sim/não | `hardware/cad/parts/waveshare_p4_devkit.py` |
| Fio 26 AWG | `gabinete.FIO_D` | diâmetro externo do fio 26 AWG de silicone | 1,4 mm | ± 0,2 | `hardware/cad/gabinete.py` |
| Canais de fio | `gabinete.OCUPACAO` | fração da seção do canal ocupada pelos fios (conferir passando os fios) | 0,5 | ≤ 0,5 | `hardware/cad/gabinete.py` |
