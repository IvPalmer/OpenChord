"""A fiação, fio a fio: a única fonte dos esquemas, das listas de marcar e do mapa do conector.

Cada fio tem um número, as duas pontas (peça, terminal), a cor e a bitola. `conferir()` compara cada pino usado com
`hardware/cad/pinagem.py` e recusa terminal repetido sem motivo. As posições na placa perfurada (mm na cavidade da
caixa, vista por cima) são as do CAD.
"""
import html
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / 'hardware/cad'))
from pinagem import HEADER  # noqa: E402  a mesma fonte da checagem do CAD

CORES = {
    'vm': ('#c4301f', ("vermelho", "red")), 'pt': ('#0c0b0b', ("preto", "black")), 'lj': ('#d9731a', ("laranja", "orange")),
    'am': ('#c79a00', ("amarelo", "yellow")), 'vd': ('#2f8a4c', ("verde", "green")), 'az': ('#2a69b0', ("azul", "blue")),
    'rx': ('#7c4fb0', ("roxo", "purple")), 'cz': ('#7d7a75', ("cinza", "grey")), 'mr': ('#80502b', ("marrom", "brown")),
    'br': ('#f7f4ee', ("branco", "white")),
}

DEV, PLACA = "DEV-KIT", ("Placa das teclas", "Key board")
MUX, USB, CARGA = ("Multiplexador", "Multiplexer"), "HW-189", "MH-CD42"
PCM, AMP = "PCM5102", "TDA1308"
JOY, ENC, TELA = "Joystick", "Encoder", ("Tela", "Screen")
JACK1, JACK2 = ("Jack 1: fone", "Jack 1: phones"), "Jack 2: MIDI"
CHAVE, BAT = ("Liga/desliga", "Power switch"), ("Conector LiPo", "LiPo connector")
HOLD, SOM, MODO = ("Botão HOLD", "HOLD button"), ("Botão SOM", "SOUND button"), ("Botão MODO", "MODE button")
FALANTE = ("Alto-falante", "Speaker")
PONTA, ANEL, CORPO = ("ponta", "tip"), ("anel", "ring"), ("corpo", "sleeve")
T3, TG = ("trilho 3V3", "3V3 rail"), ("trilho GND", "GND rail")


def k(n):
    return (f"tecla {n}", f"key {n}")


