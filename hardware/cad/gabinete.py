"""Gabinete paramétrico: casco de baixo + tampa, com recortes tirados das âncoras das peças.

O casco envolve a cavidade `cfg.inner` com paredes `WALL`, fundo `FLOOR` e tampa
`LID`. A tampa assenta sobre as paredes com um ressalto interno que centraliza.
Fixação por 4 parafusos M2,5 nos cantos (inserto térmico no casco).
Recortes: cada `Recorte` é um sólido em coordenadas da cavidade, subtraído da peça
indicada ('casco' ou 'tampa').
"""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq

from montagem import FLOOR, G, GAP, LID, R_OUT, STANDOFF, TOL, WALL
from parts.common import box, cyl, fbox, rbox

LIP_H = G.d("RESSALTO_H", 2.0, "projeto", "ressalto da tampa que entra na cavidade")
LIP_W = G.d("RESSALTO_W", 1.2, "projeto", "largura do ressalto")
BOSS_D = G.d("TORRE_D", 7.0, "projeto", "torres dos parafusos do gabinete")
INSERT_D = G.d("INSERTO_D", 3.6, "projeto", "furo para inserto térmico M2,5 (conferir com o inserto comprado)", ok=False)
SCREW_D = G.d("PARAFUSO_D", 2.8, "projeto", "furo passante M2,5 na tampa")
HEAD_D = G.d("CABECA_D", 5.0, "projeto", "rebaixo da cabeça M2,5")
STANDOFF_D = G.d("PILAR_D", 6.0, "projeto", "pilares sob a DEV-KIT")
PILOT_D = G.d("PILAR_FURO_D", 2.5, "projeto", "furo de autoatarraxante M2,5 / M3 nos pilares")
FOOT_H = G.d("PE_H", 1.0, "projeto", "pés (rebaixo para pés de borracha)")


@dataclass
class Recorte:
    alvo: str  # 'casco' ou 'tampa'
    solido: cq.Shape
    nome: str


def _outer(cfg):
    ix, iy, iz = cfg.inner
    return ix + 2 * WALL, iy + 2 * WALL, FLOOR + iz


def torres(cfg):
    if cfg.torres:
        return cfg.torres
    ix, iy, _ = cfg.inner
    m = BOSS_D / 2 - 0.5
    return [(m, m), (ix - m, m), (m, iy - m), (ix - m, iy - m)]


def parafusos_tampa(cfg, pecas):
    """Torres + topo dos espaçadores: onde a tampa leva furo de parafuso."""
    pts = list(torres(cfg))
    pts += [p.anchors["topo"][:2] for _, p in pecas if p.name.startswith("espacador")]
    return pts


def casco(cfg, recortes: list[Recorte], pilares: list[tuple[float, float]], bercos=()):
    ix, iy, iz = cfg.inner
    ox, oy, oz = _outer(cfg)
    s = rbox(ox, oy, oz, R_OUT, -WALL, -WALL, -FLOOR)
    s = s.cut(rbox(ix, iy, iz + 1, max(R_OUT - WALL, 0.5), 0, 0, 0))
    for x, y in torres(cfg):
        t = cyl(BOSS_D, iz - LIP_H - 0.2, x, y, 0).cut(cyl(INSERT_D, 6.0, x, y, iz - LIP_H - 6.2))
        s = s.fuse(t)
    for x, y, *h in pilares:  # (x, y) ou (x, y, altura)
        hh = h[0] if h else STANDOFF
        s = s.fuse(cyl(STANDOFF_D, hh, x, y, 0).cut(cyl(PILOT_D, hh + 0.1, x, y, 0.0)))
    for x0, y0, lx, ly, h, bolso in bercos:  # berço impresso no fundo, com bolso opcional para a placa
        b = box(lx, ly, h, x0, y0, 0)
        if bolso:
            bx0, by0, blx, bly, bp = bolso
            b = b.cut(box(blx, bly, bp + 1, bx0, by0, h - bp))
        s = s.fuse(b)
    for r in recortes:
        if r.alvo == "casco":
            s = s.cut(r.solido)
    return s.clean()


