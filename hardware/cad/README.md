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
| `../../build/venv/bin/python build.py base --rapido` | monta, checa folgas, grava `exports/base/relatorio.md` e `debug_topo.png` |
| `../../build/venv/bin/python build.py` | STEP, STL, PNGs, relatório e `exports/visualizador.html` |
| `../../build/venv/bin/python build.py --dupont` | refaz a checagem supondo jumpers Dupont (`relatorio_dupont.md`) |
| `../../build/venv/bin/python build.py --mx` | troca os 7 acordes por chaves MX com tecla 2u impressa: checagem em `relatorio_mx.md` e a tecla em `tecla_mx_2u.stl` |
| `../../build/venv/bin/python build.py --doc` | regenera as tabelas de cotas no documento do plano |
| `../../build/venv/bin/python visualizar.py` | só o visualizador |
| `../../build/venv/bin/python tools/medir_step.py listar ARQ.stp` | mede um STEP de fabricante |

Depois do build completo, apague os `exports/*/debug_topo.png` antes de versionar.

## Arquivos

| Arquivo | Papel |
| --- | --- |
| `parts/` | um módulo por componente; cada cota registrada com fonte (`Spec.d`) |
| `parts/common.py` | registro de cotas, cores, primitivas, classe `Part` (sólidos, exclusões, âncoras) |
| `parts/cabos.py` | envelopes de plugues e fios; modo de fiação (`FIACAO`) |
| `parts/tecla_impressa.py` | tecla nossa para imprimir (encaixe no êmbolo da chave 12×12); STL em `exports/base/tecla.stl` |
| `parts/placa_or.py` | faixa de placa perfurada com o OR (2× 1N5822) e os resistores, em pé, sobre trilhos impressos |
| `parts/mx_2u.py` | opção MX dos acordes: chave Cherry MX, estabilizador 2u de placa e a tecla larga impressa nossa |
| `montagem.py` | configuração `base` (posição de cada peça) e a chave `TECLAS` ("12x12" ou "mx") |
| `gabinete.py` | casco, tampa, torres, recortes de parede e de tampa |
| `verificar.py` | interferência sólido a sólido entre peças, exclusões, casco e tampa |
| `build.py` | recortes a partir das âncoras, exportação, renders, relatórios |
| `visualizar.py`, `visualizador_modelo.html` | visualizador 3D interativo |
| `exports/base/` | `montagem_base.step`, `casco_base.step/.stl`, `tampa_base.step/.stl` (tampa virada para imprimir), `tecla.stl`, `tecla_mx_2u.stl`, PNGs, relatórios |

## Licenças das fontes

- Waveshare (STEP, DXF e PDF da DEV-KIT): sem licença de redistribuição declarada. Ficam em
  `build/sources/` (fora do git); o modelo em `parts/waveshare_p4_devkit.py` é nosso, feito a
  partir das medidas.
- Datasheets (Cherry, Yageo, Panasonic, onsemi e outros, com o endereço em cada `Spec`): só as
  cotas, nenhum arquivo copiado.
- ai03 plate generator (AGPL-3.0): citamos três números do `plategen.py` (1u, centro e recorte
  simplificado do estabilizador 2u); nenhum código copiado.
- three.js e OrbitControls (MIT) vão embutidos em `exports/visualizador.html`, com o texto da licença MIT num comentário no topo do arquivo.
