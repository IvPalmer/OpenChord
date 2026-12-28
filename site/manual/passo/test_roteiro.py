#!/usr/bin/env python3
"""A animação não pode pular nada: confere o roteiro contra a fiação (fios.py), o texto (conteudo.py) e o CAD (cad.json)."""
import collections
import math
import re

import roteiro as R

F, C = R.F, R.C
soldas = [c for c in R.cenas if any(o[0] == 's' for o in c['ops'])]
por_fio = [c for c in soldas if 'fio' in c]
pos = {id(c): i for i, c in enumerate(R.cenas)}

# Cada ponta das 80 ligações é soldada uma vez, no terminal que fios.py manda; o que já vem pronto está listado aqui.
prontas = {(i, p) for i, (_, f) in enumerate(F.TODOS) for p in 'ab' if f[1] == 'plugue' or (f[0] == 'BAT' and p == 'a')}
assert len(prontas) == 4, prontas  # os dois fios do conector da bateria e as duas pontas do cabo do alto-falante
feitas = collections.Counter((c['fio'], c['ponta']) for c in por_fio)
esperadas = {(i, p) for i in range(F.TOTAL) for p in 'ab'} - prontas
assert set(feitas) == esperadas and set(feitas.values()) == {1}, set(feitas) ^ esperadas
for c in por_fio:
    f, bruto = R.fios[c['fio']], F.TODOS[c['fio']][1]
    peca, term = (bruto[0], bruto[1]) if c['ponta'] == 'a' else (bruto[2], bruto[3])
    s = next(o for o in c['ops'] if o[0] == 's')
    assert s[1] == f[c['ponta']] and s[4] == (1 if peca == 'DEV' else 0), c['tx']
    j = R.juntas[s[1]]
    assert j['e'] == R.ENT[peca], c['tx']
    for k, onde in enumerate(F.onde(peca, term)):
        assert onde in c['tx'][k], (onde, c['tx'][k])
    fio = next(o for o in c['ops'] if o[0] == 'f')
    assert fio[1] == c['fio'] and fio[4] <= s[2] + .01  # o fio chega antes do ferro

# Placa das teclas: 14 terminais de chave, duas pernas por resistor, todos os contatos das dez ligações.
assert sum('chave' in c for c in soldas) == 14
pernas = collections.Counter(c['perna'] for c in soldas if 'perna' in c)
assert pernas == {e: 2 for e in R.E if e.startswith(('r10k_', 'r100k_', 'r10_', 'r33_'))} and len(pernas) == 13
pontos = collections.Counter(c['elo_ponto'][0] for c in soldas if 'elo_ponto' in c)
assert [c['elo'] for c in R.cenas if 'elo' in c] == list(range(len(F.INTERNAS))) and pontos == {i: len(e['toca']) for i, e in enumerate(R.elos)}
assert all(n >= 2 for n in pontos.values()), pontos
assert sum(bool(c.get('estanho')) for c in soldas) == 4 + 16  # jack do fone e C0 a C15
assert len(soldas) == len(por_fio) + 14 + sum(pernas.values()) + sum(pontos.values()) + 20 + 2  # + 2 na demonstração

# Parafusos, furos e peças do CAD.
nomes = sorted(R.FIX)
assert len(nomes) == 31
assert not [e for e in R.E if e.startswith('porca_') and e != 'porca_encoder']  # nenhuma porca M2: o parafuso pega no plástico
assert sorted(c['parafuso'] for c in R.cenas if 'parafuso' in c and not c.get('provisorio')) == nomes
for c in R.cenas:  # o comprimento falado é o do CAD
    ditos = [int(n) for l in c['tx'] for n in re.findall(r'M2 × (\d+)', l)] if 'parafuso' in c else []
    assert set(ditos) <= {R.FIX[c['parafuso']]['L']} if ditos else True, (c['parafuso'], c['tx'])
for L in {f['L'] for f in R.FIX.values()}:  # e a lista de peças do manual soma os do CAD
    q, tx = next((q, tx) for _, itens in C.PECAS for q, tx in itens if tx[0].startswith(f'Parafuso M2 × {L}:'))
    assert int(q) == sum(f['L'] == L for f in R.FIX.values()) == (sum(map(int, re.findall(r'\((\d+)\)', tx[0]))) or int(q)), (L, q, tx)
