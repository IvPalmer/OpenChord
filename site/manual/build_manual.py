#!/usr/bin/env python3
"""Gera o manual de montagem estático (pt/en) a partir de conteudo.py, cenas.json e img/pontos.json.
uso: build_manual.py <pasta de saída>"""
import html
import json
import pathlib
import shutil
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import conteudo as C  # noqa: E402
import fios as F  # noqa: E402

saida = pathlib.Path(sys.argv[1])
pontos = json.loads((AQUI / 'img/pontos.json').read_text(encoding='utf-8'))
e = html.escape
if F.conferir():
    sys.exit('\n'.join(F.conferir()))
PASSOS = [p for _, ps in C.PARTES for p in ps]


def t(v, tag='span'):
    """Par (pt, en) vira dois trechos; o CSS mostra o do idioma escolhido."""
    if isinstance(v, str):
        return e(v)
    return f'<{tag} lang="pt-BR">{e(v[0])}</{tag}><{tag} lang="en">{e(v[1])}</{tag}>'


def svgt(v, **k):
    at = ' '.join(f'{a.rstrip("_").replace("_", "-")}="{b}"' for a, b in k.items())
    if isinstance(v, str):
        return f'<text {at}>{e(v)}</text>'
    return f'<text lang="pt-BR" {at}>{e(v[0])}</text><text lang="en" {at}>{e(v[1])}</text>'


def figura(cena, alt, rotulos=(), cotas=(), preguica=True):
    p = pontos[cena]
    w, h = p['tam']
    s = [f'<svg viewBox="0 0 {w} {h}" aria-hidden="true">']
    for a, b in p['guias']:
        s.append('<line class="guia" x1="{:.0f}" y1="{:.0f}" x2="{:.0f}" y2="{:.0f}"/>'.format(a[0] * w / 100, a[1] * h / 100, b[0] * w / 100, b[1] * h / 100))
    for (a, b), txt in zip(p['cotas'], cotas):
        x1, y1, x2, y2 = a[0] * w / 100, a[1] * h / 100, b[0] * w / 100, b[1] * h / 100
        s.append(f'<line class="cota" x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}"/>')
        horiz = abs(x2 - x1) > abs(y2 - y1)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        s.append(svgt((txt.replace('.', ','), txt), class_='cota-t', x=f'{mx if horiz else mx + (28 if mx > w / 2 else -28):.0f}',
                      y=f'{my + (58 if my > h / 2 else -24) if horiz else my + 14:.0f}', text_anchor='middle' if horiz else ('start' if mx > w / 2 else 'end')))
    s.append('</svg>')
    for i, (x, y) in enumerate(p['etiquetas'][:len(rotulos)]):
        s.append(f'<b class="ponto" style="left:{x}%;top:{y}%" aria-hidden="true">{i + 1}</b>')
    car = ' loading="lazy"' if preguica else ' fetchpriority="high"'
    return (f'<figure><div class="quadro"><img src="manual/{cena}.webp" width="{w}" height="{h}"{car} alt="{e(alt[1])}" data-pt="{e(alt[0])}" data-en="{e(alt[1])}">'
            + ''.join(s) + '</div></figure>')


# ---- esquemas -------------------------------------------------------------------------------------------------------
# contorno da placa perfurada (mm), a partir do canto da frente à esquerda
CONTORNO = [(17.98, 2.7), (17.98, 0), (25.98, 0), (25.98, 2.7), (71.78, 2.7), (71.78, 0), (79.78, 0), (79.78, 2.7), (95.66, 2.7), (95.66, 50.95), (85.08, 50.95),
            (85.08, 71.06), (51.48, 71.06), (51.48, 77.76), (43.48, 77.76), (43.48, 71.06), (31.48, 71.06), (31.48, 77.76), (23.48, 77.76), (23.48, 71.06), (0, 71.06), (0, 2.7)]


