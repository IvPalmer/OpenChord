"""Módulo amplificador de fone TDA1308 estéreo (Mercado Livre MLBU1452696207).

Entre a saída L/R da PCM5102 e o PJ-324 nº 1 (fone/linha), alimentado em 5 V (VCC_5V).

Sem medidas: o anúncio do Mercado Livre devolveu 403 (busca e navegador) em 2026-12-15 e
nenhum desenho foi achado. Tudo aqui é envelope paramétrico, marcado como não verificado;
medir o módulo entregue e acertar `PCB_L`, `PCB_W` e a posição dos pads antes de imprimir.

Convenção: origem no canto da PCB, Z=0 na face de baixo. Pads em três fileiras (suposição):
entrada L/G/R na aresta X=0, saída L/G/R na aresta X=L, VCC/GND na aresta Y=0. Se o módulo
vier com jack de 3,5 mm, ele fica por dentro e os fios saem dos pads.
"""

from . import cabos
from .common import Part, Spec, box, cyl

S = Spec(
    "tda1308",
    "Módulo amplificador de fone TDA1308 estéreo (Mercado Livre)",
    {
        "ml": "https://www.mercadolivre.com.br/modulo-amplificador-para-fones-de-ouvido-tda1308-estereo/up/MLBU1452696207 (403 em 2026-12-15: medidas não lidas)",
        "ebay": "anúncio eBay 'TDA1308 Digital Audio Headphone Amplifier Amp Preamplifier Board Module 20*20mm' (só o título, visto na busca; a página devolveu 403)",
        "projeto": "envelope de projeto, sem foto nem desenho",
    },
    note="Alimentação 5 V (VCC_5V); entrada da saída L/R da PCM5102, saída para o PJ-324 nº 1. Pads e altura supostos.",
)
L = S.d("PCB_L", 20.0, "ebay", "20 × 20 pelo título de um anúncio parecido; o do Mercado Livre não foi lido", ok=False)
W = S.d("PCB_W", 20.0, "ebay", "idem", ok=False)
T = S.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
COMP_H = S.d("COMP_H", 7.0, "projeto", "envelope dos componentes acima da PCB (eletrolíticos de saída, se houver)", ok=False)
PAD_IN = S.d("PAD_BORDA", 1.5, "projeto", "fileiras de pads a 1,5 da aresta, passo 2,54 (entrada, saída e alimentação)", ok=False)


def build() -> Part:
    p = Part("tda1308", S)
    p.add("pcb", box(L, W, T), "pcb_blue")
    p.add("componentes", box(L - 2 * (PAD_IN + 2.0), W - PAD_IN - 4.0, COMP_H, PAD_IN + 2.0, PAD_IN + 2.5, T), "cap_blue")
    p.add("ci", box(5.0, 4.0, 1.75, L / 2 - 2.5, W / 2 - 2.0, T), "ic")

    def fileira(nome: str, n: int, x0: float, y0: float, along: str):
        dx, dy = (2.54, 0.0) if along == "x" else (0.0, 2.54)
        for k in range(n):
            p.add("pad", cyl(1.6, 0.05, x0 + k * dx, y0 + k * dy, T), "gold")
        nx, ny = (n, 1) if along == "x" else (1, n)
        # fio soldado no pad (ou jumper, em --dupont): convenção de `cabos`
        p.keepout(nome, cabos.dupont_keepout(nx, ny, x0, y0, T, pin_above_body=0.0))

    yc = W / 2 - 2.54
    fileira("fios_entrada", 3, PAD_IN, yc, "y")  # L, G, R da PCM5102
    fileira("fios_saida", 3, L - PAD_IN, yc, "y")  # L, G, R para o PJ-324 nº 1
    fileira("fios_5v", 2, L / 2 - 1.27, PAD_IN, "x")  # VCC_5V, GND
    p.anchor("entrada", (PAD_IN, W / 2, T))
    p.anchor("saida", (L - PAD_IN, W / 2, T))
    return p
