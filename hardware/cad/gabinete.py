"""Gabinete paramétrico: casco de baixo + tampa, com recortes tirados das âncoras das peças.

O casco envolve a cavidade `cfg.inner` com paredes `WALL`, fundo `FLOOR` e tampa
`LID`. A tampa assenta sobre as paredes com um ressalto interno que centraliza.
Fixação por 4 parafusos M2 nos cantos, de cima, até porcas presas nas torres do casco
(`fixacao.py` fura as torres e abre os sextavados). Uma torre pode ser suspensa
(`cfg.suspensas`): só a parte de cima, fundida nas duas paredes do canto, quando há peça
embaixo. Recortes: cada `Recorte` é um sólido em coordenadas da cavidade, subtraído da peça
indicada ('casco' ou 'tampa').
"""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq

from montagem import FLOOR, G, GAP, LID, R_OUT, STANDOFF, TOL, WALL
from parts import m2
from parts.common import box, cyl, fbox, rbox

LIP_H = G.d("RESSALTO_H", 2.0, "projeto", "ressalto da tampa que entra na cavidade")
LIP_W = G.d("RESSALTO_W", 1.2, "projeto", "largura do ressalto")
BOSS_D = G.d("TORRE_D", 7.0, "projeto", "torres dos parafusos do gabinete")
SCREW_D = G.d("PARAFUSO_D", 2.8, "projeto", "furo passante do M2 na tampa")
HEAD_D = G.d("CABECA_D", 5.0, "projeto", "rebaixo da cabeça do M2 (Ø4,0) na tampa")
HEAD_H = G.d("CABECA_REBAIXO", 1.2, "projeto", "profundidade do rebaixo da cabeça na tampa")
PISO_SUSPENSA = G.d("TORRE_SUSPENSA_PISO", 0.6, "projeto", "piso sob o sextavado da torre suspensa: 3 camadas de 0,2; só segura a porca até o parafuso entrar")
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


def topo_torre(cfg):
    """Topo das torres do casco: 0,2 abaixo do ressalto da tampa."""
    return cfg.inner[2] - LIP_H - 0.2


def torre_suspensa(cfg, x, y, zs):
    """Torre de canto só de zs ao topo: a torre e o quadrante até as duas paredes mais próximas (entra 0,5 nelas)."""
    ix, iy, _ = cfg.inner
    h, rb = topo_torre(cfg) - zs, BOSS_D / 2
    dx, dy = x > ix / 2, y > iy / 2
    xa, xb = (x - rb, ix + 0.5) if dx else (-0.5, x + rb)
    ya, yb = (y, iy + 0.5) if dy else (-0.5, y)
    xc, xd = (x, ix + 0.5) if dx else (-0.5, x)
    yc, yd = (y - rb, iy + 0.5) if dy else (-0.5, y + rb)
    return cyl(BOSS_D, h, x, y, zs).fuse(box(xb - xa, yb - ya, h, xa, ya, zs)).fuse(box(xd - xc, yd - yc, h, xc, yc, zs))


def casco(cfg, recortes: list[Recorte], pilares: list[tuple[float, float]], bercos=()):
    """Casco com as torres cheias (os furos e as porcas são de `fixacao.aplicar`) e os pilares da DEV-KIT."""
    ix, iy, iz = cfg.inner
    ox, oy, oz = _outer(cfg)
    s = rbox(ox, oy, oz, R_OUT, -WALL, -WALL, -FLOOR)
    s = s.cut(rbox(ix, iy, iz + 1, max(R_OUT - WALL, 0.5), 0, 0, 0))
    suspensas = getattr(cfg, "suspensas", {})
    for i, (x, y) in enumerate(torres(cfg)):
        if i in suspensas:
            s = s.fuse(torre_suspensa(cfg, x, y, suspensas[i]))
        else:
            s = s.fuse(cyl(BOSS_D, topo_torre(cfg), x, y, 0))
    for x, y, *h in pilares:  # (x, y) ou (x, y, altura)
        s = s.fuse(cyl(m2.TORRE_D, h[0] if h else STANDOFF, x, y, 0))
    for x0, y0, lx, ly, h, bolso in bercos:  # berço impresso no fundo, com bolso opcional para a placa
        b = box(lx, ly, h, x0, y0, 0)
        if bolso:
            bx0, by0, blx, bly, bp = bolso
            b = b.cut(box(blx, bly, bp + 1, bx0, by0, h - bp))
        s = s.fuse(b)
    s = suportes(cfg, s, "casco")
    for r in recortes:
        if r.alvo == "casco":
            s = s.cut(r.solido)
    return s.clean()


def suportes(cfg, s, alvo):
    for su in cfg.suportes:
        if su.alvo == alvo:
            for q in su.solidos:
                s = s.fuse(q)
            for q in su.cortes:
                s = s.cut(q)
    return s


def tampa(cfg, recortes: list[Recorte], parafusos=None):
    ix, iy, iz = cfg.inner
    ox, oy, _ = _outer(cfg)
    s = rbox(ox, oy, LID, R_OUT, -WALL, -WALL, iz)
    lip = rbox(ix - 2 * TOL, iy - 2 * TOL, LIP_H, max(R_OUT - WALL - TOL, 0.5), TOL, TOL, iz - LIP_H)
    lip = lip.cut(rbox(ix - 2 * TOL - 2 * LIP_W, iy - 2 * TOL - 2 * LIP_W, LIP_H + 1, 0.5, TOL + LIP_W, TOL + LIP_W, iz - LIP_H - 0.5))
    s = s.fuse(lip)
    for x, y in (parafusos or torres(cfg)):
        s = s.fuse(cyl(BOSS_D, LIP_H, x, y, iz - LIP_H))
        s = s.cut(cyl(SCREW_D, LID + LIP_H + 1, x, y, iz - LIP_H - 0.5)).cut(cyl(HEAD_D, HEAD_H, x, y, iz + LID - HEAD_H))
    s = suportes(cfg, s, "tampa")
    for r in recortes:
        if r.alvo == "tampa":
            s = s.cut(r.solido)
    return s.clean()


# ------------------------------------------------------------------ recortes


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
