"""A fiação, fio a fio: a única fonte do diagrama.

Cada fio tem as duas pontas (peça, nome impresso no terminal), a cor e a bitola. `conferir()` compara cada pino usado com
`hardware/cad/pinagem.py` e recusa terminal repetido sem motivo. As posições na placa perfurada (mm na cavidade da
caixa, vista por cima) são as do CAD.
"""
import pathlib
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

NOMES = {
    'DEV': "DEV-KIT", 'PLACA': ("Placa das teclas (vista por baixo)", "Key board (seen from below)"), 'MUX': ("Multiplexador", "Multiplexer"),
    'USB': "USB-C (HW-189)", 'CARGA': ("Carregador (MH-CD42)", "Charger (MH-CD42)"), 'PCM': ("Conversor de som (PCM5102)", "Audio converter (PCM5102)"),
    'AMP': ("Amplificador de fone (TDA1308)", "Headphone amp (TDA1308)"), 'JOY': "Joystick", 'ENC': "Encoder", 'TELA': ("Tela", "Screen"),
    'JACK1': ("Jack do fone, por baixo", "Phones jack, from below"), 'JACK2': ("Jack MIDI, por baixo", "MIDI jack, from below"),
    'CHAVE': ("Liga/desliga", "Power switch"), 'BAT': ("Bateria", "Battery"), 'HOLD': ("Botão HOLD", "HOLD button"), 'SOM': ("Botão SOM", "SOUND button"),
    'MODO': ("Botão MODO", "MODE button"), 'FAL': ("Alto-falante", "Speaker"),
}
DEV, PLACA, MUX, USB, CARGA, PCM, AMP, JOY, ENC, TELA = 'DEV', 'PLACA', 'MUX', 'USB', 'CARGA', 'PCM', 'AMP', 'JOY', 'ENC', 'TELA'
JACK1, JACK2, CHAVE, BAT, HOLD, SOM, MODO, FALANTE = 'JACK1', 'JACK2', 'CHAVE', 'BAT', 'HOLD', 'SOM', 'MODO', 'FAL'
PONTA, ANEL, CORPO, CONTATO = ("ponta", "tip"), ("anel", "ring"), ("corpo", "sleeve"), ("contato", "contact")
T3, TG = ("fio comum laranja (3,3 V)", "shared orange wire (3.3 V)"), ("fio comum preto (GND)", "shared black wire (GND)")
CLIQUE, FONE = ("resistor de 10 kΩ do clique", "10 kΩ resistor for the click"), ("resistor de 10 kΩ do fone", "10 kΩ resistor for the headphones")
DIVISOR, BATERIA = ("emenda dos dois resistores de 100 kΩ", "joint of the two 100 kΩ resistors"), ("ponta livre do resistor de 100 kΩ", "free leg of the 100 kΩ resistor")
MIDI_E, MIDI_S, MIDI_A = ("resistor de 10 Ω, perna de cá", "10 Ω resistor, near leg"), ("resistor de 10 Ω, outra perna", "10 Ω resistor, other leg"), ("resistor de 33 Ω", "33 Ω resistor")


def k(n):
    return (f"chave da tecla {n}", f"switch of key {n}")


