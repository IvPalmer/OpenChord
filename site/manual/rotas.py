#!/usr/bin/env python3
"""Posiciona as peças de cada diagrama, passa cada fio de pino a pino e desenha o SVG.

`python3 rotas.py [ids]` recalcula os caminhos e grava `rotas.json` (cerca de um minuto); o build só lê o arquivo e recusa um
que não corresponda mais às peças e ligações. Regra do traçado: dois fios nunca correm um por cima do outro; podem se cruzar
em ângulo reto.
"""
import hashlib
import heapq
import json
import pathlib
import sys

import fios as F
import pecas as Q

AQUI = pathlib.Path(__file__).resolve().parent
g = 12

# peça: (x, y do canto, rotação). CORTE: a DEV-KIT aparece só até esta altura nos diagramas de um passo.
CORTE = 300
DIAGRAMAS = {
    'tudo': dict(grupos=list(F.GRUPOS), pecas={
        'PLACA': (1500, 120, 0), 'MUX': (1860, 1560, 90), 'DEV': (1560, 2160, 0),
        'TELA': (120, 336, 0), 'JOY': (240, 1200, 180), 'USB': (180, 1860, 0), 'CARGA': (780, 1860, 180), 'BAT': (120, 2340, 0), 'CHAVE': (1080, 2640, 270),
        'ENC': (3480, 120, 0), 'HOLD': (3480, 516, 0), 'SOM': (3480, 792, 0), 'MODO': (3480, 1068, 0),
        'JACK2': (3360, 1440, 180), 'JACK1': (3960, 1440, 180), 'AMP': (3480, 1800, 180), 'PCM': (3360, 2328, 0), 'FAL': (3120, 2700, 0)}, nomes={'PLACA': 'cima', 'USB': 'cima', 'CARGA': 'cima', 'MUX': 'lado', 'AMP': 'lado'}),
    'energia': dict(grupos=['forca', 'usb'], pecas={'USB': (120, 108, 0), 'CARGA': (708, 108, 180), 'BAT': (60, 576, 0), 'CHAVE': (1320, 108, 0), 'DEV': (1140, 720, 0)}, nomes={'CARGA': 'cima', 'CHAVE': 'cima', 'USB': 'cima'}),
    'midi': dict(grupos=['midi'], pecas={'JACK2': (480, 72, 0), 'DEV': (60, 396, 0)}),
    'som': dict(grupos=['som'], pecas={'PCM': (120, 552, 0), 'AMP': (264, 84, 180), 'JACK1': (828, 84, 0), 'DEV': (60, 1008, 0)}, nomes={'AMP': 'cima', 'JACK1': 'baixo'}),
    'mux': dict(grupos=['mux'], pecas={'MUX': (300, 72, 90), 'DEV': (60, 576, 0)}, nomes={'MUX': 'cima'}),
    'joystick': dict(grupos=['joystick'], pecas={'JOY': (120, 72, 180), 'MUX': (876, 72, 90), 'DEV': (180, 696, 0)}, nomes={'MUX': 'cima', 'JOY': 'baixo'}),
    'placa': dict(grupos=['placa'], pecas={'PLACA': (60, 72, 0), 'MUX': (420, 1500, 90), 'DEV': (120, 2016, 0), 'CARGA': (1620, 240, 0), 'JACK1': (1680, 720, 0), 'JACK2': (1680, 1128, 0)}, nomes={'PLACA': 'cima', 'MUX': 'lado'}),
    'encoder': dict(grupos=['encoder'], pecas={'ENC': (1620, 480, 0), 'PLACA': (60, 72, 0), 'DEV': (120, 1392, 0)}, nomes={'PLACA': 'cima'}),
    'botoes': dict(grupos=['botoes'], pecas={'PLACA': (60, 72, 0), 'HOLD': (1680, 108, 0), 'SOM': (1680, 432, 0), 'MODO': (1680, 756, 0), 'DEV': (120, 1392, 0)}, nomes={'PLACA': 'cima', 'HOLD': 'cima'}),
    'tela': dict(grupos=['tela'], pecas={'TELA': (1584, 216, 0), 'PLACA': (60, 72, 0), 'DEV': (120, 1392, 0), 'FAL': (1620, 900, 0)}, nomes={'PLACA': 'cima'}),
}
SAI = {'L': (-1, 0), 'R': (1, 0), 'U': (0, -1), 'D': (0, 1)}


