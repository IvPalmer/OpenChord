"""Exporta as malhas do CAD para o passo a passo animado (cad.json). Rodar em hardware/cad, com cadquery (≈ 2 min):
    ../../build/venv/bin/python ../../site/manual/passo/exportar.py

Cada porca, parafuso, resistor, chave e espaçador sai como uma peça própria, porque cada um entra na sua vez."""
import base64
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, '.')
import build  # noqa: E402
from parts import m2  # noqa: E402
from parts.common import COLORS, cyl  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
cfg, pecas, casco, tampa = build.montar('base')
ents = {}


def add(ent, item, shape, cor):
    v, t = shape.tessellate(0.05, 0.25)
    if not t:
        return
    p = np.round(np.array([(q.x, q.y, q.z) for q in v]) * 100).astype('<i2')
    b = shape.BoundingBox()
    m = dict(i=item, c=cor, rgb=[round(x, 3) for x in COLORS[cor][:3]],
             v=base64.b64encode(p.tobytes()).decode(), t=base64.b64encode(np.array(t, '<u2').tobytes()).decode())
    assert len(p) < 65536
    e = ents.setdefault(ent, dict(bb=[1e9] * 3 + [-1e9] * 3, m=[]))
    bb = (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)
    e['bb'] = [round(min(x, y), 2) for x, y in zip(e['bb'][:3], bb[:3])] + [round(max(x, y), 2) for x, y in zip(e['bb'][3:], bb[3:])]
    if item in ('pcb', 'mux_pcb', 'placa'):
        e['pcb'] = [round(x, 2) for x in bb]
    if item == 'hdr_pino' or item == 'pad':
        e.setdefault('pinos', []).append([round((bb[i] + bb[i + 3]) / 2, 2) for i in range(3)])
    e['m'].append(m)


add('casco', 'casco', casco, 'case')
add('tampa', 'tampa', tampa, 'case_top')
conta = {}


def novo(base):
    conta[base] = conta.get(base, 0) + 1
    return f'{base}_{conta[base]}'


for spec, p in pecas:
    atual = p.name
    for item, s, cor in p.items:
        n = p.name
        if n.startswith('porcas_'):
            continue  # saem com o parafuso de cada uma, logo abaixo
        if n == 'chaves_teclas':
            atual = novo('mx') if item == 'corpo' else atual
        elif n == 'quadro_teclas':
            atual = novo('espacador') if item == 'espacador' else 'quadro'
        elif n == 'placa_teclas':
            if item == 'cabeca_parafuso':
                continue
            atual = 'placa' if item == 'placa' else atual if item == 'terminal' else novo(item)
        elif n.startswith('funcao_'):
            atual = n + '_capa' if item == 'capa' else n
        elif n == 'knob_encoder' and item == 'porca':
            atual = 'porca_encoder'
        elif n.startswith('jack_'):
            atual = n + '_porca' if item == 'porca' else n
        elif n == 'ky023':
            atual = 'ky023_capa' if item == 'tampa' else n
        else:
            atual = n
        add(atual, item, s, cor)
fix = []
for f in cfg.fixacoes:
    lo, hi = sorted((f.zh, f.ponta))
    add('par_' + f.nome, 'haste', cyl(2.0, hi - lo, f.x, f.y, lo), 'metal')
    add('par_' + f.nome, 'cabeca', m2.cabeca(f.x, f.y, f.zh) if f.sentido < 0 else cyl(4.0, 1.6, f.x, f.y, f.zh - 1.6), 'metal')
    add('porca_' + f.nome, 'porca', m2.hexagono(m2.PORCA_S, m2.PORCA_M, f.x, f.y, f.zn).cut(cyl(2.0, m2.PORCA_M + 1, f.x, f.y, f.zn - .5)), 'metal')
    fix.append(dict(n=f.nome, x=round(f.x, 2), y=round(f.y, 2), s=f.sentido, L=f.L, r=list(f.rasgo), tampa=f.na_tampa))
(AQUI / 'cad.json').write_text(json.dumps(dict(ents=ents, fix=fix), separators=(',', ':')))
print(len(ents), 'peças,', (AQUI / 'cad.json').stat().st_size // 1024, 'KB')