assert [c['furo'] for c in R.cenas if 'furo' in c] == list(range(18))
vistos = {o[1] for c in R.cenas for o in c['ops'] if o[0] == 'v' and o[2]}
assert set(R.E) <= vistos, set(R.E) - vistos
montados = {n for c in R.cenas[1:] for o in c['ops'] if o[0] == 'p' and o[2]['p'] in ('caixaF', 'tampaF', 'blocoF') for n in [o[1]]} | set(R.CAPS) | {'knob_encoder'}
assert set(R.E) - {'par_canto_1', 'par_canto_2', 'par_canto_3', 'par_canto_4'} <= montados, set(R.E) - montados

# Os textos do manual: todo aviso aparece e os passos seguem a mesma ordem.
ordem = list(dict.fromkeys(c['passo'] for c in R.cenas))
assert ordem == list(R.PASSOS)
ditos = {c['tx'] if isinstance(c['tx'], str) else tuple(c['tx']) for c in R.cenas}
for p in R.PASSOS.values():
    for a in p.get('a', ()):
        assert tuple(a) in ditos, (p['id'], a)
assert all(isinstance(c['tx'], str) or (len(c['tx']) == 2 and all(c['tx'])) for c in R.cenas)

# Toda solda da placa das teclas cai num furo: da grade ou de 1,5 mm, aberto para o terminal que fica no meio passo.
fora = set()
for j in R.juntas:
    if j['e'] == 'placa' and not R.na_grade(*j['p'][:2]):
        furo = min((math.dist(j['p'][:2], f[:2]), i) for i, f in enumerate(R.FUROS) if f[2] == 1.5)
        assert furo[0] < .15, ('solda fora de furo', j['nome'], j['p'])
        fora.add(furo[1])
assert len(fora) == 7

# Visão geral: cada peça do CAD está em um item só, com ao menos uma etapa; toda etapa existe.
G = R.geral()
itens = [p for g in G['grupos'] for p in g['pecas']]
assert sorted(e for p in itens for e in p['e']) == sorted(R.E) == sorted(G['sobe'])
assert len({p['id'] for p in itens}) == len(itens) and not {p['id'] for p in itens} & {'visao-geral'}
for p in itens:
    assert p['etapas'] and all(R.cenas[k]['passo'] == q and u and set(u) <= set(p['e']) for q, k, u in p['etapas']), p['id']
    assert p['qtd'] == len([e for e in p['e'] if not e.endswith('_porca') and e not in ('porca_encoder', 'ky023_capa')]), p['id']

usa = {(p['id'], q): len(u) for p in itens for q, _, u in p['etapas']}
assert usa['m2x8', 'botoes'] == 4 and usa['m2x10', 'bloco'] == 4 and usa['m2x6', 'devkit'] == 4 and usa['chaves', 'solda'] == 7, usa

# As operações citam coisas que existem e cabem na cena.
alvos = set(R.TUDO) | set(R.QUADROS) | {'*'}
for c in R.cenas:
    for o in c['ops']:
        t = {'p': o[3:5], 'v': o[3:4], 's': o[2:4], 'f': o[3:5], 't': o[2:4], 'b': o[2:4], 'e': o[2:4]}.get(o[0], [])
        assert all(0 <= x <= 1 for x in t) and (len(t) < 2 or t[0] <= t[1]), (c['tx'], o)
        if o[0] in 'pv':
            assert o[1] in alvos, o

# Os terminais desenhados caem nos pinos do CAD. A HW-189 fica de fora: o desenho segue a foto e o CAD não.
perto = collections.defaultdict(set)
for f in R.fios:
    for lado in 'ab':
        j, peca = R.juntas[f[lado]], f['p' + lado]
        pinos = R.E.get(j['e'], {}).get('pinos')
        if not pinos or peca == 'USB':
            continue
        # pino deitado para fora da placa: só vale a posição ao longo da fila
        d, k = min((abs(j['p'][0] - q[0]) if peca in ('JOY', 'HOLD', 'SOM', 'MODO') else math.dist(j['p'][:2], q[:2]), i) for i, q in enumerate(pinos))
        assert d < 1.3, (peca, f['t' + lado], round(d, 2))
        perto[peca, k].add(f['t' + lado].rstrip('¹²³'))
assert len({p for p, _ in perto}) >= 7 and all(len(v) == 1 for v in perto.values()), perto
print(f"roteiro: {len(R.cenas)} cenas, {len(soldas)} pontos de solda, {F.TOTAL} ligações, 31 parafusos conferidos")
