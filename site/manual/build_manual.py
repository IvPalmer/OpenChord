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

saida = pathlib.Path(sys.argv[1])
pontos = json.loads((AQUI / 'img/pontos.json').read_text(encoding='utf-8'))
e = html.escape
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
def caixa(x, y, w, h, nome, sub=None):
    s = f'<rect class="cx" x="{x}" y="{y}" width="{w}" height="{h}"/>' + svgt(nome, class_='n', x=x + w / 2, y=y + h / 2 + (0 if sub else 5), text_anchor='middle')
    return s + (svgt(sub, class_='s', x=x + w / 2, y=y + h / 2 + 16, text_anchor='middle') if sub else '')


def fio(pts, cor='var(--ink)'):
    return f'<polyline class="f" style="stroke:{cor}" points="{" ".join(f"{x},{y}" for x, y in pts)}"/>'


def r(x, y, nome, lado=1):  # resistor vertical centrado em (x, y)
    return f'<rect class="cx" x="{x - 7}" y="{y - 17}" width="14" height="34"/>' + svgt(nome, class_='s', x=x + 13 * lado, y=y + 4, text_anchor='start' if lado > 0 else 'end')


def no(x, y):
    return f'<circle cx="{x}" cy="{y}" r="3.5"/>'


def lb(x, y, v, a='middle', c='s'):
    return svgt(v, class_=c, x=x, y=y, text_anchor=a)


VM, PT, AZ, LJ = '#b5301f', '#0c0b0b', '#2f6fa8', '#c2571a'


def esquema(titulo, corpo, h, nota=None):
    n = f'<p>{t(nota)}</p>' if nota else ''
    return f'<div class="esq"><h4>{t(titulo)}</h4><svg viewBox="0 0 340 {h}" role="img" aria-label="{e(titulo[1])}">{corpo}</svg>{n}</div>'


