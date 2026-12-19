# Manual de montagem

Página estática em português e inglês, publicada como `manual.html` (aba Build do site). `make artefato` a monta só com
Python; as imagens ficam no git porque o build do site não tem Blender.

| Arquivo | O que é |
| --- | --- |
| `conteudo.py` | Todo o texto, em pares (pt, en): passos, lista de peças, medições e tabelas de ligação |
| `cenas.json` | Uma cena por imagem: o que aparece, o que está afastado, câmera, pontos numerados, guias e cotas (mm do CAD) |
| `build_manual.py` | Gera a página, os esquemas em SVG e o molde 1:1 da placa perfurada; recusa legenda que não bate com os pontos |
| `manual.html` | Estrutura, estilo e script da página |
| `exportar.py`, `cena.py`, `converter.py` | CAD → malhas → Blender → `img/` |

## Refazer as imagens

Quando o modelo 3D mudar (na pasta `site/manual`, com `T` sendo uma pasta temporária):

```bash
(cd ../../hardware/cad && python ../../site/manual/exportar.py $T)   # cadquery
Blender -b -P cena.py -- $T/pecas.npz $T/pecas.json cenas.json $T [ids...] [--rapido]
python converter.py $T                                              # numpy e Pillow
```

O contorno do molde está em `molde()` e o mapa do conector vem de `hardware/cad/pinagem.py`.

## A conferir com as peças na mão

- Suporte do joystick (KY-023): não existe no modelo; a placa dele fica a 12,4 mm do fundo, sem apoio.
- Berços dos botões, da tela e dos módulos do fundo: não modelados; o manual manda usar fita de espuma.
- Alimentação do GY-PCM5102 pelo VIN em 5 V e SCK/FMT no GND: conferir na serigrafia do módulo.
- Feixe da placa perfurada: os 12 fios do relatório não contam o MIDI, o contato do jack 1 e a leitura da bateria.
