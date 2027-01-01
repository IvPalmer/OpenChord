"""OLED 1,3" 128×64 I²C de 4 pinos (SH1106 ou SSD1306, módulo genérico).

Painel pelo datasheet DisplayModule DM-OLED13-637 (painel nu); posição do vidro na
PCB e furos vêm de listagens/fotos.

Convenção: origem no canto inferior esquerdo da PCB vista pela frente (lado do
vidro), header de 4 pinos na aresta superior, vidro em +Z.
"""

from . import cabos
from .common import Part, Spec, box, pcb

S = Spec(
    "oled13",
    "OLED 1,3\" 128×64 I²C 4 pinos",
    {
        "medido": "peça na mão, paquímetro (2027-01-01)",
        "dm": "https://cdn.shopify.com/s/files/1/0264/7629/files/DM-OLED13-637_Datasheet.pdf (p. 3 e 7)",
        "audiophonics": "listagem Audiophonics SH1106 35,4×33,5 (furos 30×28)",
        "smartkits": "https://www.smartkits.com.br (módulo display OLED 1,3\" I2C)",
        "foto": "fotos da listagem SmartKits",
    },
)
L = S.d("PCB_L", 35.5, "medido", "comprimento (datasheet: 35,4)")
W = S.d("PCB_W", 33.8, "medido", "largura (datasheet: 33,5)")
TOTAL_T = S.d("TOTAL_T", 2.7, "dm", "espessura do módulo sem header")
GLASS_L = S.d("GLASS_L", 34.5, "dm", "vidro 34,5")
GLASS_W = S.d("GLASS_W", 23.0, "dm", "painel 34,5 × 23 (19,2 de cobertura + 3,8 da região do FPC)")
GLASS_T = S.d("GLASS_T", 1.6, "dm", "vidro 1,4 ± 0,1 + polarizador 0,2")
VA_L = S.d("VA_L", 31.42, "dm", "área de visão 31,42 × 16,7")
VA_W = S.d("VA_W", 16.7, "dm", "idem")
VA_FROM_TOP = S.d("VA_FROM_TOP", 2.1, "dm", "A/A a 2,1 da borda oposta ao FPC (desenho rotacionado)", ok=False)
GLASS_Y0 = S.d("GLASS_Y0", 4.0, "medido", "do vidro à borda oposta aos pinos")
HOLE_DX = S.d("HOLE_DX", 31.06, "medido", "centro a centro: vão interno 27,94 + Ø3,12")
HOLE_DY = S.d("HOLE_DY", 28.72, "medido", "centro a centro: vão interno 25,6 + Ø3,12")
HOLE_D = S.d("HOLE_D", 3.12, "medido", "Ø dos 4 furos")
HDR_BACK = S.d("HDR_BACK", 1, "foto", "pinos do header saem pelas costas (pré-soldado?)", ok=False, unit="—")


def build() -> Part:
    p = Part("oled13", S)
    pcb_t = TOTAL_T - GLASS_T
    x0, y0 = (L - HOLE_DX) / 2, (W - HOLE_DY) / 2
    holes = [(x0, y0, HOLE_D), (x0 + HOLE_DX, y0, HOLE_D), (x0, y0 + HOLE_DY, HOLE_D), (x0 + HOLE_DX, y0 + HOLE_DY, HOLE_D)]
    p.add("pcb", pcb(L, W, pcb_t, 0, holes), "pcb_blue")
    gx = (L - GLASS_L) / 2
    p.add("vidro", box(GLASS_L, GLASS_W, GLASS_T, gx, GLASS_Y0, pcb_t), "glass")
    vax = (L - VA_L) / 2
    va_y1 = GLASS_Y0 + GLASS_W - VA_FROM_TOP
    p.add("area_visao", box(VA_L, VA_W, 0.05, vax, va_y1 - VA_W, TOTAL_T), "screen")
    hx0 = L / 2 - 1.5 * 2.54
    hy = W - 1.6
    # plástico do header nas costas, pinos saindo para trás (ponta de solda 0,5 na frente)
    p.add("hdr_plastico", box(10.16, 2.54, 2.5, hx0 - 1.27, hy - 1.27, -2.5), "plastic_black")
    for k in range(4):
        p.add("hdr_pino", box(0.64, 0.64, 8.5 + pcb_t + 0.5, hx0 + k * 2.54 - 0.32, hy - 0.32, -8.5), "gold")
    h = cabos.DUPONT_H + cabos.CABO_CURVA if cabos.FIACAO == "dupont" else 6.0 + cabos.SOLDA_FOLGA
    p.keepout("hdr_dupont", box(10.16, 2.54, h, hx0 - 1.27, hy - 1.27, -2.5 - h))
    p.anchor("va_centro", (L / 2, va_y1 - VA_W / 2, TOTAL_T))
    for i, (x, y, _) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
    return p