# grupo: (id, título, nota, [(de, terminal, para, terminal, cor, AWG, cm, componente no meio ou None)])
# cm 0 = ponte curta, no próprio módulo
GRUPOS = [
    ('forca', ("Bateria, carga e 5 V", "Battery, charging and 5 V"),
     ("Fio de 22 AWG em todos. A chave interrompe só o fio vermelho. Deixe o conector da bateria vazio até o passo da bateria. Siga os nomes escritos na sua placa: a ordem dos terminais do MH-CD42 varia.",
      "Use 22 AWG for all of them. The switch breaks only the red wire. Leave the battery connector empty until the battery step. Follow the names printed on your board: the MH-CD42’s pad order varies."), [
        (USB, "VCC", CARGA, "VIN +", 'vm', 22, 12, None),
        (USB, "GND", CARGA, "VIN −", 'pt', 22, 12, None),
        (BAT, "+", CARGA, "BAT +", 'vm', 22, 0, None),
        (BAT, "−", CARGA, "BAT −", 'pt', 22, 0, None),
        (CARGA, "OUT +", CHAVE, "1", 'vm', 22, 10, None),
        (CHAVE, "2", DEV, 2, 'vm', 22, 18, None),
        (CARGA, "OUT −", DEV, 6, 'pt', 22, 18, None)]),
    ('usb', ("USB-C: dados e carga", "USB-C: data and charging"),
     ("As duas pontes fazem o cabo funcionar dos dois lados. Antes de soldar os resistores, meça CC1 e CC2 ao GND: se já der cerca de 5,1 kΩ, pule os dois. Torça juntos os fios D− e D+.",
      "The two bridges make the cable work either way up. Before soldering the resistors, measure CC1 and CC2 to GND: if each already reads about 5.1 kΩ, skip both. Twist the D− and D+ wires together."), [
        (USB, "DN1", USB, "DN2", 'az', 26, 0, None),
        (USB, "DP1", USB, "DP2", 'vd', 26, 0, None),
        (USB, "CC1", USB, "GND", 'cz', 0, 0, '5,1 kΩ'),
        (USB, "CC2", USB, "GND", 'cz', 0, 0, '5,1 kΩ'),
        (USB, "DN1", DEV, 31, 'az', 26, 25, None),
        (USB, "DP1", DEV, 38, 'vd', 26, 25, None)]),
    ('mux', ("Multiplexador", "Multiplexer"),
     ("O multiplexador lê teclas, bateria e clique do joystick por um pino só. A ponte e o capacitor ficam na própria plaquinha.",
      "The multiplexer reads the keys, battery and joystick click through a single pin. The bridge and the capacitor sit on the little board itself."), [
        (MUX, "EN", MUX, "GND", 'pt', 26, 0, None),
        (MUX, "VCC", MUX, "GND", 'cz', 0, 0, '100 nF'),
        (MUX, "VCC", DEV, 17, 'lj', 26, 15, None),
        (MUX, "GND", DEV, 20, 'pt', 26, 15, None),
        (MUX, "S0", DEV, 23, 'am', 26, 15, None),
        (MUX, "S1", DEV, 22, 'vd', 26, 15, None),
        (MUX, "S2", DEV, 24, 'az', 26, 15, None),
        (MUX, "S3", DEV, 21, 'rx', 26, 15, None),
        (MUX, "SIG", DEV, 13, 'br', 26, 15, None)]),
    ('joystick', "Joystick",
     ("O terminal marcado +5V recebe 3,3 V. Os dois capacitores vão direto nos pinos do joystick e tiram o tremor da leitura.",
      "The terminal marked +5V gets 3.3 V. The two capacitors go right on the joystick’s pins and steady the reading."), [
        (JOY, "VRx", JOY, "GND", 'cz', 0, 0, '100 nF'),
        (JOY, "VRy", JOY, "GND", 'cz', 0, 0, '100 nF'),
        (JOY, "GND", DEV, 14, 'pt', 26, 20, None),
        (JOY, "+5V", MUX, "VCC", 'lj', 26, 18, None),
        (JOY, "VRx", DEV, 11, 'am', 26, 20, None),
        (JOY, "VRy", DEV, 12, 'vd', 26, 20, None),
        (JOY, "SW", MUX, "C15", 'br', 26, 18, None)]),
    ('som', ("Som: conversor, amplificador e fone", "Sound: DAC, amplifier and headphones"),
     ("O PCM5102 traz quatro pontes de solda no verso: devem estar em 1 = L, 2 = L, 3 = H, 4 = L. Os nomes dos terminais do TDA1308 dependem da placa que chegar.",
      "The PCM5102 has four solder bridges on the back: they should be 1 = L, 2 = L, 3 = H, 4 = L. The TDA1308’s terminal names depend on the board that arrives."), [
        (PCM, "SCK", PCM, "GND", 'pt', 26, 0, None),
        (PCM, "VIN", DEV, 4, 'vm', 22, 20, None),
        (PCM, "GND", DEV, 25, 'pt', 22, 20, None),
        (PCM, "BCK", DEV, 26, 'am', 26, 20, None),
        (PCM, "DIN", DEV, 27, 'vd', 26, 20, None),
        (PCM, "LCK", DEV, 29, 'az', 26, 20, None),
        (PCM, "VIN", AMP, "V+", 'vm', 22, 10, None),
        (PCM, "GND", AMP, "V−", 'pt', 22, 10, None),
        (PCM, "L", AMP, "IN L", 'br', 26, 10, None),
        (PCM, "R", AMP, "IN R", 'rx', 26, 10, None),
        (PCM, "G", AMP, "IN GND", 'pt', 26, 10, None),
        (AMP, "OUT L", JACK1, PONTA, 'br', 26, 20, None),
        (AMP, "OUT R", JACK1, ANEL, 'rx', 26, 20, None),
        (AMP, "OUT GND", JACK1, CORPO, 'pt', 26, 20, None)]),
    ('placa', ("Da placa das teclas à caixa", "From the key board to the case"),
     ("São os 17 fios que ligam a tampa à caixa. Solde na placa das teclas na bancada, com as pontas etiquetadas; a outra ponta só depois de o bloco estar na tampa.",
      "These 17 wires join the lid to the case. Solder the key-board end on the bench and label the loose ends; solder the other end once the block is in the lid."), [
        (PLACA, T3, DEV, 1, 'lj', 26, 25, None),
        (PLACA, TG, DEV, 9, 'pt', 26, 25, None),
        *[(PLACA, k(n), MUX, f"C{n - 1}", c, 26, 25, None) for n, c in zip(range(1, 8), ('mr', 'vm', 'lj', 'am', 'vd', 'az', 'rx'))],
        (PLACA, ("clique", "click"), MUX, "C15", 'br', 26, 25, None),
        (PLACA, ("divisor", "divider"), MUX, "C9", 'cz', 26, 25, None),
        (PLACA, ("bateria +", "battery +"), CARGA, "BAT +", 'vm', 26, 30, None),
        (PLACA, ("fone", "phones"), DEV, 36, 'am', 26, 25, None),
        (PLACA, ("fone", "phones"), JACK1, ("contato", "contact"), 'am', 26, 30, None),
        (PLACA, ("MIDI, entrada", "MIDI in"), DEV, 28, 'az', 26, 25, None),
        (PLACA, ("MIDI, ponta", "MIDI tip"), JACK2, PONTA, 'az', 26, 30, None),
        (PLACA, ("MIDI, anel", "MIDI ring"), JACK2, ANEL, 'lj', 26, 30, None)]),
    ('midi', ("Retorno do jack MIDI", "MIDI jack return"),
     ("Só este fio do jack 2 fica inteiro na caixa; a ponta e o anel passam pelos resistores da placa das teclas.",
      "This is the only jack 2 wire that stays in the case; tip and ring go through resistors on the key board."), [
        (JACK2, CORPO, DEV, 34, 'pt', 26, 20, None)]),
    ('encoder', "Encoder",
     ("O 3,3 V e o GND vêm da placa das teclas, ali ao lado na tampa.", "3.3 V and GND come from the key board, next to it in the lid."), [
        (ENC, "+", PLACA, T3, 'lj', 26, 12, None),
        (ENC, "GND", PLACA, TG, 'pt', 26, 12, None),
        (ENC, "CLK", DEV, 37, 'am', 26, 30, None),
        (ENC, "DT", DEV, 33, 'vd', 26, 30, None),
        (ENC, "SW", DEV, 7, 'br', 26, 30, None)]),
    ('botoes', ("Botões HOLD, SOM e MODO", "HOLD, SOUND and MODE buttons"),
     ("A alimentação passa de um botão ao outro. Vistos de frente, da esquerda para a direita: HOLD, SOM, MODO.",
      "Power hops from one button to the next. Seen from the front, left to right: HOLD, SOUND, MODE."), [
        (HOLD, "VCC", PLACA, T3, 'lj', 26, 15, None),
        (HOLD, "GND", PLACA, TG, 'pt', 26, 15, None),
        (HOLD, "OUT", DEV, 19, 'am', 26, 25, None),
        (SOM, "VCC", HOLD, "VCC", 'lj', 26, 4, None),
        (SOM, "GND", HOLD, "GND", 'pt', 26, 4, None),
        (SOM, "OUT", DEV, 18, 'vd', 26, 25, None),
        (MODO, "VCC", SOM, "VCC", 'lj', 26, 4, None),
        (MODO, "GND", SOM, "GND", 'pt', 26, 4, None),
        (MODO, "OUT", DEV, 16, 'az', 26, 25, None)]),
    ('tela', ("Tela e alto-falante", "Screen and speaker"),
     ("A ordem dos quatro pinos da tela muda de um fabricante para outro: siga os nomes escritos nela. O alto-falante só encaixa.",
      "The order of the screen’s four pins varies between makers: follow the names printed on it. The speaker just plugs in."), [
        (TELA, "VCC", PLACA, T3, 'lj', 26, 15, None),
        (TELA, "GND", PLACA, TG, 'pt', 26, 15, None),
        (TELA, "SDA", DEV, 3, 'az', 26, 25, None),
        (TELA, "SCL", DEV, 5, 'am', 26, 25, None),
        (FALANTE, ("plugue", "plug"), DEV, ("conector SPK", "SPK connector"), 'cz', 0, None, None)]),
]

