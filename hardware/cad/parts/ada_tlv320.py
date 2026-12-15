"""Adafruit #6309 TLV320DAC3100 (DAC I2S com fone e alto-falante).

Convenção Adafruit: canto inferior esquerdo, Z=0 na face de baixo; jack na aresta X=L.
"""

from . import cabos
from .cabos import dupont_keepout, p2_keepout
from .common import Part, Spec, box, cyl, pcb, pin_header

S = Spec(
    "tlv320",
    "Adafruit #6309 TLV320DAC3100",
    {
        "brd": "https://github.com/adafruit/Adafruit-TLV320DAC3100-I2S-DAC-PCB",
        "cad": "https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/6309%20TLV320DAC3100%20I2S%20DAC (MIT)",
        "fab": "https://cdn-learn.adafruit.com/assets/assets/000/136/053/original/adafruit_products_fab.png",
        "projeto": "parâmetro de projeto",
    },
)
L = S.d("PCB_L", 31.75, "brd", "1,25\"")
W = S.d("PCB_W", 25.40, "brd", "1,00\"")
T = S.d("PCB_T", 1.57, "cad", "3MF")
JACK_Y = S.d("JACK_Y", 16.8, "brd", "eixo do plugue em Y≈16,83 (3MF 16,76)")
JACK_X0 = S.d("JACK_X0", 19.54, "cad", "corpo X 19,54–33,54 (sai 1,79)")
JACK_H = S.d("JACK_H", 4.8, "cad", "4,8 acima da PCB")
JACK_ZC = S.d("JACK_ZC", 2.4, "cad", "eixo do plugue acima da PCB: metade da altura, não medido", ok=False)
PLUG_D = S.d("PLUG_D", 10.0, "projeto", "plugue P2 com capa")
PLUG_L = S.d("PLUG_L", 35.0, "projeto", "plugue + curva")


def build() -> Part:
    p = Part("tlv320", S)
    holes = [(29.21, 2.54, 2.5), (2.54, 22.86, 2.5), (29.21, 22.86, 2.5)]
    p.add("pcb", pcb(L, W, T, 2.54, holes), "pcb_black")
    jack = box(33.54 - JACK_X0, 6.4, JACK_H, JACK_X0, JACK_Y - 3.2, T)
    zc = T + JACK_ZC
    jack = jack.cut(cyl(3.6, 4.0, 33.54 + 0.1, JACK_Y, zc, axis=(-1, 0, 0)))
    p.add("jack", jack, "plastic_black")
    p.add("jst_spk", box(7.6, 7.9, 4.8, 23.73, 5.07, T), "plastic_white")
    p.add("chip", box(4.0, 4.0, 0.9, 10.0, 10.0, T), "ic")
    if cabos.FIACAO == "dupont":  # headers vêm soltos; na fiação por solda os fios vão direto nos furos
        for y0, n, x0 in ((2.54, 10, 1.905), (22.86, 8, 6.985)):
            b, pn = pin_header(n, 1, x0, y0, T, above=8.5, below=3.0)
            p.add("hdr_plastico", b, "plastic_black").add("hdr_pinos", pn, "gold")
        p.keepout("hdr_dupont_a", dupont_keepout(10, 1, 1.905, 2.54, T + 2.5))
    else:
        p.keepout("fios", box(10 * 2.54, 2.54, cabos.SOLDA_FOLGA, 1.905 - 1.27, 2.54 - 1.27, T))
    p.keepout("jack_plugue", p2_keepout((33.54, JACK_Y, zc), (1, 0, 0), PLUG_D, PLUG_L))
    p.anchor("jack", (33.54, JACK_Y, zc))
    for i, (x, y, _) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
    return p
