# Compras

Estado em 2026-12-26. As compras são decisão do Palmer: aqui fica o que foi comprado, onde e o
que falta. A lista de peças com as medidas está em `docs/plans/2026-12-15-modelo-3d.md`.

## Comprado

| Loja | Itens |
| --- | --- |
| SmartKits (chegou; conteúdo da caixa ainda não conferido) | Waveshare ESP32-P4 (DEV-KIT), GY-PCM5102, KY-040, KY-023, OLED 1,3" I²C, MH-CD42, mini chave gangorra SK4829, multiplexador CD74HC4067, 3 módulos push button 12×12 com capa, USB-C fêmea 12 pinos (HW-189), placa perfurada 8×12, resistores 1/4 W (10 Ω, 5,1 kΩ, 10 kΩ e 100 kΩ, 10 de cada), resistor 33 Ω 3 W, capacitores 100 nF, termo-retrátil, cabo USB-C, protoboard 830, jumpers |
| Mercado Livre | LiPo Rontek 3,7 V 4000 mAh 12×40×65 (chegou). O amplificador TDA1308 consta como entregue em 18/12, mas não chegou |
| Amazon | Chaves Redragon Tiger A118L-PC, 38 unidades (R$ 85,99) |
| Hu Infinito, pelo site (R$ 63,62) | 2 jacks PJ-324, solda 0,5 mm Sn63 15 g, fluxo pastoso 10 g, malha dessoldadora 1,5 mm, cabo flat 14 vias 26 AWG, alicate de cortar e decapar PCAFC170 |
| Hu Infinito, no balcão, 18/12 (R$ 3,20) | Fio 22 AWG, 1 m preto e 1 m vermelho |
| Em casa | Multímetro, furadeira e brocas (4 mm para o pino central das chaves e ~1,5 mm para o terminal fora da grade), filamento PLA |

## Falta

A Hu Infinito (CLN 205, bloco A, loja 21, WhatsApp (61) 3964-8800) está em férias coletivas e reabre em 04/01.

- [ ] Amplificador de fone TDA1308, placa de 20 × 20 mm: comprar outro ([mesmo anúncio](https://www.mercadolivre.com.br/modulo-amplificador-para-fones-de-ouvido-tda1308-estereo/up/MLBU1452696207), R$ 23,90 na primeira compra) e pedir o reembolso do que não chegou. Só a saída de fone depende dele.
- [ ] Parafusos M2 cabeça panela Phillips, 31 no total. Desde 2026-12-28 entram direto no plástico, **sem porca**. Serve o
  M2 comum (de máquina) ou o autoatarraxante para plástico; não serve cabeça chata:
  - 12 × M2 × 6 mm: DEV-KIT 4, travas 3, multiplexador 2, tela 2, canto de trás da tampa 1
  - 15 × M2 × 8 mm: joystick 4, botões 4, tampa 3, bateria 2, alto-falante 2
  - 4 × M2 × 10 mm: bloco das teclas
  - Onde: avulsos no balcão da Hu Infinito, ou um kit com 30 de cada medida, que apareceu por R$ 55,40 na busca do
    [Mercado Livre](https://lista.mercadolivre.com.br/kit-parafuso-m2) em 2026-12-28 (vem com porcas, que sobram; conferir
    medidas e preço no anúncio).
- [ ] Conferir se o cabo flat veio com 1 m: a montagem usa cerca de 14 m de fio 26 AWG, e 1 m de 14 vias dá 14 m. A lista fio a fio está no manual.
- [ ] Alicate de corte diagonal: não entrou no pedido do site. Só se o PCAFC170 não der conta das pernas dos componentes.
- [ ] Conector JST fêmea com fio, igual ao plugue da LiPo: o MH-CD42 só tem terminais de solda (conferir o modelo na bateria entregue).

Só se quiser reserva, porque já vieram na SmartKits: placa perfurada e resistores de 10 kΩ.
