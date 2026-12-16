# Carrinho atual (base)

Externo: 160.0 × 100.0 × 32.0 mm (sem capas/joystick acima da tampa)
Cavidade: 156.0 × 96.0 × 28.0 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 48.0 mm do fundo externo

## Teclas Hall: folga ímã–sensor (calculada; valores de projeto são estimativa)

| Estado | Ângulo | Vertical (centro da face) | Distância (centro) | Mínima (face inteira) |
| --- | --- | --- | --- | --- |
| repouso | 0.00° | 8.70 mm | 8.70 mm | 8.70 mm |
| fundo | 6.56° | 5.70 mm | 5.71 mm | 5.71 mm |
| aftertouch | 8.09° | 5.00 mm | 5.01 mm | 5.01 mm |

Mangueira esmagada 0.90 mm no aftertouch completo; limite: 4.0 mm.

## Checagem de folgas
- exclusão devkit.hdr40_dupont × tecla_hall_6 [mola, tecla]: 237.9 mm³
- exclusão devkit.hdr40_dupont × chassi_teclas [batente, guia, parede]: 181.7 mm³
- exclusão devkit.hdr40_dupont × eixo_hall [eixo]: 35.9 mm³
- exclusão devkit.hdr40_dupont × placa_hall [placa]: 195.5 mm³
- exclusão devkit.hdr40_dupont × oled [pcb]: 20.6 mm³
- exclusão devkit.hdr40_dupont × tampa: 7.0 mm³
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão pcm5102.hdr_dupont × ky023 [corpo, pcb]: 391.8 mm³
- interferência pcm5102 [hdr_pinos] × casco: 3.4 mm³
- exclusão funcao_3.hdr_dupont × casco: 4.7 mm³
- exclusão oled.hdr_dupont × devkit [pcb]: 40.0 mm³
- exclusão ky040.hdr_dupont × espacador_30 [corpo]: 20.8 mm³

## Peças (caixa envolvente na cavidade)
- devkit: x[98.7, 155.5] y[7.2, 95.5] z[1.7, 21.8]
- tecla_hall_1: x[2.5, 20.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_2: x[21.5, 39.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_3: x[40.5, 58.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_4: x[59.5, 77.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_5: x[78.5, 96.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_6: x[97.5, 115.5] y[5.0, 47.0] z[21.1, 32.0]
- tecla_hall_7: x[116.5, 134.5] y[5.0, 47.0] z[21.1, 32.0]
- chassi_teclas: x[1.7, 135.3] y[1.7, 50.7] z[18.3, 28.0]
- eixo_hall: x[2.0, 135.0] y[40.5, 43.5] z[22.8, 25.8]
- placa_hall: x[8.5, 128.5] y[11.4, 38.7] z[14.8, 23.4]
- lipo: x[1.0, 68.0] y[2.0, 42.0] z[-0.0, 12.0]
- lm386_1: x[68.5, 82.5] y[1.0, 42.0] z[0.0, 11.6]
- lm386_2: x[83.0, 97.0] y[1.0, 42.0] z[0.0, 11.6]
- placa_or: x[8.5, 39.0] y[43.4, 51.0] z[0.5, 16.2]
- capacitor_1: x[56.0, 72.0] y[47.0, 81.5] z[0.0, 16.0]
- capacitor_2: x[72.5, 88.5] y[47.0, 81.5] z[0.0, 16.0]
- ky023: x[5.0, 47.0] y[51.3, 78.3] z[12.0, 44.0]
- pcm5102: x[23.3, 54.9] y[50.8, 69.3] z[-1.4, 10.1]
- mhcd42: x[30.5, 55.5] y[71.5, 88.5] z[0.0, 4.0]
- funcao_1: x[49.9, 64.9] y[51.7, 76.5] z[20.1, 32.5]
- funcao_2: x[65.9, 80.9] y[51.7, 76.5] z[20.1, 32.5]
- funcao_3: x[81.9, 96.9] y[51.7, 76.5] z[20.1, 32.5]
- oled: x[98.0, 133.4] y[60.8, 94.3] z[16.6, 27.9]
- alto_falante: x[133.9, 153.9] y[55.0, 95.0] z[20.9, 27.7]
- ky040: x[135.3, 154.3] y[19.0, 51.0] z[19.9, 46.0]
- usbc_painel: x[0.3, 22.8] y[52.0, 70.0] z[2.0, 6.9]
- chave: x[-6.0, 18.5] y[78.3, 94.7] z[8.8, 25.1]
- jack_midi: x[58.0, 69.5] y[82.6, 101.5] z[2.0, 12.0]
- jack_audio: x[71.0, 82.5] y[82.6, 101.5] z[2.0, 12.0]
- espacador_30: x[148.3, 154.1] y[8.5, 13.5] z[5.5, 26.0]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, sobre a RJ45 da DEV-KIT, tocando para cima por uma grade.
- Teclas Hall: exclusão `curso` = tecla, ímã e calço varridos do repouso ao aftertouch completo.
