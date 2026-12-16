"""KY-023: joystick analógico de 2 eixos com clique (módulo genérico).

PCB 34×26 em cinco fontes; furos e alturas vêm de uma fonte cada (imagem de cotas da
SmartKits e listagens), por isso quase tudo fora o contorno está "não verificado".

Convenção: origem no canto inferior esquerdo da PCB; header de 5 pinos em ângulo
reto saindo pela aresta X=0 (a de 26 mm); eixo do stick no centro da área restante.
"""

from .cabos import dupont_side_keepout
from .common import Part, Spec, box, cyl, pcb

S = Spec(
    "ky023",
    "KY-023 (joystick 2 eixos + clique)",
    {
        "smartkits": "https://www.smartkits.com.br/joystick-arduino-3-eixos (imagem de cotas)",
        "mantech": "Mantech KY-023 datasheet (34,0 × 26,0 × 32,0)",
        "flux": "fluxworkshop (via busca): 'Mounting Dimensions: 27/20mm'",
        "shilleh": "https://shillehtek.com/blogs/shillehtek-product-manuals/ky-023-dual-axis-joystick-module-ps2-analog-sensor-for-arduino-manual (4 × M3)",
        "foto": "fotos da listagem SmartKits",
    },
)
L = S.d("PCB_L", 34.0, "smartkits", "34 (cinco fontes)")
W = S.d("PCB_W", 26.0, "smartkits", "26 (cinco fontes)")
T = S.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
TOTAL_H = S.d("TOTAL_H", 32.0, "mantech", "altura total com a tampa (Mantech e UNL)")
HOLE_DX = S.d("HOLE_DX", 27.0, "flux", "27 ao longo dos 34 (uma fonte)", ok=False)
HOLE_DY = S.d("HOLE_DY", 20.0, "flux", "20 ao longo dos 26 (uma fonte)", ok=False)
HOLE_D = S.d("HOLE_D", 3.2, "shilleh", "M3; outras fontes dizem M3,5/M4", ok=False)
BODY_H = S.d("BODY_H", 12.0, "smartkits", "corpo metálico 12 acima da PCB (leitura da seta)", ok=False)
BODY_L = S.d("BODY_L", 17.5, "foto", "corpo ≈17–18 quadrado", ok=False)
STEM_H = S.d("STEM_H", 7.0, "smartkits", "haste 7 acima do corpo", ok=False)
CAP_D = S.d("CAP_D", 27.0, "smartkits", "tampa Ø27 na saia", ok=False)
CAP_Z0 = S.d("CAP_Z0", 20.0, "foto", "base da tampa acima da face de baixo da PCB (derivado: total 32, tampa ≈12)", ok=False)
STICK_CX = S.d("STICK_CX", 18.5, "foto", "eixo do stick em X", ok=False)
TILT = S.d("TILT", 25.0, "foto", "inclinação máxima da haste (graus) — sem fonte", ok=False, unit="°")
PIVOT_Z = S.d("PIVOT_Z", 9.0, "foto", "altura do pivô acima da face de baixo da PCB — sem fonte", ok=False)
HDR_OUT = S.d("HDR_OUT", 8.0, "smartkits", "pinos 8 da ponta ao plástico")


def build() -> Part:
    p = Part("ky023", S)
    x0 = (L - HOLE_DX) / 2
    y0 = (W - HOLE_DY) / 2
    holes = [(x0, y0, HOLE_D), (x0 + HOLE_DX, y0, HOLE_D), (x0, y0 + HOLE_DY, HOLE_D), (x0 + HOLE_DX, y0 + HOLE_DY, HOLE_D)]
    p.add("pcb", pcb(L, W, T, 0, holes), "pcb_black")
    cx, cy = STICK_CX, W / 2
    p.add("corpo", box(BODY_L, BODY_L, BODY_H, cx - BODY_L / 2, cy - BODY_L / 2, T), "metal")
    p.add("pot_x", box(10.0, 4.5, 9.0, cx - 5.0, cy - BODY_L / 2 - 4.5, T), "plastic_black")
    p.add("pot_y", box(4.5, 10.0, 9.0, cx + BODY_L / 2, cy - 5.0, T), "plastic_black")
    p.add("haste", cyl(4.0, CAP_Z0 - T - BODY_H + 4.0, cx, cy, T + BODY_H), "plastic_white")
    cap_h = TOTAL_H - CAP_Z0
    p.add("tampa_saia", cyl(CAP_D, 3.0, cx, cy, CAP_Z0), "plastic_black")
    p.add("tampa_topo", cyl(18.0, cap_h - 3.0, cx, cy, CAP_Z0 + 3.0), "plastic_black")
    p.add("hdr_plastico", box(2.5, 12.7, 2.5, 0.5, cy - 6.35, T), "plastic_black")
    for k in range(5):
        y = cy - 5.08 + k * 2.54
        p.add("hdr_pino", box(1.75 + HDR_OUT, 0.64, 0.64, -HDR_OUT, y - 0.32, T + 0.93), "gold")
    p.keepout("hdr_dupont", dupont_side_keepout(5, -HDR_OUT, cy, T + 1.25, "y", -1))
    p.anchor("stick", (cx, cy, T + BODY_H))
    p.anchor("pivo", (cx, cy, PIVOT_Z))
    p.anchor("tampa_base", (cx, cy, CAP_Z0))
    for i, (x, y, _) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
    return p
