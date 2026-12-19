"""Fixação M2: a lista dos parafusos da montagem, os furos e sextavados no casco e na tampa, e as contas do relatório.

Três grupos, todos com porca presa num sextavado impresso (`parts/m2.py`):
- cantos: M2 de cima, pela tampa, até a porca na torre do canto (a suspensa leva o mais curto que não sai embaixo);
- bloco das teclas: M2 × 10 de baixo, pela placa perfurada e pela placa das chaves, até a porca numa torre da tampa;
- DEV-KIT: M2 × 6 de cima, pelo furo da placa, até a porca no pilar.
"""

from __future__ import annotations

import gabinete as gb
import montagem as mt
from parts import m2
from parts import teclas as tc
from parts import waveshare_p4_devkit as dk
from parts.common import cyl
from parts.painel import P_T


def f2(v):
    return f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")


def lista(cfg) -> list[m2.Fixacao]:
    ix, iy, iz = cfg.inner
    zh = iz + mt.LID - gb.HEAD_H  # face de baixo da cabeça, no rebaixo da tampa
    zt_t = gb.topo_torre(cfg)
    out = []
    for i, (x, y) in enumerate(cfg.torres):
        rasgo = (1 if x < ix / 2 else -1, 0)  # para dentro da caixa
        zs = cfg.suspensas.get(i)
        if zs is not None:  # a porca logo acima do piso; o parafuso mais curto do kit que não sai embaixo
            zn = zs + gb.PISO_SUSPENSA + 0.1
            L = min(L_ for L_ in m2.KIT if zs <= zh - L_ <= zn)
            onde = "torre suspensa do canto"
        else:
            zn, L, onde = zt_t - m2.APOIO - 0.4 - m2.PORCA_M, 8, "torre do canto"
        out.append(m2.Fixacao(f"canto_{i + 1}", x, y, -1, zh, L, zn, rasgo, onde,
                              f"tampa {f2(mt.LID - gb.HEAD_H)} sob a cabeça + ressalto da tampa {f2(gb.LIP_H)} + folga 0,2 + "
                              f"topo da torre {f2(round(zt_t - zn - m2.PORCA_M, 2))}"))
    g = tc.geo(cfg.bloco_zt)
    lay = cfg.bloco_lay
    x0, y0 = cfg.bloco_xy
    zb = g.zp - P_T
    for i, (x, y) in enumerate(lay.postes):
        out.append(m2.Fixacao(f"bloco_{i + 1}", x0 + x, y0 + y, 1, zb, 10, g.P + m2.APOIO, lay.postes_dir[i],
                              "bloco das teclas na torre da tampa",
                              f"placa perfurada {f2(P_T)} + espaçador {f2(g.P - tc.MX_PLACA_T - g.zp)} + placa das chaves "
                              f"{f2(tc.MX_PLACA_T)} + base da torre {f2(m2.APOIO)}"))
    d = next(p for p in cfg.pecas if p.nome == "devkit")
    assert int(d.rz) == 0, "a lista dos furos da DEV-KIT supõe rz = 0"
    a, b = dk.HOLE_INSET, dk.HOLE_INSET
    for i, (xl, yl) in enumerate(((a, b), (a + dk.HOLE_DX, b), (a, b + dk.HOLE_DY), (a + dk.HOLE_DX, b + dk.HOLE_DY))):
        out.append(m2.Fixacao(f"devkit_{i + 1}", d.x + xl, d.y + yl, -1, d.z + dk.PCB_T, 6, d.z - m2.APOIO - m2.PORCA_M,
                              (0, -1) if i == 0 else (-1 if xl < dk.PCB_L / 2 else 1, 0), "DEV-KIT no pilar",
                              f"PCB da DEV-KIT {f2(dk.PCB_T)} + topo do pilar {f2(m2.APOIO)}"))
    return out


def torres_tampa(cfg, nome=None):
    """As torres da tampa que recebem as porcas do bloco (Ø7,4, da face de cima da placa das chaves até a tampa)."""
    iz = cfg.inner[2]
    return [cyl(m2.TORRE_D, iz - (f.zn - m2.APOIO) + 0.5, f.x, f.y, f.zn - m2.APOIO) for f in cfg.fixacoes if f.na_tampa and (nome is None or f.nome.startswith(nome))]


def aplicar(cfg, casco, tampa):
    """Furos e sextavados com rasgo: nas torres dos cantos e nos pilares da DEV-KIT (casco) e nas torres do bloco
    (tampa, que ganham as torres aqui)."""
    zt_t = gb.topo_torre(cfg)
    r = m2.TORRE_D / 2
    torres = iter(torres_tampa(cfg))
    for f in cfg.fixacoes:
        x, y, zn, d = f.x, f.y, f.zn, f.rasgo
        if f.nome.startswith("canto"):
            z0 = zn - gb.PISO_SUSPENSA - 0.1 if f.onde.startswith("torre suspensa") else f.ponta  # a suspensa: furo passante
            casco = casco.cut(cyl(m2.FURO, zt_t - z0 + 1.0, x, y, z0 - 0.5)).cut(m2.bolso(x, y, zn, d, gb.BOSS_D / 2))
        elif f.nome.startswith("devkit"):
            casco = casco.cut(cyl(m2.FURO, mt.STANDOFF + mt.FLOOR + 1.0, x, y, -mt.FLOOR - 0.5)).cut(m2.bolso(x, y, zn, d, r))
        elif not f.na_tampa:  # postes dos suportes (suportes.py)
            if f.nome.startswith("mux"):
                continue  # o furo alongado já vem no corte do suporte
            casco = casco.cut(cyl(m2.FURO, f.zh - f.ponta + 0.4, x, y, f.ponta - 0.4)).cut(m2.bolso(x, y, zn, d, r + 0.3))
        else:
            zp = zn - m2.APOIO  # face de cima da placa das chaves
            tampa = tampa.fuse(next(torres))
            tampa = tampa.cut(cyl(m2.FURO, f.ponta + 0.4 - zp + 0.5, x, y, zp - 0.5)).cut(m2.bolso(x, y, zn, d, r))
    return casco.clean(), tampa.clean()
