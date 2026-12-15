"""Faixa de placa perfurada: OR de alimentação (2× 1N5822) e os resistores de 1/4 W.

Cortada da placa de fibra de vidro 8×12 cm (`painel.SPERF`) em COLUNAS × FILAS furos e
apoiada em dois trilhos impressos no fundo (berços do casco, nas pontas da faixa, onde não
há terminais). As peças vão em pé para caber na faixa estreita entre os capacitores e a
LiPo: o corpo fica sobre um furo e o outro terminal volta por cima até um furo vizinho.

Convenção: origem no canto inferior esquerdo da faixa, Z=0 na face de baixo; o furo
(coluna c, fila f) fica em X = (c + 0,5)·passo, Y = (f + 0,5)·passo.
"""

import math

from .common import Part, Spec, box, cyl
from .energia import DI_D, DI_FIO, DI_L
from .painel import P_FURO, P_PITCH, P_T, SPERF

SRES = Spec(
    "resistor",
    "Resistor de filme de carbono 1/4 W axial (33 Ω e 10 Ω do MIDI TRS, 5,1 kΩ do CC da USB-C)",
    {
        "yageo": "https://cdn.sparkfun.com/assets/a/9/3/0/e/yageo-cfr_datasheet.pdf (Yageo CFR, especificação de 27/09/2023 V.2, p. 3, linha CFR-25)",
    },
    note="O resistor da lista é genérico; o corpo de 1/4 W de filme de carbono segue o mesmo tamanho. Modelado no máximo da tolerância.",
)
R_L = SRES.d("CORPO_L", 6.8, "yageo", "L 6,3 ± 0,5 (máximo)")
R_D = SRES.d("CORPO_D", 2.6, "yageo", "ØD 2,4 ± 0,2 (máximo)")
R_FIO = SRES.d("TERMINAL_D", 0.6, "yageo", "Ød 0,55 ± 0,05 (máximo)")

S = Spec(
    "placa_or",
    "Faixa de placa perfurada com o OR de alimentação e os resistores (montagem nossa)",
    {"projeto": "parâmetro de projeto (escolha nossa)"},
)
COLS = int(S.d("COLUNAS", 12, "projeto", "furos ao longo de X (30,5 mm)", unit="—"))
FILAS = int(S.d("FILAS", 3, "projeto", "furos ao longo de Y (7,6 mm)", unit="—"))
PE = S.d("FOLGA_PE", 1.0, "projeto", "corpo em pé, 1 acima da placa")
CURVA = S.d("CURVA", 1.5, "projeto", "terminal sobe 1,5 acima do corpo antes de dobrar para o furo vizinho")
PONTA = S.d("PONTA_SOLDA", 1.5, "projeto", "terminal cortado 1,5 abaixo da placa (com a solda)")
TRILHO_H = S.d("TRILHO_H", 3.0, "projeto", "trilhos impressos: altura; a placa assenta num degrau de 1 mm")
TRILHO_W = S.d("TRILHO_W", 2.5, "projeto", "largura do trilho (1,5 sob a placa + 1 de borda)")

L = COLS * P_PITCH
W = FILAS * P_PITCH


def furo(c: int, f: int) -> tuple[float, float]:
    return (c + 0.5) * P_PITCH, (f + 0.5) * P_PITCH


def _em_pe(p: Part, rotulo: str, a, b, d_corpo: float, l_corpo: float, d_fio: float, cor: str):
    """Corpo em pé sobre o furo `a`; o outro terminal sobe, dobra e desce pelo furo `b`."""
    (x, y), (x2, y2) = furo(*a), furo(*b)
    z0 = P_T + PE
    p.add(rotulo, cyl(d_corpo, l_corpo, x, y, z0), cor)
    topo = z0 + l_corpo + CURVA
    p.add("terminal", cyl(d_fio, topo + PONTA, x, y, -PONTA), "metal")
    dx, dy = x2 - x, y2 - y
    n = math.hypot(dx, dy)
    p.add("terminal", cyl(d_fio, n, x, y, topo, axis=(dx / n, dy / n, 0)), "metal")
    p.add("terminal", cyl(d_fio, topo + PONTA, x2, y2, -PONTA), "metal")


def build() -> Part:
    p = Part("placa_or", SPERF)
    placa = box(L, W, P_T)
    for c in range(COLS):
        for f in range(FILAS):
            placa = placa.cut(cyl(P_FURO, P_T + 2, *furo(c, f), -1))
    p.add("placa", placa, "perfboard")
    # colunas 0 e COLS-1 ficam sobre os trilhos: sem terminais ali
    for a, b in (((2, 1), (4, 1)), ((6, 1), (8, 1))):  # 1N5822, catodos juntos no nó de 5 V
        _em_pe(p, "diodo", a, b, DI_D, DI_L, DI_FIO, "plastic_black")
    for a, b in (((9, 0), (10, 0)), ((9, 2), (10, 2)), ((10, 1), (9, 1))):  # 33 Ω, 10 Ω, 5,1 kΩ
        _em_pe(p, "resistor", a, b, R_D, R_L, R_FIO, "plastic_beige")
    p.anchor("centro", (L / 2, W / 2, 0))
    return p


def trilhos(x0: float, y0: float, z_placa: float, tol: float) -> list[tuple]:
    """Berços do casco (formato de `Config.bercos`) para a faixa com canto em (x0, y0) e face
    de baixo em `z_placa`: um trilho em cada ponta, com degrau de TRILHO_H − z_placa."""
    bp = TRILHO_H - z_placa
    borda = TRILHO_W - 1.5
    out = []
    for xt in (x0 - borda, x0 + L - 1.5):
        out.append((xt, y0 - 0.4, TRILHO_W, W + 0.7, TRILHO_H,
                    (x0 - tol, y0 - tol, L + 2 * tol, W + 2 * tol, bp)))
    return out
