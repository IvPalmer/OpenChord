#!/usr/bin/env python3
"""Gera o manual de montagem estático (pt/en) a partir de conteudo.py, cenas.json e img/pontos.json.
uso: build_manual.py <pasta de saída>"""
import html
import json
import re
import pathlib
import shutil
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import conteudo as C  # noqa: E402
import fios as F  # noqa: E402
import pecas as Q  # noqa: E402
import rotas as R  # noqa: E402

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
from contorno import CONTORNO  # noqa: E402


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
    if k == 'medicoes':
        li = ''.join(f'<li><label><input type="checkbox" data-k="m{i}"><span>{t(a)}</span><em>{t(b)}</em></label></li>' for i, (a, b) in enumerate(C.MEDICOES))
        return f'<ul class="conf">{li}</ul><p class="miudo">{t(("Um apito curto que para sozinho é capacitor carregando; curto é o apito que continua.", "A brief beep that stops is a capacitor charging; a short keeps beeping."))}</p>'
    return ''


ROTAS = R.ler()
CORTE = f'<clipPath id="corte"><rect x="-60" y="-20" width="1400" height="{R.CORTE + 20}"/></clipPath>'
TITULOS = {'verso': ("As ligações desta placa", "This board’s own links"), 'tudo': ("O diagrama completo", "The complete diagram")}


