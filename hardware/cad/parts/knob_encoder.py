"""Knob do encoder (peça nossa, para imprimir em PETG).

Entra no eixo em D do KY-040 (EC11) e fica com o topo na altura da capa do joystick. O encoder
fica preso pela porca M7 da bucha, sobre a tampa. A saia fica acima da porca o bastante para o
clique do encoder descer sem raspar, e um rebaixo por baixo passa por cima da bucha.

Convenção: eixo em X=Y=0, Z=0 na face de baixo (a saia). A face chata do furo em D fica do
lado +Y, como no `ky040.py`, e a marca de posição aponta para ela.
Imprime de cabeça para baixo: o topo na mesa, sem suporte.
"""

from __future__ import annotations

import math

import cadquery as cq

from . import ky040
from .common import Part, Spec, box, cyl

S = Spec(
    "knob",
    "Knob do encoder (projeto nosso)",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "teste": "peças de teste impressas na A1 em PLA, encaixadas à mão (2027-01-01)",
        "alps": "https://datasheet.lcsc.com/datasheet/pdf/b5d2b31b7daa069f75c307d922b65b36.pdf (ALPS EC11E15244G1: "
                "'Travel of push-on switch 0.5mm', '0.5±0.3mm')",
    },
)
D = S.d("DIAMETRO", 13.0, "projeto", "Ø do corpo (o plano do firmware prevê ≈13)")
CURSO = S.d("CURSO_CLIQUE", 0.8, "alps", "curso do clique 0,5 ± 0,3 (máximo)")
FOLGA_PORCA = S.d("FOLGA_PORCA", 1.5, "projeto", "da saia ao topo da porca: curso de até 0,8 + 0,7")
PORCA_T = S.d("PORCA_T", 2.0, "projeto", "porca M7 × 0,75 da bucha: espessura (o datasheet não traz a porca)", ok=False)
PORCA_S = S.d("PORCA_S", 9.0, "projeto", "porca M7: medida entre faces (idem)", ok=False)
FOLGA_EIXO = S.d("FOLGA_EIXO", 0.2, "teste", "folga por lado no furo em D: peça de 3 pontos, justa no eixo")
FOLGA_PONTA = S.d("FOLGA_PONTA", 0.5, "projeto", "da ponta do eixo ao fundo do furo, e da bucha ao teto do rebaixo além do curso")
TOPO = S.d("PAREDE_TOPO", 1.0, "projeto", "parede acima do fundo do furo")
REBAIXO_D = S.d("REBAIXO_D", 9.0, "projeto", "Ø do rebaixo por baixo, sobre a bucha M7")
RANHURAS = S.d("RANHURAS", 20, "projeto", "ranhuras verticais na lateral, para girar com o dedo", unit="—")
RANHURA_D = S.d("RANHURA_D", 1.2, "projeto", "Ø das ranhuras (meio cilindro cortado na borda)")
MARCA_L = S.d("MARCA_L", 0.8, "projeto", "largura da marca de posição no topo")
MARCA_P = S.d("MARCA_P", 0.6, "projeto", "profundidade da marca")
CHANFRO = S.d("CHANFRO", 0.6, "projeto", "chanfro da borda de cima")


def medidas(zt: float, lid: float, assento: float = 0.0) -> dict:
    """Medidas do knob para a tampa com a face de cima em `zt` e espessura `lid`. O corpo do encoder encosta num
    assento impresso de `assento` sob a tampa. O eixo entra inteiro: é ele que dá a altura do knob."""
    z0 = zt + PORCA_T + FOLGA_PORCA  # saia
    face = zt - lid - assento  # face de cima do corpo do encoder
    ponta = face - ky040.ENC_BODY_H + ky040.SHAFT_TOP
    bucha = face + ky040.BUSH_L
    topo = ponta + FOLGA_PONTA + TOPO
    return {
        "z0": z0,
        "altura": topo - z0,
        "topo_acima_tampa": topo - zt,
        "rebaixo": max(bucha + CURSO + FOLGA_PONTA - z0, 0.6),
        "ponta_acima_tampa": ponta - zt,
        "furo": ponta + FOLGA_PONTA - z0,  # fundo do furo em D, medido da saia
        "encaixe": ponta - max(bucha + CURSO + FOLGA_PONTA, ponta - ky040.SHAFT_FLAT_L + 0.8),  # trecho em D dentro do knob
    }


def solido(altura: float, rebaixo: float) -> cq.Shape:
    r = D / 2
    corpo = cq.Workplane("XY").circle(r).extrude(altura).edges(">Z").chamfer(CHANFRO).val()
    n = int(RANHURAS)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        corpo = corpo.cut(cyl(RANHURA_D, altura + 2.0, r * math.cos(a), r * math.sin(a), -1.0))
    corpo = corpo.cut(box(MARCA_L, r + 1.0, MARCA_P + 1.0, -MARCA_L / 2, 0.0, altura - MARCA_P))
    corpo = corpo.cut(cyl(REBAIXO_D, rebaixo, 0.0, 0.0, -0.01))
    dfuro = ky040.SHAFT_D + 2 * FOLGA_EIXO
    chata = ky040.SHAFT_FLAT - ky040.SHAFT_D / 2 + FOLGA_EIXO  # a face chata, em y
    fundo = altura - TOPO
    furo = cyl(dfuro, fundo - rebaixo + 0.02, 0.0, 0.0, rebaixo - 0.01)
    furo = furo.cut(box(dfuro, dfuro, fundo + 1.0, -dfuro / 2, chata, -0.5))
    redondo = fundo - FOLGA_PONTA - ky040.SHAFT_FLAT_L + 0.8  # abaixo da face chata o eixo é redondo
    return corpo.cut(furo).cut(cyl(dfuro + 0.2, redondo, 0.0, 0.0, 0.0))


def build(altura: float, rebaixo: float, cor: str = "plastic_black") -> Part:
    """O knob e a porca da bucha (que fica na tampa, PORCA_T + FOLGA_PORCA abaixo da saia)."""
    p = Part("knob_encoder", S)
    p.add("knob", solido(altura, rebaixo), cor)
    porca = cq.Workplane("XY").polygon(6, PORCA_S / math.cos(math.pi / 6)).extrude(PORCA_T).faces(">Z").workplane().hole(ky040.BUSH_D)
    p.add("porca", porca.val().moved(cq.Location(cq.Vector(0, 0, -FOLGA_PORCA - PORCA_T))), "metal")
    p.anchor("eixo", (0.0, 0.0, 0.0))
    return p