# As ligações internas da placa perfurada: letra, nome, cor, traçados (x, y) na cavidade, vista por cima.
R10K = [((43.1, 18.5), (53.2, 18.5)), ((65.9, 18.5), (76.1, 18.5)), ((88.8, 18.5), (98.9, 18.5)), ((111.6, 18.5), (121.8, 18.5)),
        ((43.1, 43.9), (53.2, 43.9)), ((65.9, 43.9), (76.1, 43.9)), ((88.8, 43.9), (98.9, 43.9)), ((111.6, 43.9), (121.8, 43.9)),
        ((43.1, 38.8), (53.2, 38.8))]
CHAVES = [((44.32, 31.2), (50.67, 33.74)), ((55.75, 64.23), (49.4, 61.69)), ((67.18, 31.2), (73.53, 33.74)), ((84.96, 64.23), (78.61, 61.69)),
          ((90.04, 31.2), (96.39, 33.74)), ((106.55, 61.69), (109.09, 55.34)), ((112.9, 31.2), (119.25, 33.74))]  # (GND, sinal)
POSTES = [(48.13, 28.66), (53.21, 59.15), (70.99, 28.66), (82.42, 59.15), (93.85, 28.66), (111.63, 59.15), (116.71, 28.66)]  # pino central
NOS = [(53.2, 18.5), (53.2, 43.9), (76.1, 18.5), (76.1, 43.9), (98.9, 18.5), (111.6, 43.9), (121.8, 18.5)]  # sinal de cada tecla no resistor
INTERNAS = [
    ('A', T3, 'lj', [[(38, 69.3), (38, 15), (125, 15), (125, 43.9), (121.8, 43.9)], *[[(x, 15), (x, 18.5)] for x in (43.1, 65.9, 88.8, 111.6)],
                     [(38, 41.3), (88.8, 41.3), (88.8, 43.9)], [(43.1, 38.8), (43.1, 43.9)], [(65.9, 41.3), (65.9, 43.9)]],
     ("Um fio contínuo que toca a perna de todos os nove resistores de 10 kΩ e a do de 33 Ω.", "One continuous wire touching a leg of all nine 10 kΩ resistors and one of the 33 Ω.")),
    ('B', TG, 'pt', [[(44.32, 36.4), (112.9, 36.4)], *[[(x, 36.4), (x, 31.2)] for x in (44.32, 67.18, 90.04, 112.9)],
                     [(102, 36.4), (102, 66), (55.75, 66), (55.75, 64.23)], [(84.96, 66), (84.96, 64.23)], [(102, 61.69), (106.55, 61.69)],
                     [(71.0, 10.9), (71.0, 31.2), (67.18, 31.2)]],
     ("Um fio contínuo que toca um terminal de cada uma das sete chaves e a perna do segundo 100 kΩ.", "One continuous wire touching one terminal of each of the seven switches and a leg of the second 100 kΩ.")),
    *[(chr(66 + n), k(n), 'az', [[CHAVES[n - 1][1], NOS[n - 1]]],
       (f"Do outro terminal da chave {n} ao seu resistor de 10 kΩ.", f"From switch {n}’s other terminal to its 10 kΩ resistor.")) for n in range(1, 8)],
    ('J', ("divisor", "divider"), 'rx', [[(50.7, 10.9), (60.8, 10.9)]], ("Junta os dois resistores de 100 kΩ.", "Joins the two 100 kΩ resistors.")),
]
SAIDAS = [  # onde cada fio da placa sai: (x, y), sentido do rótulo, nome igual ao terminal em GRUPOS
    ((38, 60), T3), ((102, 63.4), TG), *[(NOS[n - 1], k(n)) for n in range(1, 8)], ((53.2, 38.8), ("clique", "click")),
    ((55.75, 10.9), ("divisor", "divider")), ((40.5, 10.9), ("bateria +", "battery +")), ((98.9, 43.9), ("fone", "phones")),
    ((73.5, 10.9), ("MIDI, entrada", "MIDI in")), ((83.7, 10.9), ("MIDI, ponta", "MIDI tip")), ((58.3, 69.3), ("MIDI, anel", "MIDI ring")),
]