def giro(p, w, h, r):
    x, y = p
    return {0: (x, y), 90: (h - y, x), 180: (w - x, h - y), 270: (y, w - x)}[r]


def vira(d, r):
    for _ in range(r // 90):
        d = (-d[1], d[0])
    return d


def caixa(pid, pos):
    """Retângulo da peça, com o que sai dela (pinos, conectores)."""
    q, (x, y, r) = Q.PECAS[pid], pos
    w, h = q['w'], q['h']
    x0, y0, x1, y1 = {'DEV': (-12, 0, 48, 24), 'JACK1': (-60, 0, 0, 0), 'JACK2': (-60, 0, 0, 0), 'USB': (-12, 0, 0, 0), 'CARGA': (0, -24, 0, 0), 'CHAVE': (-24, 0, 96, 0),
                      'PCM': (0, 0, 0, 24)}.get(pid, (0, 0, 0, 0))
    if pid in ('JOY', 'ENC'):
        x0 = -96
    if pid in ('HOLD', 'SOM', 'MODO'):
        x0 = -84
    a, b = giro((x0, y0), w, h, r), giro((w + x1, h + y1), w, h, r)
    return x + min(a[0], b[0]), y + min(a[1], b[1]), x + max(a[0], b[0]), y + max(a[1], b[1])


def nomes_de(did):
    """Onde fica o nome de cada peça: {peça: (x do meio, y da base, tamanho, peça)}."""
    out, t = {}, 46 if did == 'tudo' else 34
    for pid, pos in DIAGRAMAS[did]['pecas'].items():
        x0, y0, x1, y1 = caixa(pid, pos)
        if pid == 'DEV' and did != 'tudo':
            y1 = y0 + CORTE
        lado = DIAGRAMAS[did].get('nomes', {}).get(pid, 'baixo')
        if lado == 'lado':
            out[pid] = (x0 - len(F.pt(F.NOMES[pid])) * t * .29 - 24, (y0 + y1) / 2 + t / 3, t, pid)
            continue
        out[pid] = ((x0 + x1) / 2, y1 + t + 4, t, pid) if lado == 'baixo' else ((x0 + x1) / 2, y0 - 14, t, pid)
    return out


def montar(did):
    """Pontas de cada fio: [(grupo, fio, ponta a, ponta b)], cada ponta = (pino, pontos da saída, direção)."""
    D = DIAGRAMAS[did]
    uso, out = {}, []

    def ponta(pid, p):
        q, (X, Y, r) = Q.PECAS[pid], D['pecas'][pid]
        nome = F.pt(p)
        n = uso[(pid, nome)] = uso.get((pid, nome), -1) + 1
        if pid == 'PLACA':
            ps = Q.pinos_placa()[nome]
            x, y = ps[n % len(ps)]
            return (X + x, Y + y), [(X + x, Y + y)], None
        x, y, lado = q['pinos'][p if p in q['pinos'] else nome]
        dx, dy = vira(SAI[lado], r)
        px, py = giro((x, y), q['w'], q['h'], r)
        px, py = X + px, Y + py
        x0, y0, x1, y1 = caixa(pid, D['pecas'][pid])
        desl = n * g
        if pid == 'DEV' and isinstance(p, int) and p % 2:  # a fila de dentro passa entre os pinos da de fora
            desl = g
        ax, ay = px + (desl if dy else 0), py + (desl if dx else 0)
        fx = {-1: x0 - g, 1: x1 + g, 0: ax}[dx]
        fy = {-1: y0 - g, 1: y1 + g, 0: ay}[dy]
        pts = [(px, py)]
        if desl:
            pts.append((ax + dx * g, ay + dy * g))
        return (px, py), pts + [(fx, fy)], (dx, dy)
    for gid in D['grupos']:
        for f in F.GRUPOS[gid]:
            out.append((gid, f, None, None) if f[0] == f[2] else (gid, f, ponta(f[0], f[1]), ponta(f[2], f[3])))
    return out


def rotear(did):
    D = DIAGRAMAS[did]
    cx = {p: caixa(p, pos) for p, pos in D['pecas'].items()}
    if did != 'tudo' and 'DEV' in cx:
        a = cx['DEV']; cx['DEV'] = (a[0], a[1], a[2], a[1] + CORTE)
    W, H = (max(c[2] for c in cx.values()) + 180) // g + 1, (max(c[3] for c in cx.values()) + 120) // g + 1
    parede, custo = set(), {}
    for p, (x0, y0, x1, y1) in cx.items():
        for i in range(x0 // g, x1 // g + 1):
            for j in range(y0 // g, y1 // g + 1):
                if p == 'PLACA':
                    custo[i, j] = 2.5 if did == 'tudo' else .5
                else:
                    parede.add((i, j))
        if p != 'PLACA':
            for i in range(x0 // g - 2, x1 // g + 3):
                for j in range(y0 // g - 2, y1 // g + 3):
                    custo[i, j] = max(custo.get((i, j), 0), 1)
    for x, y, t, a in nomes_de(did).values():  # fio nenhum por cima do nome, se houver outro caminho
        lg = max(len(F.pt(F.NOMES[p])) for p in [a]) * t * .3 + 8
        for i in range(int(x - lg) // g, int(x + lg) // g + 2):
            for j in range(int(y - t) // g, int(y + 8) // g + 2):
                custo[i, j] = max(custo.get((i, j), 0), 25)
    if 'PLACA' in cx:
        X, Y, _ = D['pecas']['PLACA']
        pts = [q for par in F.CHAVES for q in par] + [q for r in F.R10K for q in r] + [(x, 10.9) for x in (40.5, 50.7, 60.8, 71.0, 73.5, 83.7)] + [(37.9, 69.3), (58.3, 69.3)]
        for q in pts:
            i, j = (X + Q.G(q)[0]) // g, (Y + Q.G(q)[1]) // g
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    custo[i + a, j + b] = 12
        for *_, tr, _ in F.INTERNAS:  # não correr em cima das ligações da própria placa
            for l in tr:
                for q, s in zip(l, l[1:]):
                    (a, b), (c, d) = Q.G(q), Q.G(s)
                    n = max(abs(c - a), abs(d - b)) // g or 1
                    for t in range(n + 1):
                        k = round((X + a + (c - a) * t / n) / g), round((Y + b + (d - b) * t / n) / g)
                        custo[k] = max(custo.get(k, 0), 4)
    pontas = montar(did)
    hor, ver, cheio = {}, {}, {}

    def ocupa(i, pts, sinal):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            n = max(abs(c - a), abs(d - b)) // g or 1
            for t in range(n + 1):
                k = round((a + (c - a) * t / n) / g), round((b + (d - b) * t / n) / g)
                for m in ([hor] if b == d else [ver] if a == c else [hor, ver]):
                    m.setdefault(k, set()).add(i) if sinal else m.get(k, set()).discard(i)
        for q in pts:
            k = q[0] // g, q[1] // g
            cheio.setdefault(k, set()).add(i) if sinal else cheio.get(k, set()).discard(i)
    for i, (_, _, a, b) in enumerate(pontas):
        if a:
            ocupa(-i - 1, a[1], 1); ocupa(-i - 1, b[1], 1)

    def caminho(i):
        _, _, (_, pa, da), (_, pb, db) = pontas[i]
        ini, fim = (pa[-1][0] // g, pa[-1][1] // g), (pb[-1][0] // g, pb[-1][1] // g)
        db2 = (-db[0], -db[1]) if db else None
        meu = {i, -i - 1}
        fila = [(0, 0, ini, da, None)]
        melhor, veio = {(ini, da): 0}, {}
        c0 = 0
        while fila:
            _, _, p, d, _ = heapq.heappop(fila)
            v = melhor[p, d]
            if p == fim:
                if db2 and d != db2:
                    v2 = v + 8
                cel, est = [p], (p, d)
                while est in veio:
                    est = veio[est]; cel.append(est[0])
                cel.reverse()
                pts = [cel[0]]
                for a, b, c in zip(cel, cel[1:], cel[2:]):
                    if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
                        pts.append(b)
                pts.append(cel[-1])
                return v, pa[:-1] + [(x * g, y * g) for x, y in pts] + pb[:-1][::-1]
            for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if d and nd == (-d[0], -d[1]):
                    continue
                n = p[0] + nd[0], p[1] + nd[1]
                if not (1 <= n[0] < W and 1 <= n[1] < H) or (n in parede and n != fim):
                    continue
                mesmo, outro = (hor, ver) if nd[0] else (ver, hor)
                if mesmo.get(n, set()) - meu or cheio.get(n, set()) - meu or (mesmo.get(p, set()) - meu and p != ini):
                    continue
                c = 1 + custo.get(n, 0)
                if d and nd != d:
                    if (hor.get(p, set()) | ver.get(p, set())) - meu:
                        continue  # não dobra em cima de outro fio
                    c += 7
                if outro.get(n, set()) - meu:
                    if n == fim:
                        continue
                    c += 6
                for s in ((nd[1], nd[0]), (-nd[1], -nd[0])):
                    if mesmo.get((n[0] + s[0], n[1] + s[1]), set()) - meu:
                        c += 1.2
                    if mesmo.get((n[0] + 2 * s[0], n[1] + 2 * s[1]), set()) - meu:
                        c += .25
                if n == fim and db2 and nd != db2:
                    c += 7
                w = v + c
                if w < melhor.get((n, nd), 1e9):
                    melhor[n, nd] = w; veio[n, nd] = (p, d)
                    c0 += 1
                    heapq.heappush(fila, (w + abs(n[0] - fim[0]) + abs(n[1] - fim[1]), c0, n, nd, None))
        return 1e6, None
    feitos = {}
    ordem = sorted((i for i, p in enumerate(pontas) if p[2]), key=lambda i: abs(pontas[i][2][0][0] - pontas[i][3][0][0]) + abs(pontas[i][2][0][1] - pontas[i][3][0][1]))
    for volta in range(4):
        total = 0
        for i in ordem:
            if i in feitos:
                ocupa(i, feitos.pop(i), 0)
            v, pts = caminho(i)
            total += v
            if pts:
                feitos[i] = pts; ocupa(i, pts, 1)
        falta = [pontas[i][1][:4] for i in ordem if i not in feitos]
        print(f'{did}: volta {volta + 1}, custo {total:.0f}, {len(falta)} sem caminho', falta[:4], flush=True)
        ordem.sort(key=lambda i: i in feitos)
    if falta:
        sys.exit(f'{did}: fio sem caminho: {falta}')
    return [feitos.get(i) for i in range(len(pontas))]


def marca():
    """Muda quando muda qualquer coisa de que os caminhos dependem."""
    d = [[{k: {str(p): v for p, v in (q['pinos'] or Q.pinos_placa()).items()}, 'w': q['w'], 'h': q['h']} for k, q in Q.PECAS.items()],
         F.GRUPOS, DIAGRAMAS]
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def ler():
    r = json.loads((AQUI / 'rotas.json').read_text(encoding='utf-8'))
    if r['marca'] != marca():
        sys.exit('rotas.json não corresponde às peças e ligações: rode python3 site/manual/rotas.py')
    return r['rotas']


# ------------------------------------------------------------------------------------------------------------ desenho
def curva(pts, r=16):
    """Linha quebrada com os cantos arredondados."""
    pts = [p for i, p in enumerate(pts) if i == 0 or tuple(p) != tuple(pts[i - 1])]
    d = f'M{pts[0][0]:g} {pts[0][1]:g}'
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lc = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5, ((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) ** .5
        ra, rc = min(r, la / 2), min(r, lc / 2)
        d += f'L{b[0] + (a[0] - b[0]) * ra / la:.1f} {b[1] + (a[1] - b[1]) * ra / la:.1f}Q{b[0]:g} {b[1]:g} {b[0] + (c[0] - b[0]) * rc / lc:.1f} {b[1] + (c[1] - b[1]) * rc / lc:.1f}'
    return d + f'L{pts[-1][0]:g} {pts[-1][1]:g}'


def cabo(d, cor, pontas, larg=7):
    c = F.CORES[cor][0]
    borda = '#0c0b0b' if cor == 'br' else '#0006'
    return (f'<path class="h" d="{d}"/><path d="{d}" stroke="{borda}" stroke-width="{larg + 2}"/><path d="{d}" stroke="{c}" stroke-width="{larg}"/>'
            + ''.join(f'<circle cx="{x:g}" cy="{y:g}" r="8.5" fill="{c}" stroke="{borda}" stroke-width="2"/>' for x, y in pontas) + f'<path class="t" d="{d}"/>')


def disco(x, y, rx, ry):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#d98a2b" stroke="#8a4f12" stroke-width="2"/>' + Q.T('104', x, y, 13, f='#3a2208', rot=-90 if ry > rx else 0)


def r5k1(x, y, vert):
    s = ''.join(Q.rc(-34 + 13 * (i + 1) - 3, -11, 7, 22, c) for i, c in enumerate(('#2f8a4c', '#80502b', '#c4301f', '#c9a43a')))
    return f'<g transform="translate({x} {y}) rotate({90 if vert else 0})">{Q.rc(-34, -11, 68, 22, "#d9bf8d", 9)}{s}</g>'


# pontes e componentes soldados entre dois pinos da mesma peça, nas coordenadas dela
LOCAIS = {
    ('USB', 'DN1'): ('M204 144C214 132 230 120 240 108', ''), ('USB', 'DP1'): ('M204 108C214 120 230 132 240 144', ''),
    ('USB', 'CC1'): ('M204 72L190 88H122V200H190L204 216', r5k1(122, 144, 1)), ('USB', 'CC2'): ('M240 180L252 198H346V262H252L240 216', r5k1(292, 198, 0)),
    ('MUX', 'EN'): ('M240 348C280 356 280 412 240 420', ''), ('MUX', 'VCC'): ('M240 384L224 397H140M240 420L224 409H140', disco(140, 403, 26, 20)),
    ('JOY', 'VRx'): ('M-84 120L-24 130V182L-84 192', disco(-24, 156, 12, 22)), ('JOY', 'VRy'): ('M-84 120L-58 134V214L-84 228', disco(-58, 174, 12, 22)),
    ('PCM', 'SCK'): ('M24 24L40 42H104V186H40L24 168', ''),
}


def desenhar(did, rotas):
    """(svg, [dados de cada fio para a página]). Cada fio é um grupo clicável; as peças vêm por baixo."""
    D = DIAGRAMAS[did]
    inteira = did == 'tudo'
    fundo, frente, nomes, dados = '', '', '', []
    lim = []
    for pid, (x, y, r) in D['pecas'].items():
        q = Q.PECAS[pid]
        w, h = q['w'], q['h']
        corte = pid == 'DEV' and not inteira
        tr = {0: f'translate({x} {y})', 90: f'translate({x + h} {y}) rotate(90)', 180: f'translate({x + w} {y + h}) rotate(180)', 270: f'translate({x} {y + w}) rotate(270)'}[r]
        fundo += f'<g class="peca" data-p="{pid}" transform="{tr}"{" clip-path=" + chr(34) + "url(#corte)" + chr(34) if corte else ""}>{q["art"](r)}</g>'
        c = caixa(pid, (x, y, r))
        c = (c[0], c[1], c[2], c[1] + CORTE) if corte else c
        lim.append(c)
        n = F.NOMES[pid]
        cx, cy, tn, _ = nomes_de(did)[pid]
        for l, t in zip(('pt-BR', 'en'), (F.pt(n), F.en(n))):
            nomes += f'<text class="nome" data-p="{pid}" lang="{l}" x="{cx:g}" y="{cy:g}" font-size="{tn}">{Q.e(t)}</text>'
        lim.append((cx - len(F.pt(n)) * tn * .3, cy - tn, cx + len(F.pt(n)) * tn * .3, cy + 10))
    for i, ((gid, f, a, b), pts) in enumerate(zip(montar(did), rotas)):
        if pts:
            frente += f'<g class="f" data-i="{i}">' + cabo(curva(pts), f[4], (a[0], b[0])) + '</g>'
            pa, pb = a[0], b[0]
            lim.append((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)))
        else:
            q, (x, y, r) = Q.PECAS[f[0]], D['pecas'][f[0]]
            w, h = q['w'], q['h']
            d, corpo = LOCAIS[f[0], f[1]]
            tr = {0: f'translate({x} {y})', 90: f'translate({x + h} {y}) rotate(90)', 180: f'translate({x + w} {y + h}) rotate(180)', 270: f'translate({x} {y + w}) rotate(270)'}[r]
            lp = [q['pinos'][p][:2] for p in (f[1], f[3])]
            frente += f'<g class="f" data-i="{i}" transform="{tr}">' + cabo(d, f[4], lp, 4 if f[7] else 7).replace('<path class="t"', corpo + '<path class="t"') + '</g>'
            pa, pb = ([x + giro(p, w, h, r)[0], y + giro(p, w, h, r)[1]] for p in lp)
        dados.append(dict(k=f'{gid}-{F.GRUPOS[gid].index(f)}', a=[*map(round, pa)], b=[*map(round, pb)], pecas=[f[0], f[2]],
                          pt=[F.pt(F.NOMES[f[0]]), F.onde(f[0], f[1])[0], F.pt(F.NOMES[f[2]]), F.onde(f[2], f[3])[0], F.descrever(f)[0]],
                          en=[F.en(F.NOMES[f[0]]), F.onde(f[0], f[1])[1], F.en(F.NOMES[f[2]]), F.onde(f[2], f[3])[1], F.descrever(f)[1]], cor=F.CORES[f[4]][0]))
    m = 40
    x0, y0, x1, y1 = min(c[0] for c in lim) - m, min(c[1] for c in lim) - m, max(c[2] for c in lim) + m, max(c[3] for c in lim) + m
    return (f'<g class="base">{fundo}{nomes}</g>{frente}', (round(x0), round(y0), round(x1 - x0), round(y1 - y0)), dados)


def verso():
    """As ligações feitas no verso da placa das teclas, uma a uma: mesmo formato de `desenhar`."""
    frente, dados = '', []
    for i, (_, nome, cor, tr, texto) in enumerate(F.INTERNAS):
        ls = [[Q.G(q) for q in l] for l in tr]
        a, b = ls[0][0], ls[0][-1]
        frente += f'<g class="f" data-i="{i}">' + cabo(''.join(curva(l, 6) for l in ls), cor, sorted({p for l in ls for p in (l[0], l[-1])}) if len(ls) > 1 else (a, b)) + '</g>'
        dados.append(dict(k=f'verso-{i}', a=a, b=b, pecas=['PLACA', 'PLACA'], cor=F.CORES[cor][0],
                          pt=['', '', '', '', texto[0]], en=['', '', '', '', texto[1]]))
    nomes = ''.join(f'<text class="nome" lang="{l}" x="678" y="1142" font-size="30">{t}</text>' for l, t in (('pt-BR', 'borda da frente do aparelho'), ('en', 'front edge of the instrument')))
    return f'<g class="base"><g class="peca" data-p="PLACA">{Q.placa(0, False)}</g>{nomes}</g>{frente}', (-30, -30, 1416, 1200), dados


if __name__ == '__main__':
    so = sys.argv[1:] or list(DIAGRAMAS)
    arq = AQUI / 'rotas.json'
    ant = json.loads(arq.read_text(encoding='utf-8'))['rotas'] if arq.exists() else {}
    ant.update({d: rotear(d) for d in so})
    arq.write_text(json.dumps({'marca': marca(), 'rotas': {d: ant[d] for d in DIAGRAMAS if d in ant}}, separators=(',', ':')) + '\n', encoding='utf-8')
