"""Módulo push button 12×12 (SmartKits), com a tecla impressa nossa ou a capa original.

Sem desenho: PCB medida em foto (escala pelo passo de 2,54 do header). Chave 12×12
pelo desenho Omron B3F-4050/4055 (variante 7,3 mm). Não tem furos de fixação: o
gabinete segura o módulo por um berço.

Convenção: origem no canto inferior esquerdo da PCB, chave junto da aresta superior,
header de 3 pinos em ângulo reto saindo pela aresta X=0.
"""

import cadquery as cq

from . import tecla_impressa
from .cabos import dupont_side_keepout
from .common import Part, Spec, box, cyl

S = Spec(
    "tact12",
    "Módulo push button 12×12 com capa",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-push-button-12x12-com-capa",
        "foto": "foto de topo da listagem SmartKits, escala pelo passo do header (81 px = 2,54)",
        "omron": "https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3f.pdf (B3F-4050/4055, p. 6)",
        "tampa": "https://www.smartkits.com.br/tampa-plastica-circular-para-chave-tactil-12x12x7-3mm-preto",
    },
)
L = S.d("PCB_L", 19.3, "foto", "≈19,3", ok=False)
W = S.d("PCB_W", 13.4, "foto", "≈13,4", ok=False)
T = S.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
SW = S.d("SW_L", 12.0, "omron", "corpo 12 × 12")
SW_BODY_H = S.d("SW_BODY_H", 4.3, "omron", "corpo 4,3 (variante 7,3 mm)")
SW_TOTAL_H = S.d("SW_TOTAL_H", 7.3, "omron", "topo do êmbolo 7,3 acima da PCB")
SW_X0 = S.d("SW_X0", 5.5, "foto", "corpo da chave em X 5,5–17,6", ok=False)
TOTAL_H = S.d("TOTAL_H", 13.0, "smartkits", "12 x 20 x 13 mm (aprox.): topo da capa")
CAP_D = S.d("CAP_D", 11.5, "tampa", "capa vendida avulsa (11,5 × 8,3); a do módulo não tem cota", ok=False)
CAP_H = S.d("CAP_H", 8.3, "tampa", "altura da capa avulsa; com o total de 13 da listagem, a capa do módulo teria ~6,8: conflito", ok=False)
CAP_GAP = S.d("CAP_GAP", 0.3, "foto", "folga entre a saia da capa e o corpo da chave", ok=False)
EMBOLO = S.d("EMBOLO", 3.8, "omron", "êmbolo quadrado 3,8 (tipo projetado; o plano tem Ø7,1): variante do módulo não confirmada", ok=False)
TRAVEL = S.d("CURSO", 0.25, "omron", "curso 0,25")
HDR_X = S.d("HDR_X", 2.2, "foto", "fileira dos pinos a ≈2,2 da aresta esquerda", ok=False)
HDR_OUT = S.d("HDR_OUT", 5.5, "foto", "pontas saem ≈5,5 além da aresta esquerda", ok=False)


def build(capa: str = "impressa", lid: float = 2.0, cor: str = "plastic_beige") -> Part:
    """capa='impressa': tecla nossa (`tecla_impressa`); 'original': a capa redonda da listagem."""
    p = Part("tact12", S)
    p.add("pcb", box(L, W, T), "pcb_blue")
    sy0 = W - SW
    p.add("chave", box(SW, SW, SW_BODY_H, SW_X0, sy0, T), "metal_dark")
    cx, cy = SW_X0 + SW / 2, sy0 + SW / 2
    p.add("embolo", box(EMBOLO, EMBOLO, SW_TOTAL_H - SW_BODY_H, cx - EMBOLO / 2, cy - EMBOLO / 2, T + SW_BODY_H), "plastic_black")
    if capa == "impressa":
        z0 = T + SW_BODY_H + tecla_impressa.FOLGA_CURSO
        tk = tecla_impressa.build(lid, cor)
        L0 = cq.Location(cq.Vector(cx, cy, z0))
        for _, s, c in tk.items:
            p.add("capa", s.moved(L0), c)
        p.anchor("aba_topo", (cx, cy, z0 + tk.anchors["aba_topo"][2]))
        p.anchor("topo_capa", (cx, cy, z0 + tk.anchors["topo"][2]))
        p.anchor("tecla", (cx, cy, z0))
    else:
        cap_z0 = T + SW_BODY_H + CAP_GAP
        p.add("capa", cyl(CAP_D, TOTAL_H - cap_z0, cx, cy, cap_z0), cor)  # topo = TOTAL_H (listagem)
        p.anchor("topo_capa", (cx, cy, TOTAL_H))
    # header em ângulo reto: plástico em pé na PCB, pinos horizontais para −X
    p.add("hdr_plastico", box(2.5, 7.62, 2.5, HDR_X - 1.25, cy - 3.81, T), "plastic_black")
    for k in range(3):
        y = cy - 2.54 + k * 2.54
        p.add("hdr_pino", box(HDR_X + HDR_OUT, 0.64, 0.64, -HDR_OUT, y - 0.32, T + 1.25 - 0.32), "gold")
    p.keepout("hdr_dupont", dupont_side_keepout(3, -HDR_OUT, cy, T + 1.25, "y", -1))
    p.anchor("centro", (cx, cy, 0))
    p.anchor("topo_chave", (cx, cy, T + SW_BODY_H))
    return p
