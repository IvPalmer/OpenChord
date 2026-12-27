#!/usr/bin/env python3
"""Gera a montagem animada (passo-a-passo.html e a pasta passo/).
uso: build_passo.py <pasta de saída>"""
import json
import pathlib
import re
import shutil
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import roteiro as R  # noqa: E402

RAIZ = AQUI.parents[2]


def three():
    """O three.js r170 que o visualizador do CAD já embute, com o aviso da licença MIT."""
    v = (RAIZ / 'hardware/cad/exports/visualizador.html').read_text(encoding='utf-8')
    achados = [re.findall(p, v, re.M | re.S) for p in (r'^<!-- (three\.js r170 e OrbitControls embutidos abaixo:\n.*?)-->', r'^const THREE = \(\(\) => \{\n.*?^\}\)\(\);')]
    if any(len(a) != 1 for a in achados):
        sys.exit('three.js não encontrado uma vez em visualizador.html')
    return '/* ' + achados[0][0].replace('*/', '* /') + '*/\n' + achados[1][0] + '\n'


def gerar(saida):
    d = saida / 'passo'
    d.mkdir(parents=True, exist_ok=True)
    js = lambda n, v: f'const {n} = ' + json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'  # noqa: E731
    arte = {p: q['art']() for p, q in R.Q.PECAS.items()} | {'defs': R.Q.DEFS}
    (d / 'three.js').write_text(three(), encoding='utf-8')
    (d / 'dados.js').write_text(js('ROTEIRO', R.montar()) + js('ARTE', arte) + js('CAD', dict(ents=R.CAD['ents'])), encoding='utf-8')
    shutil.copyfile(AQUI / 'cena.js', d / 'cena.js')
    pagina = (AQUI / 'passo.html').read_text(encoding='utf-8')
    if pagina.count('<!--DEFS-->') != 1:
        sys.exit('passo.html: marcador DEFS')
    (saida / 'passo-a-passo.html').write_text(pagina.replace('<!--DEFS-->', R.Q.DEFS), encoding='utf-8')
    print(f"passo a passo: {len(R.cenas)} cenas, {sum(c['d'] for c in R.cenas) / 60:.0f} min")


if __name__ == '__main__':
    gerar(pathlib.Path(sys.argv[1]))
