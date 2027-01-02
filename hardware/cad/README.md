# Modelo 3D paramétrico (CadQuery)

Placa, componentes, montagem e gabinete do sintetizador, com checagem de folgas. Decisões,
achados e a tabela de cotas: `docs/plans/2026-12-15-modelo-3d.md`.

**Ver o modelo:** abra `exports/visualizador.html` no navegador (arquivo único, funciona sem rede).

## Ambiente (isolado, nada global)

```bash
uv venv build/venv --python 3.12
```

```bash
uv pip install --python build/venv/bin/python cadquery
```

Opcional, para o visualizador funcionar sem rede: baixe o three.js r170 (MIT) para
`build/vendor/three/` (`three.module.min.js` e `OrbitControls.js`, do pacote `three@0.170.0`).
Sem esses arquivos o HTML carrega o three.js do jsDelivr.

## Comandos (a partir de `hardware/cad/`)

| Comando | O que faz |
| --- | --- |
| `../../build/venv/bin/python build.py base --rapido` | monta, checa interferências e exclusões (sem a folga mínima), grava `exports/base/relatorio.md` e `debug_topo.png` |
| `../../build/venv/bin/python build.py` | checagem completa (com a folga mínima de 1,5 entre corpos e a pinagem), STEP, STL, PNGs, relatório e `exports/visualizador.html` (≈ 5 min) |
| `../../build/venv/bin/python build.py --dupont` | refaz a checagem supondo jumpers Dupont (`relatorio_dupont.md`) |
| `../../build/venv/bin/python build.py --doc` | regenera as tabelas de cotas no documento do plano |
| `../../build/venv/bin/python visualizar.py` | só o visualizador |
| `../../build/venv/bin/python gabarito.py` | `exports/base/gabarito_tampa_a4.pdf`: a tampa em escala 1:1 para imprimir em A4 e testar o alcance dos botões |
| `../../build/venv/bin/python tools/medir_step.py listar ARQ.stp` | mede um STEP de fabricante |

Depois do build completo, apague os `exports/*/debug_topo.png` antes de versionar.

## Arquivos

| Arquivo | Papel |
| --- | --- |
| `parts/` | um módulo por componente; cada cota registrada com fonte (`Spec.d`) |
| `parts/common.py` | registro de cotas, cores, primitivas, classe `Part` (sólidos, exclusões, âncoras) |
| `parts/cabos.py` | envelopes de plugues e fios; modo de fiação (`FIACAO`) |
| `parts/tecla_impressa.py` | tecla nossa das 3 funções (encaixe no êmbolo da chave 12×12); STL em `exports/base/tecla.stl` |
| `parts/teclas.py` | os 7 acordes num bloco: chaves MX Redragon Tiger A118L-PC numa placa das chaves impressa (PETG preto), capas impressas com 0,6 entre vizinhas (1-3-5-7 na frente, 2-4-6 atrás, a 2 e a 6 largas), sem placa de circuito: a placa das chaves traz nervuras, espaçadores, canaleta dos fios e berços de 4 resistores (2× 100 kΩ, 10 Ω, 33 Ω 3 W); o CD74HC4067 fica no fundo da caixa. Arranjo em `layout()`, alturas em `geo()` |
| `parts/m2.py` | parafuso M2 (6, 8, 10 mm) direto no plástico: furo-piloto, boca e rosca mínima |
| `parts/tda1308.py` | módulo amplificador de fone TDA1308 (envelope não verificado: o anúncio não abriu), com exclusões de fio nos pads |
| `montagem.py` | configuração `base` (o arranjo v2l): posição de cada peça a partir das regras de folga, canais de fios |
| `gabinete.py` | casco, tampa, torres dos cantos (a de trás à direita suspensa, sobre as USB-A), recortes de parede e de tampa |
| `fixacao.py` | os parafusos M2 (cantos, bloco das teclas, DEV-KIT): furos-piloto e torres da tampa |
| `verificar.py` | interferência sólido a sólido entre peças, exclusões, casco e tampa; folga mínima entre corpos (1,5, alvo 2,0), em repouso e com as teclas no fundo |
| `pinagem.py` | header de 40 pinos da DEV-KIT ("Pin Definitions") e a ligação de cada módulo (proposta do firmware, PR #6), conferida pino a pino |
| `relatorio.py` | seções do relatório: caixa, teclas, chave, portas, parafusos, folgas, fios, pinagem, montagem |
| `impressao/gerar_3mf.py` | projeto do Bambu Studio para a A1 em PLA (`exports/impressao/`), com placa de teste; guia em `docs/impressao.md` |
| `impressao/knob_teste.py` | 3MF separado com dois knobs completos, folga de 0,10 e 0,15 no eixo |
| `build.py` | recortes a partir das âncoras, exportação, renders, relatórios |
| `visualizar.py`, `visualizador_modelo.html` | visualizador 3D interativo |
| `exports/base/` | `montagem_base.step`, `casco_base.step/.stl`, `tampa_base.step/.stl` (tampa virada para imprimir), `tecla.stl` (funções), `capa_mx_*.stl` (uma por tipo de capa, de cabeça para baixo), `placa_chaves_mx.stl` (imprimir 4), PNGs (`corte_canto.png`: a torre suspensa), relatórios |

## Licenças das fontes

- Waveshare (STEP, DXF e PDF da DEV-KIT): sem licença de redistribuição declarada. Ficam em
  `build/sources/` (fora do git); o modelo em `parts/waveshare_p4_devkit.py` é nosso, feito a
  partir das medidas.
- Datasheets (Omron, Yageo, Panasonic, onsemi e outros, com o endereço em cada `Spec`): só
  as cotas, nenhum arquivo copiado.
- three.js e OrbitControls (MIT) vão embutidos em `exports/visualizador.html`, com o texto da licença MIT num comentário no topo do arquivo.
