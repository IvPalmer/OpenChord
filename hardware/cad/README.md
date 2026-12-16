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
| `../../build/venv/bin/python build.py base --rapido` | monta, checa folgas e a guia das teclas (regra da gaveta), grava `exports/base/relatorio.md` e `debug_topo.png` |
| `../../build/venv/bin/python build.py` | STEP, STL, PNGs, relatório e `exports/visualizador.html` |
| `../../build/venv/bin/python build.py --dupont` | refaz a checagem supondo jumpers Dupont (`relatorio_dupont.md`) |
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
| `parts/tecla_impressa.py` | tecla nossa das 3 funções (encaixe no êmbolo da chave 12×12); STL em `exports/base/tecla.stl` |
| `parts/teclas.py` | os 7 acordes: chave tátil SK3350 (12 × 12 × 8) sob capa impressa, quadro-guia com uma janela por tecla (a saia da capa corre nele; `guia()` faz a regra da gaveta), placa perfurada com os resistores deitados (8× 10 kΩ, 2× 100 kΩ, 10 Ω, 5,1 kΩ, 33 Ω 3 W) e o CD74HC4067 colado por baixo. STLs em `exports/base/tecla_alta.stl`, `tecla_larga.stl` (como imprimem, aba na mesa) e `quadro_teclas.stl` (de cabeça para baixo) |
| `parts/tda1308.py` | módulo amplificador de fone TDA1308 (envelope não verificado: o anúncio não abriu), com exclusões de fio nos pads |
| `montagem.py` | configuração `base` (posição de cada peça) |
| `gabinete.py` | casco, tampa, torres, recortes de parede e de tampa |
| `verificar.py` | interferência sólido a sólido entre peças, exclusões, casco e tampa |
| `build.py` | recortes a partir das âncoras, exportação, renders, relatórios |
| `visualizar.py`, `visualizador_modelo.html` | visualizador 3D interativo |
| `exports/base/` | `montagem_base.step`, `casco_base.step/.stl`, `tampa_base.step/.stl` (tampa virada para imprimir), `tecla.stl` (funções), `tecla_alta.stl`, `tecla_larga.stl`, `quadro_teclas.stl`, PNGs, relatórios |

## Licenças das fontes

- Waveshare (STEP, DXF e PDF da DEV-KIT): sem licença de redistribuição declarada. Ficam em
  `build/sources/` (fora do git); o modelo em `parts/waveshare_p4_devkit.py` é nosso, feito a
  partir das medidas.
- Datasheets (Omron, Yageo, Panasonic, onsemi e outros, com o endereço em cada `Spec`): só
  as cotas, nenhum arquivo copiado.
- three.js e OrbitControls (MIT) vão embutidos em `exports/visualizador.html`, com o texto da licença MIT num comentário no topo do arquivo.
