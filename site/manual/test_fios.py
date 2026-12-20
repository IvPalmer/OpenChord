#!/usr/bin/env python3
"""Confere o diagrama pronto contra a lista de ligações, sem confiar no roteador: cada fio começa e termina no pino certo,
nenhum corre por cima de outro nem dobra em cima dele, e nenhum passa sobre um pino que não é o seu."""
import fios as F
import pecas as Q
import rotas as R

erros, n = list(F.conferir()), 0
rotas = R.ler()
for did, D in R.DIAGRAMAS.items():
    pinos = {}
    for pid, (x, y, r) in D['pecas'].items():
        q = Q.PECAS[pid]
        for nome, v in (q['pinos'].items() if q['pinos'] else ((k, p) for k, ps in Q.pinos_placa().items() for p in ps)):
            px, py = R.giro(v[:2], q['w'], q['h'], r)
            pinos.setdefault((pid, F.pt(nome)), set()).add((x + px, y + py))
    todos = {p for ps in pinos.values() for p in ps}
    fios = [(g, f) for g in D['grupos'] for f in F.GRUPOS[g]]
    assert len(fios) == len(rotas[did]), did
    uso = {}
    for i, ((g, f), pts) in enumerate(zip(fios, rotas[did])):
        n += 1
        if f[0] == f[2]:
            if (f[0], f[1]) not in R.LOCAIS:
                erros.append(f'{did}: ponte {f[:4]} sem desenho')
            continue
        a, b = tuple(pts[0]), tuple(pts[-1])
        if a not in pinos[f[0], F.pt(f[1])] or b not in pinos[f[2], F.pt(f[3])]:
            erros.append(f'{did}: {f[:4]} não vai de pino a pino')
        meio = set()
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            m = max(abs(x1 - x0), abs(y1 - y0)) // R.g
            for t in range(m + 1):
                k = x0 + (x1 - x0) * t // (m or 1), y0 + (y1 - y0) * t // (m or 1)
                meio.add(k)
                for s in ('h',) if y0 == y1 else ('v',) if x0 == x1 else ('h', 'v'):
                    uso.setdefault((k, s), set()).add(i)
        for p in (meio & todos) - {a, b}:
            erros.append(f'{did}: {f[:4]} passa sobre outro pino em {p}')
    for (k, s), quem in uso.items():
        if len(quem) > 1 and not (k in todos):
            erros.append(f'{did}: fios {[fios[i][1][:4] for i in quem]} um por cima do outro em {k}')
for e in erros:
    print(e)
if erros:
    raise SystemExit(f'fiação: {len(erros)} erros')
print(f'fiação: {n} traçados em {len(R.DIAGRAMAS)} diagramas, todos de pino a pino e sem sobreposição')
