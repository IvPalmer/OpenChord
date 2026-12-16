# Carrinho atual (base)

Externo: 127.0 × 110.5 × 30.5 mm (sem capas/joystick acima da tampa)
Cavidade: 123.0 × 106.5 × 26.5 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 46.5 mm do fundo externo

## Teclas: guia contra o tombamento (regra da gaveta; atrito estimado)

Altura guiada (tampa + quadro) 7.45 mm; com μ = 0.30 a capa não trava enquanto ex + ey < 12.4 mm (ex, ey: afastamento da força em relação à chave). Meio da ponta da tecla alta: 12.0; canto da tecla alta: 21.1; canto da tecla larga: 16.6. Nos cantos a capa inclina na folga e apoia a aba sob o quadro; com 0,25 de curso a chave ainda deve acionar (conferir numa impressão).

## Checagem de folgas
- exclusão devkit.hdr40_dupont × funcao_1 [hdr_pino]: 0.8 mm³
- exclusão devkit.hdr40_dupont × funcao_2 [hdr_pino]: 6.2 mm³
- exclusão devkit.hdr40_dupont × funcao_3 [hdr_pino]: 6.2 mm³
- exclusão devkit.hdr40_dupont × oled [pcb, vidro]: 87.7 mm³
- exclusão devkit.hdr40_dupont × tampa: 141.9 mm³
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão tda1308.fios_entrada × ky023 [pcb]: 30.1 mm³
- exclusão tda1308.fios_saida × ky023 [corpo, pcb]: 165.1 mm³
- exclusão tda1308.fios_5v × ky023 [corpo, pcb]: 143.2 mm³
- interferência pcm5102 [hdr_pinos] × casco: 3.4 mm³
- exclusão funcao_1.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_2.hdr_dupont × casco: 38.7 mm³
- exclusão funcao_3.hdr_dupont × casco: 38.7 mm³
- exclusão oled.hdr_dupont × devkit [fpc, pcb]: 43.0 mm³

## Peças (caixa envolvente na cavidade)
- devkit: x[34.1, 122.5] y[43.2, 100.0] z[0.7, 20.8]
- lipo: x[47.5, 114.5] y[1.5, 41.5] z[-0.0, 12.0]
- tecla_1: x[31.8, 51.5] y[7.3, 32.7] z[19.8, 31.0]
- tecla_2: x[42.0, 61.7] y[33.8, 50.2] z[19.8, 30.0]
- tecla_3: x[52.1, 71.8] y[7.3, 32.7] z[19.8, 31.0]
- tecla_4: x[62.3, 82.0] y[33.8, 50.2] z[19.8, 30.0]
- tecla_5: x[72.4, 92.1] y[7.3, 32.7] z[19.8, 31.0]
- tecla_6: x[82.6, 102.3] y[33.8, 50.2] z[19.8, 30.0]
- tecla_7: x[92.8, 112.5] y[7.3, 32.7] z[19.8, 31.0]
- quadro_teclas: x[30.3, 114.0] y[2.0, 51.7] z[18.0, 26.5]
- chaves_teclas: x[35.0, 109.2] y[14.0, 48.0] z[14.9, 26.0]
- mux: x[29.3, 46.9] y[2.2, 42.8] z[7.8, 16.4]
- placa_teclas: x[29.0, 114.5] y[2.0, 52.2] z[10.9, 20.6]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[10.5, 42.5]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[3.0, 23.0] y[28.0, 48.0] z[0.0, 8.6]
- mhcd42: x[29.5, 46.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[1.5, 33.1] y[48.5, 67.0] z[-1.4, 10.1]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[9.0, 20.5] y[93.1, 112.0] z[2.0, 12.0]
- jack_midi: x[21.5, 33.0] y[93.1, 112.0] z[2.0, 12.0]
- ky040: x[4.5, 36.5] y[48.5, 67.5] z[18.4, 44.5]
- alto_falante: x[7.0, 27.0] y[64.0, 102.0] z[19.4, 26.2]
- funcao_1: x[31.5, 46.5] y[74.5, 99.2] z[18.6, 31.0]
- funcao_2: x[47.4, 62.4] y[74.5, 99.2] z[18.6, 31.0]
- funcao_3: x[63.4, 78.4] y[74.5, 99.2] z[18.6, 31.0]
- oled: x[78.3, 113.8] y[65.3, 98.8] z[15.1, 26.4]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Teclas: chave tátil SK3350 sob capa impressa; a saia corre no quadro-guia preso sob a tampa por 4 parafusos M2 que vão até porcas sob a placa.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
