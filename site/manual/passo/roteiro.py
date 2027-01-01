#!/usr/bin/env python3
"""O roteiro do passo a passo animado: cada parafuso, corte, fio e ponto de solda vira uma cena curta.

O texto dos passos vem de `conteudo.py`, a fiação de `fios.py` e as malhas de `cad.json`; aqui fica só a ordem e o
movimento. `montar()` devolve o que `cena.js` toca; `python3 roteiro.py` mostra a contagem; `test_roteiro.py` confere que
nenhuma ligação, solda ou parafuso ficou de fora.

Coordenadas: mm na cavidade da caixa, com o aparelho fechado (as do CAD). Uma pose é {p: quadro, d: deslocamento,
r: giro em graus}. Cada cena traz `ops`, com os tempos de 0 a 1 dentro dela:
  p alvo pose t0 t1 | v alvo 0/1 t | s junta | f fio 1/2 | t parafuso | m junta junta leitura | l alvo nome | n nome de para
"""
import json
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import conteudo as C  # noqa: E402
import fios as F  # noqa: E402
import pecas as Q  # noqa: E402

CAD = json.loads((AQUI / 'cad.json').read_text(encoding='utf-8'))
E, FIX = CAD['ents'], {f['n']: f for f in CAD['fix']}
LAYOUT = {c['id']: c for c in json.loads((AQUI.parent / 'cenas.json').read_text(encoding='utf-8'))}
U = Q.U
MX = [f'mx_{i}' for i in range(1, 8)]
RES = ['r100k_1', 'r100k_2', 'r10_1', 'r33_3w_1']  # na ordem de fios.RES
BLOCO = ['quadro', *MX, *RES]
MX_DE = {n: min(MX, key=lambda e: abs((E[e]['bb'][0] + E[e]['bb'][3]) / 2 - x) + abs((E[e]['bb'][1] + E[e]['bb'][4]) / 2 - y)) for n, (x, y) in enumerate(F.POSTES, 1)}
Z_TERM = min(E[e]['bb'][2] for e in MX) + 1  # o fio dá a volta perto da ponta do terminal


def no_bloco(q):
    """Peça e altura do ponto (x, y) do bloco: terminal de chave ou perna de resistor."""
    for n, par in enumerate(F.CHAVES, 1):
        if q in par:
            return MX_DE[n], Z_TERM
    for e, par in zip(RES, F.RES):
        if q in par:
            return e, (E[e]['bb'][2] + E[e]['bb'][5]) / 2
    raise ValueError(q)

# Como cada desenho de pecas.py assenta na placa do CAD: canto do (0, 0), para onde vão u e v, e a face do desenho.
ASSENTO = {
    'DEV': ('devkit', 0, 4, (1, 0), (0, -1)), 'MUX': ('mux', 0, 4, (1, 0), (0, -1)), 'USB': ('usbc_painel', 0, 4, (1, 0), (0, -1)),
    'CARGA': ('mhcd42', 3, 1, (-1, 0), (0, 1)), 'PCM': ('pcm5102', 0, 4, (1, 0), (0, -1)), 'AMP': ('tda1308', 3, 4, (0, -1), (-1, 0)),
    'JOY': ('ky023', 0, 1, (0, 1), (1, 0)), 'ENC': ('ky040', 0, 4, (1, 0), (0, -1)), 'HOLD': ('funcao_1', 3, 4, (0, -1), (-1, 0)),
    'SOM': ('funcao_2', 3, 4, (0, -1), (-1, 0)), 'MODO': ('funcao_3', 3, 4, (0, -1), (-1, 0)), 'TELA': ('oled', 3, 1, (-1, 0), (0, 1)),
}
ENT = {k: v[0] for k, v in ASSENTO.items()} | {'PLACA': 'quadro', 'JACK1': 'jack_audio', 'JACK2': 'jack_midi', 'CHAVE': 'chave', 'BAT': 'conector_f', 'FAL': 'alto_falante'}
CURTO = {**F.NOMES, 'PLACA': ("bloco das teclas", "key block"), 'MUX': ("multiplexador", "multiplexer"), 'CARGA': ("carregador", "charger"),
         'PCM': ("conversor de som", "audio converter"), 'AMP': ("amplificador", "amplifier"), 'JOY': "joystick", 'ENC': "encoder", 'TELA': ("tela", "screen"),
         'JACK1': ("jack do fone", "headphone jack"), 'JACK2': ("jack MIDI", "MIDI jack"), 'CHAVE': ("chave liga/desliga", "power switch"), 'BAT': ("conector da bateria", "battery connector"),
         'HOLD': ("botão HOLD", "HOLD button"), 'SOM': ("botão SOM", "SOUND button"), 'MODO': ("botão MODO", "MODE button"), 'FAL': ("alto-falante", "speaker")}


def no_desenho(peca, u, v):
    ent, ix, iy, a, b = ASSENTO[peca]
    bb = E[ent]['pcb']
    return bb[ix] + (u * a[0] + v * b[0]) / U, bb[iy] + (u * a[1] + v * b[1]) / U


JACK_T = {'corpo': (2, -1, 112.7), 'ponta': (9.5, 1, 109.5), 'contato': (9.5, 1, 100.7), 'anel': (2, -1, 103.2)}
_uso = {}


def terminal(peca, nome, vez=0):
    """(peça 3D, ponto da solda, por onde o fio chega)."""
    ent, n = ENT[peca], F.pt(nome)
    if peca == 'PLACA':
        x, y = next(q for q, m in F.SAIDAS if F.pt(m) == n)
        ent, z = no_bloco((x, y))
        return ent, (x, y, z), (0, 0, -1)
    if peca in ('JACK1', 'JACK2'):
        dx, lado, y = JACK_T[n]
        return ent, (E[ent]['bb'][0] + dx, y, 3.0), (lado, 0, 0)
    if peca == 'CHAVE':
        return ent, (16.5, 85.15 if n == '1' else 78.15, 10.5), (1, 0, 0)
    if peca == 'BAT':
        return ent, (53.5, 21 + (1.27 if n == '+' else -1.27), 6), (-1, 0, 0)
    if peca == 'FAL':
        return ent, (15.6, 107.5, 23.7), (0, 0, -1)
    if nome == 'SPK':
        return ent, (120.95, 97.9, 9.2), (0, 0, 1)
    u, v = Q.PECAS[peca]['pinos'][nome][:2]
    if peca == 'ENC':
        u = 22
    x, y = no_desenho(peca, u, v)
    z = E[ent]['pcb'][5]
    return ent, *{'DEV': ((x, y, 11.4), (0, 0, 1)), 'JOY': ((x, 6.6, 15.4), (0, 0, 1)), 'ENC': ((x, y, E[ent]['pcb'][2]), (0, 0, -1)),
                  'TELA': ((x, y, 22.4), (0, 0, -1))}.get(peca, ((x, 106.6, 23.35), (0, .5, -.87)) if peca in ('HOLD', 'SOM', 'MODO') else ((x, y, z), (0, 0, 1)))


# ---- formas simples que o CAD não tem: ferramentas, plugues, papel (caixa: canto e lado; cil: base, eixo, comprimento, raio)
PRIMS = {
    'conector_f': [('caixa', (53.5, 17.5, 3), (6, 7, 6), '#ece4cf')], 'conector_m': [('caixa', (59.7, 18, 3.5), (5.5, 6, 5), '#ddd2b6'), ('caixa', (59.2, 19.6, 6.4), (7, .9, .9), '#1c1b1b'), ('caixa', (59.2, 22.2, 6.4), (7, .9, .9), '#c4301f')],
    'cabo_usb': [('caixa', (60.9, 32, 4.9), (9, 20.5, 5), '#2a2a2b'), ('cil', (65.4, 32, 7.4), (0, -1, 0), 60, 1.8, '#2a2a2b')],
    'cabo_carga': [('caixa', (-22, 25, 3.3), (20, 9, 5), '#2a2a2b'), ('cil', (-22, 29.5, 5.8), (-1, 0, 0), 60, 1.8, '#2a2a2b')],
    'plugue_spk': [('caixa', (119.6, 95, 8.4), (2.7, 5.8, 4), '#f2efe6')],
    'saquinho': [('caixa', (51.8, 15.8, 1.6), (16, 10.5, 9), '#dfe9ee', .45)],
    'arruela_encoder': [('cil', (18, 58.05, 30.45), (0, 0, 1), .5, 5.4, '#b9b6af')],
    # a demonstração de como preparar um fio
    'demo_capa': [('cil', (2, 0, 6), (1, 0, 0), 48, .8, '#c4301f')], 'demo_sobra': [('cil', (50, 0, 6), (1, 0, 0), 26, .8, '#c4301f')],
    'demo_ponta': [('cil', (0, 0, 6), (1, 0, 0), 2, .8, '#c4301f')], 'demo_cobre': [('cil', (-.02, 0, 6), (1, 0, 0), 2.1, .5, '#c77b45')],
    'demo_estanho': [('cil', (-.04, 0, 6), (1, 0, 0), 2.14, .58, '#d9d9d6')], 'demo_tubo': [('cil', (22, 0, 6), (1, 0, 0), 8, 1.25, '#1b1b1c')],
    'demo_pino': [('caixa', (-6, -.32, 5.9), (8, .64, .64), '#d8b25a'), ('caixa', (-8.5, -3.8, 3), (2.5, 7.6, 6), '#1d1d1e')],
    'regua': [('caixa', (0, -9, -2), (120, 6, 1), '#e0b83c')] + [('caixa', (i * 5, -5.2 if i % 2 else -6.2, -.98), (.35, 2 if i % 2 else 3, .05), '#0c0b0b') for i in range(25)],
    'lamina': [('caixa', (49.7, -4, 7), (.6, 8, 14), '#c9c9cc')], 'lamina_2': [('caixa', (49.7, -4, -9), (.6, 8, 14), '#c9c9cc')],
}
CAPS = [i for i in E if i.startswith('tecla_')]
TUDO = [*E, *PRIMS]


def objetos(nome):
    """Nome de objeto usado em cenas.json -> peças daqui."""
    if nome == 'quadro_teclas':
        return ['quadro']
    return [x for x in (nome, nome + '_capa', nome + '_porca') if x in E]


VIRADA = dict(d=[0, -118, -27.6], r=[-180, 0, 0])  # tampa de cabeça para baixo na mesa
ABERTA = dict(d=[0, 14, 4], r=[-105, 0, 0])  # tampa em pé atrás da caixa
FECHADA = dict(d=[0, 0, 0], r=[0, 0, 0])
FORA = -330

QUADROS = {'mundo': None, 'caixaF': dict(c=[71, 56, 0]), 'tampaF': dict(c=[70, 116, 28]), 'bancaV': dict(c=[70, 116, 28]), 'blocoF': dict(c=[81, 41, 17])}

juntas, fios, elos, cenas = [], [], [], []
usadas = {}  # (índice do fio, ponta) -> quantas soldas mostradas
passo_atual = [None]


def junta(ent, p, n, nome):
    juntas.append(dict(e=ent, p=[round(x, 2) for x in p], n=list(n), nome=nome))
    return len(juntas) - 1


