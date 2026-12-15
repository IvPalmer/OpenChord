# Carrinho atual (base)

Externo: 160.0 × 94.0 × 32.0 mm (sem capas/joystick acima da tampa)
Cavidade: 156.0 × 90.0 × 28.0 mm; fiação: dupont

Ponto mais alto (controle acima da tampa): 48.0 mm do fundo externo

## Checagem de folgas
- exclusão devkit.hdr40_dupont × acorde_4 [capa]: 2.8 mm³
- exclusão devkit.hdr40_dupont × funcao_1 [capa, chave, hdr_plastico, pcb]: 276.1 mm³
- exclusão devkit.hdr40_dupont × oled [area_visao, pcb, vidro]: 365.9 mm³
- exclusão devkit.hdr40_dupont × tampa: 7.0 mm³
- exclusão pcm5102.hdr_dupont × ky023 [pcb]: 52.5 mm³
- interferência pcm5102 [hdr_pinos] × casco: 3.4 mm³
- exclusão acorde_1.hdr_dupont × acorde_5 [chave, pcb]: 24.6 mm³
- exclusão acorde_2.hdr_dupont × acorde_5 [chave, pcb]: 24.3 mm³
- exclusão acorde_2.hdr_dupont × acorde_6 [chave, pcb]: 24.6 mm³
- exclusão acorde_3.hdr_dupont × acorde_6 [chave, pcb]: 24.3 mm³
- exclusão acorde_3.hdr_dupont × acorde_7 [chave, pcb]: 24.6 mm³
- exclusão acorde_4.hdr_dupont × acorde_7 [chave, pcb]: 24.3 mm³
- exclusão acorde_5.hdr_dupont × alto_falante [corpo]: 96.1 mm³
- exclusão acorde_6.hdr_dupont × alto_falante [corpo]: 96.8 mm³
- exclusão funcao_3.hdr_dupont × ky040 [corpo]: 47.3 mm³
- exclusão oled.hdr_dupont × devkit [pcb]: 40.0 mm³

## Peças (caixa envolvente na cavidade)
- devkit: x[98.7, 155.5] y[1.2, 89.5] z[1.7, 21.8]
- lipo: x[25.0, 92.0] y[49.0, 89.0] z[-0.0, 12.0]
- alto_falante: x[44.0, 84.0] y[66.0, 86.0] z[20.9, 27.7]
- mhcd42: x[31.5, 56.5] y[3.0, 20.0] z[0.0, 4.0]
- diodo_1: x[31.5, 49.0] y[20.4, 25.6] z[0.0, 5.3]
- diodo_2: x[31.5, 49.0] y[26.2, 31.4] z[0.0, 5.3]
- lm386_1: x[57.0, 98.0] y[1.5, 15.5] z[0.0, 11.6]
- lm386_2: x[57.0, 98.0] y[16.5, 30.5] z[0.0, 11.6]
- capacitor_1: x[35.0, 64.5] y[31.5, 47.5] z[0.0, 16.0]
- capacitor_2: x[68.6, 98.1] y[31.5, 47.5] z[0.0, 16.0]
- pcm5102: x[0.6, 19.1] y[7.4, 39.0] z[-1.4, 10.1]
- ky023: x[3.5, 30.5] y[8.5, 50.5] z[12.0, 44.0]
- acorde_1: x[32.5, 47.5] y[4.2, 29.0] z[20.1, 32.5]
- acorde_2: x[50.0, 65.0] y[4.2, 29.0] z[20.1, 32.5]
- acorde_3: x[67.5, 82.5] y[4.2, 29.0] z[20.1, 32.5]
- acorde_4: x[85.0, 100.0] y[4.2, 29.0] z[20.1, 32.5]
- acorde_5: x[41.2, 56.2] y[32.2, 57.0] z[20.1, 32.5]
- acorde_6: x[58.8, 73.8] y[32.2, 57.0] z[20.1, 32.5]
- acorde_7: x[76.2, 91.2] y[32.2, 57.0] z[20.1, 32.5]
- funcao_1: x[100.5, 115.5] y[4.2, 29.0] z[20.1, 32.5]
- funcao_2: x[116.5, 131.5] y[4.2, 29.0] z[20.1, 32.5]
- funcao_3: x[132.5, 147.5] y[4.2, 29.0] z[20.1, 32.5]
- oled: x[99.0, 134.4] y[26.0, 59.5] z[16.6, 27.9]
- ky040: x[135.5, 154.5] y[34.5, 66.5] z[19.9, 46.0]
- jack_midi: x[-5.5, 13.4] y[39.5, 51.0] z[2.0, 12.0]
- jack_audio: x[-5.5, 13.4] y[52.0, 63.5] z[2.0, 12.0]
- usbc_painel: x[0.3, 22.8] y[64.5, 82.5] z[2.0, 6.9]
- chave: x[7.7, 24.0] y[71.5, 96.0] z[8.8, 25.1]
- espacador_28: x[148.3, 154.1] y[2.5, 7.5] z[5.5, 26.0]
- espacador_29: x[99.3, 105.1] y[60.5, 65.5] z[5.5, 26.0]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, sobre a LiPo, tocando para cima por uma grade.
