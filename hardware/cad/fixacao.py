"""Fixação M2: a lista dos parafusos da montagem e os furos-piloto no casco e na tampa.

Três grupos, todos com o parafuso direto no plástico (`parts/m2.py`):
- cantos: M2 de cima, pela tampa, até a torre do canto (a suspensa leva o mais longo que não sai embaixo);
- bloco das teclas: M2 × 10 de baixo, pela placa perfurada e pela placa das chaves, até uma torre da tampa;
- DEV-KIT: M2 × 6 de cima, pelo furo da placa, até o pilar.
Os parafusos dos suportes vêm de `suportes.py`.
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
    iz = cfg.inner[2]
    zh = iz + mt.LID - gb.HEAD_H  # face de baixo da cabeça, no rebaixo da tampa
    zt_t = gb.topo_torre(cfg)
    out = []
    for i, (x, y) in enumerate(cfg.torres):
        zs = cfg.suspensas.get(i)
        L, onde = 8, "torre do canto"
        if zs is not None:  # o parafuso mais longo que não sai embaixo
            L, onde = max(L_ for L_ in m2.COMPRIMENTOS if zh - L_ >= zs), "torre suspensa do canto"
        out.append(m2.Fixacao(f"canto_{i + 1}", x, y, -1, zh, L, zt_t, onde,
                              f"tampa {f2(mt.LID - gb.HEAD_H)} sob a cabeça + ressalto da tampa {f2(gb.LIP_H)} + folga 0,2"))
    g = tc.geo(cfg.bloco_zt)
    lay = cfg.bloco_lay
    x0, y0 = cfg.bloco_xy
    zb = g.zp - P_T
    for i, (x, y) in enumerate(lay.postes):
        out.append(m2.Fixacao(f"bloco_{i + 1}", x0 + x, y0 + y, 1, zb, 10, g.P, "bloco das teclas na torre da tampa",
                              f"placa perfurada {f2(P_T)} + espaçador {f2(g.P - tc.MX_PLACA_T - g.zp)} + placa das chaves "
                              f"{f2(tc.MX_PLACA_T)}"))
    d = next(p for p in cfg.pecas if p.nome == "devkit")
    assert int(d.rz) == 0, "a lista dos furos da DEV-KIT supõe rz = 0"
    a, b = dk.HOLE_INSET, dk.HOLE_INSET
    for i, (xl, yl) in enumerate(((a, b), (a + dk.HOLE_DX, b), (a, b + dk.HOLE_DY), (a + dk.HOLE_DX, b + dk.HOLE_DY))):
        out.append(m2.Fixacao(f"devkit_{i + 1}", d.x + xl, d.y + yl, -1, d.z + dk.PCB_T, 6, d.z, "DEV-KIT no pilar",
                              f"PCB da DEV-KIT {f2(dk.PCB_T)}"))
    return out


def torres_tampa(cfg, nome=None):
    """As torres da tampa que recebem parafuso de baixo (Ø7,4, da face da peça presa até a tampa)."""
    iz = cfg.inner[2]
    return [cyl(m2.TORRE_D, iz - f.zi + 0.5, f.x, f.y, f.zi) for f in cfg.fixacoes if f.na_tampa and (nome is None or f.nome.startswith(nome))]


def aplicar(cfg, casco, tampa):
    """Furos-piloto nas torres e postes do casco e nas torres da tampa (que ela ganha aqui)."""
    for t in torres_tampa(cfg):
        tampa = tampa.fuse(t)
    for f in cfg.fixacoes:
        if f.nome.startswith("mux"):
            continue  # o furo alongado já vem no corte do suporte
        if f.na_tampa:
            tampa = tampa.cut(f.furo())
        elif f.onde.startswith("torre suspensa"):
            casco = casco.cut(f.furo(cfg.suspensas[int(f.nome[-1]) - 1] - 0.5))  # passante
        else:
            casco = casco.cut(f.furo())
    return casco.clean(), tampa.clean()