e = html.escape


def pt(v):
    return v if isinstance(v, str) else v[0]


def t(v):
    return e(v) if isinstance(v, str) else f'<span lang="pt-BR">{e(v[0])}</span><span lang="en">{e(v[1])}</span>'


def tx(x, y, v, c='s', a='start', extra=''):
    if isinstance(v, str):
        return f'<text class="{c}" x="{x:g}" y="{y:g}" text-anchor="{a}"{extra}>{e(v)}</text>'
    return ''.join(f'<text lang="{l}" class="{c}" x="{x:g}" y="{y:g}" text-anchor="{a}"{extra}>{e(s)}</text>' for l, s in zip(('pt-BR', 'en'), v))


def terminal(p):
    """Nome do terminal: um número é um pino do conector de 40 da DEV-KIT."""
    return (f"pino {p}", f"pin {p}") if isinstance(p, int) else p


def numerar():
    n, out = 0, {}
    for gid, _, _, fs in GRUPOS:
        out[gid] = [(n + i + 1, f) for i, f in enumerate(fs)]
        n += len(fs)
    return out


NUM = numerar()
TOTAL = sum(len(v) for v in NUM.values())


def medida(v):
    """Componente no meio do fio: vírgula em português, ponto em inglês."""
    return (v, v.replace(',', '.')) if ',' in v else v


