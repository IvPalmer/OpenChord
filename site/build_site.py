#!/usr/bin/env python3
"""Monta a apresentação autossuficiente a partir do simulador já gerado."""
import base64
import json
import pathlib
import re
import shutil
import sys

if len(sys.argv) != 5:
    sys.exit('uso: build_site.py <pasta build/sim> <cores.js> <pasta site> <saída.html>')
sim, cores, site, saida = map(pathlib.Path, sys.argv[1:])


def unico(padrao, texto, nome):
    encontrados = re.findall(padrao, texto, re.MULTILINE | re.DOTALL)
    if len(encontrados) != 1:
        sys.exit(f'{nome}: esperado exatamente um trecho, encontrados {len(encontrados)}')
    return encontrados[0]


try:
    visualizador = (sim / 'visualizador.html').read_text(encoding='utf-8')
    licenca = unico(r'^<!-- three\.js r170 e OrbitControls embutidos abaixo:\n.*?-->', visualizador, 'licença MIT')
    three = unico(r'^const THREE = \(\(\) => \{\n.*?^\}\)\(\);', visualizador, 'THREE embutido')
    controles = unico(r'^const \{ OrbitControls \} = \(\(\) => \{\n.*?^\}\)\(\);', visualizador, 'OrbitControls embutido')
    dados = unico(r'^<script type="application/json" id="dados">(.*?)</script>', visualizador, 'dados do CAD')
    try:
        base = json.loads(dados)['configs'][0]
    except (ValueError, KeyError, IndexError, TypeError):
        sys.exit('dados do CAD: config base ausente ou JSON inválido')
    worklet = (sim / 'worklet.js').read_text(encoding='utf-8')
    partes = {
        "<!--LICENCA-->": licenca,
        "<!--FONTE_LICENCA-->": '<!--\n' + '\n'.join((site / 'fontes' / (nome + '-OFL.txt')).read_text(encoding='utf-8') for nome in ['Sora', 'ZalandoSans', 'OverpassMono']) + '\n-->',
        '/*GEOMETRIA*/': (site / 'geometria.js').read_text(encoding='utf-8'),
        '/*CSS*/': (site / 'site.css').read_text(encoding='utf-8'),
        '/*THREE*/': three + '\n' + controles,
        '/*DADOS*/': json.dumps(base, ensure_ascii=False).replace('</', '<\\/'),
        '/*CORES*/': cores.read_text(encoding='utf-8'),
        '/*PALCO*/': (site / 'palco.js').read_text(encoding='utf-8'),
        '/*PALCO_DOM*/': (site / 'palco_dom.js').read_text(encoding='utf-8'),
        '/*MONTAGEM*/': (site / 'montagem.js').read_text(encoding='utf-8'),
        '/*AUDIO*/': (cores.parent / 'audio.js').read_text(encoding='utf-8'),
        '/*SOM*/': (site / 'som.js').read_text(encoding='utf-8'),
        '/*TOCAR*/': (site / 'tocar.js').read_text(encoding='utf-8'),
        '/*ANIMACAO*/': (site / 'animacao.js').read_text(encoding='utf-8'),
        '/*ROLAGEM*/': (site / 'rolagem.js').read_text(encoding='utf-8'),
        '/*SITE*/': (site / 'site.js').read_text(encoding='utf-8'),
        '__WASM__': base64.b64encode((sim / 'core.wasm').read_bytes()).decode('ascii'),
        '__WORKLET__': json.dumps(worklet),
    }
    pagina = (site / 'index.html').read_text(encoding='utf-8')
    for marcador, trecho in partes.items():
        if pagina.count(marcador) != 1:
            sys.exit(f'marcador {marcador}: deve aparecer exatamente uma vez em index.html')
        if '</script' in trecho.lower():
            sys.exit(f'{marcador}: trecho embutido contém fechamento de script')
    # Substituição única impede que o conteúdo inserido seja tratado como marcador.
    pagina = re.sub('|'.join(map(re.escape, partes)), lambda m: partes[m[0]], pagina)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(pagina, encoding='utf-8')
    shutil.copyfile(sim / 'worklet.js', saida.parent / 'worklet.js')
    (saida.parent / 'fontes').mkdir(exist_ok=True)
    for fonte in (site / 'fontes').glob('*.woff2'):
        shutil.copyfile(fonte, saida.parent / 'fontes' / fonte.name)
except OSError as erro:
    sys.exit(f'não foi possível montar o site: {erro}')
print(f'{saida}: {len(pagina.encode("utf-8")) / 1024:.1f} KiB')