# grupo: [(peça, terminal, peça, terminal, cor, AWG, cm, componente no meio ou None)]. O terminal é o nome impresso na
# placa (pecas.PECAS); um número é um pino do conector de 40 da DEV-KIT; cm 0 = ponte curta, no próprio módulo.
GRUPOS = {
    'forca': [
        (USB, "VCC", CARGA, "VIN", 'vm', 22, 12, None),
        (USB, "GND", CARGA, "GND", 'pt', 22, 12, None),
        (BAT, "+", CARGA, "BAT", 'vm', 22, 0, None),
        (BAT, "−", CARGA, "GND²", 'pt', 22, 0, None),
        (CARGA, "OUT-5V", CHAVE, "1", 'vm', 22, 10, None),
        (CHAVE, "2", DEV, 2, 'vm', 22, 18, None),
        (CARGA, "GND³", DEV, 6, 'pt', 22, 18, None)],
    'usb': [
        (USB, "DN1", USB, "DN2", 'az', 26, 0, None),
        (USB, "DP1", USB, "DP2", 'vd', 26, 0, None),
        (USB, "CC1", USB, "GND¹", 'cz', 0, 0, '5,1 kΩ'),
        (USB, "CC2", USB, "GND", 'cz', 0, 0, '5,1 kΩ'),
        (USB, "DN2", DEV, 31, 'az', 26, 25, None),
        (USB, "DP2", DEV, 38, 'vd', 26, 25, None)],
    'mux': [
        (MUX, "EN", MUX, "GND", 'pt', 26, 0, None),
        (MUX, "VCC", MUX, "GND", 'cz', 0, 0, '100 nF'),
        (MUX, "VCC", DEV, 17, 'lj', 26, 15, None),
        (MUX, "GND", DEV, 20, 'pt', 26, 15, None),
        (MUX, "S0", DEV, 23, 'am', 26, 15, None),
        (MUX, "S1", DEV, 22, 'vd', 26, 15, None),
        (MUX, "S2", DEV, 24, 'az', 26, 15, None),
        (MUX, "S3", DEV, 21, 'rx', 26, 15, None),
        (MUX, "SIG", DEV, 13, 'br', 26, 15, None)],
    'joystick': [
        (JOY, "VRx", JOY, "GND", 'cz', 0, 0, '100 nF'),
        (JOY, "VRy", JOY, "GND", 'cz', 0, 0, '100 nF'),
        (JOY, "GND", DEV, 14, 'pt', 26, 20, None),
        (JOY, "+5V", MUX, "VCC", 'lj', 26, 18, None),
        (JOY, "VRx", DEV, 11, 'am', 26, 20, None),
        (JOY, "VRy", DEV, 12, 'vd', 26, 20, None),
        (JOY, "SW", MUX, "C15", 'br', 26, 18, None)],
    'som': [
        (PCM, "SCK", PCM, "GND", 'pt', 26, 0, None),
        (PCM, "VIN", DEV, 4, 'vm', 22, 20, None),
        (PCM, "GND", DEV, 25, 'pt', 22, 20, None),
        (PCM, "BCK", DEV, 26, 'am', 26, 20, None),
        (PCM, "DIN", DEV, 27, 'vd', 26, 20, None),
        (PCM, "LCK", DEV, 29, 'az', 26, 20, None),
        (PCM, "VIN", AMP, "VCC +", 'vm', 22, 10, None),
        (PCM, "GND", AMP, "VCC −", 'pt', 22, 10, None),
        (PCM, "L", AMP, "IN L", 'br', 26, 10, None),
        (PCM, "R", AMP, "IN R", 'rx', 26, 10, None),
        (PCM, "G", AMP, "IN GND", 'pt', 26, 10, None),
        (AMP, "OUT L", JACK1, PONTA, 'br', 26, 20, None),
        (AMP, "OUT R", JACK1, ANEL, 'rx', 26, 20, None),
        (AMP, "OUT GND", JACK1, CORPO, 'pt', 26, 20, None)],
    'placa': [
        (PLACA, T3, DEV, 1, 'lj', 26, 25, None),
        (PLACA, TG, DEV, 9, 'pt', 26, 25, None),
        *[(PLACA, k(n), MUX, f"C{n - 1}", c, 26, 25, None) for n, c in zip(range(1, 8), ('mr', 'vm', 'lj', 'am', 'vd', 'az', 'rx'))],
        (PLACA, CLIQUE, MUX, "C15", 'br', 26, 25, None),
        (PLACA, DIVISOR, MUX, "C9", 'cz', 26, 25, None),
        (PLACA, BATERIA, CARGA, "BAT", 'vm', 26, 30, None),
        (PLACA, FONE, DEV, 36, 'am', 26, 25, None),
        (PLACA, FONE, JACK1, CONTATO, 'am', 26, 30, None),
        (PLACA, MIDI_E, DEV, 28, 'az', 26, 25, None),
        (PLACA, MIDI_S, JACK2, PONTA, 'az', 26, 30, None),
        (PLACA, MIDI_A, JACK2, ANEL, 'lj', 26, 30, None)],
    'midi': [(JACK2, CORPO, DEV, 34, 'pt', 26, 20, None)],
    'encoder': [
        (ENC, "+", PLACA, T3, 'lj', 26, 12, None),
        (ENC, "GND", PLACA, TG, 'pt', 26, 12, None),
        (ENC, "CLK", DEV, 37, 'am', 26, 30, None),
        (ENC, "DT", DEV, 33, 'vd', 26, 30, None),
        (ENC, "SW", DEV, 7, 'br', 26, 30, None)],
    'botoes': [
        (HOLD, "VCC", PLACA, T3, 'lj', 26, 15, None),
        (HOLD, "GND", PLACA, TG, 'pt', 26, 15, None),
        (HOLD, "OUT", DEV, 19, 'am', 26, 25, None),
        (SOM, "VCC", HOLD, "VCC", 'lj', 26, 4, None),
        (SOM, "GND", HOLD, "GND", 'pt', 26, 4, None),
        (SOM, "OUT", DEV, 18, 'vd', 26, 25, None),
        (MODO, "VCC", SOM, "VCC", 'lj', 26, 4, None),
        (MODO, "GND", SOM, "GND", 'pt', 26, 4, None),
        (MODO, "OUT", DEV, 16, 'az', 26, 25, None)],
    'tela': [
        (TELA, "VDD", PLACA, T3, 'lj', 26, 15, None),
        (TELA, "GND", PLACA, TG, 'pt', 26, 15, None),
        (TELA, "SDA", DEV, 3, 'az', 26, 25, None),
        (TELA, "SCK", DEV, 5, 'am', 26, 25, None),
        (FALANTE, "plugue", DEV, 'SPK', 'cz', 0, None, None)],
}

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
                     [(101.5, 36.4), (101.5, 66), (55.75, 66), (55.75, 64.23)], [(84.96, 66), (84.96, 64.23)], [(101.5, 61.69), (106.55, 61.69)],
                     [(71.0, 10.9), (71.0, 31.2), (67.18, 31.2)]],
     ("Um fio contínuo que toca um terminal de cada uma das sete chaves e a perna do segundo 100 kΩ.", "One continuous wire touching one terminal of each of the seven switches and a leg of the second 100 kΩ.")),
    *[(chr(66 + n), k(n), 'az', [[CHAVES[n - 1][1], NOS[n - 1]]],
       (f"Do outro terminal da chave {n} ao seu resistor de 10 kΩ.", f"From switch {n}’s other terminal to its 10 kΩ resistor.")) for n in range(1, 8)],
    ('J', DIVISOR, 'rx', [[(50.7, 10.9), (60.8, 10.9)]], ("Junta os dois resistores de 100 kΩ.", "Joins the two 100 kΩ resistors.")),
]
SAIDAS = [  # onde cada fio da placa sai: (x, y), sentido do rótulo, nome igual ao terminal em GRUPOS
    ((38, 61.7), T3), ((101.5, 64.2), TG), *[(NOS[n - 1], k(n)) for n in range(1, 8)], ((53.2, 38.8), CLIQUE),
    ((55.75, 10.9), DIVISOR), ((40.5, 10.9), BATERIA), ((98.9, 43.9), FONE),
    ((73.5, 10.9), MIDI_E), ((83.7, 10.9), MIDI_S), ((58.3, 69.3), MIDI_A),
]


