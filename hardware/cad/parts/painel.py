"""Peças de painel e placa de protótipo: chave gangorra, placa perfurada, jack PJ-324, USB-C HW-189.

Convenção das peças de painel: Z = eixo de inserção apontando para fora do gabinete;
a face da frente do flange fica em Z=0 e o corpo vai para Z negativo (para dentro).
"""

import math

import cadquery as cq

from . import cabos
from .cabos import p2_keepout
from .common import Part, Spec, box, cyl, fbox

SROCK = Spec(
    "rocker",
    "Mini chave gangorra redonda (SmartKits SK4829; alternativa KCD1 SK5093)",
    {
        "sk4829": "http://www.smartkits.com.br/mini-chave-gangorra-redonda-preta (16,3 × 22,5 × 16,3)",
        "sk5093": "http://www.smartkits.com.br/chave-gangorra-redonda-kcd1-106-101-2-terminais-preta (desenho KCD1)",
    },
)
R_FACE_D = SROCK.d("FACE_D", 16.3, "sk4829", "16,3 na face (SK4829)")
R_TOTAL = SROCK.d("TOTAL", 22.5, "sk4829", "22,5 ao longo do eixo (SK4829)")
R_CUT_D = SROCK.d("RECORTE_D", 15.0, "sk4829", "recorte não publicado para a SK4829", ok=False)
R_FLANGE_T = SROCK.d("FLANGE_T", 2.0, "sk4829", "espessura do flange", ok=False)
R_KCD1_CUT = SROCK.d("KCD1_RECORTE_D", 20.0, "sk5093", "KCD1: Ø20 com chaveta 2,2; flange Ø23; total 25,7")

SPERF = Spec(
    "perfboard",
    "Placa perfurada de fibra de vidro 8×12 cm (SmartKits), cortada para a placa das teclas",
    {
        "smartkits": "listagem SmartKits da placa perfurada de fibra de vidro 8×12 cm (lista de peças de 2026-12-15): 80 × 120, passo 2,54",
        "projeto": "parâmetro de projeto (a listagem não publica espessura nem furo)",
        "abra": "https://abra-electronics.com/boards/printed-circuit-boards/brd-260-dd.html (outra placa 8 × 12: '1260 Solder Holes' = 30 × 42)",
    },
)
P_L = SPERF.d("L", 120.0, "smartkits", "80 × 120")
P_W = SPERF.d("W", 80.0, "smartkits", "idem")
P_PITCH = SPERF.d("PASSO", 2.54, "smartkits", "passo 2,54")
P_T = SPERF.d("T", 1.6, "projeto", "espessura não publicada; 1,6 é o FR-4 comum", ok=False)
P_COLS = SPERF.d("FUROS_X", 42, "abra", "42 furos ao longo dos 120 (campo de 41 × 2,54 = 104,1, centrado); a listagem SmartKits não diz", ok=False, unit="—")
P_FURO = SPERF.d("FURO_D", 1.0, "projeto", "furo não publicado; ≈1,0 é o comum", ok=False)

# ---------------------------------------------------------------- resistores axiais (deitados na placa das teclas)

SRES = Spec(
    "resistor",
    "Resistor de filme de carbono 1/4 W axial (10 Ω do MIDI, 5,1 kΩ do CC da USB-C, 9× 10 kΩ: 7 pull-ups das teclas + chave do jack + clique do joystick, 2× 100 kΩ do divisor da bateria)",
    {
        "yageo": "https://cdn.sparkfun.com/assets/a/9/3/0/e/yageo-cfr_datasheet.pdf (Yageo CFR, especificação de 27/09/2023 V.2, p. 3, linha CFR-25)",
    },
    note="O resistor da lista é genérico; o corpo de 1/4 W de filme de carbono segue o mesmo tamanho. Modelado no máximo da tolerância.",
)
RES_L = SRES.d("CORPO_L", 6.8, "yageo", "L 6,3 ± 0,5 (máximo)")
RES_D = SRES.d("CORPO_D", 2.6, "yageo", "ØD 2,4 ± 0,2 (máximo)")
RES_FIO = SRES.d("TERMINAL_D", 0.6, "yageo", "Ød 0,55 ± 0,05 (máximo)")

