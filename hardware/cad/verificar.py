"""Checagem de folgas: interferência entre peças, exclusões (plugues, cabos, dedos) e gabinete, e a folga mínima entre
corpos (1,5; alvo 2,0), em repouso e com as teclas no fundo."""

from __future__ import annotations

import math

import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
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


# ------------------------------------------------------------------ folga mínima entre corpos
# pares com folga menor que a mínima por escolha: (prefixo, prefixo) → por quê
EXCECOES = {
    ("tecla_", "tecla_"): "vão de 0,6 entre capas: o arranjo do bloco",
    ("tampa", "tecla_"): "capa no poço: 0,6 até a borda, o arranjo do bloco",
    ("lipo_reserva", "paredes"): "é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede",
}
# pares montados um no outro (prefixos), fora da conta
JUNTAS = [("placa_teclas", "chaves_teclas"), ("quadro_teclas", "chaves_teclas"), ("quadro_teclas", "placa_teclas"),
          ("tecla_", "chaves_teclas"), ("paredes", "jack_"), ("paredes", "chave"), ("paredes", "usbc_painel"),
          ("paredes", "devkit"), ("paredes", "rj45"), ("lipo_reserva", "lipo"), ("rj45", "devkit"), ("paredes", "tampa"),
          ("paredes", "usb_a"), ("usb_a", "devkit"), ("usb_a", "rj45"), ("torres_tampa", "tampa"),
          ("torres_tampa", "quadro_teclas"), ("torres_canto", "paredes"), ("torres_canto", "tampa"),
          ("knob_encoder", "ky040"), ("knob_encoder", "tampa")]


def excecao(a, b):
    for (x, y), m in EXCECOES.items():
        if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
            return m
    return None


def dist(a, b) -> float:
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value() if d.IsDone() else -1.0


def bb_dist(a, b) -> float:
    dx = max(a.xmin - b.xmax, b.xmin - a.xmax, 0.0)
    dy = max(a.ymin - b.ymax, b.ymin - a.ymax, 0.0)
    dz = max(a.zmin - b.zmax, b.zmin - a.zmax, 0.0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def folgas_minimas(pecas, limite=2.0, juntas=(), extras=()):
    """Menor distância entre os corpos de cada par de peças (sólido a sólido), para os pares abaixo de `limite`.
    `juntas`: pares montados um no outro (prefixos), fora da conta. `extras`: (nome, [(rótulo, sólido)]) a medir
    também. Devolve {(a, b): (d, rótulo_a, rótulo_b)}."""
    def junta(a, b):
        return any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in juntas)
    lst = [(p.name, [(lb, so, so.BoundingBox()) for lb, s, _ in p.items for so in _solidos(s)]) for _, p in pecas]
    lst += [(n, [(lb, so, so.BoundingBox()) for lb, s in its for so in _solidos(s)]) for n, its in extras]
    out = {}
    for i, (a, ia) in enumerate(lst):
        for b, ib in lst[i + 1:]:
            if junta(a, b):
                continue
            best = (limite, None, None)
            for la, sa, ba in ia:
                for lb, sb, bb in ib:
                    if bb_dist(ba, bb) >= best[0]:
                        continue
                    d = dist(sa, sb)
                    if 0 <= d < best[0]:
                        best = (d, la, lb)
            if best[1] is not None:
                out[(a, b)] = best
    return out


def corpos_extras(cfg, pecas, casco, tampa):
    """O que entra na conta além das peças: as paredes (o casco acima do fundo), a tampa, as torres dos cantos (à parte,
    para valerem contra a DEV-KIT e as portas, que encostam nas paredes), a reserva de inchaço da LiPo, a RJ45 e as
    USB-A (à parte da placa) e as torres da tampa do bloco."""
    import fixacao
    import gabinete as gb
    from parts.common import box, cyl

    ix, iy, iz = cfg.inner
    # as paredes sem as torres nem os suportes, que entram à parte: uma casca de 0,4 para dentro
    paredes = casco.intersect(box(ix + 20, iy + 20, iz + 10, -10, -10, 0.3)).cut(box(ix - 0.02, iy - 0.02, iz + 20, 0.01, 0.01, -1))
    ex = [("paredes", [("paredes", paredes)]), ("tampa", [("tampa", tampa)])]
    cav = box(ix, iy, iz, 0, 0, 0)
    tor = []
    for i, (x, y) in enumerate(cfg.torres):
        zs = cfg.suspensas.get(i)
        tor.append(("suspensa" if zs is not None else "torre",
                    gb.torre_suspensa(cfg, x, y, zs).intersect(cav) if zs is not None else cyl(gb.BOSS_D, gb.topo_torre(cfg), x, y, 0)))
    ex.append(("torres_canto", tor))
    for _, p in pecas:
        if p.name == "lipo":
            ex.append(("lipo_reserva", [("inchaco", p.keepouts["inchaco"])]))
        if p.name == "devkit":
            ex.append(("rj45", [(lb, s) for lb, s, _ in p.items if lb == "rj45"]))
            ex.append(("usb_a", [(lb, s) for lb, s, _ in p.items if lb in ("usb_a_0", "usb_a_1")]))
    ex.append(("torres_tampa", [("torre", b) for b in fixacao.torres_tampa(cfg, "bloco")]))
    for su in cfg.suportes:  # cada suporte à parte: encosta no que segura, e só nisso
        ex.append((su.nome, [("suporte", q) for q in su.solidos]))
    for n in ("bandeja", "moldura", "travessa"):
        ex.append((f"torres_{n}", [("torre", b) for b in fixacao.torres_tampa(cfg, n)]))
    return ex


