"""KY-023: joystick analógico de 2 eixos com clique (módulo genérico).

PCB 34×26 em cinco fontes; furos e alturas vêm de uma fonte cada (imagem de cotas da
SmartKits e listagens), por isso quase tudo fora o contorno está "não verificado".

Convenção: origem no canto inferior esquerdo da PCB; header de 5 pinos em ângulo
reto saindo pela aresta X=0 (a de 26 mm); eixo do stick no centro da área restante.
"""

import math

import cadquery as cq

from .cabos import dupont_side_keepout
from .common import Part, Spec, box, cyl, pcb

S = Spec(
    "ky023",
    "KY-023 (joystick 2 eixos + clique)",
    {
        "medido": "peça na mão, paquímetro (2027-01-01)",
        "smartkits": "https://www.smartkits.com.br/joystick-arduino-3-eixos (imagem de cotas)",
        "mantech": "Mantech KY-023 datasheet (34,0 × 26,0 × 32,0)",
        "flux": "fluxworkshop (via busca): 'Mounting Dimensions: 27/20mm'",
        "shilleh": "https://shillehtek.com/blogs/shillehtek-product-manuals/ky-023-dual-axis-joystick-module-ps2-analog-sensor-for-arduino-manual (4 × M3)",
        "foto": "fotos da listagem SmartKits",
    },
)
L = S.d("PCB_L", 33.82, "medido", "comprimento (vendedores: 34)")
W = S.d("PCB_W", 26.0, "smartkits", "26 (cinco fontes)")
T = S.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
TOTAL_H = S.d("TOTAL_H", 29.73, "medido", "da face de baixo da placa ao topo da capa (vendedores: 32)")
HOLE_DX = S.d("HOLE_DX", 26.08, "medido", "centro a centro no lado maior, lido duas vezes (vendedores: 27)")
HOLE_DY = S.d("HOLE_DY", 19.65, "medido", "centro a centro no lado menor (vendedores: 20)")
HOLE_D = S.d("HOLE_D", 3.4, "medido", "Ø dos 4 furos")
BODY_H = S.d("BODY_H", 11.23, "medido", "corpo de metal, da placa ao topo (foto da SmartKits: 12)")
BODY_L = S.d("BODY_L", 16.11, "medido", "lado do corpo de metal, sem as partes pretas; suposto quadrado")
POT_OUT = S.d("POT_OUT", 2.98, "medido", "quanto cada potenciômetro sai do corpo: 19,09 com as partes pretas − 16,11, com uma só por eixo")
STEM_H = S.d("STEM_H", 7.0, "smartkits", "haste 7 acima do corpo (foto cotada)")
CAP_D = S.d("CAP_D", 26.08, "medido", "Ø da capa na saia (foto cotada: 27)")
CAP_H = S.d("CAP_H", 17.54, "medido", "altura da capa (foto cotada: 18)")
CAP_Z0 = S.d("CAP_Z0", TOTAL_H - CAP_H, "medido", "base da capa acima da face de baixo da PCB: altura total menos a da capa")
CAP_TOPO_D = S.d("CAP_TOPO_D", 20.0, "foto", "disco de cima da capa, pela foto (0,76 da saia)", ok=False)
CAP_SAIA_H = S.d("CAP_SAIA_H", 10.0, "foto", "saia em cúpula até o pescoço, pela foto", ok=False)
CAP_PESCOCO_D = S.d("CAP_PESCOCO_D", 14.0, "foto", "pescoço entre a saia e o disco, pela foto", ok=False)
STICK_CX = S.d("STICK_CX", 18.5, "foto", "eixo do stick em X", ok=False)
TILT = S.d("TILT", 25.0, "foto", "inclinação máxima da haste (graus) — sem fonte", ok=False, unit="°")
PIVOT_Z = S.d("PIVOT_Z", 9.0, "foto", "altura do pivô acima da face de baixo da PCB — sem fonte", ok=False)
HDR_OUT = S.d("HDR_OUT", 8.0, "smartkits", "pinos 8 da ponta ao plástico")


def capa_perfil():
    """Perfil externo da capa (raio, z da face de baixo da PCB), de baixo para cima: saia, pescoço e disco."""
    z = CAP_Z0
    zn = z + CAP_SAIA_H
    r, rp, rt = CAP_D / 2, CAP_PESCOCO_D / 2, CAP_TOPO_D / 2
    return [(r, z), (r, z + 2.0), (r - 1.5, z + 5.0), (rp + 1.2, zn - 1.5), (rp, zn), (rp, zn + 1.0), (rt, zn + 4.0), (rt, TOTAL_H - 1.2),
            (rt - 1.5, TOTAL_H)]


def raio_varrido(z0: float, z1: float) -> float:
    """Maior raio que a capa alcança entre as alturas z0 e z1 (da face de baixo da PCB), reta ou inclinada até TILT."""
    pts = []
    pf = capa_perfil()
    for (ra, za), (rb, zb) in zip(pf, pf[1:]):
        pts += [(ra + (rb - ra) * k / 20, za + (zb - za) * k / 20) for k in range(21)]
    m = 0.0
    for g in range(0, int(TILT) + 1):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        for r, z in pts:
            for lado in (r, -r):
                x, y = lado * c + (z - PIVOT_Z) * s, (z - PIVOT_Z) * c - lado * s + PIVOT_Z
                if z0 <= y <= z1:
                    m = max(m, abs(x))
    return m


def build() -> Part:
    p = Part("ky023", S)
    x0 = (L - HOLE_DX) / 2
    y0 = (W - HOLE_DY) / 2
    holes = [(x0, y0, HOLE_D), (x0 + HOLE_DX, y0, HOLE_D), (x0, y0 + HOLE_DY, HOLE_D), (x0 + HOLE_DX, y0 + HOLE_DY, HOLE_D)]
    p.add("pcb", pcb(L, W, T, 0, holes), "pcb_black")
    cx, cy = STICK_CX, W / 2
    p.add("corpo", box(BODY_L, BODY_L, BODY_H, cx - BODY_L / 2, cy - BODY_L / 2, T), "metal")
    p.add("pot_x", box(10.0, POT_OUT, 9.0, cx - 5.0, cy - BODY_L / 2 - POT_OUT, T), "plastic_black")
    p.add("pot_y", box(POT_OUT, 10.0, 9.0, cx + BODY_L / 2, cy - 5.0, T), "plastic_black")
    p.add("haste", cyl(4.0, STEM_H, cx, cy, T + BODY_H), "plastic_white")
    perfil = capa_perfil()
    capa = cq.Workplane("XZ").polyline([(0, perfil[0][1] + 3.0)] + [(CAP_D / 2 - 1.5, perfil[0][1] + 3.0)]
                                       + [(CAP_D / 2 - 1.5, perfil[0][1])] + perfil + [(0, perfil[-1][1])]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    p.add("tampa", capa.val().moved(cq.Location(cq.Vector(cx, cy, 0))), "plastic_black")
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