for i, (g, f) in enumerate(F.TODOS):
    pontas = []
    for peca, nome in ((f[0], f[1]), (f[2], f[3])):
        k = (peca, F.pt(nome))
        vez = _uso.get(k, 0)
        _uso[k] = vez + 1
        ent, p, n = terminal(peca, nome, vez)
        pontas.append(junta(ent, p, n, (f"{F.onde(peca, nome)[0]} · {F.pt(CURTO[peca])}", f"{F.onde(peca, nome)[1]} · {F.en(CURTO[peca])}")))
    uv = []
    for peca, nome, vez in ((f[0], f[1], _uso[f[0], F.pt(f[1])] - 1), (f[2], f[3], _uso[f[2], F.pt(f[3])] - 1)):
        q = Q.PECAS[peca]['pinos']
        uv.append(list(Q.pinos_placa()[F.pt(nome)][0] if q is None else q[nome if nome in q else F.pt(nome)][:2]))
    fios.append(dict(uv=uv, a=pontas[0], b=pontas[1], cor=F.CORES[f[4]][0], awg=f[5], cm=f[6], meio=f[7], local=f[0] == f[2], pa=f[0], pb=f[2], ta=str(F.pt(f[1])), tb=str(F.pt(f[3])),
                     txt=F.descrever(f), oa=F.onde(f[0], f[1]), ob=F.onde(f[2], f[3]), na=CURTO[f[0]], nb=CURTO[f[2]]))


def qual(a, ta, b, tb):
    r = [i for i, (_, f) in enumerate(F.TODOS) if (f[0], F.pt(f[1]), f[2], F.pt(f[3])) in ((a, F.pt(ta), b, F.pt(tb)), (b, F.pt(tb), a, F.pt(ta)))]
    assert len(r) == 1, (a, ta, b, tb, r)
    return r[0]


# ---- cenas
def cena(tx, d, cam, ops=(), **k):
    cenas.append(dict(passo=passo_atual[0], tx=tx, d=d, cam=cam, ops=list(ops), **k))
    return cenas[-1]


def olha(*alvos, az=-90, el=45, r=60, **k):
    return dict(e=list(alvos), az=az, el=el, r=r, **k)


def mostra(nomes, t=0):
    return [['v', n, 1, t] for n in nomes]


def some(nomes, t=0):
    return [['v', n, 0, t] for n in nomes]


def pose(alvo, p='mundo', d=(0, 0, 0), r=(0, 0, 0), t0=0, t1=0):
    return ['p', alvo, dict(p=p, d=list(d), r=list(r)), t0, t1]


def entra(alvo, p, de, t0=.15, t1=.75, ate=(0, 0, 0), r=(0, 0, 0)):
    """Aparece deslocado e desce até o lugar."""
    return [['v', alvo, 1, t0], pose(alvo, p, [a + b for a, b in zip(ate, de)], r, t0, t0), pose(alvo, p, ate, r, t0, t1)]


def solda(i, ponta, extra=None, **k):
    """Uma cena por ponto de solda de um fio."""
    f = fios[i]
    ja = (i, 'a') in usadas or (i, 'b') in usadas
    usadas[i, ponta] = usadas.get((i, ponta), 0) + 1
    j, onde, nome = (f['a'], f['oa'], f['na']) if ponta == 'a' else (f['b'], f['ob'], f['nb'])
    em = "no" if onde[0].startswith(("pino", "fio", "terminal", "resistor")) else "na" if onde[0].startswith(("chave", "emenda", "ponta livre")) else "no terminal" if onde[0].startswith(("ponta", "anel", "corpo", "contato")) else "em"
    para = "to" if onde[1].startswith(("“", "pin")) else "to the"
    dev = 'DEV' == (f['pa'] if ponta == 'a' else f['pb'])
    if ja:
        tx = (f"{f['txt'][0]}: a outra ponta. Solde {em} {onde[0]} ({F.pt(nome)}).", f"{f['txt'][1]}: the other end. Solder {para} {onde[1]} ({F.en(nome)}).")
    elif f['local'] or f['meio']:
        tx = (f"{f['txt'][0]}. Primeiro lado: solde {em} {onde[0]} ({F.pt(nome)}).", f"{f['txt'][1]}. First side: solder {para} {onde[1]} ({F.en(nome)}).")
    else:
        tx = (f"{f['txt'][0]}. Corte, descasque 2 mm, estanhe e solde {em} {onde[0]} ({F.pt(nome)}).", f"{f['txt'][1]}. Cut, strip 2 mm, tin and solder {para} {onde[1]} ({F.en(nome)}).")
    if dev:
        tx = (tx[0] + " Termorretrátil antes; cubra o pino depois.", tx[1] + " Heat-shrink first; cover the pin afterwards.")
    estado = 2 if ja else 1
    if ponta == 'b' and not ja:
        estado = -1  # nasce preso na ponta b, com a outra solta
    return cena(tx, 2.8 if dev else 2.4, dict(j=j, az=k.pop('az', -72), el=k.pop('el', 46), r=k.pop('r', 15)), [['f', i, estado, .05, .38], ['s', j, .42, .72, 1 if dev else 0], *(extra or [])], fio=i, ponta=ponta, **k)


def ponto(ent, p, n, nome, tx, d=1.7, extra=(), **k):
    """Solda sem fio: perna de componente ou estanho num terminal."""
    j = junta(ent, p, n, nome)
    return cena(tx, d, dict(j=j, az=k.pop('az', -72), el=k.pop('el', 48), r=k.pop('r', 14)), [['s', j, .3, .7, 0], *extra], **k)


def parafuso(nome, tx, quadro, d=1.7, extra=(), **k):
    f, e = FIX[nome], 'par_' + nome
    z = -f['s'] * (f['L'] + 12)
    return cena(tx, d, dict(e=[e], az=k.pop('az', -70), el=k.pop('el', 42), r=k.pop('r', 26)), [['v', e, 1, .03], pose(e, quadro, [0, 0, z], t0=.03, t1=.03), pose(e, quadro, [0, 0, -f['s'] * f['L'] * .8], t0=.03, t1=.35),
                pose(e, quadro, r=[0, 0, 1080 * f['s']], t0=.38, t1=.88), ['t', e, .35, .92], *extra], parafuso=nome)


def cam_quadro(q):
    return 'bancaV' if q == 'tampaF' else q


def abre(pid, d=5.5, cam=None, ops=(), corte=True):
    """Primeira cena de um passo: o título e o primeiro parágrafo do manual."""
    p = PASSOS[pid]
    passo_atual[0] = pid
    return cena(p['x'][0], d, cam or olha('casco', r=95), ([['limpa', '*', 0]] if corte else []) + list(ops), titulo=p['t'], corte=corte)


def diz(pid, i, cam, ops=(), d=5.0, **k):
    return cena(PASSOS[pid]['x'][i], d, cam, ops, **k)


def avisa(pid, cam, d=6.0):
    for a in PASSOS[pid].get('a', ()):
        cena(a, d, cam, aviso=True)


TODOS_PASSOS = [p for _, ps in C.PARTES for p in ps]
NUM = {p['id']: i for i, p in enumerate(TODOS_PASSOS, 1)}  # o número do passo é o do manual
PASSOS = {p['id']: p for p in TODOS_PASSOS if not p.get('so_manual')}  # o teste na protoboard não é animado
N = lambda v, i: (v[0].format(i=i), v[1].format(i=i))  # noqa: E731
DENTRO = ['casco']  # o que já está na caixa, para reaparecer depois de um corte


def na_caixa(*nomes):
    DENTRO.extend(nomes)


def volta_caixa(d=(0, 0, 0)):
    out = [pose('caixaF', 'mundo', d)]
    for n in DENTRO:
        out += [['v', n, 1, 0], pose(n, 'caixaF')]
    return out


NA_TAMPA = ['tampa']


def volta_tampa(p, d=(0, 0, 0)):
    out = [pose('tampaF', 'mundo', [a + b for a, b in zip(p['d'], d)], p['r'])]
    for n in NA_TAMPA:
        out += [['v', n, 1, 0], pose(n, 'tampaF')]
    return out


CHEGA_CAIXA = [pose('caixaF', 'mundo', (0, 0, 0), t0=.1, t1=.8)]
CHEGA_TAMPA = [pose('tampaF', 'mundo', VIRADA['d'], VIRADA['r'], .1, .8)]


def assenta(grupo, de, quadro, tx, d, cam, banca, r=(0, 0, 0), meio=None):
    """Peças saem da bancada, sobem, a caixa (ou a tampa) chega por baixo e elas descem."""
    up = -1 if quadro == 'tampaF' else 1
    b = 'bancaV' if quadro == 'tampaF' else 'mundo'
    cena(("Agora traga a tampa, de cabeça para baixo." if up < 0 else "Agora traga a caixa.", "Now bring in the lid, upside down." if up < 0 else "Now bring in the case."), 2.4, dict(cam, r=cam['r'] * 1.25),
         [pose(g, b, [0, 0, 48 * up], r, 0, .4) for g in grupo] + [[*(CHEGA_TAMPA if up < 0 else CHEGA_CAIXA)[0][:3], .3, .95]])
    if meio:  # soldas feitas com a peça ainda fora do lugar
        meio()
    cena(tx, d, cam, [x for g in grupo for x in (pose(g, quadro, [0, 0, 48 * up], r), pose(g, quadro, t0=.12, t1=.7))])


def passo_pecas():
    inteiro = [e for e in E if e != 'conector_f']
    abre('pecas', 7, dict(p=[71, 56, 14], f='mundo', az=-112, el=36, r=84), [*mostra(inteiro), *[pose(q) for q in ('caixaF', 'tampaF', 'blocoF')], ['n', 'ligado', 1, 1, 0, 0]])
    cenas[-1]['tx'] = ("Este é o OpenChord pronto. A seguir, a montagem inteira: cada peça, parafuso, fio e ponto de solda. Role para avançar no seu ritmo ou aperte o play.", "This is the finished OpenChord. What follows is the whole build: every part, screw, wire and solder joint. Scroll at your own pace or press play.")
    diz('pecas', 0, dict(p=[78, 78, 0], f='mundo', az=-90, el=58, r=125), [['limpa', '*', 0], ['n', 'ligado', 0, 0, 0, 0]], corte=True)
    lay = LAYOUT['eletronica']
    mov = {m['de'][0]: m['d'] for m in lay['move']}
    nomes = {'funcao_1': (("3 módulos de botão", "3 button modules")), 'jack_audio': ("2 jacks P2", "2 jacks, 3.5 mm")}
    leg = dict(zip([e['em'] for e in lay['etiquetas']], PASSOS['pecas']['l']))
    ordem = ['devkit', 'lipo', 'mhcd42', 'usbc_painel', 'pcm5102', 'tda1308', 'mux', 'ky023', 'ky040', 'oled', ('funcao_1', 'funcao_2', 'funcao_3'), 'alto_falante', ('jack_audio', 'jack_midi'), 'chave']
    desc = {v[1] if isinstance(v, tuple) else v: v for _, ls in C.PECAS for _, v in ls}
    for o in ordem:
        grupo = (o,) if isinstance(o, str) else o
        ops = []
        for g in grupo:
            es = [x for x in objetos(g) if not x.endswith('_capa') or x == 'ky023_capa']
            z = -2 - min(E[x]['bb'][2] for x in es)
            for x in es:
                ops += entra(x, 'mundo', (0, 0, 60), .05, .6, (mov[g][0], mov[g][1], z))
        n = nomes.get(grupo[0]) or leg.get(grupo[0]) or leg.get('funcao_2')
        cena(n, 1.7, olha(*grupo, az=-90, el=52, r=48), [*ops, ['l', grupo[0], n]])
    soltas = [([f'mx_{i}' for i in range(1, 8)], ("7 chaves MX lineares de 3 pinos", "7 linear 3-pin MX switches"), 17),
              (['r100k_1', 'r100k_2', 'r10_1', 'r33_3w_1'], ("2 resistores de 100 kΩ, 1 de 10 Ω e 1 de 33 Ω 3 W", "2 resistors of 100 kΩ, 1 of 10 Ω and 1 of 33 Ω 3 W"), 26),
              ([f'par_{n}' for n in FIX], ("31 parafusos M2: 12 de 6 mm, 15 de 8 mm e 4 de 10 mm", "31 M2 screws: 12 × 6 mm, 15 × 8 mm and 4 × 10 mm"), 5.4)]
    soltas[2][0].sort(key=lambda n: FIX[n[4:]]['L'])
    for k, (es, n, dx) in enumerate(soltas):
        y, ops, x0 = -78 - k * 17, [], 78 - dx * (len(es) - 1) / 2
        for i, x in enumerate(es):
            b = E[x]['bb']
            ops += entra(x, 'mundo', (0, 0, 40), .05 + .3 * i / len(es), .4 + .3 * i / len(es), (x0 + i * dx - (b[0] + b[3]) / 2, y - (b[1] + b[4]) / 2, -2 - b[2]))
        cena(n, 2.6, dict(p=[78, y, 0], f='mundo', az=-90, el=55, r=44 if dx * len(es) > 100 else 34), ops)
    diz('pecas', 1, dict(p=[78, 40, 0], f='mundo', az=-90, el=60, r=140))