def juntas_suportes(cfg):
    """Quem encosta em quem por projeto: o suporte e a peça que ele segura, a trava e a peça, e os suportes entre si."""
    j = [(su.nome, n) for su in cfg.suportes for n in su.de]
    seg = {"trava_usb_carga": ("usbc_painel", "mhcd42", "sup_usb", "sup_carga"), "trava_pcm": ("pcm5102", "sup_pcm"),
           "trava_tda": ("tda1308", "sup_tda", "sup_pcm"), "trava_lipo": ("lipo", "sup_lipo", "paredes"),
           "bandeja_funcoes": ("funcao_", "torres_bandeja", "sup_funcoes"), "moldura_oled": ("oled", "torres_moldura", "sup_oled"),
           "travessa_som": ("alto_falante", "torres_travessa", "sup_som")}
    j += [(a, b) for a, bs in seg.items() for b in bs]
    j += [("torres_bandeja", "funcao_"), ("torres_moldura", "oled"), ("torres_travessa", "alto_falante")]
    j += [("sup_", "sup_"), ("sup_", "paredes"), ("sup_", "torres_"), ("sup_", "tampa"), ("torres_", "torres_"), ("torres_", "tampa")]
    return j


def medir_folgas(cfg, pecas, casco, tampa, limite=2.0):
    """Folgas entre corpos abaixo de `limite`, em repouso e com as teclas no fundo (o menor dos dois)."""
    from parts import teclas as tc

    ex = corpos_extras(cfg, pecas, casco, tampa)
    j = JUNTAS + juntas_suportes(cfg) + [("tampa", sp.nome) for sp, p in pecas if sp.tampa and not p.name.startswith("tecla_")]
    out = {}
    for est, pc in (("repouso", pecas), ("fundo", tc.afundar(pecas))):
        for k, v in folgas_minimas(pc, limite, j, ex).items():
            if est == "fundo" and not any(n.startswith(("tecla_", "chaves_teclas")) for n in k):
                continue
            if k not in out or v[0] < out[k][0]:
                out[k] = v + (est,)
    return out


MIN_SUPORTE = 0.4  # um suporte impresso não anda nem conduz: basta não encostar no que ele não segura
PREFIXOS_SUPORTE = ("sup_", "trava_", "bandeja_", "moldura_", "travessa_", "torres_bandeja", "torres_moldura", "torres_travessa")


def de_suporte(a, b):
    return any(n.startswith(PREFIXOS_SUPORTE) for n in (a, b)) or {a, b} == {"paredes", "mhcd42"}


def parafusos_pegam(cfg, casco, tampa) -> list[str]:
    """Cada parafuso precisa de rosca suficiente, de plástico em volta dela e de não sair do outro lado."""
    import montagem as mt
    from parts import m2
    from parts.common import cyl

    probs = []
    for f in cfg.fixacoes:
        corpo = tampa if f.na_tampa else casco
        corpo = corpo.val() if isinstance(corpo, cq.Workplane) else corpo
        if f.pega < m2.PEGA_MIN - 1e-6:
            probs.append(f"parafuso {f.nome}: só {f.pega:.2f} de rosca no plástico (mínimo {m2.PEGA_MIN})")
        L = max(f.L, f.L_max)
        fim = f.zh + f.sentido * L
        if not -mt.FLOOR <= fim <= cfg.inner[2] + mt.LID - 0.6:
            probs.append(f"parafuso {f.nome}: M2 × {L} atravessa a caixa (ponta em z {fim:.2f})")
        lo, hi = sorted((f.zi + f.sentido * m2.ENTRADA, f.ponta))
        if vol_comum(cyl(m2.PILOTO - 0.1, hi - lo, f.x, f.y, lo), corpo) > 0.01:
            probs.append(f"parafuso {f.nome}: furo-piloto obstruído")
        anel = cyl(4.4, hi - lo, f.x, f.y, lo).cut(cyl(m2.PILOTO, hi - lo, f.x, f.y, lo))
        cheio = vol_comum(anel, corpo) / anel.Volume()
        if cheio < (0.6 if f.nome.startswith("mux") else 0.99):  # o do multiplexador é alongado
            probs.append(f"parafuso {f.nome}: só {cheio:.0%} de plástico em volta da rosca")
    return probs


def checar_folgas(medidas, minimo) -> list[str]:
    """Uma linha por par abaixo da folga mínima que não esteja nas exceções."""
    return [f"folga {a}.{v[1]} × {b}.{v[2]}: {v[0]:.2f} < {m:g}" for (a, b), v in sorted(medidas.items(), key=lambda kv: kv[1][0])
            for m in (MIN_SUPORTE if de_suporte(a, b) else minimo,) if v[0] < m and not excecao(a, b)]