def selo(x, y, n, cor):
    branco = cor == CORES['br'][0]
    return (f'<circle cx="{x:g}" cy="{y:g}" r="10" style="fill:#fff;stroke:{"#0c0b0b" if branco else cor};stroke-width:{1 if branco else 2}"/>'
            + tx(x, y + 4, str(n), 'selo', 'middle'))


def traco(d, cor, larg=3.4):
    borda = f'<path d="{d}" fill="none" stroke="#0c0b0b" stroke-width="{larg + 1.6}" stroke-linecap="round"/>' if cor == CORES['br'][0] else ''
    return borda + f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>'


def esquema(gid):
    """Um traço por fio, um fio por linha: de um lado o terminal de origem, do outro o de destino."""
    linhas = NUM[gid]
    y, ant, blocos, s = 6, (None, None), [], []
    for n, (a, ta, b, tb, cor, awg, cm, meio) in linhas:
        if a != ant[0] or b != ant[1]:
            y += 30 if ant != (None, None) else 24
            for lado, p in ((0, a), (1, b)):
                if p != ant[lado]:
                    blocos.append([lado, p, y - 24, y])
            ant = (a, b)
        cy, c = y + 14, CORES[cor][0]
        s.append(traco(f'M118 {cy}H242', c))
        if meio:
            s.append(f'<rect x="168" y="{cy - 9}" width="62" height="18" fill="#fff" stroke="#0c0b0b"/>' + tx(199, cy + 4, medida(meio), 's', 'middle'))
        s.append(selo(142, cy, n, c))
        s.append(f'<circle cx="118" cy="{cy}" r="4"/><circle cx="242" cy="{cy}" r="4"/>')
        s.append(tx(108, cy + 5, terminal(ta), 'n', 'end'))
        if isinstance(tb, int):
            s.append(tx(252, cy + 5, terminal(tb), 'n') + tx(352, cy + 5, HEADER[tb].replace('GPIO', 'IO'), 's', 'end'))
        else:
            s.append(tx(252, cy + 5, tb, 'n'))
        y += 28
        for bl in blocos:
            if (bl[0], bl[1]) in ((0, a), (1, b)) and bl is [q for q in blocos if q[0] == bl[0]][-1]:
                bl[3] = y
    cx = ''
    for lado, p, y0, y1 in blocos:
        x = 2 if lado == 0 else 242
        cx += f'<rect class="cx" x="{x}" y="{y0}" width="116" height="{y1 - y0 + 4}"/><rect x="{x}" y="{y0}" width="116" height="20"/>' + tx(x + 58, y0 + 14, p, 'tit', 'middle')
    return f'<svg viewBox="0 0 360 {y + 10}" role="img" aria-label="Wiring">{cx}{"".join(s)}</svg>'