def passo_imprimir():
    abre('imprimir', 6, dict(p=[165, 68, 0], f='mundo', az=-90, el=55, r=110))
    lay = LAYOUT['impressas']
    mov = {m['de'][0]: m['d'] for m in lay['move']}
    n = dict(zip(['casco', 'tampa', 'quadro_teclas', 'tecla_1', 'tecla_2', 'funcao_1', 'knob_encoder', 'bandeja_funcoes', 'moldura_oled', 'travessa_som', 'trava_usb_carga', 'trava_lipo_1'], PASSOS['imprimir']['l']))
    ordem = [('casco',), ('tampa',), ('quadro_teclas',), ('tecla_1', 'tecla_3', 'tecla_5', 'tecla_7'), ('tecla_2', 'tecla_4', 'tecla_6'), ('funcao_1', 'funcao_2', 'funcao_3'), ('knob_encoder',),
             ('trava_usb_carga', 'trava_pcm', 'trava_tda'), ('trava_lipo_1', 'trava_lipo_2'), ('bandeja_funcoes',), ('moldura_oled',), ('travessa_som',)]
    for g in ordem:
        ops, alvo = [], []
        for o in g:
            es = [o + '_capa'] if o.startswith('funcao') else objetos(o)
            if o == 'knob_encoder':
                es = ['knob_encoder']
            z = -2 - min(E[x]['bb'][2] for x in es)
            d = mov[o]
            for x in es:
                ops += entra(x, 'mundo', (0, 0, 60), .05, .6, (d[0], d[1], z))
            alvo += es
        cena(n[g[0]], 1.8, olha(*alvo, az=-90, el=48, r=62 if g[0] in ('casco', 'tampa') else 42), [*ops, ['l', alvo[0], n[g[0]]]])
    diz('imprimir', 1, dict(p=[165, 68, 0], f='mundo', az=-90, el=60, r=120), d=7)


def dj(p):
    e, q, n = terminal('DEV', p)
    return junta(e, q, n, (f"{F.onde('DEV', p)[0]}", F.onde('DEV', p)[1]))


def passo_firmware():
    abre('firmware', 6, olha('devkit', r=52, el=50), [*mostra(['devkit']), pose('devkit', 'mundo')])
    cena(("Cabo USB na porta “Type-C UART”. Nada mais ligado na placa.", "USB cable into the “Type-C UART” port. Nothing else attached to the board."), 2.8, dict(p=[66, 48, 5], f='mundo', az=-110, el=38, r=34), [*entra('cabo_usb', 'mundo', (0, -40, 0), .1, .7), ['l', 'cabo_usb', ("Type-C UART", "Type-C UART")]])
    cena(("No computador: make toolchains, make esp e make flash. Se a placa não responder, segure BOOT ao conectar o cabo.", "On the computer: make toolchains, make esp and make flash. If the board does not answer, hold BOOT while plugging in."), 5, olha('devkit', r=52, el=42, az=-120))
    a, b, c = dj(2), dj(6), dj(1)
    cena(("Multímetro em volts: ponta vermelha no pino 2, preta no pino 6. Deve dar 5 V.", "Multimeter on volts: red probe on pin 2, black on pin 6. It should read 5 V."), 4, dict(j=a, az=-90, el=45, r=17), [['m', a, b, ("5,0 V", "5.0 V")]])
    cena(("Ponta vermelha no pino 1, preta no pino 6. Deve dar 3,3 V.", "Red probe on pin 1, black on pin 6. It should read 3.3 V."), 4, dict(j=c, az=-90, el=45, r=17), [['m', c, b, ("3,3 V", "3.3 V")]])
    cena(("Marque o pino 1 com caneta e desligue o cabo.", "Mark pin 1 with a pen and unplug the cable."), 3, dict(j=c, az=-90, el=60, r=24), [['l', c, ("pino 1", "pin 1")], pose('cabo_usb', 'mundo', (0, -90, 0), t0=.3, t1=.9)])


def passo_fios():
    k = dict(p=[25, 0, 4], f='mundo')
    abre('fios', 6, dict(**k, az=-90, el=40, r=30), [*mostra(['demo_capa', 'demo_sobra', 'demo_ponta', 'demo_cobre', 'regua'])])
    diz('fios', 1, dict(**k, az=-80, el=35, r=30), d=7)
    cena(("1. Meça na régua o comprimento que a cena de cada fio informa.", "1. Measure the length each wire’s scene gives you against the ruler."), 3, dict(**k, az=-90, el=55, r=26))
    cena(("2. Corte.", "2. Cut."), 2.4, dict(p=[50, 0, 6], f='mundo', az=-70, el=30, r=16), [*mostra(['lamina', 'lamina_2'], .05), pose('lamina', d=(0, 0, 12), t0=.05, t1=.05), pose('lamina_2', d=(0, 0, -5), t0=.05, t1=.05), pose('lamina', d=(0, 0, -1), t0=.1, t1=.5), pose('lamina_2', d=(0, 0, 1), t0=.1, t1=.5),
         pose('lamina', d=(0, 0, 14), t0=.55, t1=.9), pose('lamina_2', d=(0, 0, -5), t0=.55, t1=.9), pose('demo_sobra', d=(16, 0, 0), t0=.55, t1=.9), ['v', 'lamina', 0, .95], ['v', 'lamina_2', 0, .95]])
    cena(("3. Descasque 2 mm. Sobre o cobre à mostra não pode ficar fiapo solto.", "3. Strip 2 mm. No loose strands should stick out."), 2.8, dict(p=[1, 0, 6], f='mundo', az=-80, el=32, r=8), [pose('demo_ponta', d=(-9, 0, 0), t0=.3, t1=.8), ['v', 'demo_ponta', 0, .95]])
    j = junta('demo_cobre', (1, 0, 6.4), (0, 0, 1), ("ponta do fio", "wire end"))
    cena(("4. Estanhe: encoste o ferro no cobre, derreta um pouco de solda nele e afaste.", "4. Tin it: touch the iron to the copper, melt a little solder onto it and move away."), 3.4, dict(p=[1, 0, 6], f='mundo', az=-80, el=32, r=8), [['s', j, .3, .7, 2], ['v', 'demo_estanho', 1, .55]])
    cena(("5. No conector da DEV-KIT, enfie antes 8 mm de termorretrátil no fio, longe do calor.", "5. At the DEV-KIT header, first slide 8 mm of heat-shrink onto the wire, away from the heat."), 2.8, dict(p=[14, 0, 6], f='mundo', az=-80, el=32, r=17), [*mostra(['demo_tubo', 'demo_pino'], .1), pose('demo_tubo', d=(60, 0, 0), t0=.1, t1=.1), pose('demo_tubo', t0=.1, t1=.8), pose('demo_pino', d=(-20, 0, 0), t0=.1, t1=.1)])
    j2 = junta('demo_pino', (1, 0, 6.7), (0, 0, 1), ("fio deitado no pino", "wire along the pin"))
    cena(("6. Encoste o fio estanhado ao longo do pino.", "6. Lay the tinned wire along the pin."), 2.4, dict(p=[0, 0, 6], f='mundo', az=-80, el=35, r=9), [pose('demo_pino', d=(0, 0, -.9), t0=.15, t1=.75)])
    cena(("7. Aqueça o pino e o fio juntos por um ou dois segundos, encoste a solda na junta e só depois tire o ferro. A solda boa fica lisa e brilhante.", "7. Heat pin and wire together for a second or two, feed solder into the joint, and only then lift the iron. A good joint is smooth and shiny."), 4.6, dict(p=[0, 0, 6], f='mundo', az=-80, el=38, r=8), [['s', j2, .25, .7, 0]])
    cena(("8. Corra o termorretrátil sobre a solda e aqueça até ele abraçar o pino.", "8. Slide the heat-shrink over the joint and heat it until it grips the pin."), 3.2, dict(p=[0, 0, 6], f='mundo', az=-80, el=35, r=12), [pose('demo_tubo', d=(-25, 0, 0), t0=.15, t1=.75)])
    diz('fios', 2, dict(**k, az=-90, el=40, r=30), d=6)


MESA = dict(p='mundo', d=[0, 0, round(-2 - min(E['quadro']['bb'][2], *(E[e]['bb'][2] for e in MX)), 2)])
VIRADO = dict(p='mundo', d=[0, 0, round(max(E[e]['bb'][5] for e in MX) - 36, 2)], r=[180, 0, 0])  # apoiado nas hastes das chaves


def passo_chaves():
    abre('chaves', 6, olha('quadro', az=-90, el=45, r=54), [*mostra(['quadro']), pose('blocoF', **MESA), pose('quadro', 'blocoF')])
    for n in range(1, 8):
        g = n == 6
        cena((f"Chave da tecla {n}: aperte até estalar." + (" Esta entra girada 90°." if g else ""), f"Switch for key {n}: press until it clicks." + (" This one goes in rotated 90°." if g else "")), 2.4 if g else 1.7, olha(MX_DE[n], az=-75, el=40, r=28), [*entra(MX_DE[n], 'blocoF', (0, 0, 38), .08, .75), ['l', MX_DE[n], (f"tecla {n}", f"key {n}")]], componente=MX_DE[n])
    cena(("Vire o conjunto: ele fica apoiado nas hastes das chaves, com os 14 terminais para cima.", "Flip the assembly: it rests on the switch stems, with the 14 terminals pointing up."), 3.4, olha('quadro', az=-90, el=45, r=54), [pose('blocoF', **VIRADO, t0=.15, t1=.85)])
    diz('chaves', 1, olha('quadro', az=-80, el=50, r=50), d=5)


def sobre(p, a, b, tol=.4):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** .5 < tol


