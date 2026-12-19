# Manual de montagem

Página estática em português e inglês, publicada como `manual.html` (aba Build do site). `make artefato` a monta só com
Python; as imagens ficam no git porque o build do site não tem Blender.

| Arquivo | O que é |
| --- | --- |
| `conteudo.py` | Todo o texto, em pares (pt, en): passos, lista de peças, medições |
| `fios.py` | A fiação, fio a fio: esquemas, listas de marcar, verso da placa e mapa do conector. `python3 fios.py` confere com `pinagem.py` |
| `cenas.json` | Uma cena por imagem: o que aparece, o que está afastado, câmera, pontos numerados, guias e cotas (mm do CAD) |
| `build_manual.py` | Gera a página e o molde 1:1 da placa perfurada; recusa legenda que não bate com os pontos |
| `manual.html` | Estrutura, estilo e script da página |
| `exportar.py`, `cena.py`, `converter.py` | CAD → malhas → Blender → `img/` |

## Refazer as imagens

Quando o modelo 3D mudar (na pasta `site/manual`, com `T` sendo uma pasta temporária):

```bash
(cd ../../hardware/cad && python ../../site/manual/exportar.py $T)   # cadquery
Blender -b -P cena.py -- $T/pecas.npz $T/pecas.json cenas.json $T [ids...] [--rapido]
python converter.py $T                                              # numpy e Pillow
```

O contorno do molde está em `molde()` e a pinagem vem de `hardware/cad/pinagem.py`.

## A conferir com as peças na mão

- Medidas dos furos e bordas que os suportes usam: tabela em `docs/medicoes.md`.
- Nomes e ordem dos terminais do TDA1308, do MH-CD42 e da tela: seguir a serigrafia.
- Alimentação do GY-PCM5102 pelo VIN em 5 V e as quatro pontes de solda do verso (1 = L, 2 = L, 3 = H, 4 = L).