def diagrama(d):
    """Um desenho com as peças e os fios, o botão que passa fio por fio e as duas lupas com o ponto de cada solda."""
    corpo, v, dados = R.verso() if d == 'verso' else R.desenhar(d, ROTAS[d])
    n = len(dados)
    # os nomes ficam fora do <g> que as lupas repetem: num <use> o navegador não aplica a troca de idioma e sairiam os dois
    nomes = ''.join(re.findall(r'<text class="nome".*?</text>', corpo))
    corpo = re.sub(r'<text class="nome".*?</text>', '', corpo)
    dados = json.dumps(dados, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    zoom = f'<button type="button" data-z="-1" aria-label="Zoom out">−</button><button type="button" data-z="1" aria-label="Zoom in">+</button>'
    sai = f'<a class="acao" href="manual/fiacao-pt.svg" target="_blank" rel="noopener" lang="pt-BR">Abrir sozinho, para imprimir</a><a class="acao" href="manual/fiacao-en.svg" target="_blank" rel="noopener" lang="en">Open on its own, to print</a>' if d == 'tudo' else ''
    lupa = lambda q: f'<div class="lupa" data-q="{q}"><svg viewBox="0 0 10 10" aria-hidden="true"><use href="#g-{d}"/><circle r="17"/></svg><p><strong></strong><span></span></p></div>'  # noqa: E731
    h = f'<h4>{t(TITULOS[d])}</h4>' if d in TITULOS else ''
    return (f'<div class="dia" id="dia-{d}" data-w="{v[2]}">{h}<div class="barra"><button type="button" data-p="-1" aria-label="Previous wire">←</button>'
            f'<p class="conta" aria-live="polite"><b>{n}</b> {t(("ligações. Use as setas para ver uma de cada vez, ou toque em um fio.", "connections. Use the arrows to see one at a time, or tap a wire."))}</p>'
            f'<button type="button" data-p="1" aria-label="Next wire">→</button></div>'
            f'<div class="ficha" hidden><p class="qual"><i></i><span></span></p>{lupa("a")}{lupa("b")}<div class="fim"><label class="feito"><input type="checkbox"><span>{t(("Soldado", "Soldered"))}</span></label>'
            f'<button type="button" class="todos">{t(("Ver todos os fios", "Show all wires"))}</button></div></div>'
            f'<div class="rola"><svg viewBox="{v[0]} {v[1]} {v[2]} {v[3]}" role="img" aria-label="Wiring diagram"><g id="g-{d}">{corpo}</g>{nomes}</svg></div>'
            f'<div class="pe"><span class="zoom">{zoom}</span>{sai}</div><script type="application/json">{dados}</script></div>')


def solto(l):
    """O diagrama completo em um arquivo só, para abrir em tela cheia ou imprimir."""
    corpo, v, _ = R.desenhar('tudo', ROTAS['tudo'])
    css = ('svg{--ground:#ece3d3}text{font-family:"Overpass Mono",ui-monospace,Menlo,monospace}.nome{font-family:Sora,system-ui,sans-serif;font-weight:700;text-anchor:middle;fill:#0c0b0b}'
           '.f path{fill:none;stroke-linejoin:round}.f .h{stroke:#ece3d3;stroke-width:14}.f .t{stroke:none}' + ('[lang=en]' if l == 'pt' else '[lang=pt-BR]') + '{display:none}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{v[0]} {v[1]} {v[2]} {v[3]}"><style>{css}</style><defs>{Q.DEFS}</defs>'
            f'<rect x="{v[0]}" y="{v[1]}" width="{v[2]}" height="{v[3]}" fill="#ece3d3"/>{corpo}</svg>')


def passo(i, p):
    cotas = ('95.7 mm', '77.8 mm', '10.6 mm', '20.1 mm') if p['cena'] == 'placa' else ()
    leg = ''.join(f'<li><b>{j + 1}</b>{t(v)}</li>' for j, v in enumerate(p['l']))
    leg = f'<ol class="leg">{leg}</ol>' if leg else ''
    det = ''.join(f'<div>{figura(c, v)}<p class="miudo">{t(v)}</p></div>' for c, v in p.get('det', ()))
    det = f'<div class="det">{det}</div>' if det else ''
    av = ''.join(f'<p class="aviso">{t(v)}</p>' for v in p.get('a', ()))
    ex = p.get('extra')
    fora = ''.join(diagrama(d) for d in p.get('dia', ()))
    fora = f'<div class="largo">{fora}</div>' if fora else ''
    img = f'<div class="img">{figura(p["cena"], p["t"], p["l"], cotas)}{leg}{det}</div>' if p['cena'] else ''
    return (f'<article id="{p["id"]}" class="passo{"" if img else " sem-img"}"><header><span class="num">{i}</span><h3>{t(p["t"])}</h3></header>{img}'
            f'<div class="txt">{"".join(t(x, "p") for x in p["x"])}{extra(ex)}{av}'
            f'<p><a class="acao" href="passo-a-passo.html#{p["id"]}">{t(("Ver este passo animado", "Watch this step animated"))}</a></p>'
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
usados = [d for p in PASSOS for d in p.get('dia', ())]
if sorted(usados) != sorted([*R.DIAGRAMAS, 'verso']):
    sys.exit(f'diagramas: cada um tem de aparecer em um passo, e só um: {usados}')
for k, v in {
    '<!--DEFS-->': Q.DEFS + CORTE, '<!--TITULO-->': t(C.TITULO), '<!--ABERTURA-->': t(ab, 'p'), '<!--AVISO-->': t(C.AVISO, 'p'), '<!--CAPA-->': figura('capa', C.TITULO, preguica=False),
    '<!--INDICE-->': ''.join(indice), '<!--PECAS-->': pecas, '<!--SEGURANCA-->': seg, '<!--PASSOS-->': ''.join(corpo),
    '<!--EXPLODIDO-->': figura('explodido', ("O aparelho aberto em camadas", "The instrument opened into layers"), expl) + '<ol class="leg">' + ''.join(f'<li><b>{j + 1}</b>{t(v)}</li>' for j, v in enumerate(expl)) + '</ol>',
}.items():
    if pagina.count(k) != 1:
        sys.exit(f'marcador {k}: deve aparecer uma vez em manual.html')
    pagina = pagina.replace(k, v)
(saida / 'manual').mkdir(parents=True, exist_ok=True)
(saida / 'manual.html').write_text(pagina, encoding='utf-8')
(saida / 'manual/molde-placa.svg').write_text(molde(), encoding='utf-8')
for l in ('pt', 'en'):
    (saida / f'manual/fiacao-{l}.svg').write_text(solto(l), encoding='utf-8')
usadas = {'capa', 'explodido'} | {p['cena'] for p in PASSOS if p['cena']} | {c for p in PASSOS for c, _ in p.get('det', ())}
for c in usadas:
    shutil.copyfile(AQUI / f'img/{c}.webp', saida / f'manual/{c}.webp')
for p in PASSOS:  # legenda e pontos têm de bater
    if p['cena'] and len(pontos[p['cena']]['etiquetas']) != len(p['l']):
        sys.exit(f'{p["id"]}: {len(p["l"])} nomes para {len(pontos[p["cena"]]["etiquetas"])} pontos')
print(f'manual: {i} passos, {len(usadas)} imagens, {F.TOTAL} fios')