def pt(v):
    return v[0] if isinstance(v, tuple) else v


def en(v):
    return v[1] if isinstance(v, tuple) else v


TODOS = [(g, f) for g, fs in GRUPOS.items() for f in fs]
TOTAL = len(TODOS)


def onde(peca, p):
    """Onde soldar, em palavras: o nome impresso e, na DEV-KIT, a fila e a posição do pino."""
    from pecas import escrito
    if peca == DEV and isinstance(p, int):
        n, fora, o = (p + 1) // 2, p % 2 == 0, escrito(p)
        ing = {1: 'st', 2: 'nd', 3: 'rd'}.get(n if n < 20 else n % 10, 'th')
        return (f"pino “{o}”, {n}º da esquerda na fila {'de fora' if fora else 'de dentro'}", f"pin “{o}”, {n}{ing} from the left in the {'outer' if fora else 'inner'} row")
    if p == 'SPK':
        return ("conector “SPK”", "“SPK” connector")
    if p == 'plugue':
        return ("plugue", "plug")
    if peca == BAT:
        return (f"fio {'vermelho (+)' if p == '+' else 'preto (−)'} do conector", f"connector’s {'red (+)' if p == '+' else 'black (−)'} lead")
    if peca == CHAVE:
        return (f"terminal de {'cima' if p == '1' else 'baixo'} (tanto faz qual)", f"{'upper' if p == '1' else 'lower'} terminal (either way round)")
    if peca in (PLACA, JACK1, JACK2):
        return (pt(p), en(p))
    limpo = p.rstrip('¹²³')
    return (f"“{limpo}”", f"“{limpo}”")


