"""As peças do diagrama de fiação, desenhadas a partir das fotos dos produtos comprados.

Tudo na mesma escala: 36 unidades = 2,54 mm (o passo dos pinos). Cada pino cai na grade de 12 unidades em que
`rotas.py` passa os fios, o que desloca um furo em até 0,4 mm em relação à foto. Nada aqui copia as fotos: elas serviram
para medir furos e ler os nomes impressos. `PECAS[id]['pinos']` = {nome impresso: (x, y, lado por onde o fio sai)}.
"""
import html

U = 36 / 2.54
e = html.escape
SERIG = '#f3f1ea'


def rc(x, y, w, h, f, r=0, extra=''):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{f}"' + (f' rx="{r:g}"' if r else '') + f' {extra}/>'


def ci(x, y, r, f, extra=''):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{f}" {extra}/>'


def li(d, cor, w=2, extra=''):
    return f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{w:g}" {extra}/>'


def T(s, x, y, t=17, a='middle', f=SERIG, rot=0, giro=0, peso=500):
    """Texto impresso na placa. `giro` = rotação da peça: a 180° o texto é desvirado para continuar legível."""
    if giro == 180:
        rot, a = rot + 180, {'start': 'end', 'end': 'start'}.get(a, a)
    tr = f' transform="rotate({rot} {x:g} {y:g})"' if rot % 360 else ''
    return f'<text x="{x:g}" y="{y + t * .36:.1f}" font-size="{t:g}" font-weight="{peso}" text-anchor="{a}" fill="{f}"{tr}>{e(s)}</text>'


def pad(x, y, quadrado=False, furo='#fff9', r=12):
    b = rc(x - r, y - r, 2 * r, 2 * r, 'url(#prata)', 2) if quadrado else ci(x, y, r, 'url(#prata)')
    return b + ci(x, y, r * .5, '#2b2926')


def furo(x, y, r=22, anel='#d9d6ce'):
    return ci(x, y, r + 7, anel) + ci(x, y, r, 'var(--ground,#ece3d3)', 'stroke="#0003" stroke-width="2"')


def smd(x, y, w=26, h=14, cor='#8a6a50', vert=False):
    """Resistor ou capacitor de superfície, com os dois contatos."""
    if vert:
        return rc(x - h / 2, y - w / 2, h, w, '#cfccc4', 1) + rc(x - h / 2, y - w / 2 + 6, h, w - 12, cor)
    return rc(x - w / 2, y - h / 2, w, h, '#cfccc4', 1) + rc(x - w / 2 + 6, y - h / 2, w - 12, h, cor)


def chip(x, y, w, h, n, lados='tb', nome='', giro=0):
    s = ''
    for i in range(n):
        if 't' in lados:
            p = x + (i + .5) * w / n
            s += rc(p - w / n * .25, y - 10, w / n * .5, h + 20, '#c9c6be')
        else:
            p = y + (i + .5) * h / n
            s += rc(x - 14, p - h / n * .22, w + 28, h / n * .44, '#c9c6be')
    return s + rc(x, y, w, h, '#232223', 3) + rc(x + 3, y + 3, w - 6, 4, '#ffffff1c') + (T(nome, x + w / 2, y + h / 2, 12, f='#8f8c86', giro=giro) if nome else '')


def pcb(w, h, cor, r=6):
    return rc(4, 6, w, h, '#0c0b0b33', r) + rc(0, 0, w, h, cor, r) + rc(1.5, 1.5, w - 3, h - 3, 'none', r, 'stroke="#ffffff26" stroke-width="2"')


def barra(pinos, x_placa, y0=None):
    """Barra de pinos em ângulo na borda esquerda: o fio é soldado na ponta de cada pino."""
    ys = [y for _, y in pinos]
    s = rc(x_placa, min(ys) - 18, 34, max(ys) - min(ys) + 36, '#1c1b1c', 3)
    for x, y in pinos:
        s += rc(x - 10, y - 4.5, x_placa + 22 - x + 10, 9, 'url(#prata)', 2)
    return s