PONTAS = [q for par in F.CHAVES + F.RES for q in par]
for letra, nome, cor, tracos, desc in F.INTERNAS:
    toca = [q for q in PONTAS if any(sobre(q, a, b) for tr in tracos for a, b in zip(tr, tr[1:]))]
    zr = no_bloco(toca[-1])[1]  # os trechos entre resistores correm na altura deles; o resto, na dos terminais
    alt = lambda q: no_bloco(q)[1] if q in PONTAS else Z_TERM  # noqa: B023,E731
    elos.append(dict(letra=letra, nome=nome, cor=F.CORES[cor][0], e='quadro' if letra == 'A' else 'r100k_2', tr=[[[*q, round(alt(q), 2)] for q in tr] for tr in tracos], toca=toca, desc=desc))


def quem_e(q):
    for n, par in enumerate(F.CHAVES, 1):
        if q in par:
            return (f"terminal da chave {n}", f"terminal of switch {n}")
    v = ("100 kΩ", "100 kΩ", "10 Ω", "33 Ω")[next(i for i, par in enumerate(F.RES) if q in par)]
    return (f"perna do {v}", f"{v} leg")


def une(i, q, tx, d=1.7, **k):
    """Um ponto de solda da ligação interna `i`."""
    e, z = no_bloco(q)
    ponto(e, (*q, z), (0, 0, -1), quem_e(q), tx, d, elo_ponto=(i, q), **k)


ALTO = (0, 0, -26)  # os resistores são soldados fora do berço, longe do plástico


def passo_solda():
    par = [e for e in BLOCO if e not in RES]
    abre('solda', 7, olha('quadro', az=-90, el=55, r=52), [*mostra(par), pose('blocoF', **VIRADO), *[pose(e, 'blocoF') for e in par]])
    el = elos[0]
    cena((f"O fio preto: {F.pt(el['desc'])[0].lower()}{F.pt(el['desc'])[1:]} Descasque 3 mm em cada parada.", f"The black wire: {F.en(el['desc'])[0].lower()}{F.en(el['desc'])[1:]} Strip 3 mm at each stop."), 5, olha('quadro', az=-90, el=66, r=48), [['e', 0, .1, .9]], elo=0)
    for k, q in enumerate(el['toca'], 1):
        n = next(n for n, p in enumerate(F.CHAVES, 1) if q in p)
        une(0, q, (f"Fio preto, parada {k} de 7: uma volta no terminal da chave {n} e solde perto da ponta. O pino central grosso não leva solda.", f"Black wire, stop {k} of 7: once around switch {n}’s terminal, then solder near the tip. The thick centre pin gets no solder."), 2, chave=n)
    diz('solda', 1, olha('quadro', az=-90, el=60, r=52), d=6)
    for n in range(1, 8):
        solda(qual('PLACA', F.k(n), 'MUX', f'C{n - 1}'), 'a', az=-84, el=52, chave=n)
    solda(qual('PLACA', F.TG, 'DEV', 9), 'a', az=-84, el=52)
    cena(("Junte os oito fios na saída da canaleta e etiquete cada ponta solta com o número da tecla.", "Gather the eight wires where they leave the channel and tag each loose end with its key number."), 4, olha('quadro', az=-110, el=48, r=54))
    gnd = junta(*terminal('PLACA', F.TG), F.TG)
    for n in range(1, 8):
        s = junta(*terminal('PLACA', F.k(n)), (f"fio da tecla {n}", f"key {n} wire"))
        cena((f"Teste a tecla {n}: apertada, o multímetro apita entre o fio dela e o preto. Solta, silêncio.", f"Test key {n}: pressed, the multimeter beeps between its wire and the black one. Released, silence."), 2.6, dict(j=s, az=-90, el=50, r=42), [['m', gnd, s, ("apita", "beeps")]], teste=n)


def passo_resistores():
    par = [e for e in BLOCO if e not in RES]
    abre('resistores', 7, dict(p=[74, 14, 14], f='blocoF', az=-90, el=50, r=48), [*mostra(par), pose('blocoF', **VIRADO), *[pose(e, 'blocoF') for e in par]])
    for i, (e, v, para) in enumerate(zip(RES, ("100 kΩ", "100 kΩ", "10 Ω", "33 Ω 3 W"), (("medida da bateria", "battery reading"), ("medida da bateria", "battery reading"), ("saída MIDI", "MIDI out"), ("saída MIDI", "MIDI out"))), 1):
        cena((f"Resistor {i} de 4: {v}, {para[0]}. Confira o valor com o multímetro e corte as pernas a 5 mm.", f"Resistor {i} of 4: {v}, {para[1]}. Check its value with the multimeter and trim the legs to 5 mm."), 2.4, olha(e, az=-80, el=42, r=24), [*entra(e, 'blocoF', (0, 0, -30), .08, .7, ALTO), ['l', e, (v, v)]], componente=e)
    a, b = elos[2]['toca']
    cena(("Junte uma perna de cada 100 kΩ.", "Bring together one leg of each 100 kΩ."), 2.2, olha('r100k_1', 'r100k_2', az=-80, el=48, r=20), [['e', 2, .15, .8]], elo=2)
    for q in (a, b):
        une(2, q, ("Solde a emenda dos dois 100 kΩ.", "Solder the joint of the two 100 kΩ."))
    solda(qual('PLACA', F.DIVISOR, 'MUX', "C9"), 'a', az=-84, el=50)
    solda(qual('PLACA', F.BATERIA, 'CARGA', "BAT"), 'a', az=-84, el=50)
    cena(("Um fio preto curto sai da perna livre do segundo 100 kΩ.", "A short black wire leaves the free leg of the second 100 kΩ."), 2.2, olha('r100k_2', az=-80, el=48, r=24), [['e', 1, .15, .8]], elo=1)
    livre, term = sorted(elos[1]['toca'], key=lambda q: q in [p for par in F.CHAVES for p in par])
    une(1, livre, ("Solde o fio preto curto nesta perna.", "Solder the short black wire to this leg."))
    for t, x, p in ((F.MIDI_E, 'DEV', 28), (F.MIDI_S, 'JACK2', F.PONTA), (F.MIDI_V, 'JOY', "+5V"), (F.MIDI_A, 'JACK2', F.ANEL)):
        solda(qual('PLACA', t, x, p), 'a', az=-84, el=50)
    cena(("Cubra cada solda com termorretrátil antes de encaixar.", "Cover each joint with heat-shrink before fitting them."), 3, dict(p=[74, 14, 40], f='mundo', az=-90, el=46, r=48))
    diz('resistores', 1, dict(p=[74, 14, 14], f='blocoF', az=-85, el=46, r=48), [pose(e, 'blocoF', t0=.1 + i * .15, t1=.3 + i * .15) for i, e in enumerate(RES)], d=6)
    une(1, term, ("Solde a outra ponta do fio preto curto no terminal preto da chave 1.", "Solder the other end of the short black wire to switch 1’s black terminal."), 2)
    diz('resistores', 2, olha('quadro', az=-90, el=52, r=56), d=4)


def passo_paredes():
    abre('paredes', 7, olha('chave', 'jack_midi', 'jack_audio', az=-60, el=40, r=36), [*volta_caixa((FORA, 0, 0)), *mostra(['chave', 'jack_audio', 'jack_midi']), pose('chave', d=(-4, -4, -3)), pose('jack_audio', d=(22, -30, 0), r=(180, 0, 0)), pose('jack_midi', d=(26, -30, 0), r=(180, 0, 0))])
    solda(qual('CARGA', "OUT-5V", 'CHAVE', "1"), 'b', az=-50, el=40)
    solda(qual('CHAVE', "2", 'DEV', 2), 'a', az=-50, el=40)
    solda(qual('JACK2', F.CORPO, 'DEV', 34), 'a', az=-110, el=48)
    for n in ('ponta', 'anel', 'corpo', 'contato'):
        ent, p, v = terminal('JACK1', n)
        nome = next(x for x in (F.PONTA, F.ANEL, F.CORPO, F.CONTATO) if x[0] == n)
        ponto(ent, p, v, nome, (f"Jack do fone: só estanhe o terminal “{nome[0]}”. O fio vem depois.", f"Headphone jack: just tin the “{nome[1]}” terminal. Its wire comes later."), 1.7, az=-110 if v[0] > 0 else -60, estanho=True)
    solta = lambda t0, t1: [pose('jack_audio', 'mundo', (0, -40, 34), t0=t0, t1=t1), pose('jack_midi', 'mundo', (0, -40, 34), t0=t0, t1=t1), pose('chave', 'mundo', (-60, 0, 0), t0=t0, t1=t1)]  # noqa: E731
    cena(("Traga a caixa e afaste as três peças para o lado por onde cada uma entra.", "Bring in the case and move the three parts to the side each one enters from."), 3, olha('chave', 'jack_midi', az=-130, el=40, r=70), [*solta(0, .5), pose('caixaF', 'mundo', t0=.4, t1=.95), *some(['jack_audio_porca', 'jack_midi_porca'])])
    cena(("A chave entra por fora, sob pressão, até as travas abrirem por dentro.", "The switch presses in from outside until its tabs spring open inside."), 3, olha('chave', az=-150, el=30, r=36), [pose('chave', 'caixaF', (-60, 0, 0)), pose('chave', 'caixaF', t0=.1, t1=.8)])
    for e, n in (('jack_audio', PASSOS['paredes']['l'][1]), ('jack_midi', PASSOS['paredes']['l'][2])):
        cena((f"{n[0].capitalize()}: entra por dentro, com a rosca saindo pela parede de trás.", f"{n[1].capitalize()}: goes in from inside, thread out through the rear wall."), 2.8, olha(e, az=-70, el=48, r=32), [pose(e, 'caixaF', (0, -40, 34)), pose(e, 'caixaF', (0, -8, 0), t0=.05, t1=.5), pose(e, 'caixaF', t0=.55, t1=.85), ['l', e, n]])
        cena(("Aperte a porca do próprio jack por fora.", "Tighten the jack’s own nut from outside."), 2.2, olha(e, az=70, el=28, r=24), [*entra(e + '_porca', 'caixaF', (0, 22, 0), .05, .4, (0, 4, 0)), pose(e + '_porca', 'caixaF', (0, 0, 0), (0, 1080, 0), .42, .9)])
    diz('paredes', 1, olha('jack_audio', 'jack_midi', az=-70, el=45, r=42), d=8)
    na_caixa('chave', 'jack_audio', 'jack_midi', 'jack_audio_porca', 'jack_midi_porca')


def ambos(i, **k):
    solda(i, 'a', **k)
    solda(i, 'b', **k)


