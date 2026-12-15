"""Peças de painel e placa de protótipo: USB-C SK1688, chave gangorra, placa perfurada.

Convenção das peças de painel: Z = eixo de inserção apontando para fora do gabinete;
a face da frente do flange fica em Z=0 e o corpo vai para Z negativo (para dentro).
"""

import math

import cadquery as cq

from . import cabos
from .cabos import p2_keepout
from .common import Part, Spec, box, cyl, fbox, rbox

SUSB = Spec(
    "usbc_sk1688",
    "Conector USB-C de painel 2 fios (SmartKits SK1688)",
    {
        "sk1688": "https://www.smartkits.com.br (Conector USB tipo C de painel 2 fios, SK1688): texto e desenho",
    },
)
U_FL_L = SUSB.d("FLANGE_L", 15.8, "sk1688", "flange 15,8 × 9,5 (texto e desenho)")
U_FL_W = SUSB.d("FLANGE_W", 9.5, "sk1688", "idem")
U_DEPTH = SUSB.d("CORPO_PROF", 9.5, "sk1688", "profundidade do corpo 9,5")
U_TOTAL = SUSB.d("TOTAL", 11.5, "sk1688", "comprimento total 11,5 (flange = 2,0)")
U_BODY_L = SUSB.d("CORPO_L", 12.2, "sk1688", "bloco principal 12,2 × 5,2")
U_BODY_W = SUSB.d("CORPO_W", 5.2, "sk1688", "idem")
U_WING = SUSB.d("ASAS_L", 15.6, "sk1688", "largura sobre as travas 15,6")
U_CUT_L = SUSB.d("RECORTE_L", 14.2, "sk1688", "recorte 14,2 × 5,4 no desenho; o texto diz 15,6 × 5,2", ok=False)
U_CUT_W = SUSB.d("RECORTE_W", 5.4, "sk1688", "idem", ok=False)
U_PANEL_T = SUSB.d("PAINEL_T", 1.5, "sk1688", "espessura de painel aceita: não publicada", ok=False)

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
    "Placa perfurada 8×12 cm (SmartKits SK3601)",
    {
        "sk3601": "https://www.smartkits.com.br (Placa perfurada 8x12, SK3601): 80 × 120 × 1,5, passo 2,54",
        "foto": "foto da listagem SK3601",
    },
)
P_L = SPERF.d("L", 120.0, "sk3601", "80 × 120")
P_W = SPERF.d("W", 80.0, "sk3601", "idem")
P_T = SPERF.d("T", 1.5, "sk3601", "espessura 1,5")
P_PITCH = SPERF.d("PASSO", 2.54, "sk3601", "passo 2,54")
P_HOLE = SPERF.d("FURO_CANTO_D", 1.9, "foto", "furos de canto ≈1,7–2,0, a ≈2 das bordas", ok=False)


def usbc_sk1688() -> Part:
    p = Part("usbc_sk1688", SUSB)
    fl_t = U_TOTAL - U_DEPTH
    fl = fbox(U_FL_L, U_FL_W, fl_t, U_FL_W / 2 - 0.01, "|Z", -U_FL_L / 2, -U_FL_W / 2, -fl_t)
    fl = fl.cut(fbox(8.94, 3.26, fl_t + 0.2, 1.6, "|Z", -4.47, -1.63, -fl_t - 0.1))
    p.add("flange", fl, "plastic_black")
    body = fbox(U_BODY_L, U_BODY_W, U_DEPTH, 2.0, "|Z", -U_BODY_L / 2, -U_BODY_W / 2, -U_TOTAL)
    p.add("corpo", body, "plastic_black")
    p.add("asas", box(U_WING, 2.0, 3.0, -U_WING / 2, -1.0, -fl_t - U_PANEL_T - 3.0), "plastic_black")  # travas atrás de um painel U_PANEL_T
    p.add("lingua", box(6.6, 0.7, 5.0, -3.3, -0.35, -5.0), "plastic_white")
    p.add("fio_v", box(1.4, 1.4, 12.0, -2.0, -0.7, -U_TOTAL - 12.0), "wire_red")
    p.add("fio_p", box(1.4, 1.4, 12.0, 0.6, -0.7, -U_TOTAL - 12.0), "wire_black")
    p.keepout("plugue", box(12.35, 6.5, 30.0, -12.35 / 2, -3.25, 0.0))
    p.keepout("fios_curva", box(8.0, 6.0, 10.0, -4.0, -3.0, -U_TOTAL - 10.0))
    p.anchor("recorte", (0, 0, 0))
    return p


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


def perfboard(L: float = P_L, W: float = P_W, furos: bool = False) -> Part:
    """Placa perfurada cortada em L × W (o original é 120 × 80)."""
    p = Part("perfboard", SPERF)
    s = box(L, W, P_T)
    holes = [(2.0, 2.0), (L - 2.0, 2.0), (2.0, W - 2.0), (L - 2.0, W - 2.0)]
    for x, y in holes:
        s = s.cut(cyl(P_HOLE, P_T + 2, x, y, -1))
    p.add("placa", s, "perfboard")
    for i, (x, y) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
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
    p.add("pcb", box(HW_W, HW_L, HW_T), "pcb_black")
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
