"""GY-PCM5102: DAC I2S PCM5102A com jack 3,5 mm (módulo genérico, SmartKits).

Sem desenho do fabricante. Contorno e furos vêm de um footprint KiCad de terceiros;
o jack tem divergência entre footprint e foto (ver `JACK_*`).

Convenção: origem no canto inferior esquerdo, jack saindo pela aresta Y=0 perto da
aresta direita; header de 6 sinais na aresta esquerda (X=1,495).
"""

from . import cabos
from .cabos import dupont_keepout, p2_keepout
from .common import Part, Spec, box, cyl, pcb, pin_header

S = Spec(
    "pcm5102",
    "GY-PCM5102 (DAC I2S com jack 3,5 mm)",
    {
        "medido": "peça na mão, paquímetro (2027-01-01)",
        "kicad": "https://github.com/sstojos/zynthian-miniature/blob/main/GY-PCM5102.kicad_mod",
        "smartkits": "https://www.smartkits.com.br/modulo-decodificador-de-audio-i2s-pcm5102",
        "foto": "fotos da listagem SmartKits (escala pelo comprimento de 31,6)",
        "projeto": "parâmetro de projeto",
    },
)
L = S.d("PCB_L", 31.49, "medido", "comprimento (footprint: 31,6)")
W = S.d("PCB_W", 17.74, "medido", "largura (footprint: 17)")
T = S.d("PCB_T", 1.63, "medido", "espessura da placa")
R = S.d("PCB_R", 1.5, "kicad", "cantos R1,5")
HA_X = S.d("HDR_A_X", 1.495, "kicad", "6 furos em X=1,495, Y 2,15…14,85")
HA_Y0 = S.d("HDR_A_Y0", 2.15, "kicad", "primeiro furo (VIN)")
JACK_X0 = S.d("JACK_X0", 24.0, "kicad", "corpo 24,0–28,7 no footprint; foto sugere 24,1–30,5", ok=False)
JACK_W = S.d("JACK_W", 6.0, "foto", "largura do corpo: 4,7 (footprint) × 6,4 (foto)", ok=False)
JACK_OUT = S.d("JACK_OUT", 1.5, "kicad", "boca sai 1,5 além da aresta Y=0")
JACK_LEN = S.d("JACK_LEN", 14.0, "kicad", "de Y −1,5 a 12,5")
JACK_H = S.d("JACK_H", 5.0, "foto", "altura do corpo do jack acima da PCB", ok=False)
SAIDA_L = S.d("SAIDA_FIOS", 4.0, "projeto", "saída L/G/R para o TDA1308: fios soldados nos terminais de trás do jack (pads de saída do módulo não conferidos)", ok=False)
PLUG_D = S.d("PLUG_D", 10.0, "projeto", "plugue P2 com capa: diâmetro reservado fora da parede")
PLUG_L = S.d("PLUG_L", 35.0, "projeto", "comprimento reservado do plugue + curva")


def build() -> Part:
    p = Part("pcm5102", S)
    p.add("pcb", pcb(L, W, T, R), "pcb_purple")
    xc = JACK_X0 + JACK_W / 2
    zc = T + JACK_H / 2
    jack = box(JACK_W, JACK_LEN, JACK_H, JACK_X0, -JACK_OUT, T)
    jack = jack.cut(cyl(3.6, 4.0, xc, -JACK_OUT - 0.1, zc, axis=(0, 1, 0)))
    p.add("jack", jack, "plastic_black")
    p.add("chip", box(6.5, 4.4, 1.2, 12.0, 6.0, T), "ic")
    if cabos.FIACAO == "dupont":  # o header vem solto; na fiação por solda os fios vão direto nos furos
        b, pn = pin_header(1, 6, HA_X, HA_Y0, T, above=8.5, below=3.0)
        p.add("hdr_plastico", b, "plastic_black").add("hdr_pinos", pn, "gold")
        p.keepout("hdr_dupont", dupont_keepout(1, 6, HA_X, HA_Y0, T + 2.5))
    else:
        p.keepout("fios", box(2.54, 6 * 2.54, cabos.SOLDA_FOLGA, HA_X - 1.27, HA_Y0 - 1.27, T))
    # saída L/G/R para o TDA1308: fios soldados atrás do jack (o jack fica por dentro, sem plugue)
    p.keepout("fios_saida", box(JACK_W, SAIDA_L, JACK_H, JACK_X0, JACK_LEN - JACK_OUT, T))
    p.anchor("jack", (xc, -JACK_OUT, zc))
    p.keepout("jack_plugue", p2_keepout((xc, -JACK_OUT, zc), (0, -1, 0), PLUG_D, PLUG_L))
    return p
