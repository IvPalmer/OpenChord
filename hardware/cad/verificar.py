"""Checagem de folgas: interferência entre peças, exclusões (plugues, cabos, dedos) e gabinete."""

from __future__ import annotations

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

MIN_VOL = 0.5  # mm³: abaixo disso é contato numérico, não interferência


def _overlap(a, b, m=0.0):
    return not (a.xmax + m < b.xmin or b.xmax + m < a.xmin or a.ymax + m < b.ymin or b.ymax + m < a.ymin or a.zmax + m < b.zmin or b.zmax + m < a.zmin)


def vol_comum(a, b) -> float:
    if not _overlap(a.BoundingBox(), b.BoundingBox()):
        return 0.0
    op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    op.Build()
    if not op.IsDone():
        return -1.0
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(op.Shape(), props)
    return abs(props.Mass())


def _solidos(shape):
    """Sólidos de um shape; compostos com sólidos sobrepostos dão booleana errada (OCCT), então vão um a um."""
    return list(shape.Solids()) or [shape]


def _cruzar(a: list, b: list) -> tuple[float, set, set]:
    """Soma das interseções item a item. a, b: listas de (rótulo, shape). Devolve volume e rótulos que tocam."""
    bb = [(lb, s, s.BoundingBox()) for lb0, sh in b for lb, s in ((lb0, x) for x in _solidos(sh))]
    tot, la, lb_ = 0.0, set(), set()
    for lab_a, sh in a:
        for sa in _solidos(sh):
            ba = sa.BoundingBox()
            for lab_b, sb, bbx in bb:
                if not _overlap(ba, bbx):
                    continue
                v = vol_comum(sa, sb)
                if v > 0.05:
                    tot += v
                    la.add(lab_a)
                    lb_.add(lab_b)
    return tot, la, lb_


def _rot(labs) -> str:
    return f" [{', '.join(sorted(labs))}]" if labs else ""


def checar(pecas, casco, tampa, ignorar=()) -> list[str]:
    """Devolve uma linha por problema; lista vazia = tudo livre.

    Confere item a item (cada sólido de cada peça), porque a interseção entre compostos
    cujos sólidos se sobrepõem volta vazia no OCCT.
    """
    ign = {frozenset(p) for p in ignorar}
    probs = []
    parts = [p for _, p in pecas]
    itens = {p.name: [(lb, s) for lb, s, _ in p.items] for p in parts}
    caixas = {p.name: p.bbox() for p in parts}
    gab = (("casco", [("casco", casco)]), ("tampa", [("tampa", tampa)]))
    for i, pa in enumerate(parts):
        a = pa.name
        for pb in parts[i + 1:]:
            b = pb.name
            if frozenset((a, b)) in ign or not _overlap(caixas[a], caixas[b]):
                continue
            v, la, lb = _cruzar(itens[a], itens[b])
            if v > MIN_VOL:
                probs.append(f"interferência {a}{_rot(la)} × {b}{_rot(lb)}: {v:.1f} mm³")
    for pa in parts:
        for nome_k, k in pa.keepouts.items():
            kb = k.BoundingBox()
            for pb in parts:
                if pb.name == pa.name or frozenset((pa.name, pb.name)) in ign or not _overlap(kb, caixas[pb.name]):
                    continue
                v, _, lb = _cruzar([(nome_k, k)], itens[pb.name])
                if v > MIN_VOL:
                    probs.append(f"exclusão {pa.name}.{nome_k} × {pb.name}{_rot(lb)}: {v:.1f} mm³")
            for alvo, g in gab:
                v, _, _ = _cruzar([(nome_k, k)], g)
                if v > MIN_VOL:
                    probs.append(f"exclusão {pa.name}.{nome_k} × {alvo}: {v:.1f} mm³")
        for alvo, g in gab:
            v, la, _ = _cruzar(itens[pa.name], g)
            if v > MIN_VOL:
                probs.append(f"interferência {pa.name}{_rot(la)} × {alvo}: {v:.1f} mm³")
    return probs
