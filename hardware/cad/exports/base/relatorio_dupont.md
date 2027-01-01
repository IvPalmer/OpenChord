# Base: v2l (7 teclas MX Redragon, folga de 1,5 a 2,0, fixação M2)

Externo: 146.53 × 117.21 × 32.40 mm (sem capas/joystick acima da tampa)
Cavidade: 142.53 × 113.21 × 28.40 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 50.4 mm do fundo externo

## Checagem de folgas
Interferência entre peças, exclusões (plugues, cabos, canais de fios) e gabinete; folga mínima entre corpos 1,5 (alvo 2,0), salvo as exceções da tabela de folgas; pinagem da proposta do firmware contra a imagem "Pin Definitions".
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão funcao_1.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_2.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_3.hdr_dupont × casco: 38.7 mm³
- exclusão oled.hdr_dupont × devkit [fpc, pcb]: 43.4 mm³
- exclusão devkit.hdr40_dupont × funcao_2 [hdr_pino, pcb]: 9.3 mm³
- exclusão devkit.hdr40_dupont × funcao_3 [hdr_pino, pcb]: 10.6 mm³
- exclusão devkit.hdr40_dupont × oled [pcb, vidro]: 80.1 mm³
- exclusão devkit.hdr40_dupont × bandeja_funcoes [corpo]: 412.1 mm³
- exclusão devkit.hdr40_dupont × moldura_oled [corpo]: 121.3 mm³
- exclusão devkit.hdr40_dupont × tampa: 202.8 mm³
- exclusão tda1308.fios_entrada × quadro_teclas [quadro]: 62.7 mm³
- exclusão tda1308.fios_entrada × resistores_teclas [r100k, terminal]: 7.5 mm³
- exclusão tda1308.fios_entrada × tampa: 4.3 mm³
- exclusão tda1308.fios_saida × quadro_teclas [quadro]: 5.4 mm³
- exclusão tda1308.fios_5v × quadro_teclas [quadro]: 19.4 mm³

## Peças (caixa envolvente na cavidade)
- ky023: x[5.0, 31.0] y[4.5, 46.3] z[12.4, 42.1]
- funcao_1: x[40.0, 55.0] y[84.4, 109.2] z[20.5, 32.9]
- funcao_2: x[57.0, 72.0] y[84.4, 109.2] z[20.5, 32.9]
- funcao_3: x[74.0, 89.0] y[84.4, 109.2] z[20.5, 32.9]
- oled: x[97.5, 133.0] y[75.0, 108.8] z[17.0, 28.2]
- devkit: x[53.7, 142.0] y[52.8, 109.5] z[0.7, 20.8]
- tecla_1: x[36.8, 59.0] y[11.4, 45.9] z[29.2, 35.9]
- tecla_2: x[36.8, 69.2] y[46.5, 71.8] z[29.2, 34.9]
- tecla_3: x[59.6, 81.9] y[11.4, 45.9] z[29.2, 35.9]
- tecla_4: x[69.8, 94.6] y[46.5, 71.8] z[29.2, 34.9]
- tecla_5: x[82.5, 104.7] y[11.4, 45.9] z[29.2, 35.9]
- tecla_6: x[95.2, 127.6] y[46.5, 71.8] z[29.2, 34.9]
- tecla_7: x[105.3, 127.6] y[11.4, 45.9] z[29.2, 35.9]
- quadro_teclas: x[35.5, 128.8] y[2.0, 81.2] z[15.0, 23.2]
- chaves_teclas: x[39.9, 124.4] y[20.8, 67.1] z[14.9, 33.4]
- resistores_teclas: x[42.9, 104.0] y[10.2, 17.9] z[16.2, 21.7]
- usbc_painel: x[0.3, 22.6] y[20.5, 38.3] z[2.5, 7.5]
- mhcd42: x[1.2, 26.3] y[52.5, 69.8] z[2.6, 6.6]
- chave: x[-6.0, 18.5] y[73.8, 90.1] z[2.3, 18.6]
- jack_audio: x[10.0, 21.5] y[99.8, 118.7] z[2.0, 12.0]
- jack_midi: x[23.5, 35.0] y[99.8, 118.7] z[2.0, 12.0]
- tda1308: x[33.2, 53.2] y[2.0, 22.0] z[2.6, 6.0]
- pcm5102: x[32.1, 63.6] y[30.5, 49.7] z[1.2, 12.7]
- lipo: x[65.5, 132.5] y[2.5, 42.5] z[-0.0, 12.0]
- mux: x[34.3, 52.1] y[57.7, 98.3] z[3.3, 9.2]
- ky040: x[2.5, 28.5] y[48.5, 67.5] z[18.8, 46.8]
- knob_encoder: x[11.5, 24.5] y[51.5, 64.5] z[30.4, 48.4]
- alto_falante: x[8.4, 28.7] y[70.5, 108.6] z[21.0, 28.1]
- trava_usb_carga: x[14.0, 22.0] y[36.7, 55.1] z[4.2, 6.6]
- trava_pcm: x[35.6, 43.6] y[48.1, 56.4] z[4.2, 6.6]
- trava_tda: x[32.2, 40.2] y[20.8, 30.8] z[3.0, 6.6]
- trava_lipo_1: x[57.4, 72.0] y[5.0, 13.0] z[9.0, 14.6]
- trava_lipo_2: x[128.0, 142.5] y[26.0, 34.0] z[9.0, 14.6]
- bandeja_funcoes: x[30.9, 96.7] y[82.6, 111.1] z[17.5, 21.9]
- moldura_oled: x[89.8, 140.7] y[65.8, 108.8] z[22.4, 25.4]
- travessa_som: x[0.4, 36.6] y[91.6, 99.6] z[17.9, 20.9]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; a placa das chaves (PLA) segura as chaves, sem placa de circuito: os fios soldam nos terminais; 4 M2 × 10 de baixo, direto nas torres da tampa.
- Os 4 resistores do meio dos fios (2× 100 kΩ, 10 Ω e 33 Ω 3 W) ficam nos berços da borda da frente da placa das chaves; as teclas usam o pull-up interno do SIG do multiplexador.
- Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira atrás do bloco.
- DEV-KIT deitada, portas nas aberturas da parede da direita; a RJ45 fica à direita da tecla 6, não embaixo dela.
- Tampa presa por 4 M2 nos cantos; a torre do canto de trás à direita é suspensa (as USB-A passam embaixo).