def molde():
    """Molde 1:1 da placa perfurada, visto do lado dos componentes."""
    cen = next(c for c in json.loads((AQUI / 'cenas.json').read_text(encoding='utf-8')) if c['id'] == 'placa')['cilindros']
    X, Y = 57, 60  # margem na folha A4
    P = lambda x, y: (X + x, Y + 77.76 - y)  # noqa: E731
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="monospace" font-size="3.6">',
         '<rect width="210" height="297" fill="#fff"/><g fill="none" stroke="#000" stroke-width=".2">',
         '<path d="M' + ' L'.join(f'{a:.2f} {b:.2f}' for a, b in (P(*q) for q in CONTORNO)) + ' Z"/>']
    for c in cen:
        x, y = P(c['x'] - 33.5, c['y'] - 2.7)
        d = 1.5 if c['d'] == 1.9 else c['d']
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{d / 2}"/><path d="M{x - 3:.2f} {y:.2f}h6M{x:.2f} {y - 3:.2f}v6" stroke-width=".1"/>')
    s.append('<path d="M55 165h100M55 162v6M155 162v6"/>' + ''.join(f'<path d="M{55 + i * 10} 163.5v3"/>' for i in range(1, 10)) + '</g>')
    if len(cen) != 18:
        sys.exit(f'molde: esperados 18 furos, achados {len(cen)}')
    for i, l in enumerate(['OpenChord: placa das teclas, escala 1:1, lado dos componentes', 'OpenChord: key board, 1:1 scale, component side']):
        s.append(f'<text x="20" y="{30 + i * 6}">{l}</text>')
    s.append('<text x="55" y="174">100 mm: se medir diferente, imprima de novo em 100 %</text><text x="55" y="179">100 mm: if it measures otherwise, reprint at 100 %</text>'
             '<text x="55" y="189">Furos / holes: 7 × 4,0 · 7 × 1,5 · 4 × 2,4 mm</text></svg>')
    return ''.join(s)


def extra(k):
    if k == 'molde':
        return f'<p><a class="acao" href="manual/molde-placa.svg" target="_blank" rel="noopener">{t(("Abrir o molde 1:1 (A4)", "Open the 1:1 template (A4)"))}</a></p>'
    if k == 'comandos':
        return '<pre><code>make toolchains\nmake esp\nmake flash PORT=/dev/cu.usbmodemXXXX</code></pre>'
    if k == 'impressao':
        li = ''.join(f'<tr><th>{t(n)}</th><td>{a}</td><td>{g}</td></tr>' for n, a, g in C.PLACAS)
        return f'<table><thead><tr><th>{t(("placa de impressão", "print plate"))}</th><th>{t(("tempo", "time"))}</th><th>PLA</th></tr></thead><tbody>{li}</tbody></table><p class="miudo">{t(("Tempos do fatiador para a Bambu Lab A1.", "Slicer estimates for a Bambu Lab A1."))}</p>'
    if k == 'mapa':
        return ''
    if k == 'medicoes':
        li = ''.join(f'<li><label><input type="checkbox" data-k="m{i}"><span>{t(a)}</span><em>{t(b)}</em></label></li>' for i, (a, b) in enumerate(C.MEDICOES))
        return f'<ul class="conf">{li}</ul><p class="miudo">{t(("Um apito curto que para sozinho é capacitor carregando; curto é o apito que continua.", "A brief beep that stops is a capacitor charging; a short keeps beeping."))}</p>'
    return ''


def passo(i, p):
    cotas = ('95.7 mm', '77.8 mm', '10.6 mm', '20.1 mm') if p['cena'] == 'placa' else ()
    leg = ''.join(f'<li><b>{j + 1}</b>{t(v)}</li>' for j, v in enumerate(p['l']))
    leg = f'<ol class="leg">{leg}</ol>' if leg else ''
    det = ''.join(f'<div>{figura(c, v)}<p class="miudo">{t(v)}</p></div>' for c, v in p.get('det', ()))
    det = f'<div class="det">{det}</div>' if det else ''
    av = ''.join(f'<p class="aviso">{t(v)}</p>' for v in p.get('a', ()))
    ex = p.get('extra')
    fora = ''.join(F.placa(CONTORNO) if g == 'verso' else F.grupo(g) for g in p.get('fios', ()))
    if ex == 'mapa':
        fora = f'<div class="mapa"><h4>{t(("O conector de 40 pinos", "The 40-pin header"))}</h4><p>{t(("Visto por cima, com o pino 1 no canto. O número no círculo é o pino; o selo ao lado é o fio.", "Seen from above, pin 1 in the corner. The number in the circle is the pin; the badge beside it is the wire."))}</p>{F.mapa()}</div>'
    fora = f'<div class="largo">{fora}</div>' if fora else ''
    img = f'<div class="img">{figura(p["cena"], p["t"], p["l"], cotas)}{leg}{det}</div>' if p['cena'] else ''
    return (f'<article id="{p["id"]}" class="passo{"" if img else " sem-img"}"><header><span class="num">{i}</span><h3>{t(p["t"])}</h3></header>{img}'
            f'<div class="txt">{"".join(t(x, "p") for x in p["x"])}{extra(ex)}{av}'
            f'<label class="feito"><input type="checkbox" data-k="{p["id"]}"><span>{t(("Passo feito", "Step done"))}</span></label></div>{fora}</article>')