def passo_usb():
    g = ['usbc_painel', 'mhcd42']
    abre('usb-carga', 7, olha(*g, az=-90, el=55, r=36), [*volta_caixa((FORA, 0, 0)), *mostra(g), *[pose(e, d=(0, 0, -4.6)) for e in g]])
    c1, c2, gg = (junta(*terminal('USB', n), (n.rstrip('¹'), n.rstrip('¹'))) for n in ('CC1', 'CC2', 'GND'))
    for c, n in ((c1, 'CC1'), (c2, 'CC2')):
        cena((f"Antes dos resistores: ohmímetro entre {n} e GND. Se já der cerca de 5,1 kΩ, pule o resistor deste lado.", f"Before the resistors: ohmmeter between {n} and GND. If it already reads about 5.1 kΩ, skip this side’s resistor."), 4, dict(j=c, az=-90, el=52, r=16), [['m', c, gg, ("5,1 kΩ?", "5.1 kΩ?")]], aviso=True)
    for a, b in (("CC1", "GND¹"), ("CC2", "GND"), ("DN1", "DN2"), ("DP1", "DP2")):
        ambos(qual('USB', a, 'USB', b), az=-90, el=54, r=13)
    ambos(qual('USB', "VCC", 'CARGA', "VIN"))
    ambos(qual('USB', "GND", 'CARGA', "GND"))
    cena(("O conector fêmea com fio, igual ao plugue da bateria. A LiPo continua guardada: aqui é só o conector.", "The female connector with leads, matching the battery plug. The LiPo stays away: this is only the connector."), 3.4, olha('conector_f', 'mhcd42', az=-80, el=45, r=36), [*entra('conector_f', 'mundo', (0, 0, 40), .1, .7, (0, 20, -4))])
    for t, alvo in (("+", "BAT"), ("−", "GND²")):
        i = qual('BAT', t, 'CARGA', alvo)
        usadas[i, 'a'] = 1  # esta ponta já vem presa no conector
        solda(i, 'b')
        cenas[-1]['tx'] = (f"{fios[i]['txt'][0]}: solde em {fios[i]['ob'][0]} (carregador). Confira a cor contra o plugue da bateria.", f"{fios[i]['txt'][1]}: solder to {fios[i]['ob'][1]} (charger). Check the colour against the battery plug.")
    solda(qual('CARGA', "GND³", 'DEV', 6), 'a')
    solda(qual('USB', "DN2", 'DEV', 31), 'a')
    solda(qual('USB', "DP2", 'DEV', 38), 'a')
    cena(PASSOS['usb-carga']['a'][0], 6, olha(*g, az=-90, el=55, r=34), aviso=True)
    assenta(g + ['conector_f'], 0, 'caixaF', PASSOS['usb-carga']['x'][1], 7, olha(*g, az=-60, el=42, r=48), 0)
    cena(("A trava vai entre as duas placas e segura as duas bordas.", "The clip sits between the two boards and holds both edges."), 2.6, olha('trava_usb_carga', az=-60, el=42, r=30), entra('trava_usb_carga', 'caixaF', (0, 0, 40), .1, .75), componente='trava_usb_carga')
    parafuso('trava_usb_carga', ("Um parafuso M2 × 6. Aperte até a trava encostar e pare.", "One M2 × 6 screw. Tighten until the clip touches, then stop."), 'caixaF')
    diz('usb-carga', 2, olha(*g, az=-140, el=30, r=44), d=4)
    na_caixa(*g, 'conector_f', 'trava_usb_carga', 'par_trava_usb_carga')


def passo_som():
    g = ['pcm5102', 'tda1308']
    abre('som', 6, olha(*g, az=-90, el=55, r=38), [*volta_caixa((FORA, 0, 0)), *mostra(g), *[pose(e, d=(0, 0, -4.6)) for e in g]])
    avisa('som', olha('pcm5102', az=-90, el=60, r=22))
    ambos(qual('PCM', "SCK", 'PCM', "GND"), az=-90, el=54, r=13)
    for t, p in (("VIN", 4), ("GND", 25), ("BCK", 26), ("DIN", 27), ("LCK", 29)):
        solda(qual('PCM', t, 'DEV', p), 'a', az=-110)
    for t, p in (("VIN", "VCC +"), ("GND", "VCC −"), ("L", "IN L"), ("R", "IN R"), ("G", "IN GND")):
        solda(qual('PCM', t, 'AMP', p), 'a')
    for t, p in (("OUT L", F.PONTA), ("OUT R", F.ANEL), ("OUT GND", F.CORPO)):
        solda(qual('AMP', t, 'JACK1', p), 'a', az=-110)
    assenta(g, 0, 'caixaF', ("O amplificador desce entre as guias da frente e o conversor entra com o jack para a direita.", "The amplifier drops between the front guides and the converter goes in with its jack to the right."), 4, olha(*g, az=-75, el=42, r=50), 0)
    for t, n, tx in (('trava_tda', 'tda1308', ("A trava do amplificador tem furo alongado: corra até encostar na placa.", "The amplifier’s clip has a slotted hole: slide it until it meets the board.")), ('trava_pcm', 'pcm5102', ("A trava do conversor segura a borda de trás, sobre os terminais sem uso.", "The converter’s clip holds the rear edge, over the unused pads."))):
        cena(tx, 2.8, olha(t, az=-60, el=42, r=28), entra(t, 'caixaF', (0, 0, 38), .1, .75), componente=t)
        parafuso(t, ("Um parafuso M2 × 6.", "One M2 × 6 screw."), 'caixaF')
    diz('som', 1, olha(*g, az=-80, el=50, r=42), d=5)
    na_caixa(*g, 'trava_tda', 'trava_pcm', 'par_trava_tda', 'par_trava_pcm')


def passo_mux():
    abre('multiplexador', 5, olha('mux', az=-90, el=55, r=30), [*volta_caixa((FORA, 0, 0)), *mostra(['mux']), pose('mux', d=(0, 0, -4.6))])
    ambos(qual('MUX', "EN", 'MUX', "GND"), az=-60, el=52, r=13)
    ambos(qual('MUX', "VCC", 'MUX', "GND"), az=-60, el=52, r=13)
    for t, p in (("SIG", 13), ("S3", 21), ("S2", 24), ("S1", 22), ("S0", 23), ("VCC", 17), ("GND", 20)):
        solda(qual('MUX', t, 'DEV', p), 'a', az=-60)
    for c in range(16):
        ent, p, v = terminal('MUX', f'C{c}')
        ponto(ent, p, v, (f"C{c}", f"C{c}"), (f"Estanhe C{c}.", f"Tin C{c}."), .9, az=-110, estanho=True)
    assenta(['mux'], 0, 'caixaF', PASSOS['multiplexador']['x'][1], 6, olha('mux', az=-60, el=42, r=46), 0)
    avisa('multiplexador', olha('mux', az=-60, el=50, r=36), 4)
    for i in (1, 2):
        parafuso(f'mux_{i}', (f"Parafuso M2 × 6, {i} de 2.", f"M2 × 6 screw, {i} of 2."), 'caixaF')
    na_caixa('mux', 'par_mux_1', 'par_mux_2')


def passo_joystick():
    g = ['ky023', 'ky023_capa']
    abre('joystick', 5, olha('ky023', az=-70, el=40, r=36), [*volta_caixa((FORA, 0, 0)), *mostra(g), *[pose(e, d=(0, 0, -14.4)) for e in g]])
    cena(("Puxe a capa para cima: ela sai e libera os parafusos.", "Pull the cap straight up: it comes off and frees the screws."), 2.4, olha('ky023', az=-70, el=35, r=40), [pose('ky023_capa', d=(0, 0, 40), t0=.15, t1=.7), ['v', 'ky023_capa', 0, .9]])
    for t in ("VRx", "VRy"):
        ambos(qual('JOY', t, 'JOY', "GND"), az=-90, el=40, r=13)
    for a, b, p in (("GND", 'DEV', 14), ("+5V", 'MUX', "VCC"), ("VRx", 'DEV', 11), ("VRy", 'DEV', 12), ("SW", 'MUX', "C15")):
        solda(qual('JOY', a, b, p), 'a', az=-90, el=40)
        if a == "+5V":
            avisa('joystick', dict(j=fios[qual('JOY', a, b, p)]['a'], az=-90, el=40, r=17), 5)
    assenta(['ky023'], 0, 'caixaF', PASSOS['joystick']['x'][1], 6, olha('ky023', az=-60, el=38, r=50), 0)
    for i in range(1, 5):
        parafuso(f'joystick_{i}', (f"Parafuso M2 × 8, {i} de 4.", f"M2 × 8 screw, {i} of 4."), 'caixaF')
    cena(("Recoloque a capa.", "Put the cap back."), 2, olha('ky023', az=-70, el=38, r=40), entra('ky023_capa', 'caixaF', (0, 0, 40), .1, .75))
    na_caixa(*g, *[f'par_joystick_{i}' for i in range(1, 5)])


def passo_lipo():
    abre('lipo', 5, olha('casco', az=-90, el=50, r=74), volta_caixa())
    cena(("A bateria desce entre as cercas, com o fio para a esquerda.", "The battery drops between the fences, lead to the left."), 3, olha('lipo', az=-80, el=42, r=52), [*entra('lipo', 'caixaF', (0, 0, 60), .1, .75), *entra('conector_m', 'caixaF', (6, 0, 60), .1, .75, (6, 0, 0))])
    for i, n in ((1, ("esquerda", "left")), (2, ("direita", "right"))):
        cena((f"Trava em degrau da {n[0]}.", f"Stepped clip on the {n[1]}."), 2.2, olha(f'trava_lipo_{i}', az=-70, el=42, r=32), entra(f'trava_lipo_{i}', 'caixaF', (0, 0, 40), .1, .75), componente=f'trava_lipo_{i}')
        parafuso(f'trava_lipo_{i}', ("Um parafuso M2 × 8, sem apertar a célula.", "One M2 × 8 screw, without squeezing the cell."), 'caixaF')
    diz('lipo', 1, olha('conector_m', 'lipo', az=-90, el=48, r=40), entra('saquinho', 'caixaF', (0, 0, 25), .3, .6), d=7, aviso=True)
    na_caixa('lipo', 'conector_m', 'trava_lipo_1', 'trava_lipo_2', 'par_trava_lipo_1', 'par_trava_lipo_2', 'saquinho')


def passo_devkit():
    abre('devkit', 6, olha('casco', az=-90, el=50, r=74), volta_caixa())
    cena(("Incline a placa, passe a rede e as USB pelas aberturas da direita e desça sobre os quatro pilares.", "Tilt the board, put Ethernet and USB through the right-hand openings and lower it onto the four posts."), 4.4, olha('devkit', az=-100, el=38, r=62),
         [*entra('devkit', 'caixaF', (0, 0, 0), .02, .02, (-26, 0, 46), (0, 14, 0)), pose('devkit', 'caixaF', (-6, 0, 12), (0, 9, 0), .05, .5), pose('devkit', 'caixaF', t0=.5, t1=.85)], componente='devkit')
    for i in range(1, 5):
        parafuso(f'devkit_{i}', (f"Parafuso M2 × 6, {i} de 4, só justo.", f"M2 × 6 screw, {i} of 4, just snug."), 'caixaF')
    na_caixa('devkit', *[f'par_devkit_{i}' for i in range(1, 5)])


CAIXA_PECAS = {'USB', 'CARGA', 'MUX', 'JOY', 'PCM', 'AMP', 'JACK1', 'JACK2', 'CHAVE'}


JACK_VIRADO = dict(d=(0, -20, 19), r=(180, 0, 0))  # montado, o jack tem os terminais para o chão: ele sai para levar solda


def vira_jack(e, n):
    cena((f"Montado, o {n[0]} fica com os terminais para baixo. Solte a porca, recue o jack e vire-o.", f"Once mounted, the {n[1]}’s terminals face down. Undo its nut, pull the jack back and turn it over."), 3.4, olha(e, az=-90, el=55, r=36),
         [pose(e + '_porca', 'caixaF', (0, 12, 0), (0, -1080, 0), .05, .3), ['v', e + '_porca', 0, .32], pose(e, 'caixaF', (0, -10, 0), t0=.32, t1=.5), pose(e, 'caixaF', **JACK_VIRADO, t0=.5, t1=.9)])


def volta_jack(e, n):
    cena((f"Desvire o {n[0]}, passe a rosca pela parede e aperte a porca.", f"Turn the {n[1]} back over, put its thread through the wall and tighten the nut."), 3.4, olha(e, az=-90, el=55, r=36),
         [pose(e, 'caixaF', (0, -10, 0), t0=.05, t1=.4), pose(e, 'caixaF', t0=.42, t1=.6), ['v', e + '_porca', 1, .6], pose(e + '_porca', 'caixaF', (0, 12, 0), t0=.6, t1=.6), pose(e + '_porca', 'caixaF', (0, 0, 0), (0, 1080, 0), .62, .95)])