def lista(gid):
    li = ''
    for n, (a, ta, b, tb, cor, awg, cm, meio) in NUM[gid]:
        hexa, nome = CORES[cor]
        if meio:
            o = "capacitor" if 'nF' in meio else "resistor"
            det = (f"{o} de {meio}", f"{meio.replace(',', '.')} {o}")
        elif awg == 0:
            det = ("encaixe", "plug")
        elif cm == 0 and a == b:
            det = (f"ponte curta, {nome[0]}", f"short bridge, {nome[1]}")
        elif cm == 0:
            det = (f"{nome[0]}, o fio do conector", f"{nome[1]}, the connector’s own lead")
        else:
            det = (f"{nome[0]}, {awg} AWG, {cm} cm", f"{nome[1]}, {awg} AWG, {cm} cm")
        li += (f'<li><label><input type="checkbox" data-k="f-{gid}-{n}"><b>{n}</b><i style="background:{hexa}"></i>'
               f'<span>{t(a)} <strong>{t(terminal(ta))}</strong> → {t(b)} <strong>{t(terminal(tb))}</strong></span><em>{t(det)}</em></label></li>')
    return f'<ul class="fios">{li}</ul>'


def grupo(gid):
    _, nome, nota, _ = next(g for g in GRUPOS if g[0] == gid)
    ns = [n for n, _ in NUM[gid]]
    faixa = (f"fios {ns[0]} a {ns[-1]}", f"wires {ns[0]} to {ns[-1]}") if len(ns) > 1 else (f"fio {ns[0]}", f"wire {ns[0]}")
    return (f'<div class="fiacao" id="fios-{gid}"><h4>{t(nome)} <small>{t(faixa)}</small></h4><p>{t(nota)}</p>'
            f'<div class="par"><div class="esq">{esquema(gid)}</div>{lista(gid)}</div></div>')