def tampa(cfg, recortes: list[Recorte], parafusos=None):
    ix, iy, iz = cfg.inner
    ox, oy, _ = _outer(cfg)
    s = rbox(ox, oy, LID, R_OUT, -WALL, -WALL, iz)
    lip = rbox(ix - 2 * TOL, iy - 2 * TOL, LIP_H, max(R_OUT - WALL - TOL, 0.5), TOL, TOL, iz - LIP_H)
    lip = lip.cut(rbox(ix - 2 * TOL - 2 * LIP_W, iy - 2 * TOL - 2 * LIP_W, LIP_H + 1, 0.5, TOL + LIP_W, TOL + LIP_W, iz - LIP_H - 0.5))
    s = s.fuse(lip)
    for x, y in (parafusos or torres(cfg)):
        s = s.fuse(cyl(BOSS_D, LIP_H, x, y, iz - LIP_H))
        s = s.cut(cyl(SCREW_D, LID + LIP_H + 1, x, y, iz - LIP_H - 0.5)).cut(cyl(HEAD_D, 1.2, x, y, iz + LID - 1.2))
    for r in recortes:
        if r.alvo == "tampa":
            s = s.cut(r.solido)
    return s.clean()


# ------------------------------------------------------------------ recortes


def rebaixo_tampa(cfg, x0, y0, lx, ly, esp: float, nome: str):
    """Afina a tampa por baixo até a espessura `esp` numa área (placa de chaves Choc)."""
    iz = cfg.inner[2]
    return Recorte("tampa", box(lx, ly, LIP_H + 1 + LID - esp, x0, y0, iz - LIP_H - 1), nome)


def furo_tampa(cfg, x, y, d, nome):
    iz = cfg.inner[2]
    return Recorte("tampa", cyl(d, LID + LIP_H + 2, x, y, iz - LIP_H - 1), nome)


def janela_tampa(cfg, x0, y0, lx, ly, nome, r=1.0):
    iz = cfg.inner[2]
    return Recorte("tampa", rbox(lx, ly, LID + LIP_H + 2, r, x0, y0, iz - LIP_H - 1), nome)


def grade_tampa(cfg, cx, cy, lx, ly, nome, d=1.6, passo=3.0):
    iz = cfg.inner[2]
    furos = []
    nx, ny = int(lx // passo), int(ly // passo)
    for i in range(nx):
        for j in range(ny):
            x = cx - (nx - 1) * passo / 2 + i * passo
            y = cy - (ny - 1) * passo / 2 + j * passo
            if ((x - cx) / (lx / 2)) ** 2 + ((y - cy) / (ly / 2)) ** 2 <= 1.0:
                furos.append(cyl(d, LID + LIP_H + 2, x, y, iz - LIP_H - 1))
    comp = cq.Compound.makeCompound(furos)
    return Recorte("tampa", comp, nome)


def _faixa_parede(cfg, face: str, extra: float = 0.0):
    """Início e comprimento, na normal da parede, de um corte que a atravessa inteira (+1 mm de cada lado)."""
    ix, iy, _ = cfg.inner
    d = WALL + 2 + extra
    return {"-x": -WALL - 1, "-y": -WALL - 1, "+x": ix - 1 - extra, "+y": iy - 1 - extra}[face], d


def porta_parede(cfg, face: str, c: tuple[float, float, float], lx: float, lz: float, nome: str, r: float = 0.0, extra: float = 0.0):
    """Recorte retangular (lx × lz, raio r) atravessando a parede `face` ('-x','+x','-y','+y') no ponto c."""
    x, y, z = c
    n0, d = _faixa_parede(cfg, face, extra)
    if face in ("-y", "+y"):
        s = fbox(lx, d, lz, r, "|Y", x - lx / 2, n0, z - lz / 2) if r else box(lx, d, lz, x - lx / 2, n0, z - lz / 2)
    else:
        s = fbox(d, lx, lz, r, "|X", n0, y - lx / 2, z - lz / 2) if r else box(d, lx, lz, n0, y - lx / 2, z - lz / 2)
    return Recorte("casco", s, nome)


def rebaixo_parede(cfg, face: str, c, lx: float, lz: float, prof: float, nome: str):
    """Afina a parede por dentro (profundidade `prof`) numa área lx × lz: travas de peças de painel."""
    x, y, z = c
    ix, iy, _ = cfg.inner
    n0 = {"-x": -prof, "-y": -prof, "+x": ix - 1, "+y": iy - 1}[face]
    d = prof + 1
    s = box(lx, d, lz, x - lx / 2, n0, z - lz / 2) if face in ("-y", "+y") else box(d, lx, lz, n0, y - lx / 2, z - lz / 2)
    return Recorte("casco", s, nome)


def furo_parede(cfg, face: str, c, d: float, nome: str):
    x, y, z = c
    n0, L = _faixa_parede(cfg, face)
    s = cyl(d, L, n0, y, z, axis=(1, 0, 0)) if face in ("-x", "+x") else cyl(d, L, x, n0, z, axis=(0, 1, 0))
    return Recorte("casco", s, nome)
