"""Fixação M2: parafuso cabeça panela Phillips direto no plástico, sem porca.

A peça presa tem furo passante (FURO); a torre ou o poste tem um furo-piloto (PILOTO) onde o parafuso abre a própria
rosca. Serve parafuso M2 autoatarraxante para plástico ou M2 comum de máquina.
"""

from __future__ import annotations

from dataclasses import dataclass

from .common import Spec, cyl

S = Spec(
    "m2",
    "Fixação só com parafusos M2 cabeça panela Phillips de 6, 8 e 10, direto no plástico",
    {
        "iso7045": "ISO 7045, parafuso cabeça panela Phillips M2: cabeça Ø4,0 (dk), altura 1,6 (k)",
        "projeto": "parâmetro de projeto",
    },
)
CABECA_D = S.d("CABECA_D", 4.0, "iso7045", "diâmetro da cabeça")
CABECA_K = S.d("CABECA_K", 1.6, "iso7045", "altura da cabeça")
FURO = S.d("FURO", 2.4, "projeto", "furo passante do M2 nas peças impressas que ele prende")
PILOTO = S.d("PILOTO", 1.8, "projeto", "furo-piloto nas torres e postes: impresso sai perto de 1,7, e o parafuso abre a rosca", ok=False)
ENTRADA = S.d("ENTRADA", 0.3, "projeto", "boca do piloto com o Ø do furo passante: o plástico que sobe não afasta a peça")
TORRE_D = S.d("TORRE_TAMPA_D", 7.4, "projeto", "torres da tampa que prendem o bloco e pilares da DEV-KIT: 2,8 de plástico em volta do piloto")
PEGA_MIN = S.d("PEGA_MIN", 2.5, "projeto", "rosca mínima dentro do plástico")
COMPRIMENTOS = (6, 8, 10)


@dataclass
class Fixacao:
    """Um parafuso: sentido −1 = de cima para baixo; zh = face de baixo da cabeça; zi = face da torre ou do poste, onde
    começa a rosca; pilha = o que fica preso entre a cabeça e zi; L_max = o maior comprimento que o furo aceita."""
    nome: str
    x: float
    y: float
    sentido: int
    zh: float
    L: int
    zi: float
    onde: str
    pilha: str
    L_max: int = 0

    @property
    def na_tampa(self) -> bool:  # rosca numa torre da tampa, parafuso de baixo
        return self.nome.startswith(("bloco", "bandeja", "moldura", "travessa"))

    @property
    def ponta(self) -> float:
        return self.zh + self.sentido * self.L

    @property
    def pega(self) -> float:
        """Rosca dentro do plástico."""
        return abs(self.ponta - self.zi) - ENTRADA

    def furo(self, fundo=None):
        """O sólido a cortar: a entrada e o piloto, até 0,3 além do maior parafuso ou até `fundo`."""
        fim = self.zh + self.sentido * (max(self.L, self.L_max) + 0.3) if fundo is None else fundo
        lo, hi = sorted((fim, self.zi - self.sentido * 0.5))
        e0, e1 = sorted((self.zi - self.sentido * 0.5, self.zi + self.sentido * ENTRADA))
        return cyl(PILOTO, hi - lo, self.x, self.y, lo).fuse(cyl(FURO, e1 - e0, self.x, self.y, e0))


def cabeca(x, y, z):
    """Cabeça do parafuso (ISO 7045) com a face de baixo em z."""
    return cyl(CABECA_D, CABECA_K, x, y, z)