SR3 = Spec(
    "resistor_3w",
    "Resistor 33 Ω 3 W 5 % de filme de carbono, axial (SmartKits SK6060): 33 Ω do MIDI",
    {
        "sk6060": "https://www.smartkits.com.br/resistor-33r-3w-5 (REF SK6060, R$ 0,82: filme de carbono, 3 W, 5 %, axial; sem medidas)",
        "yageo": "https://cdn.sparkfun.com/assets/a/9/3/0/e/yageo-cfr_datasheet.pdf (Yageo CFR, 27/09/2023 V.2, p. 3: CFR-3WS, L 15,5 ± 1,0, ØD 5,0 ± 0,5, Ød 0,8 ± 0,05)",
    },
    note="A listagem não dá medidas. Modelado no máximo do Yageo CFR-3WS (3 W miniatura); um 3 W de tamanho normal pode ser maior: medir o entregue.",
)
R3_L = SR3.d("CORPO_L", 16.5, "yageo", "CFR-3WS no máximo (15,5 + 1,0); o SK6060 (OEM) não publica medidas", ok=False)
R3_D = SR3.d("CORPO_D", 5.5, "yageo", "CFR-3WS no máximo (5,0 + 0,5); idem", ok=False)
R3_FIO = SR3.d("TERMINAL_D", 0.85, "yageo", "CFR-3WS no máximo (0,8 + 0,05); idem", ok=False)


def rocker() -> Part:
    p = Part("rocker", SROCK)
    p.add("flange", cyl(R_FACE_D, R_FLANGE_T, 0, 0, -R_FLANGE_T), "plastic_black")
    p.add("tecla", box(R_FACE_D * 0.62, R_FACE_D * 0.7, 2.0, -R_FACE_D * 0.31, -R_FACE_D * 0.35, 0), "plastic_black")
    body_l = R_TOTAL - R_FLANGE_T - 6.0
    p.add("corpo", cyl(R_CUT_D - 0.4, body_l, 0, 0, -R_FLANGE_T - body_l), "plastic_black")
    for sx in (-1, 1):
        p.add("terminal", box(4.8, 0.8, 6.0, sx * 3.5 - 2.4, -0.4, -R_TOTAL), "metal")
    p.keepout("fios", box(14.0, 8.0, 8.0, -7.0, -4.0, -R_TOTAL - 8.0))
    p.anchor("recorte", (0, 0, 0))
    return p


# ---------------------------------------------------------------- jack P2 de painel PJ-324M0

SPJ = Spec(
    "pj324",
    "Jack P2 estéreo de painel PJ-324 (5 terminais, rosca M6)",
    {
        "xkb": "https://datasheet.lcsc.com/datasheet/pdf/eefa0619a0ce1477276391a20adcc6f1.pdf?productCode=C2884986 (XKB PJ-324M0)",
        "sofng": "https://datasheet.lcsc.com/datasheet/pdf/395b593f42439001b9f3ac57d1dcc4e1.pdf?productCode=C22355738 (SOFNG PJ-324, mesmo corpo sem rosca)",
        "huinfinito": "listagem Hu Infinito 'CONECTOR JACK J2 STEREO 5T C/ ROSCA PJ-324': não acessível; não conferida contra o desenho",
        "projeto": "parâmetro de projeto",
    },
)
PJ_W = SPJ.d("CORPO_W", 11.5, "xkb", "largura 11,50")
PJ_H = SPJ.d("CORPO_H", 6.45, "xkb", "altura 6,00 + ressalto 0,45")
PJ_L = SPJ.d("CORPO_L", 14.2, "xkb", "tampa 14,20 atrás da rosca (17,75 com a rosca)")
PJ_EIXO_X = SPJ.d("EIXO_LADO", 6.0, "xkb", "eixo a 6,00 de um lado e 5,50 do outro")
PJ_EIXO_Z = SPJ.d("EIXO_ALTURA", 3.0, "projeto", "altura do eixo no corpo: não cotada, assumida no meio dos 6,00", ok=False)
PJ_ROSCA_D = SPJ.d("ROSCA_D", 6.0, "xkb", "rosca M6 (passo não impresso; M6 × 0,5 suposto)")
PJ_ROSCA_L = SPJ.d("ROSCA_L", 3.55, "xkb", "comprimento da rosca 3,55")
PJ_PORCA_T = SPJ.d("PORCA_T", 3.5, "xkb", "porca de 3,50")
PJ_PORCA_S = SPJ.d("PORCA_S", 8.0, "projeto", "porca: medida entre faces não cotada", ok=False)
PJ_PINO = SPJ.d("PINO_L", 3.0, "xkb", "terminais ≈3,00 abaixo do corpo")
PJ_PAINEL = SPJ.d("PAINEL", 1.2, "projeto", "parede afinada a 1,2 no jack: a rosca de 3,55 com porca de 3,5 não pega em parede de 2", ok=False)


