"""Tecla impressa para chave tátil 12×12 (peça nossa, para imprimir na A1).

Encaixa no êmbolo quadrado de 3,8 da chave (Omron B3F-4055, tipo projetado) e passa
por uma janela na tampa. A aba de baixo, mais larga que a janela, segura a tecla por
dentro; ela é colocada pela parte de baixo antes do módulo.

Convenção: eixo do encaixe em X=Y=0, Z=0 na face de baixo da tecla. Altura total =
aba + folga até a tampa + tampa + quanto sobe acima dela (a tampa entra como parâmetro).
"""

from __future__ import annotations

import cadquery as cq

from .common import Part, Spec

S = Spec(
    "tecla",
    "Tecla impressa para chave 12×12 (projeto nosso)",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "teste": "peças de teste impressas na A1 em PLA, encaixadas à mão (2027-01-01)",
        "omron": "https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3f.pdf (B3F-4055: êmbolo quadrado 3,8, projeta 3,0 acima do corpo)",
    },
)
L = S.d("LADO", 13.0, "projeto", "lado do topo (quadrado de cantos arredondados)")
R = S.d("RAIO", 2.0, "projeto", "raio dos cantos")
ABA = S.d("ABA", 1.0, "projeto", "aba de retenção: quanto passa da janela de cada lado")
ABA_T = S.d("ABA_T", 1.0, "projeto", "espessura da aba")
ACIMA = S.d("ACIMA", 2.5, "projeto", "quanto a tecla sobe acima da face de cima da tampa")
FOLGA_TAMPA = S.d("FOLGA_TAMPA", 0.5, "projeto", "folga entre a aba e a face de baixo da tampa (curso 0,25 + margem)")
FOLGA_CURSO = S.d("FOLGA_CURSO", 0.5, "projeto", "folga entre a tecla e o corpo da chave em repouso")
ENCAIXE = S.d("ENCAIXE", 3.8, "omron", "êmbolo quadrado 3,8 (variante do módulo não confirmada)", ok=False)
FOLGA_ENCAIXE = S.d("FOLGA_ENCAIXE", 0.2, "teste", "folga por lado no encaixe: peça de 3 pontos, justa no êmbolo")
PROF = S.d("PROF_ENCAIXE", 2.5, "projeto", "profundidade do encaixe: êmbolo de 3,0 menos FOLGA_CURSO")
CHANFRO = S.d("CHANFRO", 0.6, "projeto", "arredondamento da borda de cima")


def altura(lid: float) -> float:
    return ABA_T + FOLGA_TAMPA + lid + ACIMA


def build(lid: float, cor: str = "plastic_beige") -> Part:
    h = altura(lid)
    la = L + 2 * ABA
    aba = cq.Workplane("XY").rect(la, la).extrude(ABA_T).edges("|Z").fillet(R + ABA)
    corpo = cq.Workplane("XY").workplane(offset=ABA_T).rect(L, L).extrude(h - ABA_T).edges("|Z").fillet(R).faces(">Z").edges().fillet(CHANFRO)
    e = ENCAIXE + 2 * FOLGA_ENCAIXE
    tecla = aba.union(corpo).cut(cq.Workplane("XY").rect(e, e).extrude(PROF))
    p = Part("tecla", S)
    p.add("tecla", tecla, cor)
    p.anchor("aba_topo", (0, 0, ABA_T))
    p.anchor("topo", (0, 0, h))
    return p
