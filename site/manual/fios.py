"""A fiação, fio a fio: a única fonte do diagrama.

Cada fio tem as duas pontas (peça, nome impresso no terminal), a cor e a bitola. `conferir()` compara cada pino usado com
`hardware/cad/pinagem.py` e recusa terminal repetido sem motivo. As posições no bloco das teclas (mm na cavidade da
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
    'DEV': "DEV-KIT", 'PLACA': ("Bloco das teclas (visto por baixo)", "Key block (seen from below)"), 'MUX': ("Multiplexador", "Multiplexer"),
    'USB': "USB-C (HW-189)", 'CARGA': ("Carregador (MH-CD42)", "Charger (MH-CD42)"), 'PCM': ("Conversor de som (PCM5102)", "Audio converter (PCM5102)"),
    'AMP': ("Amplificador de fone (TDA1308)", "Headphone amp (TDA1308)"), 'JOY': "Joystick", 'ENC': "Encoder", 'TELA': ("Tela", "Screen"),
    'JACK1': ("Jack do fone, por baixo", "Phones jack, from below"), 'JACK2': ("Jack MIDI, por baixo", "MIDI jack, from below"),
    'CHAVE': ("Liga/desliga", "Power switch"), 'BAT': ("Bateria", "Battery"), 'HOLD': ("Botão HOLD", "HOLD button"), 'SOM': ("Botão SOM", "SOUND button"),
    'MODO': ("Botão MODO", "MODE button"), 'FAL': ("Alto-falante", "Speaker"),
}
DEV, PLACA, MUX, USB, CARGA, PCM, AMP, JOY, ENC, TELA = 'DEV', 'PLACA', 'MUX', 'USB', 'CARGA', 'PCM', 'AMP', 'JOY', 'ENC', 'TELA'
JACK1, JACK2, CHAVE, BAT, HOLD, SOM, MODO, FALANTE = 'JACK1', 'JACK2', 'CHAVE', 'BAT', 'HOLD', 'SOM', 'MODO', 'FAL'
PONTA, ANEL, CORPO, CONTATO = ("ponta", "tip"), ("anel", "ring"), ("corpo", "sleeve"), ("contato", "contact")
TG = ("terminal preto da chave 2 (GND)", "black terminal of switch 2 (GND)")
PRETO = ("fio preto das sete chaves (GND)", "black wire of the seven switches (GND)")
DIVISOR, BATERIA = ("emenda dos dois resistores de 100 kΩ", "joint of the two 100 kΩ resistors"), ("ponta livre do resistor de 100 kΩ", "free leg of the 100 kΩ resistor")
MIDI_E, MIDI_S = ("resistor de 10 Ω, perna de cá", "10 Ω resistor, near leg"), ("resistor de 10 Ω, outra perna", "10 Ω resistor, other leg")
MIDI_V, MIDI_A = ("resistor de 33 Ω, perna de cá", "33 Ω resistor, near leg"), ("resistor de 33 Ω, outra perna", "33 Ω resistor, other leg")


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
        (AMP, "OUT GND", JACK1, CORPO, 'pt', 26, 20, None),
        (JACK1, CONTATO, DEV, 36, 'am', 26, 25, None)],
    'placa': [
        (PLACA, TG, DEV, 9, 'pt', 26, 25, None),
        *[(PLACA, k(n), MUX, f"C{n - 1}", c, 26, 25, None) for n, c in zip(range(1, 8), ('mr', 'vm', 'lj', 'am', 'vd', 'az', 'rx'))],
        (PLACA, DIVISOR, MUX, "C9", 'cz', 26, 25, None),
        (PLACA, BATERIA, CARGA, "BAT", 'vm', 26, 30, None),
        (PLACA, MIDI_E, DEV, 28, 'az', 26, 25, None),
        (PLACA, MIDI_S, JACK2, PONTA, 'az', 26, 30, None),
        (PLACA, MIDI_V, JOY, "+5V", 'lj', 26, 20, None),
        (PLACA, MIDI_A, JACK2, ANEL, 'lj', 26, 30, None)],
    'midi': [(JACK2, CORPO, DEV, 34, 'pt', 26, 20, None)],
    'encoder': [
        (ENC, "+", DEV, 1, 'lj', 26, 30, None),
        (ENC, "GND", DEV, 30, 'pt', 26, 30, None),
        (ENC, "CLK", DEV, 37, 'am', 26, 30, None),
        (ENC, "DT", DEV, 33, 'vd', 26, 30, None),
        (ENC, "SW", DEV, 7, 'br', 26, 30, None)],
    'botoes': [
        (HOLD, "VCC", ENC, "+", 'lj', 26, 15, None),
        (HOLD, "GND", ENC, "GND", 'pt', 26, 15, None),
        (HOLD, "OUT", DEV, 19, 'am', 26, 25, None),
        (SOM, "VCC", HOLD, "VCC", 'lj', 26, 4, None),
        (SOM, "GND", HOLD, "GND", 'pt', 26, 4, None),
        (SOM, "OUT", DEV, 18, 'vd', 26, 25, None),
        (MODO, "VCC", SOM, "VCC", 'lj', 26, 4, None),
        (MODO, "GND", SOM, "GND", 'pt', 26, 4, None),
        (MODO, "OUT", DEV, 16, 'az', 26, 25, None)],
    'tela': [
        (TELA, "VDD", MODO, "VCC", 'lj', 26, 15, None),
        (TELA, "GND", MODO, "GND", 'pt', 26, 15, None),
        (TELA, "SDA", DEV, 3, 'az', 26, 25, None),
        (TELA, "SCK", DEV, 5, 'am', 26, 25, None),
        (FALANTE, "plugue", DEV, 'SPK', 'cz', 0, None, None)],
}

# A bancada, antes de soldar: (peça, terminal, destino). Destino: pino da DEV-KIT, '3V3' ou 'GND' (as duas trilhas da
# protoboard, alimentadas pelos pinos de TRILHAS), ou (peça, terminal). `conferir()` exige a mesma ligação do aparelho pronto.
TRILHAS = {'3V3': 1, 'GND': 6}
BANCADA = {
    'solta': [
        (TELA, "VDD", '3V3'), (TELA, "GND", 'GND'), (TELA, "SCK", 5), (TELA, "SDA", 3),
        (ENC, "+", '3V3'), (ENC, "GND", 'GND'), (ENC, "CLK", 37), (ENC, "DT", 33), (ENC, "SW", 7),
        (HOLD, "VCC", '3V3'), (HOLD, "GND", 'GND'), (HOLD, "OUT", 19),
        (SOM, "VCC", '3V3'), (SOM, "GND", 'GND'), (SOM, "OUT", 18),
        (MODO, "VCC", '3V3'), (MODO, "GND", 'GND'), (MODO, "OUT", 16),
        (JOY, "+5V", '3V3'), (JOY, "GND", 'GND'), (JOY, "VRx", 11), (JOY, "VRy", 12),
        (FALANTE, "plugue", 'SPK')],
    'mux': [
        (MUX, "VCC", '3V3'), (MUX, "GND", 'GND'), (MUX, "EN", 'GND'), (MUX, "SIG", 13),
        (MUX, "S0", 23), (MUX, "S1", 22), (MUX, "S2", 24), (MUX, "S3", 21), (JOY, "SW", (MUX, "C15"))],
    'pcm': [
        (PCM, "VIN", 4), (PCM, "GND", 'GND'), (PCM, "SCK", 'GND'), (PCM, "BCK", 26), (PCM, "DIN", 27), (PCM, "LCK", 29)],
}

# O bloco das teclas: letra, nome, cor, traçados (x, y) na cavidade, visto por cima.
RES = [((43.1, 11.5), (55.1, 11.5)), ((43.1, 16.6), (55.1, 16.6)), ((65.0, 13.4), (77.0, 13.4)), ((83.8, 13.4), (104.3, 13.4))]  # 100 kΩ, 100 kΩ, 10 Ω, 33 Ω: pontas nos berços
CHAVES = [((44.32, 31.2), (50.67, 33.74)), ((55.75, 64.23), (49.4, 61.69)), ((67.18, 31.2), (73.53, 33.74)), ((84.96, 64.23), (78.61, 61.69)),
          ((90.04, 31.2), (96.39, 33.74)), ((106.55, 61.69), (109.09, 55.34)), ((112.9, 31.2), (119.25, 33.74))]  # (GND, sinal)
POSTES = [(48.13, 28.66), (53.21, 59.15), (70.99, 28.66), (82.42, 59.15), (93.85, 28.66), (111.63, 59.15), (116.71, 28.66)]  # pino central
INTERNAS = [
    ('A', PRETO, 'pt', [[(112.9, 31.2), (39.6, 31.2), (39.6, 64.23), (84.96, 64.23), (104, 64.23), (106.55, 61.69)]],
     ("Um fio contínuo que toca um terminal de cada uma das sete chaves.", "One continuous wire touching one terminal of each of the seven switches.")),
    ('B', ("GND da medida da bateria", "GND of the battery reading"), 'pt', [[(43.1, 16.6), (41.5, 19), (41.5, 29), (44.32, 31.2)]],
     ("Da perna livre do segundo resistor de 100 kΩ ao terminal preto da chave 1.", "From the free leg of the second 100 kΩ resistor to switch 1’s black terminal.")),
    ('C', DIVISOR, 'rx', [[(55.1, 11.5), (55.1, 16.6)]], ("Junta os dois resistores de 100 kΩ.", "Joins the two 100 kΩ resistors.")),
]
SAIDAS = [  # onde cada fio do bloco sai: (x, y), nome igual ao terminal em GRUPOS
    (CHAVES[1][0], TG), *[(CHAVES[n - 1][1], k(n)) for n in range(1, 8)], (RES[1][1], DIVISOR), (RES[0][0], BATERIA),
    (RES[2][0], MIDI_E), (RES[2][1], MIDI_S), (RES[3][0], MIDI_V), (RES[3][1], MIDI_A),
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
    for p, peca, gpio in ((19, HOLD, 'GPIO3'), (18, SOM, 'GPIO4'), (16, MODO, 'GPIO5'), (28, PLACA, 'GPIO25'), (36, JACK1, 'GPIO46')):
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
    return erros + conferir_bancada()


def conferir_bancada():
    """Cada ligação da protoboard é a mesma do aparelho pronto: o sinal no mesmo pino, a alimentação na mesma tensão."""
    rede = {}  # união dos terminais ligados por fio (não por resistor ou capacitor)

    def raiz(x):
        while rede.setdefault(x, x) != x:
            x = rede[x]
        return x
    for _, f in TODOS:
        if not f[7]:
            rede[raiz(f[:2])] = raiz(f[2:4])
    erros = [f'bancada: o pino {p} não é {v}' for v, p in TRILHAS.items() if HEADER[p] != v]
    vistos = set()
    for g, l in BANCADA.items():
        for peca, p, d in l:
            if (peca, p) in vistos:
                erros.append(f'bancada {g}: {peca} {p} repetido')
            vistos.add((peca, p))
            alvos = [(DEV, n) for n, v in HEADER.items() if v == d] if d in TRILHAS else [d if isinstance(d, tuple) else (DEV, d)]
            if raiz((peca, p)) not in {raiz(x) for x in alvos}:
                erros.append(f'bancada {g}: {peca} {p} não vai a {d} no aparelho')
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