# ---------------------------------------------------------------------------------------------------------- DEV-KIT
FORA = ['5V', '5V', 'GND', 'TXD', 'RXD', '22', 'GND', '5', '4', 'GND', '1', '36', '32', '25', 'GND', '54', 'GND', '46', '27', '45']
DENTRO = ['3V3', 'SDA', 'SCL', '23', 'GND', '21', '20', '6', '3V3', '3', '2', '0', 'GND', '24', '33', '26', '48', '53', '47', 'GND']


def pino_dev(p):
    """Pino do conector de 40 (numeração da placa) -> posição no desenho. Pares = fila de fora (da borda)."""
    return 120 + (p - 1) // 2 * 36, 24 if p % 2 == 0 else 60


def escrito(p):
    """O que está impresso na placa ao lado do pino."""
    return (FORA if p % 2 == 0 else DENTRO)[(p - 1) // 2]


def usb_a(x, y, w, h):
    return rc(x, y, w, h, 'url(#aco)', 5, 'stroke="#8d8a84" stroke-width="2"') + li(f'M{x + 66} {y + 52}H{x + w - 8}M{x + 66} {y + h - 52}H{x + w - 8}', '#8d8a84', 12) + rc(x + 14, y + 12, 6, h - 24, '#0003')


def dev(giro=0, corte=None):
    P = '#171718'
    s = rc(4, 6, 1200, 792, '#0c0b0b33', 42) + rc(0, 0, 1200, 792, P, 42)
    s += ''.join(furo(x, y, 24) for x, y in ((49, 49), (860, 49), (49, 743), (860, 743)))
    s += rc(98, 4, 728, 78, '#0b0b0c', 3, 'stroke="#e9e6de" stroke-width="2.5"')
    for i in range(20):
        x = 120 + i * 36
        for y in (24, 60):
            s += rc(x - 15, y - 15, 30, 30, '#232324', 5) + rc(x - 6, y - 6, 12, 12, 'url(#ouro)', 2)
        s += T(FORA[i], x, 100, 15) + T(DENTRO[i], x, 122, 15)
    if corte and corte < 160:
        return s
    # modulo ESP32-P4
    s += rc(224, 166, 372, 372, '#23211d', 4)
    for i in range(22):
        k = 238 + i * 16
        for q in (rc(k - 4, 166, 9, 12, '#b98f45'), rc(k - 4, 526, 9, 12, '#b98f45'), rc(224, k - 58, 12, 9, '#b98f45'), rc(584, k - 58, 12, 9, '#b98f45')):
            s += q
    s += f'<path d="M322 190H572V514H248V276H322Z" fill="url(#aco)" stroke="#8d8a84" stroke-width="2"/>' + li('M258 206H308V262M276 206V244M292 206V244', '#d8d5cd', 7)
    s += T('ESP32-P4-Module', 400, 320, 28, f='#f8f6f0', peso=700) + T('ESP32-P4-Module-DEV-KIT', 410, 572, 22, peso=700)
    # borda esquerda
    s += rc(4, 110, 28, 84, '#c53227', 2) + rc(4, 98, 28, 14, '#d8d5cd') + rc(4, 190, 28, 14, '#d8d5cd')
    for y, h, t in ((272, 96, 'C6_UART'), (388, 66, '')):
        s += rc(8, y, 46, h, 'url(#creme)', 4) + rc(20, y + 12, 18, h - 24, '#cfc7b1')
        s += T(t, 50, y - 16, 15) if t else ''
    for y, t in ((486, 'BOOT'), (576, 'RST')):
        s += rc(-2, y, 44, 64, '#2c2b2c', 4, 'stroke="#6d6a66" stroke-width="2"') + rc(-12, y + 18, 14, 28, '#0b0b0b', 2) + T(t, 52, y + 32, 15, 'start')
    s += rc(116, 500, 72, 88, '#7d7671', 8) + T('4R7', 152, 544, 20, f='#3c3835', rot=-90)
    for x, t in ((92, 'USB TO UART'), (318, 'USB')):
        s += rc(x, 702, 130, 116, 'url(#aco)', 14, 'stroke="#8d8a84" stroke-width="2"') + T(t, x + 65, 680, 15)
    s += rc(240, 742, 62, 50, 'url(#creme)', 4) + T('RTC', 271, 728, 14)
    for y, t in ((636, 'I3C'), (740, 'I2C')):
        s += rc(476, y, 92, 50, 'url(#creme)', 4) + rc(488, y + 14, 68, 20, '#cfc7b1') + T(t, 522, y - 14, 14)
    for x in (648, 756):
        s += rc(x, 490, 48, 300, '#101011', 3, 'stroke="#55534f" stroke-width="2"')
        s += ''.join(rc(x - 8 + 56 * k, 510 + i * 13, 8, 6, '#c9c6be') for i in range(21) for k in (0, 1))
    s += T('DISPLAY', 612, 690, 15, rot=-90) + T('CAMERA', 834, 552, 15, rot=-90)
    # centro e direita
    s += T('Waveshare', 846, 312, 20) + chip(678, 414, 64, 64, 6, 'tb') + chip(818, 372, 58, 58, 6, 'tb') + rc(690, 332, 56, 40, 'url(#aco)', 4)
    s += ''.join(smd(x, y) for x, y in ((690, 170), (770, 170), (682, 208), (760, 208), (840, 178), (880, 178), (840, 196), (880, 196), (680, 284), (700, 284)))
    s += rc(930, 16, 44, 54, '#c9c6be', 4) + ci(952, 44, 5, '#33312e') + T('MIC', 952, 84, 14)
    s += rc(912, 112, 62, 116, 'url(#creme)', 5) + rc(926, 140, 34, 60, '#cfc7b1', 2) + T('SPK', 944, 244, 17)
    s += ''.join(rc(950, y, 46, 32, '#e6c81e', 3) for y in (380, 412, 448)) + T('HOST', 946, 362, 15) + T('DEVICE', 946, 506, 15)
    s += rc(838, 620, 74, 70, '#0b0b0c', 4) + ''.join(rc(x - 5, y - 5, 10, 10, 'url(#ouro)') for x in (858, 892) for y in (638, 672)) + T('PoE', 874, 604, 15)
    s += usb_a(1000, 18, 248, 200) + usb_a(1000, 280, 248, 200)
    s += rc(950, 540, 302, 232, 'url(#aco)', 4, 'stroke="#8d8a84" stroke-width="2"') + T('RJ45', 1100, 656, 24, f='#7a7772')
    return s


# ---------------------------------------------------------------------------------------------------------- módulos
def mux(giro=0):
    s = pcb(252, 576, '#1668a6')
    for i in range(16):
        y = 24 + i * 36
        x2 = 112 + (i if i < 8 else 15 - i) * 5
        s += li(f'M12 {y}H{x2 - 8}L{x2} {y + (8 if i < 8 else -8)}V{238 if i < 8 else 352}', '#4f9bd1', 2)
    s += ''.join(li(f'M240 {168 + i * 36}H{186 + i % 2 * 8}V{238 if i < 3 else 352}', '#4f9bd1', 2) for i in range(8))
    s += furo(214, 36, 24, '#1668a6') + furo(214, 540, 24, '#1668a6')
    s += chip(72, 236, 112, 110, 12, 'tb', 'HP4067', giro) + smd(160, 196, vert=True) + smd(166, 416, vert=True)
    for i in range(16):
        y = 24 + i * 36
        s += pad(12, y) + T(f'C{15 - i}', 30, y, 18, 'start', giro=giro)
    for i, n in enumerate(MUX_D):
        y = 168 + i * 36
        s += pad(240, y, n == 'GND') + T(n, 224, y, 18, 'end', giro=giro)
    return s + T('16-Channel', 122, 474, 19, giro=giro) + T('Analog', 122, 496, 17, giro=giro) + T('Multiplexer', 122, 516, 17, giro=giro)


MUX_D = ['SIG', 'S3', 'S2', 'S1', 'S0', 'EN', 'VCC', 'GND']


def hw189(giro=0):
    s = pcb(312, 252, '#0f8a56')
    s += rc(-8, 62, 112, 128, 'url(#aco)', 10, 'stroke="#8d8a84" stroke-width="2"') + ''.join(rc(104, 70 + i * 9.6, 16, 5, '#d8d5cd') for i in range(12))
    s += rc(184, 14, 76, 224, 'none', 0, f'stroke="{SERIG}" stroke-width="2.5"') + ci(132, 34, 7, '#d8d5cd') + T('0712', 46, 226, 16, giro=giro)
    for i, (a, b) in enumerate(zip(HW_E, HW_D)):
        y = 36 + i * 36
        s += pad(204, y, i == 0) + pad(240, y) + T(a.rstrip('¹'), 180, y, 16, 'end', giro=giro) + T(b, 264, y, 16, 'start', giro=giro)
    return s


HW_E, HW_D = ['VCC', 'CC1', 'DP1', 'DN1', 'SUB1', 'GND¹'], ['VCC', 'SBU2', 'DN2', 'DP2', 'CC2', 'GND']


def cd42(giro=0):
    """Face dos componentes. Os nomes ficam impressos no verso; aqui vão ao lado dos furos para não errar."""
    s = pcb(360, 228, '#1b1a1b', 3)
    for i, n in enumerate(('VIN', 'GND', 'GND', 'BAT', 'GND', 'OUT-5V')):
        y = 24 + i * 36
        ret = n in ('VIN', 'BAT', 'OUT-5V')
        s += (rc(3, y - 12, 38, 24, 'url(#ouro)', 2) if ret else rc(3, y - 13, 38, 26, 'url(#ouro)', 13)) + ci(24, y, 7, '#2b2926') + T(n, 48, y, 16, 'start', giro=giro)
    s += rc(116, 74, 98, 96, '#8f8782', 6, 'stroke="#d8d5cd" stroke-width="3"') + T('1R0', 165, 122, 30, f='#35312e', giro=giro)
    s += chip(234, 82, 50, 74, 4, 'lr') + ''.join(smd(x, y, 56, 26, '#6d4430') for x, y in ((158, 28), (212, 62), (232, 176), (232, 206), (158, 206)))
    s += rc(258, 6, 72, 34, '#cfc3ad', 4) + rc(280, -16, 28, 24, '#55524e', 2) + T('KEY', 336, 56, 12, giro=giro)
    return s + ''.join(rc(322, 76 + i * 28, 30, 16, '#d9e4da', 2) for i in range(4))


def pcm(giro=0):
    s = pcb(444, 240, '#5b2a78', 8)
    s += li('M140 100H90L36 60M140 120H36M140 140H90L36 132M280 100H320L396 40M280 120H310L324 40', '#7d49a0', 2)
    s += chip(146, 92, 80, 92, 12, 'lr', 'PCM5102A', giro) + chip(172, 52, 30, 26, 3, 'tb') + chip(172, 204, 30, 22, 3, 'tb')
    s += ''.join(smd(x, y, vert=v) for x, y, v in ((130, 62, 1), (214, 62, 1), (236, 62, 1), (272, 70, 0), (272, 88, 0), (272, 106, 0), (272, 126, 0), (272, 156, 0), (272, 178, 0), (272, 200, 0), (92, 148, 0), (92, 168, 0), (92, 188, 0), (92, 208, 0), (214, 208, 1), (236, 208, 1)))
    s += rc(342, 60, 92, 168, '#161617', 6) + rc(352, 226, 72, 34, '#161617', 5) + rc(346, 72, 84, 42, 'url(#ouro)', 3) + rc(312, 66, 34, 18, 'url(#ouro)') + rc(312, 144, 50, 18, 'url(#ouro)') + rc(312, 202, 50, 18, 'url(#ouro)') + T('LINE OUT', 438, 120, 13, rot=90)
    for i, n in enumerate(PCM_E):
        s += pad(24, 24 + i * 36) + T(n, 42, 24 + i * 36, 17, 'start', giro=giro)
    for i, n in enumerate(PCM_C):
        s += pad(108 + i * 36, 24) + T(n, 108 + i * 36, 48, 17, giro=giro)
    return s


PCM_E, PCM_C = ['SCK', 'BCK', 'DIN', 'LCK', 'GND', 'VIN'], ['1', '2', '3', '4', '', 'G', 'R', 'G', 'L']


def tda(giro=0):
    s = pcb(288, 288, '#c9261d', 3) + li('M168 24C130 30 110 60 108 100M240 24C262 40 260 90 250 110M168 264C140 240 150 220 160 210M240 264C250 240 250 220 240 210', '#96170f', 14)
    s += furo(41, 41, 25) + rc(156, 112, 60, 78, '#1f1e1f', 3) + ''.join(rc(x, 120 + i * 18, 26, 9, '#d8d5cd', 4) for i in range(4) for x in (130, 216)) + T('TDA1308', 186, 151, 13, f='#8f8c86', rot=-90)
    for x, y, v, c in ((109, 54, 1, '#8a7a66'), (156, 64, 0, '#222'), (140, 94, 0, '#8a7a66'), (192, 94, 0, '#222'), (243, 80, 0, '#8a7a66'), (99, 114, 1, '#222'), (99, 164, 1, '#222'), (264, 124, 1, '#222'), (264, 176, 1, '#222'), (95, 216, 1, '#8a7a66'), (125, 216, 1, '#8a7a66'), (162, 211, 0, '#8a7a66'), (216, 211, 0, '#8a7a66')):
        s += rc(x - (12 if v else 20), y - (20 if v else 12), 24 if v else 40, 40 if v else 24, 'none', 0, f'stroke="{SERIG}" stroke-width="2"') + smd(x, y, 28, 14, c, bool(v))
    for x, n in ((168, 'R'), (204, 'GND'), (240, 'L')):
        s += pad(x, 24) + pad(x, 264) + T(n, x, 48, 15, giro=giro) + T(n, x, 240, 15, giro=giro)
    s += pad(36, 192) + pad(36, 228) + T('+', 12, 192, 24, giro=giro) + T('−', 12, 228, 24, giro=giro)
    return s + T('VCC', 42, 166, 18, giro=giro) + T('IN', 270, 48, 20, giro=giro) + T('OUT', 264, 238, 17, giro=giro)


def joy(giro=0):
    s = pcb(480, 372, '#1a1a1b', 4) + ''.join(furo(x, y, 22) for x, y in ((52, 44), (434, 44), (52, 328), (434, 328)))
    s += rc(150, 84, 250, 212, 'url(#aco)', 6, 'stroke="#8d8a84" stroke-width="2"') + rc(400, 112, 34, 150, '#202021', 8) + rc(196, 50, 150, 36, '#202021', 8)
    s += rc(214, 290, 120, 46, '#d8d5cd', 6) + rc(250, 302, 48, 24, '#1b1b1c', 4)
    s += ci(275, 190, 140, '#0c0b0b55') + ci(275, 186, 138, '#242425') + ci(275, 182, 102, '#303032') + ci(275, 182, 96, '#39393b') + ci(250, 156, 46, '#ffffff0d')
    s += barra([(-84, 120 + i * 36) for i in range(5)], 2)
    return s + ''.join(T(n, 42, 120 + i * 36, 17, 'start', giro=giro) for i, n in enumerate(('GND', '+5V', 'VRx', 'VRy', 'SW')))


def enc(giro=0):
    s = pcb(372, 264, '#1a1a1b', 4) + furo(52, 28, 16) + furo(250, 28, 16)
    s += rc(134, 52, 176, 172, 'url(#aco)', 6, 'stroke="#8d8a84" stroke-width="2"') + rc(126, 80, 10, 116, '#1d9a7c')
    s += '<path d="M222 76L276 107V169L222 200L168 169V107Z" fill="#b9b6af" stroke="#7d7a75" stroke-width="2"/>' + ci(222, 138, 44, '#d6d3cb', 'stroke="#8d8a84" stroke-width="2"') + ci(222, 138, 36, '#efece5') + li('M192 158H252', '#9a978f', 4)
    s += barra([(-84, 60 + i * 36) for i in range(5)], 2)
    return s + ''.join(T(n, 42, 60 + i * 36, 17, 'start', giro=giro) for i, n in enumerate(('GND', '+', 'SW', 'DT', 'CLK')))


def btn(giro=0, capa='#d92a20'):
    s = pcb(276, 192, '#17639c', 2) + rc(80, 6, 174, 180, '#1b1b1c', 8) + ''.join(rc(x, y, 18, 18, '#d8d5cd', 5) for x in (64, 252) for y in (44, 124))
    s += ci(168, 98, 94, '#0c0b0b44') + ci(168, 94, 94, capa) + ci(168, 94, 80, 'none', 'stroke="#ffffff40" stroke-width="4"')
    s += barra([(-72, 48 + i * 36) for i in range(3)], 8)
    return s + T('VCC', 32, 17, 17, giro=giro) + T('GND', 32, 154, 17, giro=giro) + T('OUT', 58, 84, 15, rot=90, giro=giro)


def oled(giro=0):
    s = pcb(504, 480, '#1b5fa0', 4) + ''.join(furo(x, y, 18) for x, y in ((36, 36), (468, 36), (36, 444), (468, 444)))
    s += rc(8, 88, 488, 326, '#0e0f13', 4) + rc(8, 362, 488, 52, '#2b2d35') + rc(180, 414, 140, 44, '#b98f2a', 3) + rc(190, 420, 120, 28, '#141416')
    s += T('OpenChord', 252, 190, 50, f='#59d0ec', peso=700) + T('C   Dm   Em   F   G', 252, 262, 30, f='#59d0ec') + li('M60 310H444', '#59d0ec', 4)
    for i, n in enumerate(('VDD', 'GND', 'SCK', 'SDA')):
        s += pad(192 + i * 36, 24) + T(n, 192 + i * 36, 54, 16, giro=giro)
    return s


# ------------------------------------------------------------------------------------------------- painel e energia
def jack(giro=0):
    """Visto por baixo, do lado dos terminais, com a boca à esquerda (desenho XKB PJ-324M0)."""
    s = rc(-52, 42, 56, 84, 'url(#aco)', 4) + ''.join(li(f'M{x} 42V126', '#8d8a84', 2) for x in range(-46, 0, 8)) + rc(-34, 28, 20, 112, '#b9b6af', 3, 'stroke="#7d7a75" stroke-width="2"')
    s += rc(4, 6, 204, 168, '#0c0b0b33', 8) + rc(0, 0, 204, 168, '#201f21', 8) + rc(8, 8, 188, 152, '#2c2b2d', 5)
    return s + ''.join(rc(x - 9, y - 5, 18, 10, 'url(#ouro)', 2) for x, y, _ in JACK.values())


JACK = {'corpo': (24, 84, 'D'), 'ponta': (84, 24, 'U'), 'contato': (180, 24, 'U'), 'anel': (144, 156, 'D'), 'sem uso': (120, 120, 'D')}


def chave(giro=0):
    s = rc(40, 20, 176, 200, '#1d1d1e', 10) + rc(66, -2, 60, 244, '#262627', 8) + rc(0, 2, 44, 236, '#29292a', 12) + rc(-14, 46, 18, 148, '#333335', 8)
    for y in (72, 168):
        s += rc(214, y - 22, 92, 44, 'url(#prata)', 4) + ci(282, y, 9, '#2b2926')
    return s + T('I  O', 22, 120, 22, rot=-90, giro=giro)


def bateria(giro=0):
    s = rc(6, 8, 640, 396, '#0c0b0b33', 18) + rc(0, 0, 640, 396, 'url(#aco)', 18) + rc(590, 0, 50, 396, '#c9a43a', 10)
    s += T('LiPo', 296, 158, 66, f='#4a4743', peso=700, giro=giro) + T('3,7 V  4000 mAh', 296, 230, 34, f='#4a4743', giro=giro)
    for y, c in ((180, '#c4301f'), (216, '#1c1b1b')):
        s += li(f'M636 {y}H716', c, 8)
        s += li(f'M812 {y}H900', c, 8)
    return s + rc(704, 156, 60, 84, 'url(#creme)', 5, 'stroke="#b9b09a" stroke-width="2"') + rc(770, 150, 56, 96, 'url(#creme)', 5, 'stroke="#b9b09a" stroke-width="2"') + T('+', 900, 154, 34, f='#c4301f', peso=700, giro=giro) + T('−', 900, 246, 34, f='#1c1b1b', peso=700, giro=giro)


def falante(giro=0):
    s = rc(4, 6, 288, 432, '#0c0b0b33', 24) + rc(0, 0, 288, 432, '#232324', 24) + ''.join(furo(x, y, 12, '#3a3a3c') for x, y in ((34, 34), (254, 34), (34, 398), (254, 398)))
    return s + ci(144, 216, 112, '#39393b') + ci(144, 216, 98, '#111112') + ci(144, 216, 44, '#2a2a2c') + T('8 Ω 2 W', 144, 384, 22, giro=giro)


# --------------------------------------------------------------------------------- placa das teclas, lado da solda
def G(q):
    """mm na cavidade da caixa -> unidades no desenho, com a placa virada (lado da solda) e o ponto preso na grade."""
    return round(((129.2 - q[0]) * U + 3) / 12) * 12, round(((80.5 - q[1]) * U - 3) / 12) * 12


def resistor(a, b, faixas, grosso=0, sombra=1):
    (x0, y), (x1, _) = sorted((a, b))
    h = 58 if grosso else 30
    m, l = (x0 + x1) / 2, min(x1 - x0 - 30, 190 if grosso else 96)
    s = li(f'M{x0} {y}H{x1}', '#b9b6af', 5) + rc(m - l / 2, y - h / 2, l, h, '#8fb4c4' if grosso else '#d9bf8d', h * .4)
    passo = l / (len(faixas) + 1)
    return f'<g opacity="{sombra}">' + s + ''.join(rc(m - l / 2 + passo * (i + 1) - 5, y - h / 2, 10, h, c) for i, c in enumerate(faixas)) + '</g>'


def placa(giro=0, ligacoes=True):
    from fios import CHAVES, CORES, INTERNAS, POSTES, R10K
    from contorno import CONTORNO
    d = 'M' + 'L'.join(f'{(129.2 - x - 33.5) * U + 3:.0f} {(80.5 - y - 2.7) * U - 3:.0f}' for x, y in CONTORNO) + 'Z'
    s = f'<path d="{d}" transform="translate(5 8)" fill="#0c0b0b33"/><path d="{d}" fill="#3d7a5c"/><path d="{d}" fill="url(#furos)"/>'
    for n, q in enumerate(POSTES, 1):
        x, y = (129.2 - q[0]) * U + 3, (80.5 - q[1]) * U - 3
        s += rc(x - 99, y - 99, 198, 198, '#0c0b0b2e', 10, 'stroke="#f3f1ea88" stroke-width="2" stroke-dasharray="9 7"') + ci(x, y, 28, '#1d1d1e', 'stroke="#f3f1ea" stroke-width="2"')
        s += T(str(n), x, y, 34, peso=700)
    for a, b in R10K:
        s += resistor(G(a), G(b), ('#80502b', '#111', '#d9731a', '#c9a43a'), sombra=.85)
    for a, b, f in (((40.5, 10.9), (50.7, 10.9), ('#80502b', '#111', '#e0b400', '#c9a43a')), ((60.8, 10.9), (71.0, 10.9), ('#80502b', '#111', '#e0b400', '#c9a43a')), ((73.5, 10.9), (83.7, 10.9), ('#80502b', '#111', '#111', '#c9a43a'))):
        s += resistor(G(a), G(b), f, sombra=.85)
    s += resistor(G((37.9, 69.3)), G((58.3, 69.3)), ('#d9731a', '#d9731a', '#111', '#c9a43a'), 1)
    if ligacoes:
        for _, _, cor, tr, _ in INTERNAS:
            for p in tr:
                s += li('M' + 'L'.join('%g %g' % G(q) for q in p), CORES[cor][0], 5, 'stroke-linejoin="round" opacity=".9"')
    pts = [q for par in CHAVES for q in par] + [q for a, b in R10K for q in (a, b)] + [(x, 10.9) for x in (40.5, 50.7, 60.8, 71.0, 73.5, 83.7)] + [(37.9, 69.3), (58.3, 69.3)]
    return s + ''.join(ci(*G(q), 9, 'url(#prata)', 'stroke="#0006" stroke-width="1.5"') for q in pts)


def pinos_placa():
    from fios import SAIDAS, pt
    out = {}
    for q, nome in SAIDAS:
        x, y = G(q)
        n = pt(nome)
        out[n] = [(x, y + 36 * k) for k in range(4)] if n.startswith('fio comum') else [(x, y)]
    return out


def P(nomes, x, y, dx, dy, lado):
    return {n: (x + i * dx, y + i * dy, lado) for i, n in enumerate(nomes) if n}


PECAS = {
    'DEV': dict(w=1200, h=792, art=dev, pinos={**{p: (*pino_dev(p), 'U') for p in range(1, 41)}, 'SPK': (924, 168, 'U')}),
    'MUX': dict(w=252, h=576, art=mux, pinos={**P([f'C{15 - i}' for i in range(16)], 12, 24, 0, 36, 'L'), **P(MUX_D, 240, 168, 0, 36, 'R')}),
    'USB': dict(w=312, h=252, art=hw189, pinos={**P(HW_E[1:], 204, 72, 0, 36, 'L'), **P(HW_D, 240, 36, 0, 36, 'R')}),
    'CARGA': dict(w=360, h=228, art=cd42, pinos=P(['VIN', 'GND', 'GND²', 'BAT', 'GND³', 'OUT-5V'], 24, 24, 0, 36, 'L')),
    'PCM': dict(w=444, h=240, art=pcm, pinos={**P(PCM_E, 24, 24, 0, 36, 'L'), **P(['G', 'R', None, 'L'], 288, 24, 36, 0, 'U')}),
    'AMP': dict(w=288, h=288, art=tda, pinos={**P(['VCC +', 'VCC −'], 36, 192, 0, 36, 'L'), **P(['IN R', 'IN GND', 'IN L'], 168, 24, 36, 0, 'U'), **P(['OUT R', 'OUT GND', 'OUT L'], 168, 264, 36, 0, 'D')}),
    'JOY': dict(w=480, h=372, art=joy, pinos=P(['GND', '+5V', 'VRx', 'VRy', 'SW'], -84, 120, 0, 36, 'L')),
    'ENC': dict(w=372, h=264, art=enc, pinos=P(['GND', '+', 'SW', 'DT', 'CLK'], -84, 60, 0, 36, 'L')),
    'HOLD': dict(w=276, h=192, art=lambda g=0: btn(g, '#8b8984'), pinos=P(['VCC', 'OUT', 'GND'], -72, 48, 0, 36, 'L')),
    'SOM': dict(w=276, h=192, art=lambda g=0: btn(g, '#e2b51f'), pinos=P(['VCC', 'OUT', 'GND'], -72, 48, 0, 36, 'L')),
    'MODO': dict(w=276, h=192, art=btn, pinos=P(['VCC', 'OUT', 'GND'], -72, 48, 0, 36, 'L')),
    'TELA': dict(w=504, h=480, art=oled, pinos=P(['VDD', 'GND', 'SCK', 'SDA'], 192, 24, 36, 0, 'U')),
    'JACK1': dict(w=204, h=168, art=jack, pinos=JACK), 'JACK2': dict(w=204, h=168, art=jack, pinos=JACK),
    'CHAVE': dict(w=216, h=240, art=chave, pinos={'1': (300, 72, 'R'), '2': (300, 168, 'R')}),
    'BAT': dict(w=912, h=396, art=bateria, pinos={'+': (900, 180, 'R'), '−': (900, 216, 'R')}),
    'FAL': dict(w=288, h=432, art=falante, pinos={'plugue': (144, 12, 'U')}),
    'PLACA': dict(w=1356, h=1104, art=placa, pinos=None),
}

DEFS = ('<linearGradient id="prata" x2="1" y2="1"><stop stop-color="#f4f2ec"/><stop offset=".5" stop-color="#c3c0b8"/><stop offset="1" stop-color="#e3e0d8"/></linearGradient>'
        '<linearGradient id="ouro" x2="1" y2="1"><stop stop-color="#f5dc93"/><stop offset="1" stop-color="#b98f35"/></linearGradient>'
        '<linearGradient id="aco" x2="1" y2="1"><stop stop-color="#dedbd4"/><stop offset=".5" stop-color="#b9b6af"/><stop offset="1" stop-color="#d2cfc8"/></linearGradient>'
        '<linearGradient id="creme" x2="0" y2="1"><stop stop-color="#f6f0df"/><stop offset="1" stop-color="#ddd4bd"/></linearGradient>'
        '<pattern id="furos" width="36" height="36" patternUnits="userSpaceOnUse" x="-18" y="-18"><circle cx="18" cy="18" r="8" fill="#c8a96a"/><circle cx="18" cy="18" r="4.5" fill="#2a4a3a"/></pattern>')
