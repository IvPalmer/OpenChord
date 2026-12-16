"""KY-040: encoder rotativo EC11 com chave, em módulo genérico.

Fontes fracas para a PCB (listagens divergem entre 26 e 32 mm; os 32 parecem incluir
os pinos). Encoder pelo desenho ALPS EC11E15244G1 + catálogo EC11 (bucha M7×0,75).

Convenção: origem no canto inferior esquerdo da PCB; eixo do encoder no centro da
parte sem header; header de 5 pinos em ângulo reto saindo pela aresta X=0.
"""

from .cabos import SOLDA_FOLGA, dupont_side_keepout
from .common import Part, Spec, box, cyl, pcb

S = Spec(
    "ky040",
    "KY-040 (encoder EC11 com chave)",
    {
        "smartkits": "https://www.smartkits.com.br/encoder-decoder-ky-040-rotacional",
        "tbd": "https://github.com/tbdtechpro/tbd-kicad (docs/components.md: estimativa 26×19, 'not measured')",
        "kitsguru": "listagem KitsGuru (via busca): furos Ø2,75, passo 13,75",
        "alps": "https://datasheet.lcsc.com/datasheet/pdf/b5d2b31b7daa069f75c307d922b65b36.pdf (ALPS EC11E15244G1)",
        "alps_cat": "catálogo ALPS EC11 (bucha roscada M7×0,75)",
        "foto": "fotos da listagem SmartKits",
    },
)
L = S.d("PCB_L", 26.0, "tbd", "26 (estimativa; listagens: 32 com pinos)", ok=False)
W = S.d("PCB_W", 19.0, "smartkits", "19 (todas as listagens)")
T = S.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
HOLE_D = S.d("HOLE_D", 2.75, "kitsguru", "Ø2,75 (um vendedor)", ok=False)
HOLE_PITCH = S.d("HOLE_PITCH", 13.75, "kitsguru", "passo 13,75 (um vendedor)", ok=False)
ENC_W = S.d("ENC_W", 11.7, "alps", "largura do corpo 11,7")
ENC_L = S.d("ENC_L", 12.0, "alps", "6 + 6 em torno do eixo")
ENC_BODY_H = S.d("ENC_BODY_H", 6.5, "alps", "altura do corpo com a chave: leitura do desenho incerta (4,5 de base + suporte da chave)", ok=False)
SHAFT_D = S.d("SHAFT_D", 6.0, "alps", "Ø6 −0,05")
SHAFT_FLAT = S.d("SHAFT_FLAT", 4.5, "alps", "face chata 4,5")
SHAFT_TOP = S.d("SHAFT_TOP", 24.5, "alps", "24,5 da face de montagem à ponta (EC11E15244G1)")
BUSH_D = S.d("BUSH_D", 7.0, "alps_cat", "rosca M7×0,75")
BUSH_L = S.d("BUSH_L", 7.0, "alps_cat", "comprimento da rosca ≈7 (desenho pequeno)", ok=False)
HDR_OUT = S.d("HDR_OUT", 6.0, "foto", "pinos ≈6 além da PCB", ok=False)
ENC_CX = S.d("ENC_CX", 15.5, "foto", "eixo do encoder em X (centro da área sem header)", ok=False)


def build(corte: float = 0.0) -> Part:
    """`corte`: quanto se tira da ponta do eixo (para o knob ficar na altura certa)."""
    p = Part("ky040", S)
    cy = W / 2
    holes = [(ENC_CX - HOLE_PITCH / 2, 2.0, HOLE_D), (ENC_CX + HOLE_PITCH / 2, W - 2.0, HOLE_D)]
    p.add("pcb", pcb(L, W, T, 0, holes), "pcb_blue")
    p.add("corpo", box(ENC_L, ENC_W, ENC_BODY_H, ENC_CX - ENC_L / 2, cy - ENC_W / 2, T), "metal")
    p.add("bucha", cyl(BUSH_D, BUSH_L, ENC_CX, cy, T + ENC_BODY_H), "metal")
    z0 = T + ENC_BODY_H + BUSH_L
    shaft = cyl(SHAFT_D, SHAFT_TOP - corte - ENC_BODY_H - BUSH_L, ENC_CX, cy, z0)
    shaft = shaft.cut(box(SHAFT_D, SHAFT_D, 10.0, ENC_CX - SHAFT_D / 2, cy + SHAFT_FLAT - SHAFT_D / 2, T + SHAFT_TOP - 10.0))
    p.add("eixo", shaft, "metal")
    p.add("hdr_plastico", box(2.5, 12.7, 2.5, 0.6, cy - 6.35, T), "plastic_black")
    for k in range(5):
        y = cy - 5.08 + k * 2.54
        p.add("hdr_pino", box(1.85 + HDR_OUT, 0.64, 0.64, -HDR_OUT, y - 0.32, T + 0.93), "gold")
    p.keepout("hdr_dupont", dupont_side_keepout(5, -HDR_OUT, cy, T + 1.25, "y", -1))
    p.anchor("eixo", (ENC_CX, cy, T + ENC_BODY_H))  # face de montagem (base da bucha)
    p.anchor("ponta", (ENC_CX, cy, T + SHAFT_TOP - corte))
    for i, (x, y, _) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
    return p


def build_fios_baixo(corte: float = 0.0) -> Part:
    """Sem o header em ângulo reto: os 5 fios soldados nos furos do header, saindo por baixo da PCB."""
    p = build(corte)
    p.items = [it for it in p.items if not it[0].startswith("hdr_")]
    p.keepouts.pop("hdr_dupont", None)
    p.keepout("fios_baixo", box(2.4, 5 * 2.54, SOLDA_FOLGA, 0.3, W / 2 - 6.35, -SOLDA_FOLGA))
    return p
