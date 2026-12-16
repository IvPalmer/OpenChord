# Carrinho atual (base)

Externo: 160.0 × 94.0 × 31.0 mm (sem capas/joystick acima da tampa)
Cavidade: 156.0 × 90.0 × 27.0 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 47.0 mm do fundo externo

## Teclas Hall: folga ímã–sensor (calculada; valores de projeto são estimativa)

| Estado | Ângulo | Vertical (centro da face) | Distância (centro) | Mínima (face inteira) |
| --- | --- | --- | --- | --- |
| repouso | 0.00° | 8.70 mm | 8.70 mm | 8.70 mm |
| fundo | 6.56° | 5.70 mm | 5.71 mm | 5.71 mm |
| aftertouch | 8.09° | 5.00 mm | 5.01 mm | 5.01 mm |

Mangueira esmagada 0.90 mm no aftertouch completo. Folga mínima aceita: 4.0 mm (abaixo disso o build falha).

## Checagem de folgas
- exclusão devkit.hdr40_dupont × tecla_hall_6 [mangueira, mola, tecla]: 246.0 mm³
- exclusão devkit.hdr40_dupont × chassi_teclas [batente, guia, limitador, parede, poste]: 212.7 mm³
- exclusão devkit.hdr40_dupont × eixo_hall [eixo]: 35.9 mm³
- exclusão devkit.hdr40_dupont × placa_hall [placa, terminal]: 223.3 mm³
- exclusão devkit.hdr40_dupont × oled [pcb]: 20.6 mm³
- exclusão devkit.hdr40_dupont × tampa: 5.4 mm³
- exclusão ky023.hdr_dupont × casco: 64.5 mm³
- exclusão pcm5102.hdr_dupont × chassi_teclas [parede]: 24.5 mm³
- exclusão pcm5102.hdr_dupont × ky023 [corpo, pcb]: 285.8 mm³
- interferência pcm5102 [hdr_pinos] × casco: 3.4 mm³
- exclusão funcao_1.hdr_dupont × casco: 9.7 mm³
- exclusão funcao_2.hdr_dupont × casco: 9.7 mm³
- exclusão funcao_3.hdr_dupont × casco: 33.9 mm³
- exclusão tda1308.fios_entrada × funcao_2 [chave, pcb]: 46.6 mm³
- exclusão tda1308.fios_saida × funcao_3 [chave, pcb]: 47.7 mm³
- exclusão tda1308.fios_5v × funcao_2 [chave, pcb]: 25.7 mm³
- exclusão oled.hdr_dupont × devkit [pcb]: 40.0 mm³
- exclusão ky040.hdr_dupont × espacador_26 [corpo]: 10.4 mm³

## Peças (caixa envolvente na cavidade)
- devkit: x[98.7, 155.5] y[1.2, 89.5] z[0.7, 20.8]
- tecla_hall_1: x[2.5, 20.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_2: x[21.5, 39.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_3: x[40.5, 58.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_4: x[59.5, 77.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_5: x[78.5, 96.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_6: x[97.5, 115.5] y[5.0, 47.0] z[20.1, 31.0]
- tecla_hall_7: x[116.5, 134.5] y[5.0, 47.0] z[20.1, 31.0]
- chassi_teclas: x[1.7, 135.3] y[1.7, 50.7] z[17.3, 27.0]
- eixo_hall: x[2.0, 135.0] y[40.5, 43.5] z[21.8, 24.8]
- placa_hall: x[8.5, 128.5] y[11.4, 38.7] z[13.8, 22.4]
- lipo: x[1.0, 68.0] y[2.0, 42.0] z[-0.0, 12.0]
- ky023: x[5.0, 47.0] y[51.3, 78.3] z[11.0, 43.0]
- pcm5102: x[23.3, 54.9] y[46.5, 65.0] z[-1.4, 10.1]
- mhcd42: x[13.0, 38.0] y[66.0, 83.0] z[0.0, 4.0]
- funcao_1: x[49.9, 64.9] y[51.7, 76.5] z[19.1, 31.5]
- funcao_2: x[65.9, 80.9] y[51.7, 76.5] z[19.1, 31.5]
- funcao_3: x[81.9, 96.9] y[51.7, 76.5] z[19.1, 31.5]
- tda1308: x[67.0, 87.0] y[52.0, 72.0] z[0.0, 8.6]
- oled: x[98.0, 133.4] y[54.8, 88.3] z[15.6, 26.9]
- alto_falante: x[133.9, 153.9] y[51.5, 89.5] z[19.9, 26.7]
- ky040: x[135.3, 154.3] y[19.0, 51.0] z[18.9, 45.0]
- usbc_painel: x[0.3, 22.8] y[46.0, 64.0] z[2.0, 6.9]
- chave: x[48.9, 65.2] y[71.5, 96.0] z[2.3, 18.6]
- jack_audio: x[66.0, 77.5] y[76.6, 95.5] z[2.0, 12.0]
- jack_midi: x[79.0, 90.5] y[76.6, 95.5] z[2.0, 12.0]
- espacador_26: x[148.3, 154.1] y[2.5, 7.5] z[4.5, 25.0]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, sobre a RJ45 da DEV-KIT, tocando para cima por uma grade.
- Teclas Hall: exclusão `curso` = tecla, ímã e calço varridos do repouso ao aftertouch completo.
- Resistores (33 Ω 3 W, 10 Ω, 5,1 kΩ, 10 kΩ, 2× 100 kΩ) deitados sob a faixa das teclas Hall.