def esquemas():
    s = []
    s.append(esquema(("Alimentação", "Power"),
        caixa(10, 14, 90, 46, 'HW-189', 'USB-C') + fio([(100, 30), (190, 30)], VM) + lb(145, 23, 'VBUS → VIN')
        + caixa(190, 14, 120, 46, 'MH-CD42', ("carga e 5 V", "charge, 5 V"))
        + fio([(220, 60), (220, 98), (100, 98)], VM) + lb(160, 91, 'BAT') + caixa(10, 76, 90, 44, 'LiPo', '3,7 V')
        + fio([(285, 60), (285, 92)], VM) + lb(293, 80, 'OUT', 'start') + caixa(218, 92, 116, 34, ("liga/desliga", "power switch"))
        + fio([(285, 126), (285, 148)], VM) + caixa(150, 148, 180, 42, 'DEV-KIT', ("pinos 2 e 4 (5 V)", "pins 2 and 4 (5 V)"))
        + fio([(150, 169), (100, 169)], VM) + caixa(10, 148, 90, 42, 'TDA1308', '+ PCM5102'), 200,
        ("Fios 22 AWG. Ligue também todos os GND entre si. A chave corta só o fio positivo.", "Use 22 AWG. Also join every GND together. The switch breaks only the positive wire.")))
    s.append(esquema(("Uma tecla (são sete iguais)", "One key (seven alike)"),
        lb(170, 16, '3V3', c='n') + fio([(170, 22), (170, 40)], LJ) + r(170, 57, '10 kΩ') + fio([(170, 74), (170, 130)]) + no(170, 96)
        + fio([(170, 96), (250, 96)]) + caixa(250, 76, 82, 40, 'mux', 'C0–C6')
        + fio([(170, 130), (188, 152)]) + no(170, 130) + no(170, 158) + fio([(170, 158), (170, 176)]) + lb(156, 148, ("chave MX", "MX switch"), 'end') + lb(170, 192, 'GND', c='n'), 200,
        ("Tecla 1 no C0, tecla 2 no C1, e assim até a 7 no C6. O clique do joystick (SW) usa outro resistor de 10 kΩ e vai ao C15.",
         "Key 1 to C0, key 2 to C1, up to key 7 at C6. The joystick click (SW) uses another 10 kΩ resistor and goes to C15.")))
    s.append(esquema(("Fone de ouvido", "Headphones"),
        caixa(8, 40, 92, 50, 'PCM5102', 'L · R · GND') + fio([(100, 65), (132, 65)], AZ) + caixa(132, 40, 84, 50, 'TDA1308', '5 V') + fio([(216, 65), (248, 65)], AZ) + caixa(248, 40, 84, 50, 'jack 1', ("do canto", "by the corner"))
        + fio([(290, 90), (290, 128), (150, 128)]) + no(190, 128) + lb(142, 124, ("pino 36", "pin 36"), 'end', 'n') + lb(142, 139, 'GPIO46', 'end')
        + fio([(190, 128), (190, 138)]) + r(190, 155, '10 kΩ') + fio([(190, 172), (190, 180)], LJ) + lb(190, 194, '3V3', c='n') + lb(282, 112, ("contato", "contact"), 'end'), 200,
        ("O contato do jack avisa que há fone e silencia o alto-falante. Ache-o com o multímetro: é o terminal que muda quando o plugue entra.",
         "The jack’s switch contact signals that headphones are in and mutes the speaker. Find it with the multimeter: it is the terminal that changes when a plug goes in.")))
    s.append(esquema(("Saída MIDI (TRS tipo A)", "MIDI out (TRS type A)"),
        lb(12, 45, ("pino 28", "pin 28"), 'start', 'n') + lb(12, 60, 'GPIO25', 'start') + fio([(75, 48), (110, 48)]) + '<rect class="cx" x="110" y="41" width="34" height="14"/>' + lb(127, 34, '10 Ω') + fio([(144, 48), (218, 48)])
        + lb(12, 103, '3V3', 'start', 'n') + fio([(75, 98), (110, 98)], LJ) + '<rect class="cx" x="110" y="91" width="34" height="14"/>' + lb(127, 84, '33 Ω 3 W') + fio([(144, 98), (218, 98)])
        + lb(12, 153, 'GND', 'start', 'n') + fio([(75, 148), (218, 148)])
        + '<rect class="cx" x="218" y="20" width="114" height="156"/>' + lb(228, 52, ("ponta", "tip"), 'start', 'n') + lb(228, 102, ("anel", "ring"), 'start', 'n') + lb(228, 152, ("corpo", "sleeve"), 'start', 'n') + lb(275, 192, 'jack 2'), 200))
    s.append(esquema(("Leitura da bateria", "Battery reading"),
        lb(110, 16, 'BAT +', c='n') + fio([(110, 22), (110, 34)], VM) + r(110, 51, '100 kΩ') + fio([(110, 68), (110, 116)]) + no(110, 92) + fio([(110, 92), (230, 92)]) + caixa(230, 72, 90, 40, 'mux', 'C9')
        + r(110, 133, '100 kΩ') + fio([(110, 150), (110, 172)]) + lb(110, 190, 'GND', c='n'), 200,
        ("Os dois resistores dividem a tensão da bateria por dois antes do multiplexador.", "The two resistors halve the battery voltage before the multiplexer.")))
    mapa = C_mapa()
    cart = []
    for nome, cor, ls in C.MODULOS:
        li = ''.join(f'<tr><th>{t(a)}</th><td>{t(p)}</td><td>{e(g)}</td></tr>' for a, p, g in ls)
        cart.append(f'<div class="mod"><h4><i style="background:{cor}"></i>{t(nome)}</h4><table><thead><tr><th>{t(("terminal", "terminal"))}</th><th>{t(("pino", "pin"))}</th><th>GPIO</th></tr></thead><tbody>{li}</tbody></table></div>')
    return (f'<div class="largo"><h3>{t(("Os esquemas", "The diagrams"))}</h3><div class="esqs">{"".join(s)}</div>'
            f'<h3>{t(("O conector de 40 pinos", "The 40-pin header"))}</h3><div class="pinos"><div class="mapa">{mapa}</div><div class="mods">{"".join(cart)}</div></div></div>')


def C_mapa():
    usos = {}
    for nome, cor, ls in C.MODULOS:
        for a, p, g in ls:
            if isinstance(p, str) and p.isdigit():
                usos[int(p)] = (nome, a, cor)
    sys.path.insert(0, str(AQUI.parents[1] / 'hardware/cad'))
    from pinagem import HEADER  # a mesma fonte da checagem do CAD
    s = []
    for n, g in HEADER.items():
        lin, esq = (n - 1) // 2, n % 2 == 1
        y, x = 18 + lin * 25, 152 if esq else 188
        fixo = {'5V': VM, '3V3': LJ, 'GND': PT}.get(g)
        if n in usos and not g.startswith(usos[n][0] if isinstance(usos[n][0], str) else '\0'):
            _, sinal, cor = usos[n]
            rot = sinal
        else:
            cor, rot = fixo, ({'5V': '5 V', '3V3': '3V3', 'GND': 'GND'}.get(g))
        s.append(f'<circle cx="{x}" cy="{y}" r="11" style="fill:{cor or "none"};stroke:{cor or "#0c0b0b66"}"/>'
                 + f'<text class="p" x="{x}" y="{y + 3.5}" text-anchor="middle" style="fill:{"#fff" if cor else "#0c0b0b"}">{n}</text>')
        if rot:
            s.append(svgt(rot, class_='n' if n in usos else 's', x=x - 18 if esq else x + 18, y=y + 4, text_anchor='end' if esq else 'start'))
    return f'<svg viewBox="0 0 340 512" role="img" aria-label="40-pin header map">{"".join(s)}</svg><p>{t(("Colunas ímpar e par, com o pino 1 no alto. Os pinos sem cor ficam livres.", "Odd and even columns, pin 1 at the top. Pins without colour stay free."))}</p>'


