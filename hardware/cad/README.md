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
| `../../build/venv/bin/python build.py` | todas as configs: STEP, STL, PNGs, relatórios e `exports/visualizador.html` |
| `../../build/venv/bin/python build.py --dupont` | refaz a checagem supondo jumpers Dupont (`relatorio_dupont.md`) |
| `../../build/venv/bin/python build.py --doc` | regenera as tabelas de cotas no documento do plano |
| `../../build/venv/bin/python visualizar.py base qualidade` | só o visualizador |
| `../../build/venv/bin/python tools/medir_step.py listar ARQ.stp` | mede um STEP de fabricante |

## Arquivos

| Arquivo | Papel |
| --- | --- |
| `parts/` | um módulo por componente; cada cota registrada com fonte (`Spec.d`) |
| `parts/common.py` | registro de cotas, cores, primitivas, classe `Part` (sólidos, exclusões, âncoras) |
| `parts/cabos.py` | envelopes de plugues e fios; modo de fiação (`FIACAO`) |
| `parts/tecla_impressa.py` | tecla nossa para imprimir (encaixe no êmbolo da chave 12×12); STL em `exports/<config>/tecla.stl` |
| `montagem.py` | configurações `base` e `qualidade`: posição de cada peça |
| `gabinete.py` | casco, tampa, torres, recortes de parede e de tampa |
| `verificar.py` | interferência sólido a sólido entre peças, exclusões, casco e tampa |
| `build.py` | recortes a partir das âncoras, exportação, renders, relatórios |
| `visualizar.py`, `visualizador_modelo.html` | visualizador 3D interativo |
| `exports/<config>/` | `montagem_*.step`, `casco_*.step/.stl`, `tampa_*.step/.stl` (tampa virada para imprimir), PNGs, relatórios |

## Licenças das fontes

- Waveshare (STEP, DXF e PDF da DEV-KIT): sem licença de redistribuição declarada. Ficam em
  `build/sources/` (fora do git); o modelo em `parts/waveshare_p4_devkit.py` é nosso, feito a
  partir das medidas.
- Adafruit: arquivos de CAD sob MIT e de PCB sob CC BY-SA 3.0. Não copiamos os arquivos; só
  usamos as cotas.
- three.js e OrbitControls (MIT) vão embutidos em `exports/visualizador.html`, com o texto da licença MIT num comentário no topo do arquivo.