def placa(contorno):
    """O verso da placa perfurada, em escala: o lado da solda, espelhado como se vê com a placa virada."""
    E, M = 4.4, 48
    P = lambda q: (M + (129.2 - q[0]) * E, M + (80.5 - q[1]) * E)  # noqa: E731
    d = lambda pts: 'M' + 'L'.join(f'{P(q)[0]:.1f} {P(q)[1]:.1f}' for q in pts)  # noqa: E731
    L, H = 2 * M + 95.7 * E, 2 * M + 77.8 * E
    s = [f'<path class="cx" d="{d([(x + 33.5, y + 2.7) for x, y in contorno])}Z"/>']
    for n, q in enumerate(POSTES, 1):
        x, y = P(q)
        s.append(f'<rect x="{x - 7 * E:.1f}" y="{y - 7 * E:.1f}" width="{14 * E:.1f}" height="{14 * E:.1f}" fill="#0c0b0b" opacity=".07"/>' + tx(x, y + 9, str(n), 'tecla', 'middle'))
    comp = [(a, b, '10k') for a, b in R10K] + [((40.5, 10.9), (50.7, 10.9), '100k'), ((60.8, 10.9), (71.0, 10.9), '100k'),
                                                 ((73.5, 10.9), (83.7, 10.9), '10 Ω'), ((37.9, 69.3), (58.3, 69.3), '33 Ω 3 W')]
    for a, b, nome in comp:
        (x0, y0), (x1, _) = P(b), P(a)
        s.append(f'<rect x="{x0 + 7:.1f}" y="{y0 - 6:.1f}" width="{x1 - x0 - 14:.1f}" height="12" fill="#fff" stroke="#0c0b0b" stroke-dasharray="3 2" opacity=".85"/>'
                 + tx((x0 + x1) / 2, y0 + 3.5, nome, 'mini', 'middle'))
    for letra, _, cor, tr, _ in INTERNAS:
        for pts in tr:
            s.append(traco(d(pts), CORES[cor][0], 3))
    for q in [q for par in CHAVES for q in par] + [q for a, b, _ in comp for q in (a, b)]:
        x, y = P(q)
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#ddd" stroke="#0c0b0b"/>')
    meio = {'A': (38, 28), 'B': (80, 36.4), 'J': (53.2, 10.9)}
    for letra, nome, cor, tr, _ in INTERNAS:
        a, b = (tr[0][0], tr[0][1])
        x, y = P(meio.get(letra, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)))
        s.append(f'<rect x="{x - 8:.1f}" y="{y - 8:.1f}" width="16" height="16" fill="{CORES[cor][0]}"/>' + tx(x, y + 4, letra, 'selo inv', 'middle'))
    nums = {}
    for n, f in (x for v in NUM.values() for x in v):
        if PLACA in (f[0], f[2]):
            nums.setdefault(pt(f[1] if f[0] == PLACA else f[3]), []).append((n, f[4]))
    desl = {'trilho 3V3': (36, 0), 'trilho GND': (17, 0), 'clique': (-15, 5), 'divisor': (0, 18), 'bateria +': (14, 12), 'fone': (5, 25), 'MIDI, entrada': (0, 18),
            'MIDI, ponta': (0, 18), 'MIDI, anel': (-16, 0), 'tecla 1': (-15, 5), 'tecla 2': (-15, 2), 'tecla 3': (-15, 5), 'tecla 4': (-15, 2), 'tecla 5': (-15, 5),
            'tecla 6': (15, 8), 'tecla 7': (-1, 18)}
    for q, nome in SAIDAS:
        x, y = P(q)
        dx, dy = desl[pt(nome)]
        for i, (n, cor) in enumerate(nums[pt(nome)]):
            px, py = {'trilho 3V3': (0, 22 * i), 'trilho GND': (0, 22 * i), 'fone': (22 * i, 0)}.get(pt(nome), (-21 * i, 0))
            if pt(nome) == 'trilho 3V3':
                s.append(traco(f'M{x} {y + py}H{x + dx}', CORES[cor][0], 2))
            s.append(selo(x + dx + px, y + dy + py, n, CORES[cor][0]))
    s.append(tx(L / 2, H - 6, ("frente do aparelho (borda das teclas 1, 3, 5 e 7)", "front of the instrument (edge of keys 1, 3, 5 and 7)"), 's', 'middle'))
    li = ''.join(f'<li><label><input type="checkbox" data-k="p-{l}"><b>{l}</b><i style="background:{CORES[c][0]}"></i><span><strong>{t(n)}</strong> {t(x)}</span></label></li>'
                 for l, n, c, _, x in INTERNAS)
    return (f'<div class="fiacao" id="fios-verso"><h4>{t(("O verso da placa das teclas", "The back of the key board"))} <small>{t(("ligações A a J", "links A to J"))}</small></h4>'
            f'<p>{t(("A placa aparece virada, com o lado da solda para você, por isso a tecla 1 fica à direita. As letras são ligações feitas aqui; os números são os fios que chegam ou saem.", "The board is shown flipped, solder side towards you, so key 1 is on the right. Letters are links made here; numbers are the wires that arrive or leave."))}</p>'
            f'<div class="rola"><svg class="verso" viewBox="0 0 {L:.0f} {H:.0f}" role="img" aria-label="Key board, solder side">{"".join(s)}</svg></div><ul class="fios">{li}</ul>'
            f'<p class="miudo">{t(("O fio A cruza o B uma vez, perto da tecla 3: use fio encapado nos dois. Os resistores tracejados estão do outro lado, menos o de 33 Ω.", "Wire A crosses wire B once, near key 3: use insulated wire for both. Dashed resistors sit on the other side, except the 33 Ω one."))}</p></div>')