def passo_ligacoes():
    abre('ligacoes', 6, olha('devkit', 'mux', az=-90, el=62, r=66), volta_caixa())
    diz('ligacoes', 1, dict(p=[86, 106, 9], f='caixaF', az=-90, el=55, r=34), d=7)
    dev = {f[3]: i for i, (g, f) in enumerate(F.TODOS) if f[2] == 'DEV' and f[0] in CAIXA_PECAS and isinstance(f[3], int)}
    for fila, n in ((1, ("de dentro", "inner")), (0, ("de fora", "outer"))):
        ps = sorted(p for p in dev if p % 2 == fila)
        cena((f"Fila {n[0]}, da esquerda para a direita: {len(ps)} fios.", f"{n[1].capitalize()} row, left to right: {len(ps)} wires."), 2.6, dict(p=[86, 106, 9], f='caixaF', az=-90, el=55, r=30))
        for p in ps:
            solda(dev[p], 'b', az=-90, el=50, r=14)
    diz('ligacoes', 2, olha('mux', 'pcm5102', az=-90, el=58, r=60), d=4)
    for a in (qual('JOY', "+5V", 'MUX', "VCC"), qual('JOY', "SW", 'MUX', "C15"), qual('PCM', "VIN", 'AMP', "VCC +"), qual('PCM', "GND", 'AMP', "VCC −"), qual('PCM', "L", 'AMP', "IN L"), qual('PCM', "R", 'AMP', "IN R"), qual('PCM', "G", 'AMP', "IN GND"),
              ):
        solda(a, 'b', az=-90, el=52)
    vira_jack('jack_audio', ("jack do fone", "headphone jack"))
    for t, p in (("OUT L", F.PONTA), ("OUT R", F.ANEL), ("OUT GND", F.CORPO)):
        solda(qual('AMP', t, 'JACK1', p), 'b', az=-90, el=52)
    solda(qual('JACK1', F.CONTATO, 'DEV', 36), 'a', az=-90, el=52)
    volta_jack('jack_audio', ("jack do fone", "headphone jack"))
    solda(qual('CARGA', "OUT-5V", 'CHAVE', "1"), 'a', az=-60, el=52)
    cena(("O fundo está pronto. Confira pino a pino, com o multímetro, que nenhum fio encosta no vizinho.", "The base is done. Check pin by pin with the multimeter that no wire touches its neighbour."), 4.5, olha('casco', az=-90, el=62, r=76))


def abre_tampa(pid, d, ents, cam, lift=0):
    abre(pid, d, cam, [*volta_tampa(VIRADA, (FORA, 0, 0)), pose('bancaV', 'mundo', **VIRADA), *mostra(ents), *[pose(e, 'bancaV', (0, 0, lift)) for e in ents]])


def passo_encoder():
    abre_tampa('encoder', 5, ['ky040'], olha('ky040', az=-90, el=45, r=32), -17)
    for t, b, p in (("GND", 'DEV', 30), ("+", 'DEV', 1), ("SW", 'DEV', 7), ("DT", 'DEV', 33), ("CLK", 'DEV', 37)):
        solda(qual('ENC', t, b, p), 'a', az=-100, el=48)
    for t, e in (("VCC", "+"), ("GND", "GND")):  # os dois que seguem para os botões
        solda(qual('HOLD', t, 'ENC', e), 'b', az=-100, el=48)
    assenta(['ky040'], 0, 'tampaF', ("O corpo entra no quadro da tampa, que impede o encoder de girar. Pinos para a parede da esquerda.", "The body fits into the frame in the lid, which stops it from turning. Pins towards the left wall."), 4, olha('ky040', az=-90, el=45, r=44), 0)
    cena(("Vire a tampa: a bucha roscada aparece por fora.", "Turn the lid over: the threaded bushing shows on the outside."), 3, olha('ky040', az=-90, el=42, r=60), [pose('tampaF', 'mundo', (0, 0, 20), t0=.1, t1=.85)])
    cena(("Arruela do encoder.", "The encoder’s washer."), 1.8, olha('arruela_encoder', az=-80, el=35, r=26), entra('arruela_encoder', 'tampaF', (0, 0, 34), .1, .8))
    cena(("Porca do encoder: aperte. O eixo fica inteiro, não corte.", "The encoder’s nut: tighten. Leave the shaft whole, do not cut it."), 2.6, olha('porca_encoder', az=-80, el=35, r=26), [['v', 'porca_encoder', 1, .02], pose('porca_encoder', 'tampaF', (0, 0, 34), t0=.02, t1=.02), pose('porca_encoder', 'tampaF', (0, 0, 5), t0=.05, t1=.35), pose('porca_encoder', 'tampaF', (0, 0, 0), (0, 0, -1080), .35, .9)])
    NA_TAMPA.extend(['ky040', 'arruela_encoder', 'porca_encoder'])


def passo_falante():
    abre('alto-falante', 5, dict(p=[18, 85, 24], f='bancaV', az=-90, el=48, r=46), volta_tampa(VIRADA))
    for e, tx in (('alto_falante', ("O alto-falante deita entre as cantoneiras, com a membrana para a grade.", "The speaker lies between the corner guides, cone to the grille.")), ('travessa_som', ("A travessa passa por trás dele, só encostando.", "The bar goes across its back, just touching."))):
        cena(tx, 2.8, olha(e, az=-90, el=42, r=38), entra(e, 'tampaF', (0, 0, -45), .1, .75), componente=e)
    for i in (1, 2):
        parafuso(f'travessa_{i}', (f"Parafuso M2 × 8, {i} de 2.", f"M2 × 8 screw, {i} of 2."), 'tampaF')
    NA_TAMPA.extend(['alto_falante', 'travessa_som', 'par_travessa_1', 'par_travessa_2'])


def passo_botoes():
    g = ['funcao_1', 'funcao_2', 'funcao_3']
    abre_tampa('botoes', 7, g, olha(*g, az=-90, el=48, r=36), -3)
    for a, b, c, d_ in (('SOM', "VCC", 'HOLD', "VCC"), ('SOM', "GND", 'HOLD', "GND"), ('MODO', "VCC", 'SOM', "VCC"), ('MODO', "GND", 'SOM', "GND")):
        ambos(qual(a, b, c, d_), az=-90, el=50, r=17)
    for a, b, c, d_ in (('HOLD', "OUT", 'DEV', 19), ('SOM', "OUT", 'DEV', 18), ('MODO', "OUT", 'DEV', 16)):
        solda(qual(a, b, c, d_), 'a', az=-90, el=50)
    for t, m in (("VDD", "VCC"), ("GND", "GND")):  # os dois que seguem para a tela
        solda(qual('TELA', t, 'MODO', m), 'b', az=-90, el=50)
    cena(("Afaste os módulos e traga a tampa, de cabeça para baixo.", "Move the modules aside and bring in the lid, upside down."), 2.6, dict(p=[64, 96, 24], f='bancaV', az=-90, el=46, r=58), [*[pose(e, 'bancaV', (0, 0, -52), t0=0, t1=.4) for e in g], [*CHEGA_TAMPA[0][:3], .3, .95]])
    for t, e in (("VCC", "+"), ("GND", "GND")):
        solda(qual('HOLD', t, 'ENC', e), 'a', az=-90, el=50)
    for i, n in enumerate(("HOLD", ("SOM", "SOUND"), ("MODO", "MODE")), 1):
        cena((f"Botão impresso {F.pt(n)} na janela, com a aba para dentro.", f"Printed {F.en(n)} button into its window, flange inwards."), 1.8, olha(f'funcao_{i}_capa', az=-80, el=44, r=26), entra(f'funcao_{i}_capa', 'tampaF', (0, 0, -34), .1, .75), componente=f'funcao_{i}_capa')
    cena(("Um módulo sobre cada botão.", "One module on each button."), 2.8, olha(*g, az=-90, el=44, r=42), [x for e in g for x in (pose(e, 'tampaF', (0, 0, -52)), pose(e, 'tampaF', t0=.1, t1=.8))])
    cena(("A bandeja segura os três de uma vez.", "The tray holds all three at once."), 2.6, olha('bandeja_funcoes', az=-90, el=44, r=44), entra('bandeja_funcoes', 'tampaF', (0, 0, -40), .1, .75), componente='bandeja_funcoes')
    for i in range(1, 5):
        parafuso(f'bandeja_{i}', (f"Parafuso M2 × 8, {i} de 4. Antes do aperto final, teste o clique de cada botão.", f"M2 × 8 screw, {i} of 4. Before the final tightening, test each button’s click."), 'tampaF')
    NA_TAMPA.extend([*g, *[f'funcao_{i}_capa' for i in (1, 2, 3)], 'bandeja_funcoes', *[f'par_bandeja_{i}' for i in range(1, 5)]])


def passo_tela():
    abre_tampa('tela', 7, ['oled'], olha('oled', az=-90, el=48, r=32))
    for t, b, p in (("SCK", 'DEV', 5), ("SDA", 'DEV', 3)):
        solda(qual('TELA', t, b, p), 'a', az=-90, el=48)
    assenta(['oled'], 0, 'tampaF', ("Tire a película e centre a área visível na janela.", "Peel the film and centre the visible area in the window."), 3.4, olha('oled', az=-90, el=45, r=44), 0,
            meio=lambda: [solda(qual('TELA', t, 'MODO', m), 'a', az=-90, el=48) for t, m in (("VDD", "VCC"), ("GND", "GND"))])
    cena(("A moldura cobre as bordas da placa.", "The frame covers the board’s edges."), 2.4, olha('moldura_oled', az=-90, el=45, r=42), entra('moldura_oled', 'tampaF', (0, 0, -40), .1, .75), componente='moldura_oled')
    for i in (1, 2):
        parafuso(f'moldura_{i}', (f"Parafuso M2 × 6, {i} de 2. Alterne o aperto: o vidro trinca se um lado entrar antes.", f"M2 × 6 screw, {i} of 2. Alternate: the glass cracks if one side goes down first."), 'tampaF')
    NA_TAMPA.extend(['oled', 'moldura_oled', 'par_moldura_1', 'par_moldura_2'])


def passo_bloco():
    b = BLOCO
    abre('bloco', 5, dict(p=[81, 41, 20], f='bancaV', az=-90, el=48, r=66), volta_tampa(VIRADA))
    cena(("O bloco desce nas quatro torres, com as chaves para dentro da abertura.", "The block goes onto its four towers, switches into the opening."), 3.6, dict(p=[81, 41, 18], f='bancaV', az=-90, el=42, r=62), [pose('blocoF', 'tampaF', (0, 0, -70)), *mostra(b, .02), *[pose(e, 'blocoF') for e in b], pose('blocoF', 'tampaF', t0=.1, t1=.8)])
    for i in range(1, 5):
        parafuso(f'bloco_{i}', (f"Parafuso M2 × 10, {i} de 4, pelo espaçador da placa preta.", f"M2 × 10 screw, {i} of 4, through the black plate’s spacer."), 'tampaF')
    diz('bloco', 1, dict(p=[70, 60, 16], f='bancaV', az=-90, el=55, r=58), d=5)
    NA_TAMPA.extend(f'par_bloco_{i}' for i in range(1, 5))


