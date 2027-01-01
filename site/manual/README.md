# Manual de montagem

Página estática em português e inglês, publicada como `manual.html` (aba Build do site). `make artefato` a monta só com
Python; as imagens ficam no git porque o build do site não tem Blender.

| Arquivo | O que é |
| --- | --- |
| `conteudo.py` | Todo o texto, em pares (pt, en): passos, lista de peças, medições |
| `fios.py` | As 78 ligações: peça e nome impresso no terminal, nas duas pontas. `python3 fios.py` confere com `pinagem.py` |
| `fios.py`, `BANCADA` | As ligações do teste na protoboard. `conferir_bancada()` exige o mesmo pino e a mesma tensão do aparelho pronto; os testes e o que esperar estão em `conteudo.BANCADA` |
| `pecas.py` | Cada peça desenhada em escala a partir das fotos dos produtos, com a posição de cada pino |
| `rotas.py` | Onde cada peça fica em cada diagrama e o caminho de cada fio. `python3 rotas.py [ids]` recalcula `rotas.json` (≈ 2,5 min) e é obrigatório depois de mexer em ligação, peça ou posição: o build recusa caminhos velhos |
| `test_fios.py` | Confere o resultado sem usar o roteador: pino a pino, sem fio por cima de fio (roda em `make test`) |
| `contorno.py` | Contorno da placa das chaves, para o diagrama |
| `cenas.json` | Uma cena por imagem: o que aparece, o que está afastado, câmera, pontos numerados, guias e cotas (mm do CAD) |
| `build_manual.py` | Gera a página; recusa legenda que não bate com os pontos |
| `manual.html` | Estrutura, estilo e script da página |
| `exportar.py`, `cena.py`, `converter.py` | CAD → malhas → Blender → `img/` |

## A montagem animada (`passo/`)

`passo-a-passo.html` mostra a montagem inteira em 3D, movida pela rolagem ou pelo play: 442 cenas curtas, uma por peça,
parafuso, ponta de fio e ponto de solda (185).

| Arquivo | O que é |
| --- | --- |
| `passo/roteiro.py` | A ordem e o movimento de cada cena. O texto vem de `conteudo.py` e a fiação de `fios.py`; rodar sozinho mostra a contagem |
| `passo/test_roteiro.py` | Recusa ligação, solda, parafuso, peça ou aviso que falte ou se repita, e terminal fora do pino do CAD (roda em `make test`) |
| `passo/cad.json`, `passo/exportar.py` | As malhas, uma por peça, e como tirá-las de novo do CAD quando o modelo mudar (≈ 2 min, cadquery) |
| `passo/cena.js`, `passo/passo.html` | Quem desenha a cena e a página. A tela é função só do tempo, então rolar para trás desfaz a montagem |
| `passo/build_passo.py` | Junta tudo; o three.js sai do visualizador do CAD |

O caminho dos fios no ar é ilustrativo; pontas, cor, bitola e comprimento são os de `fios.py`. A HW-189 fica fora da
comparação com o CAD, porque o desenho dela segue a foto do produto. O teste na protoboard (`so_manual` em `conteudo.py`) só existe no
manual: a animação pula esse passo e mantém a numeração.

## Refazer as imagens

Quando o modelo 3D mudar (na pasta `site/manual`, com `T` sendo uma pasta temporária):

```bash
(cd ../../hardware/cad && python ../../site/manual/exportar.py $T)   # cadquery
Blender -b -P cena.py -- $T/pecas.npz $T/pecas.json cenas.json $T [ids...] [--rapido]
python converter.py $T                                              # numpy e Pillow
```

Só as cenas refeitas precisam estar em `T`: as outras imagens ficam como estão. A pinagem vem de `hardware/cad/pinagem.py`.

## A conferir com as peças na mão

- Medidas dos furos e bordas que os suportes usam: tabela em `docs/medicoes.md`.
- Nomes e ordem dos terminais: os desenhos seguem as fotos dos anúncios; se a placa entregue for outra, corrigir `pecas.py`.
- Terminais do PJ-324: posição do desenho XKB PJ-324M0 (ponta 5, chave da ponta 4, anel 2, corpo 1); confirmar com plugue e multímetro.
- Alimentação do GY-PCM5102 pelo VIN em 5 V e as quatro pontes de solda do verso (1 = L, 2 = L, 3 = H, 4 = L).