corpo, indice, i = [], [], 0
for nome, ps in C.PARTES:
    li = ''
    sec = ''
    ini = i + 1
    for p in ps:
        i += 1
        sec += passo(i, p)
        li += f'<li value="{i}"><a href="#{p["id"]}">{t(p["t"])}</a></li>'
    corpo.append(f'<section><h2>{t(nome)}</h2>{sec}</section>')
    indice.append(f'<div><h3>{t(nome)}</h3><ol start="{ini}">{li}</ol></div>')
pecas = ''.join(f'<div><h3>{t(n)}</h3><ul>' + ''.join(f'<li><b>{q}</b>{t(v)}</li>' for q, v in ls) + '</ul></div>' for n, ls in C.PECAS)
seg = ''.join(f'<li><strong>{t((a, b))}</strong> {t((c, d))}</li>' for a, b, c, d in C.SEGURANCA)
ab = tuple(x.format(n=i) for x in C.ABERTURA)
expl = [("capas das teclas", "key caps"), "knob", ("tampa", "lid"), ("tela", "screen"), ("chaves", "switches"), "DEV-KIT", ("bateria", "battery"), ("caixa", "case")]

pagina = (AQUI / 'manual.html').read_text(encoding='utf-8')
for k, v in {
    '<!--TITULO-->': t(C.TITULO), '<!--ABERTURA-->': t(ab, 'p'), '<!--AVISO-->': t(C.AVISO, 'p'), '<!--CAPA-->': figura('capa', C.TITULO, preguica=False),
    '<!--INDICE-->': ''.join(indice), '<!--PECAS-->': pecas, '<!--SEGURANCA-->': seg, '<!--PASSOS-->': ''.join(corpo),
    '<!--EXPLODIDO-->': figura('explodido', ("O aparelho aberto em camadas", "The instrument opened into layers"), expl) + '<ol class="leg">' + ''.join(f'<li><b>{j + 1}</b>{t(v)}</li>' for j, v in enumerate(expl)) + '</ol>',
}.items():
    if pagina.count(k) != 1:
        sys.exit(f'marcador {k}: deve aparecer uma vez em manual.html')
    pagina = pagina.replace(k, v)
(saida / 'manual').mkdir(parents=True, exist_ok=True)
(saida / 'manual.html').write_text(pagina, encoding='utf-8')
(saida / 'manual/molde-placa.svg').write_text(molde(), encoding='utf-8')
for g in ('verso', *F.NUM):  # nenhum esquema pode ficar fora do manual
    if sum(g in p.get('fios', ()) for p in PASSOS) != 1:
        sys.exit(f'fios: o grupo {g} tem de aparecer em um passo, e só um')
usadas = {'capa', 'explodido'} | {p['cena'] for p in PASSOS if p['cena']} | {c for p in PASSOS for c, _ in p.get('det', ())}
for c in usadas:
    shutil.copyfile(AQUI / f'img/{c}.webp', saida / f'manual/{c}.webp')
for p in PASSOS:  # legenda e pontos têm de bater
    if p['cena'] and len(pontos[p['cena']]['etiquetas']) != len(p['l']):
        sys.exit(f'{p["id"]}: {len(p["l"])} nomes para {len(pontos[p["cena"]]["etiquetas"])} pontos')
print(f'manual: {i} passos, {len(usadas)} imagens, {F.TOTAL} fios')