def bloco_na_tampa():
    b = BLOCO
    return [pose('blocoF', 'tampaF'), *mostra(b), *[pose(e, 'blocoF') for e in b]]


def passo_fios_tampa():
    abre('fios-tampa', 6, dict(p=[71, 90, 40], f='mundo', az=-100, el=32, r=100), [*volta_caixa(), *volta_tampa(ABERTA), *bloco_na_tampa()])
    for n in range(1, 8):
        solda(qual('PLACA', F.k(n), 'MUX', f'C{n - 1}'), 'b', az=-90, el=60)
    for t, b, p in ((F.TG, 'DEV', 9), (F.DIVISOR, 'MUX', "C9"), (F.BATERIA, 'CARGA', "BAT"), (F.MIDI_E, 'DEV', 28), (F.MIDI_V, 'JOY', "+5V"), (F.MIDI_S, 'JACK2', F.PONTA), (F.MIDI_A, 'JACK2', F.ANEL)):
        if t is F.MIDI_S:
            vira_jack('jack_midi', ("jack MIDI", "MIDI jack"))
        solda(qual('PLACA', t, b, p), 'b', az=-90, el=50)
    volta_jack('jack_midi', ("jack MIDI", "MIDI jack"))
    for a, t, p in (('ENC', "+", 1), ('ENC', "GND", 30), ('ENC', "CLK", 37), ('ENC', "DT", 33), ('ENC', "SW", 7), ('HOLD', "OUT", 19), ('SOM', "OUT", 18), ('MODO', "OUT", 16), ('TELA', "SDA", 3), ('TELA', "SCK", 5)):
        solda(qual(a, t, 'DEV', p), 'b', az=-95, el=46)
    i = qual('FAL', "plugue", 'DEV', 'SPK')
    usadas[i, 'a'] = usadas[i, 'b'] = 1
    cena(("Encaixe o plugue do alto-falante no conector “SPK”. Este não leva solda.", "Plug the speaker into the “SPK” connector. No solder here."), 3, dict(j=fios[i]['b'], az=-80, el=42, r=26), [['f', i, 1, 0, 0], ['f', i, 2, .1, .7], *entra('plugue_spk', 'caixaF', (0, 0, 24), .1, .7)], fio=i, ponta='b', plugue=True)
    diz('fios-tampa', 1, dict(p=[71, 90, 40], f='mundo', az=-100, el=30, r=100), d=6)
    na_caixa('plugue_spk')


def passo_medir():
    abre('medir', 5, dict(p=[71, 90, 40], f='mundo', az=-100, el=34, r=100), [*volta_caixa(), *volta_tampa(ABERTA), *bloco_na_tampa()])
    p1, p2, p6, p13, p36 = dj(1), dj(2), dj(6), dj(13), dj(36)
    mede = lambda i, a, b, extra=None: cena(tuple(f"{C.MEDICOES[i][0][k]}: {C.MEDICOES[i][1][k]}." for k in (0, 1)) if not extra else extra, 3.2, dict(j=a, az=-90, el=46, r=22), [['m', a, b, C.MEDICOES[i][1]]], medicao=i)  # noqa: E731
    mede(0, p2, p6); mede(1, p1, p6); mede(2, p2, p1)
    ctl = [('MUX', "VCC"), ('JOY', "+5V"), ('ENC', "+"), ('HOLD', "VCC"), ('SOM', "VCC"), ('MODO', "VCC"), ('TELA', "VDD"), ('PLACA', F.MIDI_V)]
    for peca, t in ctl:
        j = junta(*terminal(peca, t), F.onde(peca, t))
        n = CURTO[peca]
        mede(3, j, p1, (f"{F.pt(n).capitalize()}, {F.onde(peca, t)[0]}, com o pino 1: apita.", f"{F.en(n).capitalize()}, {F.onde(peca, t)[1]}, with pin 1: beeps."))
        cenas[-1]['cam'] = dict(j=j, az=-90, el=36, r=48)
        mede(4, j, p2, (f"{F.pt(n).capitalize()}, {F.onde(peca, t)[0]}, com o pino 2: não apita.", f"{F.en(n).capitalize()}, {F.onde(peca, t)[1]}, with pin 2: silent."))
        cenas[-1]['cam'] = dict(j=j, az=-90, el=36, r=48)
    for peca, t in (('USB', "GND"), ('CARGA', "GND"), ('PCM', "GND"), ('AMP', "VCC −"), ('MUX', "GND"), ('JOY', "GND"), ('ENC', "GND"), ('HOLD', "GND"), ('SOM', "GND"), ('MODO', "GND"), ('TELA', "GND"), ('PLACA', F.TG), ('JACK1', 'corpo'), ('JACK2', 'corpo')):
        nome = F.CORPO if t == 'corpo' else t
        j, n = junta(*terminal(peca, t), F.onde(peca, nome)), CURTO[peca]
        mede(5, j, p6, (f"GND: {F.pt(n)}, {F.onde(peca, nome)[0]}, com o pino 6: apita.", f"GND: {F.en(n)}, {F.onde(peca, nome)[1]}, with pin 6: beeps."))
        cenas[-1]['cam'] = dict(j=j, az=-90, el=38, r=48); cenas[-1]['d'] = 2.2
    g = junta(*terminal('USB', "GND"), ("GND", "GND"))
    for t in ("CC1", "CC2"):
        mede(6, junta(*terminal('USB', t), (t, t)), g)
    mede(7, p13, p2); mede(7, p36, p2)
    cena(("Um apito curto que para sozinho é capacitor carregando; curto é o apito que continua. Só siga se tudo passou.", "A brief beep that stops is a capacitor charging; a short keeps beeping. Continue only if everything passed."), 5, dict(p=[71, 90, 40], f='mundo', az=-100, el=34, r=100), aviso=True)


def passo_bateria():
    abre('bateria', 7, dict(p=[62, 21, 6], f='mundo', az=-90, el=48, r=40), [*volta_caixa(), *volta_tampa(ABERTA), *bloco_na_tampa(), ['v', 'saquinho', 0, .3]])
    vm, pt = junta('conector_m', (65.7, 22.6, 7.6), (0, 0, 1), ("+ do plugue", "plug +")), junta('conector_m', (65.7, 20, 7.6), (0, 0, 1), ("− do plugue", "plug −"))
    cena(("Polaridade do plugue da bateria: ponta vermelha no +, preta no −. Tem de dar entre 3,0 e 4,2 V, sem sinal de menos.", "Battery plug polarity: red probe on +, black on −. It must read between 3.0 and 4.2 V, with no minus sign."), 5.5, dict(j=vm, az=-90, el=45, r=24), [['m', vm, pt, ("3,7 V", "3.7 V")]], aviso=True)
    cena(("Vermelho com vermelho, preto com preto: conecte.", "Red to red, black to black: plug it in."), 3, dict(p=[59, 21, 6], f='mundo', az=-90, el=45, r=24), [pose('conector_m', 'caixaF', t0=.2, t1=.75)])
    o, g = junta(*terminal('CARGA', "OUT-5V"), ("OUT-5V", "OUT-5V")), junta(*terminal('CARGA', "GND³"), ("GND", "GND"))
    cena(("Saída do carregador: 5 V. Se der zero, aperte o botão do módulo.", "Charger output: 5 V. If it reads zero, press the module’s button."), 4, dict(j=o, az=-70, el=48, r=20), [['m', o, g, ("5,0 V", "5.0 V")]])
    cena(("Ligue a chave.", "Switch on."), 2.4, olha('chave', az=-150, el=28, r=36), [['n', 'ligado', 0, 1, .5, .6]])
    p1, p2, p6 = dj(1), dj(2), dj(6)
    cena(("Pino 2: 5 V.", "Pin 2: 5 V."), 2.8, dict(j=p2, az=-90, el=46, r=18), [['m', p2, p6, ("5,0 V", "5.0 V")]])
    cena(("Pino 1: 3,3 V. A tela deve acender.", "Pin 1: 3.3 V. The screen should light up."), 2.8, dict(j=p1, az=-90, el=46, r=18), [['m', p1, p6, ("3,3 V", "3.3 V")]])
    avisa('bateria', dict(p=[71, 60, 20], f='mundo', az=-100, el=38, r=80), 5)


def passo_fechar():
    abre('fechar', 8, dict(p=[71, 90, 40], f='mundo', az=-100, el=32, r=100), [*volta_caixa(), *volta_tampa(ABERTA), *bloco_na_tampa(), pose('conector_m', 'caixaF'), ['v', 'saquinho', 0, 0], ['n', 'ligado', 1, 0, 0, .5]])
    cena(("Acomode os dois feixes longe das torres e desça a tampa devagar. Nenhum fio pode esticar nem ficar na borda.", "Tuck both bundles clear of the towers and lower the lid slowly. No wire may pull tight or sit on the edge."), 5, dict(p=[71, 60, 25], f='mundo', az=-115, el=32, r=88), [pose('tampaF', 'mundo', t0=.1, t1=.9)])
    for i in range(1, 5):
        c = i == 4
        parafuso(f'canto_{i}', (f"Canto {i} de 4: M2 × {6 if c else 8}." + (" O curto vai aqui: um mais longo encosta na porta USB." if c else ""), f"Corner {i} of 4: M2 × {6 if c else 8}." + (" The short one goes here: a longer one touches the USB port." if c else "")), 'mundo', 3 if c else 1.8, r=32)
    NA_TAMPA.extend(f'par_canto_{i}' for i in range(1, 5))


def passo_capas():
    abre('capas', 5, dict(p=[71, 56, 28], f='mundo', az=-90, el=48, r=80), [*volta_caixa(), *volta_tampa(FECHADA), *bloco_na_tampa(), pose('conector_m', 'caixaF'), ['v', 'saquinho', 0, 0]])
    for n in (1, 3, 5, 7, 2, 4, 6):
        cena((f"Capa da tecla {n}: aperte na vertical, sobre a cruz.", f"Key {n} cap: press straight down onto the cross."), 1.6, olha(f'tecla_{n}', az=-80, el=42, r=34), entra(f'tecla_{n}', 'mundo', (0, 0, 40), .08, .78), componente=f'tecla_{n}')
    cena(("Knob: alinhe o lado reto do furo com o do eixo e empurre até o fim.", "Knob: line up the flat side of its hole with the shaft’s and push fully home."), 2.8, olha('knob_encoder', az=-70, el=38, r=36), entra('knob_encoder', 'mundo', (0, 0, 42), .1, .8), componente='knob_encoder')
    NA_TAMPA.extend([*CAPS, 'knob_encoder'])


def passo_tocar():
    k = dict(p=[71, 52, 28], f='mundo')
    abre('tocar', 7, dict(**k, az=-90, el=52, r=76), [*volta_caixa(), *volta_tampa(FECHADA), *bloco_na_tampa(), pose('conector_m', 'caixaF'), ['v', 'saquinho', 0, 0], ['n', 'ligado', 0, 1, .1, .2]])
    n = PASSOS['tocar']['l']
    for e, r in zip(('chave', 'knob_encoder', 'ky023_capa', 'tecla_3', 'funcao_1_capa', 'funcao_2_capa', 'funcao_3_capa', 'oled'), n):
        cena((F.pt(r), F.en(r)), 1.8, olha(e, az=-150 if e == 'chave' else -85, el=30 if e == 'chave' else 45, r=38), [['l', e, r], *([pose('tecla_3', 'tampaF', (0, 0, -1.2), t0=.3, t1=.45), pose('tecla_3', 'tampaF', t0=.7, t1=.85)] if e == 'tecla_3' else [])])
    diz('tocar', 1, dict(p=[10, 30, 8], f='mundo', az=-150, el=30, r=48), entra('cabo_carga', 'mundo', (-40, 0, 0), .15, .7), d=5)
    cena(("Pronto. Este é o seu OpenChord.", "Done. This is your OpenChord."), 6, dict(**k, az=-110, el=36, r=80), [['v', 'cabo_carga', 0, .02]])