def molde():
    """Molde 1:1 da placa perfurada, visto do lado dos componentes."""
    B = [(17.98, 2.7), (17.98, 0), (25.98, 0), (25.98, 2.7), (71.78, 2.7), (71.78, 0), (79.78, 0), (79.78, 2.7), (95.66, 2.7), (95.66, 50.95), (85.08, 50.95),
         (85.08, 71.06), (51.48, 71.06), (51.48, 77.76), (43.48, 77.76), (43.48, 71.06), (31.48, 71.06), (31.48, 77.76), (23.48, 77.76), (23.48, 71.06), (0, 71.06), (0, 2.7)]
    cen = next(c for c in json.loads((AQUI / 'cenas.json').read_text(encoding='utf-8')) if c['id'] == 'placa')['cilindros']
    X, Y = 57, 60  # margem na folha A4
    P = lambda x, y: (X + x, Y + 77.76 - y)  # noqa: E731
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="monospace" font-size="3.6">',
         '<rect width="210" height="297" fill="#fff"/><g fill="none" stroke="#000" stroke-width=".2">',
         '<path d="M' + ' L'.join(f'{a:.2f} {b:.2f}' for a, b in (P(*q) for q in B)) + ' Z"/>']
    for c in cen:
        x, y = P(c['x'] - 30.5, c['y'] - 2.7)
        d = 1.5 if c['d'] == 1.9 else c['d']
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{d / 2}"/><path d="M{x - 3:.2f} {y:.2f}h6M{x:.2f} {y - 3:.2f}v6" stroke-width=".1"/>')
    s.append('<path d="M55 165h100M55 162v6M155 162v6"/>' + ''.join(f'<path d="M{55 + i * 10} 163.5v3"/>' for i in range(1, 10)) + '</g>')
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


def passo(i, p):
    cotas = ('95.7 mm', '77.8 mm', '10.6 mm', '20.1 mm') if p['cena'] == 'placa' else ()
    leg = ''.join(f'<li><b>{j + 1}</b>{t(v)}</li>' for j, v in enumerate(p['l']))
    leg = f'<ol class="leg">{leg}</ol>' if leg else ''
    det = ''.join(f'<div>{figura(c, v)}<p class="miudo">{t(v)}</p></div>' for c, v in p.get('det', ()))
    det = f'<div class="det">{det}</div>' if det else ''
    av = ''.join(f'<p class="aviso">{t(v)}</p>' for v in p.get('a', ()))
    ex = p.get('extra')
    fora = esquemas() if ex == 'esquemas' else ''
    img = f'<div class="img">{figura(p["cena"], p["t"], p["l"], cotas)}{leg}{det}</div>' if p['cena'] else ''
    return (f'<article id="{p["id"]}" class="passo{"" if img else " sem-img"}"><header><span class="num">{i}</span><h3>{t(p["t"])}</h3></header>{img}'
            f'<div class="txt">{"".join(t(x, "p") for x in p["x"])}{extra(ex) if ex != "esquemas" else ""}{av}'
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
usadas = {'capa', 'explodido'} | {p['cena'] for p in PASSOS if p['cena']} | {c for p in PASSOS for c, _ in p.get('det', ())}
for c in usadas:
    shutil.copyfile(AQUI / f'img/{c}.webp', saida / f'manual/{c}.webp')
for p in PASSOS:  # legenda e pontos têm de bater
    if p['cena'] and len(pontos[p['cena']]['etiquetas']) != len(p['l']):
        sys.exit(f'{p["id"]}: {len(p["l"])} nomes para {len(pontos[p["cena"]]["etiquetas"])} pontos')
print(f'manual: {i} passos, {len(usadas)} imagens')
