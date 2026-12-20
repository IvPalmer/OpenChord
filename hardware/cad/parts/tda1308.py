"""Módulo amplificador de fone TDA1308 estéreo (Mercado Livre MLBU1452696207).

Entre a saída L/R da PCM5102 e o PJ-324 nº 1 (fone/linha), alimentado em 5 V (VCC_5V).

Medidas e pads pelas fotos do próprio anúncio, lidas em 2026-12-20: 20 × 20 cotados na foto; posição dos furos pela foto
retificada (erro de leitura ≈ 0,3). Componentes todos de superfície, sem eletrolítico.

Convenção: origem no canto da PCB, Z=0 na face de baixo. Entrada R/GND/L na aresta X=0, saída R/GND/L na aresta X=L,
VCC +/− na aresta Y=0, furo de fixação no canto da origem.
"""

from . import cabos
from .common import Part, Spec, box, cyl, pcb

S = Spec(
    "tda1308",
    "Módulo amplificador de fone TDA1308 estéreo (Mercado Livre)",
    {
        "ml": "https://www.mercadolivre.com.br/modulo-amplificador-para-fones-de-ouvido-tda1308-estereo/up/MLBU1452696207 (fotos do anúncio, 2026-12-20)",
        "projeto": "parâmetro de projeto",
    },
    note="Alimentação 5 V (VCC_5V); entrada da saída L/R da PCM5102, saída para o PJ-324 nº 1. Espessura e altura supostas.",
)
L = S.d("PCB_L", 20.0, "ml", "20 × 20, cotado na foto")
W = S.d("PCB_W", 20.0, "ml", "idem")
T = S.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
COMP_H = S.d("COMP_H", 2.0, "ml", "componentes de superfície; o CI SO8 é o mais alto (≈1,75)", ok=False)
PAD_IN = S.d("PAD_BORDA", 1.7, "ml", "fileiras de entrada e saída: centro a ≈1,7 da aresta, passo 2,54", ok=False)
PAD_Y0 = S.d("PAD_Y0", 11.5, "ml", "terminal R da entrada e da saída; GND e L a +2,54 e +5,08", ok=False)
VCC_X0 = S.d("VCC_X0", 13.6, "ml", "terminal VCC +; o − a +2,54", ok=False)
VCC_Y = S.d("VCC_Y", 2.6, "ml", "centro dos terminais de VCC à aresta", ok=False)
FURO = S.d("FURO_XY", 2.9, "ml", "furo de fixação, centro a ≈2,9 das duas arestas", ok=False)
FURO_D = S.d("FURO_D", 3.4, "ml", "diâmetro do furo", ok=False)


def build() -> Part:
    p = Part("tda1308", S)
    p.add("pcb", pcb(L, W, T, 0, [(FURO, FURO, FURO_D)]), "pcb_red")
    p.add("ci", box(4.0, 5.0, 1.75, 8.0, 10.7, T), "ic")
    for x, y in ((4.4, 7.6), (4.5, 10.8), (6.5, 9.7), (6.5, 13.4), (5.5, 16.9), (8.6, 18.4), (12.3, 18.4), (8.0, 6.9), (11.4, 6.9), (15.0, 6.6), (15.0, 8.7), (14.7, 11.3), (14.7, 15.0)):
        p.add("smd", box(2.0, 1.2, 0.8, x - 1.0, y - 0.6, T), "ic")

    def fileira(nome: str, n: int, x0: float, y0: float, along: str):
        dx, dy = (2.54, 0.0) if along == "x" else (0.0, 2.54)
        for k in range(n):
            p.add("pad", cyl(1.6, 0.05, x0 + k * dx, y0 + k * dy, T), "gold")
        nx, ny = (n, 1) if along == "x" else (1, n)
        # fio soldado no pad (ou jumper, em --dupont): convenção de `cabos`
        p.keepout(nome, cabos.dupont_keepout(nx, ny, x0, y0, T, pin_above_body=0.0))

    fileira("fios_entrada", 3, PAD_IN, PAD_Y0, "y")  # R, GND, L da PCM5102
    fileira("fios_saida", 3, L - PAD_IN, PAD_Y0, "y")  # R, GND, L para o PJ-324 nº 1
    fileira("fios_5v", 2, VCC_X0, VCC_Y, "x")  # VCC +, VCC −
    p.anchor("entrada", (PAD_IN, W / 2, T))
    p.anchor("saida", (L - PAD_IN, W / 2, T))
    return p
