"""Fixação M2: parafuso cabeça panela Phillips e porca sextavada presa num sextavado impresso.

Todo parafuso do projeto é M2 do kit do operador (6, 8, 10 e 12 mm, 10 de cada, e 50 porcas).
A porca entra de lado, com pinça, num sextavado de 4,2 com um rasgo até fora da peça: não gira
nem cai; entre ela e a peça presa fica plástico (APOIO), que segura o aperto.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq

from .common import Part, Spec, box, cyl

S = Spec(
    "m2",
    "Fixação só com parafusos M2 cabeça panela Phillips de 6, 8, 10 e 12 e porcas sextavadas M2",
    {
        "iso4032": "ISO 4032 / DIN 934, porca sextavada M2: s = 4,0 (entre faces), m = 1,6 (altura)",
        "iso7045": "ISO 7045, parafuso cabeça panela Phillips M2: cabeça Ø4,0 (dk), altura 1,6 (k)",
        "iso261": "ISO 261: passo grosso do M2 = 0,4",
        "kit": "kit do operador: 10 de cada comprimento (6/8/10/12) e 50 porcas",
        "projeto": "parâmetro de projeto",
    },
)
PORCA_S = S.d("PORCA_S", 4.0, "iso4032", "entre faces")
PORCA_M = S.d("PORCA_M", 1.6, "iso4032", "altura")
CABECA_D = S.d("CABECA_D", 4.0, "iso7045", "diâmetro da cabeça")
CABECA_K = S.d("CABECA_K", 1.6, "iso7045", "altura da cabeça")
PASSO = S.d("PASSO", 0.4, "iso261", "passo")
FURO = S.d("FURO", 2.4, "projeto", "furo passante do M2 nas peças impressas")
BOLSO_S = S.d("BOLSO_S", 4.2, "projeto", "sextavado da porca presa: 0,1 de folga por face; altura 1,8; rasgo lateral para entrar")
TORRE_D = S.d("TORRE_TAMPA_D", 7.4, "projeto", "torres da tampa que prendem o bloco e pilares da DEV-KIT: 1,3 de parede no canto do sextavado")
APOIO = S.d("APOIO", 1.2, "projeto", "material entre a porca e a peça presa (o que segura a porca quando aperta)")
KIT = (6, 8, 10, 12)  # [kit] comprimentos
KIT_N, PORCAS_N = 10, 50  # [kit] parafusos de cada comprimento, porcas


@dataclass
class Fixacao:
    """Um parafuso: sentido −1 = de cima para baixo; zh = face de baixo da cabeça; zn = face de baixo da porca;
    rasgo = sentido do rasgo do sextavado; pilha = o que fica preso entre a cabeça e a porca."""
    nome: str
    x: float
    y: float
    sentido: int
    zh: float
    L: int
    zn: float
    rasgo: tuple[int, int]
    onde: str
    pilha: str

    @property
    def na_tampa(self) -> bool:  # porca numa torre da tampa, parafuso de baixo
        return self.nome.startswith(("bloco", "bandeja", "moldura", "travessa"))

    @property
    def ponta(self) -> float:
        return self.zh + self.sentido * self.L

    def rosca(self) -> tuple[float, float]:
        """Rosca dentro da porca e quanto passa dela."""
        lo, hi = sorted((self.ponta, self.zh))
        eng = max(0.0, min(hi, self.zn + PORCA_M) - max(lo, self.zn))
        passa = (self.zn - self.ponta) if self.sentido < 0 else (self.ponta - self.zn - PORCA_M)
        return eng, passa


def hexagono(s, h, x, y, z):
    """Prisma sextavado de s entre faces e altura h, centrado em (x, y), de z a z + h."""
    return cq.Workplane("XY").polygon(6, s / math.cos(math.radians(30))).extrude(h).val().moved(cq.Location(cq.Vector(x, y, z)))


def bolso(x, y, zn, d, r):
    """Sextavado para a porca com a face de baixo em zn e um rasgo até fora da peça (raio r) no sentido d."""
    s, h = BOLSO_S, PORCA_M + 0.2
    b = hexagono(s, h, x, y, zn - 0.1)
    dx, dy = d
    if dx:
        b = b.fuse(box(r + 1.0, s, h, x if dx > 0 else x - r - 1.0, y - s / 2, zn - 0.1))
    else:
        b = b.fuse(box(s, r + 1.0, h, x - s / 2, y if dy > 0 else y - r - 1.0, zn - 0.1))
    return b


def cabeca(x, y, z):
    """Cabeça do parafuso (ISO 7045) com a face de baixo em z."""
    return cyl(CABECA_D, CABECA_K, x, y, z)


def porcas(lista, tampa: bool) -> Part:
    """As porcas de uma lista de fixações (ver `fixacao.lista`): as da tampa ou as do fundo."""
    p = Part("porcas_tampa" if tampa else "porcas_fundo", S)
    for f in lista:
        if f.na_tampa == tampa:
            p.add("porca", hexagono(PORCA_S, PORCA_M, f.x, f.y, f.zn).cut(cyl(2.0, PORCA_M + 1, f.x, f.y, f.zn - 0.5)), "metal")
    return p
