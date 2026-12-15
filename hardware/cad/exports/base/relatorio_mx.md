# Carrinho atual (base) com acordes em MX 2u

Externo: 160.0 × 94.0 × 32.0 mm (sem capas/joystick acima da tampa)
Cavidade: 156.0 × 90.0 × 28.0 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 48.0 mm do fundo externo

## Checagem de folgas
- interferência alto_falante [corpo, membrana] × acorde_5 [carcaca, carcaca_baixo, fio]: 377.5 mm³
- interferência alto_falante [corpo, membrana] × acorde_6 [carcaca, carcaca_baixo, fio]: 330.9 mm³
- interferência acorde_4 [carcaca, carcaca_baixo, carcaca_base, carcaca_cima] × funcao_1 [capa, chave]: 262.0 mm³
- interferência acorde_4 [carcaca, carcaca_baixo] × oled [area_visao, pcb, vidro]: 97.7 mm³
- exclusão acorde_4.tecla_mx_2u_curso × funcao_1 [capa]: 34.2 mm³

## Peças (caixa envolvente na cavidade)
- devkit: x[98.7, 155.5] y[1.2, 89.5] z[1.7, 21.8]
- lipo: x[25.0, 92.0] y[49.0, 89.0] z[-0.0, 12.0]
- alto_falante: x[44.0, 84.0] y[66.0, 86.0] z[20.9, 27.7]
- mhcd42: x[18.6, 35.6] y[21.0, 46.0] z[0.0, 4.0]
- capacitor_1: x[36.1, 52.1] y[1.0, 35.5] z[0.0, 16.0]
- capacitor_2: x[52.6, 68.6] y[1.0, 35.5] z[0.0, 16.0]
- lm386_1: x[69.1, 83.1] y[1.0, 42.0] z[0.0, 11.6]
- lm386_2: x[83.6, 97.6] y[1.0, 42.0] z[0.0, 11.6]
- placa_or: x[37.0, 67.5] y[40.0, 47.6] z[0.5, 16.2]
- pcm5102: x[0.6, 19.1] y[7.4, 39.0] z[0.0, 6.6]
- ky023: x[3.5, 30.5] y[8.5, 50.5] z[12.0, 44.0]
- acorde_1: x[32.0, 50.0] y[2.5, 39.5] z[21.7, 43.2]
- acorde_2: x[51.0, 69.0] y[2.5, 39.5] z[21.7, 43.2]
- acorde_3: x[70.1, 88.1] y[2.5, 39.5] z[21.7, 43.2]
- acorde_4: x[89.2, 107.2] y[2.5, 39.5] z[21.7, 43.2]
- acorde_5: x[41.5, 59.5] y[40.6, 77.6] z[21.7, 43.2]
- acorde_6: x[60.6, 78.6] y[40.6, 77.6] z[21.7, 43.2]
- acorde_7: x[79.6, 97.6] y[40.6, 77.6] z[21.7, 43.2]
- funcao_1: x[100.5, 115.5] y[4.2, 29.0] z[20.1, 32.5]
- funcao_2: x[116.5, 131.5] y[4.2, 29.0] z[20.1, 32.5]
- funcao_3: x[132.5, 147.5] y[4.2, 29.0] z[20.1, 32.5]
- oled: x[99.0, 134.4] y[26.0, 59.5] z[16.6, 27.9]
- ky040: x[135.5, 154.5] y[34.5, 66.5] z[19.9, 46.0]
- jack_midi: x[-5.5, 13.4] y[39.5, 51.0] z[2.0, 12.0]
- jack_audio: x[-5.5, 13.4] y[52.0, 63.5] z[2.0, 12.0]
- usbc_painel: x[0.3, 22.8] y[64.5, 82.5] z[2.0, 6.9]
- chave: x[7.7, 24.0] y[71.5, 96.0] z[8.8, 25.1]
- espacador_27: x[148.3, 154.1] y[2.5, 7.5] z[5.5, 26.0]
- espacador_28: x[99.3, 105.1] y[60.5, 65.5] z[5.5, 26.0]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, sobre a LiPo, tocando para cima por uma grade.