def descrever(f):
    """Como é o fio (cor, bitola e comprimento) ou a peça que vai no lugar dele."""
    a, _, b, _, cor, awg, cm, meio = f
    nome = CORES[cor][1]
    if meio:
        o = "capacitor" if 'nF' in meio else "resistor"
        return (f"{o.capitalize()} de {meio}", f"{meio.replace(',', '.')} {o}")
    if f[1] == 'plugue':
        return ("Cabo do próprio alto-falante, só encaixar", "The speaker’s own cable, just plug it in")
    if a == b:
        return (f"Ponte curta, fio {nome[0]}", f"Short {nome[1]} bridge")
    if a == BAT:
        return (f"Fio {nome[0]} do próprio conector", f"The connector’s own {nome[1]} lead")
    return (f"Fio {nome[0]}, {awg} AWG, {cm} cm", f"{nome[1].capitalize()} wire, {awg} AWG, {cm} cm")


def conferir():
    """Cada pino do conector recebe um fio só, cada GPIO é o que `pinagem.LIGACAO` manda e cada terminal existe na peça."""
    from pecas import PECAS, pinos_placa
    from pinagem import LIGACAO
    usos, erros = {}, []
    for g, f in TODOS:
        for peca, p in ((f[0], f[1]), (f[2], f[3])):
            if pt(p) not in (pinos_placa() if peca == PLACA else PECAS[peca]['pinos']) and p not in (PECAS[peca]['pinos'] or ()):
                erros.append(f'{g}: {peca} não tem o terminal {pt(p)}')
        if f[0] == f[2] and f[1] == f[3]:
            erros.append(f'{g}: as duas pontas em {f[:2]}')
        if isinstance(f[3], int):
            if f[3] in usos:
                erros.append(f'pino {f[3]}: dois fios')
            usos[f[3]] = f
    quem = {'CD74HC4067': MUX, 'KY-023': JOY, 'KY-040': ENC, 'GY-PCM5102': PCM, 'OLED + codec': TELA, 'HW-189': USB}
    for mod, sinais, gpios, pinos, _ in LIGACAO:
        for sinal, p in zip(sinais.split(', '), pinos) if mod in quem else ():
            sinal = {'D−': 'DN2', 'D+': 'DP2', 'SCL': 'SCK'}.get(sinal, sinal)
            f = usos.get(p, (None, None))
            if f[0] != quem[mod] or f[1] != sinal:
                erros.append(f'pino {p}: esperado {mod} {sinal}, achado {f[:2]}')
    for p, peca, gpio in ((19, HOLD, 'GPIO3'), (18, SOM, 'GPIO4'), (16, MODO, 'GPIO5'), (28, PLACA, 'GPIO25'), (36, PLACA, 'GPIO46')):
        if HEADER[p] != gpio or usos.get(p, (None,))[0] != peca:
            erros.append(f'pino {p}: esperado {gpio} em {peca}')
    for p, f in usos.items():  # cor da alimentação: vermelho 5 V, laranja 3V3, preto GND
        certo = {'5V': 'vm', '3V3': 'lj', 'GND': 'pt'}.get(HEADER[p])
        if (certo or f[4]) != f[4] or (not certo and f[4] in ('vm', 'lj', 'pt')):
            erros.append(f'{f[:2]}: cor {f[4]} no pino {p} ({HEADER[p]})')
    from pecas import escrito
    serig = {'GPIO7': 'SDA', 'GPIO8': 'SCL', 'GPIO37': 'TXD', 'GPIO38': 'RXD'}
    for p, g in HEADER.items():  # o que está impresso na placa, lido da foto, contra a tabela do fabricante
        if escrito(p) != serig.get(g, g.replace('GPIO', '')):
            erros.append(f'pino {p}: impresso {escrito(p)}, tabela {g}')
    return erros


def metros():
    """Comprimento total por bitola, com 15 % de sobra."""
    m = {}
    for _, f in TODOS:
        m[f[5]] = m.get(f[5], 0) + (f[6] or 0)
    return {a: c * 1.15 / 100 for a, c in m.items() if a}


if __name__ == '__main__':
    for x in conferir():
        print(x)
    print(TOTAL, 'fios', {a: f'{m:.1f} m' for a, m in metros().items()})