ORDEM = {'pecas': passo_pecas, 'imprimir': passo_imprimir, 'firmware': passo_firmware, 'fios': passo_fios, 'chaves': passo_chaves, 'solda': passo_solda, 'resistores': passo_resistores,
         'paredes': passo_paredes, 'usb-carga': passo_usb, 'som': passo_som, 'multiplexador': passo_mux, 'joystick': passo_joystick, 'lipo': passo_lipo, 'devkit': passo_devkit, 'ligacoes': passo_ligacoes,
         'encoder': passo_encoder, 'alto-falante': passo_falante, 'botoes': passo_botoes, 'tela': passo_tela, 'bloco': passo_bloco, 'fios-tampa': passo_fios_tampa,
         'medir': passo_medir, 'bateria': passo_bateria, 'fechar': passo_fechar, 'capas': passo_capas, 'tocar': passo_tocar}
if list(ORDEM) != list(PASSOS):
    sys.exit(f'roteiro: os passos não são os do manual: {set(ORDEM) ^ set(PASSOS)}')
for _f in ORDEM.values():
    _f()


# Dentro da caixa a parede da frente e os vizinhos tapam a vista: a câmera sobe.
DENTRO_ENT = {ENT[p] for p in (*CAIXA_PECAS, 'DEV')} | {'conector_m'}
for _c in cenas:
    _k = _c['cam']
    if 'j' in _k and _c['passo'] in ('ligacoes', 'fios-tampa', 'medir', 'bateria') and juntas[_k['j']]['e'] in DENTRO_ENT:
        _k['el'] = max(_k['el'], 82 if juntas[_k['j']]['p'][1] < 17 else 68 if juntas[_k['j']]['p'][1] < 36 else 56)
    elif _c.get('parafuso', '').startswith(('joystick', 'mux', 'trava', 'devkit')):
        _k['el'] = 66 if FIX[_c['parafuso']]['y'] < 36 else 54
    elif (_c['passo'] == 'lipo' and _k.get('r', 0) < 60) or (_c['passo'] == 'bateria' and _k.get('p', [0, 99])[1] == 21):
        _k['el'] = 66


def texturas():
    """Canto e eixos do desenho de cada placa, para a cena vestir a malha com ele."""
    out = {}
    for peca, (ent, *_r) in ASSENTO.items():
        q = Q.PECAS[peca]
        w, h = q['w'], q['h']
        out[ent] = dict(q=[[round(x, 3) for x in no_desenho(peca, u, v)] for u, v in ((0, 0), (w, 0), (0, h))], z=E[ent]['pcb'][5], w=w, h=h, peca=peca)
    return out


# ---- visão geral: cada peça, onde ela fica com o conjunto separado e em que etapas aparece
def _so(ini, *mais):
    return [e for e in E if e.startswith(ini)] + list(mais)


_L = {n: [f"par_{k}" for k, f in FIX.items() if f['L'] == n] for n in (6, 8, 10)}
GERAL = [  # (grupo, [(id, nome, quantidade, peças do CAD)])
    (("Eletrônica", "Electronics"), [
        ('devkit', ("Waveshare ESP32-P4, a placa principal", "Waveshare ESP32-P4, the main board"), 1, ['devkit']),
        ('tela', ("Tela OLED 1,3″", "1.3″ OLED screen"), 1, ['oled']),
        ('joystick', ("Joystick KY-023", "KY-023 joystick"), 1, ['ky023', 'ky023_capa']),
        ('encoder', ("Encoder KY-040", "KY-040 encoder"), 1, ['ky040', 'porca_encoder']),
        ('hold', ("Botão HOLD", "HOLD button"), 1, ['funcao_1']),
        ('som', ("Botão SOM", "SOUND button"), 1, ['funcao_2']),
        ('modo', ("Botão MODO", "MODE button"), 1, ['funcao_3']),
        ('chaves', ("Chaves MX das teclas", "MX key switches"), 7, _so('mx_')),
        ('multiplexador', ("Multiplexador CD74HC4067", "CD74HC4067 multiplexer"), 1, ['mux']),
        ('conversor', ("Conversor de áudio PCM5102", "PCM5102 audio converter"), 1, ['pcm5102']),
        ('amplificador', ("Amplificador de fone TDA1308", "TDA1308 headphone amp"), 1, ['tda1308']),
        ('alto-falante', ("Alto-falante", "Speaker"), 1, ['alto_falante']),
        ('jack-fone', ("Jack do fone", "Headphone jack"), 1, ['jack_audio', 'jack_audio_porca']),
        ('jack-midi', ("Jack MIDI", "MIDI jack"), 1, ['jack_midi', 'jack_midi_porca']),
    ]),
    (("Energia", "Power"), [
        ('bateria', ("Bateria LiPo 4000 mAh", "4000 mAh LiPo battery"), 1, ['lipo']),
        ('carregador', ("Carregador MH-CD42", "MH-CD42 charger"), 1, ['mhcd42']),
        ('usb-c', ("Entrada USB-C HW-189", "HW-189 USB-C input"), 1, ['usbc_painel']),
        ('liga-desliga', ("Chave liga/desliga", "Power switch"), 1, ['chave']),
    ]),
    (("Resistores", "Resistors"), [
        ('r100k', ("Resistor 100 kΩ", "100 kΩ resistor"), 2, _so('r100k_')),
        ('r10', ("Resistor 10 Ω", "10 Ω resistor"), 1, _so('r10_')),
        ('r33', ("Resistor 33 Ω 3 W", "33 Ω 3 W resistor"), 1, _so('r33_')),
    ]),
    (("Peças impressas", "Printed parts"), [
        ('caixa', ("Caixa", "Case"), 1, ['casco']),
        ('tampa', ("Tampa", "Lid"), 1, ['tampa']),
        ('placa-chaves', ("Placa das chaves", "Switch plate"), 1, ['quadro']),
        ('capas-teclas', ("Capas das teclas", "Keycaps"), 7, _so('tecla_')),
        ('capas-botoes', ("Capas dos botões", "Button caps"), 3, ['funcao_1_capa', 'funcao_2_capa', 'funcao_3_capa']),
        ('knob', ("Knob do encoder", "Encoder knob"), 1, ['knob_encoder']),
        ('bandeja', ("Bandeja dos botões", "Button tray"), 1, ['bandeja_funcoes']),
        ('moldura', ("Moldura da tela", "Screen frame"), 1, ['moldura_oled']),
        ('travessa', ("Travessa do alto-falante", "Speaker bar"), 1, ['travessa_som']),
        ('travas', ("Travas das placas", "Board clips"), 3, ['trava_usb_carga', 'trava_pcm', 'trava_tda']),
        ('travas-bateria', ("Travas da bateria", "Battery clips"), 2, _so('trava_lipo_')),
    ]),
    (("Parafusos", "Screws"), [(f'm2x{n}', (f"Parafuso M2 × {n}", f"M2 × {n} screw"), len(l), l) for n, l in _L.items()]),
]
# Quanto cada peça sobe (mm) com o conjunto todo separado; o parafuso segue a peça que prende.
_SOBE = {'casco': -24, 'devkit': 34, 'trava_lipo': 26, 'trava': 18, 'r33': 66, 'r1': 66, 'quadro': 82, 'mx_': 96, 'alto_falante': 78, 'travessa_som': 62, 'bandeja': 66,
         'funcao_1_capa': 100, 'funcao_2_capa': 100, 'funcao_3_capa': 100, 'funcao': 84, 'moldura': 64, 'oled': 82, 'ky040': 92, 'ky023_capa': 150, 'ky023': 16, 'tampa': 124, 'porca_encoder': 138, 'knob': 156, 'tecla': 154}
_PRENDE = {'canto': 124, 'bloco': 58, 'devkit': 34, 'joystick': 16, 'trava_lipo': 26, 'trava': 18, 'mux': 0, 'bandeja': 66, 'moldura': 64, 'travessa': 62}


def sobe(e):
    if e.startswith('par_'):
        n = e[4:]
        return next(v for k, v in _PRENDE.items() if n.startswith(k)) - 13 * FIX[n]['s']
    return next((v for k, v in _SOBE.items() if e.startswith(k)), 0)


def _toca(c):
    """Peças do CAD de que a cena trata (não as que só estão no quadro)."""
    q = {c.get('componente')} | ({'par_' + c['parafuso']} if 'parafuso' in c and not c.get('provisorio') else set())
    q |= {juntas[o[1]]['e'] for o in c['ops'] if o[0] == 's'} | {o[1] for o in c['ops'] if o[0] == 'l' and isinstance(o[1], str)}
    novas = {o[1] for o in c['ops'] if o[0] == 'v' and o[2] and o[3] > 0} & set(E)
    q |= novas if len(novas) < 10 else set()  # um conjunto inteiro que volta à cena não conta
    if len(c['cam'].get('e', ())) == 1:
        q |= set(c['cam']['e'])
    if 'chave' in c:
        q.add(MX_DE[c['chave']])
    return q & set(E)


TAMBEM = {'bateria': ['bateria'], 'caixa': ['paredes', 'fechar'], 'tampa': ['encoder', 'bloco', 'fechar']}  # etapas em que a peça trabalha sem ser o foco de uma cena


def geral():
    toca = [_toca(c) for c in cenas]
    grupos = []
    for nome, itens in GERAL:
        l = []
        for i, n, qtd, es in itens:
            etapas = {}
            for k, q in enumerate(toca):
                if q & set(es):
                    etapas.setdefault(cenas[k]['passo'], (k, set()))[1].update(q & set(es))  # a primeira cena da etapa e as unidades que entram nela
            for p in TAMBEM.get(i, ()):
                etapas.setdefault(p, (next(k for k, c in enumerate(cenas) if c['passo'] == p), set(es)))
            etapas = dict(sorted(etapas.items(), key=lambda x: list(PASSOS).index(x[0])))
            l.append(dict(id=i, nome=n, qtd=qtd, e=es, etapas=[[p, k, sorted(q)] for p, (k, q) in etapas.items()], fios=[k for k, f in enumerate(fios) if {juntas[f['a']]['e'], juntas[f['b']]['e']} & set(es)]))
        grupos.append(dict(nome=nome, pecas=l))
    return dict(grupos=grupos, sobe={e: sobe(e) for e in E})


def montar():
    partes = [dict(nome=n, passos=[p['id'] for p in ps if p['id'] in PASSOS]) for n, ps in C.PARTES]
    return dict(cenas=cenas, juntas=juntas, fios=fios, elos=elos, quadros=QUADROS, prims=PRIMS, tex=texturas(), partes=partes, passos={k: v['t'] for k, v in PASSOS.items()}, num=NUM,
                postes=[list(q) for q in F.POSTES], fix=CAD['fix'], geral=geral())


if __name__ == '__main__':
    t = sum(c['d'] for c in cenas)
    s = sum(1 for c in cenas if any(o[0] == 's' for o in c['ops']))
    print(f"{len(cenas)} cenas, {s} pontos de solda, {t / 60:.1f} min")