def pj324() -> Part:
    """Origem no eixo, na face da frente do corpo (encostada no painel por dentro); +Z para fora,
    terminais para −Y."""
    p = Part("pj324", SPJ)
    x0, y0 = -(PJ_W - PJ_EIXO_X), -PJ_EIXO_Z
    corpo = box(PJ_W, PJ_H, PJ_L, x0, y0, -PJ_L).cut(cyl(3.6, 5.0, 0, 0, -5.0))
    p.add("corpo", corpo, "plastic_black")
    p.add("rosca", cyl(PJ_ROSCA_D, PJ_ROSCA_L, 0, 0, 0).cut(cyl(3.6, PJ_ROSCA_L + 1, 0, 0, -0.5)), "metal")
    porca = cq.Workplane("XY").polygon(6, PJ_PORCA_S / math.cos(math.pi / 6)).extrude(PJ_PORCA_T).faces(">Z").workplane().hole(PJ_ROSCA_D)
    p.add("porca", porca.val().moved(cq.Location(cq.Vector(0, 0, PJ_PAINEL))), "metal")
    for k, zc in enumerate((-1.0, -4.2, -8.6, -13.0, -10.5)):
        xc = x0 + (2.0 if k % 2 else PJ_W - 2.0)
        p.add("terminal", box(1.5, PJ_PINO, 0.6, xc - 0.75, y0 - PJ_PINO, zc - 0.3), "metal")
    p.keepout("plugue", p2_keepout((0, 0, PJ_ROSCA_L), (0, 0, 1), 10.0, 35.0))
    p.keepout("fios", box(PJ_W, 1.5, PJ_L - 1.0, x0, y0 - PJ_PINO - 1.5, -PJ_L))  # fio soldado saindo de lado
    p.anchor("recorte", (0, 0, 0))
    return p


# ---------------------------------------------------------------- USB-C fêmea 12 pinos (HW-189)

SHW = Spec(
    "hw189",
    "Módulo adaptador USB-C fêmea 12 pinos (SmartKits, marcado HW-189)",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-adaptador-usb-c-femea-12-pinos-com-header",
        "foto": "foto de baixo da listagem, escala pelo passo de 2,54",
        "usbc": "receptáculo USB-C SMD genérico (8,94 × 3,26): não medido nesta placa",
    },
)
HW_L = SHW.d("PCB_L", 22.0, "smartkits", "≈22 (texto 'aprox.'; foto: 21,8)", ok=False)
HW_W = SHW.d("PCB_W", 18.0, "smartkits", "≈18 (texto 'aprox.'; foto: 17,2)", ok=False)
HW_T = SHW.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
HW_UW = SHW.d("USBC_W", 8.94, "usbc", "receptáculo montado por cima, centrado na aresta curta", ok=False)
HW_UH = SHW.d("USBC_H", 3.26, "usbc", "idem", ok=False)
HW_UL = SHW.d("USBC_L", 7.35, "usbc", "profundidade do receptáculo", ok=False)
HW_UOUT = SHW.d("USBC_OUT", 0.5, "foto", "boca passa um pouco da aresta", ok=False)
HW_FUROS = SHW.d("FUROS", 12, "foto", "furos 2 × 6, passo 2,54, na ponta oposta (o texto da listagem diz 1×8; vem barra 1×12)", unit="—")


def usbc_hw189() -> Part:
    """Origem no canto da PCB; receptáculo na aresta Y=0 (boca para −Y), furos na ponta oposta."""
    p = Part("hw189", SHW)
    p.add("pcb", box(HW_W, HW_L, HW_T), "pcb_green")
    xc = HW_W / 2
    p.add("usbc", fbox(HW_UW, HW_UL, HW_UH, 1.2, "|Y", xc - HW_UW / 2, -HW_UOUT, HW_T), "metal")
    yf = HW_L - 2.0 - 5 * 2.54
    for i in range(2):
        for j in range(6):
            p.add("pad", cyl(1.6, 0.05, xc - 1.27 + i * 2.54, yf + j * 2.54, HW_T), "gold")
    p.keepout("fios", box(2 * 2.54 + 1, 6 * 2.54 + 1, cabos.SOLDA_FOLGA, xc - 3.04, yf - 1.77, HW_T))
    p.keepout("plugue", cabos.usbc_plug_keepout(xc, -HW_UOUT, HW_T + HW_UH / 2, -1))
    p.anchor("usbc", (xc, -HW_UOUT, HW_T + HW_UH / 2))
    return p