def mapa():
    """O conector de 40 pinos, com o número do fio em cada pino usado."""
    usos = {f[3]: (n, f) for v in NUM.values() for n, f in v if isinstance(f[3], int)}
    s = []
    for p, g in HEADER.items():
        lin, esq = (p - 1) // 2, p % 2 == 1
        y, x, sx = 18 + lin * 25, 162 if esq else 198, -1 if esq else 1
        n, f = usos.get(p, (None, None))
        cor = CORES[f[4]][0] if f else None
        s.append(f'<circle cx="{x}" cy="{y}" r="11" style="fill:{"#fff" if f else "none"};stroke:{"#0c0b0b" if cor == CORES["br"][0] else cor or "#0c0b0b55"};stroke-width:{3 if f and cor != CORES["br"][0] else 1}"/>' + tx(x, y + 3.5, str(p), 'p', 'middle'))
        if f:
            s.append(traco(f'M{x + 13 * sx} {y}H{x + 24 * sx}', cor, 2.5) + selo(x + 34 * sx, y, n, cor))
            nome = tuple(f'{a} {b}' for a, b in zip((pt(f[0]), f[0] if isinstance(f[0], str) else f[0][1]), (pt(f[1]), f[1] if isinstance(f[1], str) else f[1][1])))
            nome = tuple(re.sub('Placa das teclas |Key board |Botão | button|Multiplexador |Multiplexer ', lambda m: 'mux ' if m[0].startswith('Mult') else '', q).replace(': MIDI', '') for q in nome)
            s.append(tx(x + 48 * sx, y + 4, nome, 's', 'end' if esq else 'start'))
        else:
            s.append(tx(x + 18 * sx, y + 4, g, 'livre', 'end' if esq else 'start'))
    return f'<svg viewBox="0 0 360 512" role="img" aria-label="40-pin header map">{"".join(s)}</svg>'


def conferir():
    """Cada pino do conector recebe um fio só, e cada GPIO é o que `pinagem.LIGACAO` manda."""
    from pinagem import LIGACAO
    usos, erros = {}, []
    for fs in NUM.values():
        for n, f in fs:
            if f[0] == f[2] and f[1] == f[3]:
                erros.append(f'fio {n}: as duas pontas no mesmo terminal')
            if isinstance(f[3], int):
                if f[3] in usos:
                    erros.append(f'pino {f[3]}: fios {usos[f[3]][0]} e {n}')
                usos[f[3]] = (n, f)
    quem = {'CD74HC4067': MUX, 'KY-023': JOY, 'KY-040': ENC, 'GY-PCM5102': PCM, 'OLED + codec': TELA, 'HW-189': USB}
    for mod, sinais, gpios, pinos, _ in LIGACAO:
        if mod not in quem:
            continue
        for sinal, p in zip(sinais.split(', '), pinos):
            sinal = {'D−': 'DN1', 'D+': 'DP1'}.get(sinal, sinal)
            n, f = usos.get(p, (None, (None, None)))
            if f[0] != quem[mod] or f[1] != sinal:
                erros.append(f'pino {p}: esperado {mod} {sinal}, achado {f[:2]}')
    for p, peca, gpio in ((19, HOLD, 'GPIO3'), (18, SOM, 'GPIO4'), (16, MODO, 'GPIO5'), (28, PLACA, 'GPIO25'), (36, PLACA, 'GPIO46')):
        if HEADER[p] != gpio or usos.get(p, (0, (None,)))[1][0] != peca:
            erros.append(f'pino {p}: esperado {gpio} em {pt(peca)}')
    for p, (n, f) in usos.items():  # cor da alimentação: vermelho 5 V, laranja 3V3, preto GND
        certo = {'5V': 'vm', '3V3': 'lj', 'GND': 'pt'}.get(HEADER[p])
        if (certo or f[4]) != f[4] or (not certo and f[4] in ('vm', 'lj', 'pt')):
            erros.append(f'fio {n}: cor {f[4]} no pino {p} ({HEADER[p]})')
    nomes = {pt(x) for _, x in SAIDAS}
    for n, f in NUM['placa']:
        if pt(f[1]) not in nomes:
            erros.append(f'fio {n}: {pt(f[1])} sem saída no desenho da placa')
    return erros


def entre_modulos():
    """Os fios da caixa que não passam pela DEV-KIT nem pela placa das teclas e não são pontes: soldados entre módulos."""
    fora = {PLACA, DEV, ENC, TELA, HOLD, SOM, MODO, FALANTE, BAT}
    return [n for v in NUM.values() for n, f in v if f[0] != f[2] and f[0] not in fora and f[2] not in fora]


def metros():
    """Comprimento total por bitola, com 15 % de sobra."""
    m = {}
    for fs in NUM.values():
        for _, f in fs:
            m[f[5]] = m.get(f[5], 0) + (f[6] or 0)
    return {a: c * 1.15 / 100 for a, c in m.items() if a}


if __name__ == '__main__':
    for x in conferir():
        print(x)
    print(TOTAL, 'fios', {a: f'{m:.1f} m' for a, m in metros().items()})
