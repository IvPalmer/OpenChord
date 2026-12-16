"""Gera montagem, gabinete, checagens, exportações, renders e a tabela de dimensões.

Uso (do diretório hardware/cad, com o venv de build/):
    ../../build/venv/bin/python build.py              # tudo: STEP, STL, PNGs, relatório, visualizador
    ../../build/venv/bin/python build.py base --rapido  # só checagem + vista de topo
    ../../build/venv/bin/python build.py --dupont       # checagem supondo jumpers (relatorio_dupont.md)
    ../../build/venv/bin/python build.py --doc          # só regenera a tabela do plano
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from parts import cabos  # noqa: E402

import gabinete as gb  # noqa: E402
import montagem as mt  # noqa: E402
import verificar  # noqa: E402
from parts import ky023, ky040, oled13, painel, tact12_module, tecla_impressa  # noqa: E402
from parts import teclas as tc  # noqa: E402
from parts.common import cyl  # noqa: E402
from parts.common import COLORS, REGISTRY, SPECS  # noqa: E402

OUT = HERE / "exports"
DOC = HERE.parent.parent / "docs" / "plans" / "2026-12-15-modelo-3d.md"


def parede_mais_proxima(cfg, p):
    ix, iy, _ = cfg.inner
    x, y, _ = p
    d = {"-x": x, "+x": ix - x, "-y": y, "+y": iy - y}
    return min(d, key=d.get)


def recortes(cfg, pecas):
    r = []
    pil = []
    T = gb.TOL
    fechadas = {(pc, anc) for pc, anc, _ in cfg.sem_porta}
    for spec, p in pecas:
        a = p.anchors
        n = p.name
        if n.startswith("tecla_") and "janela_a" in a:  # acorde: janela da capa (continua a guia do quadro)
            (xa, ya, _), (xb, yb, _) = a["janela_a"], a["janela_b"]
            f = tc.FOLGA_GUIA
            r.append(gb.janela_tampa(cfg, xa - f, ya - f, xb - xa + 2 * f, yb - ya + 2 * f, n, r=tc.RAIO + f))
        elif n == "quadro_teclas":  # parafusos M2 da tampa até as porcas sob a placa
            for k, (x, y, _) in a.items():
                if k.startswith("fixa_"):
                    r.append(gb.furo_tampa(cfg, x, y, 2.4, f"teclas_{k}"))
                    r.append(gb.Recorte("tampa", cyl(4.0, 1.2, x, y, cfg.inner[2] + mt.LID - 1.2), f"teclas_{k}_cabeca"))
        elif n.startswith("funcao_"):
            x, y, _ = a["topo_capa"]
            if "tecla" in a:  # tecla impressa: janela quadrada; a aba fica por baixo
                h = tecla_impressa.L / 2 + T
                r.append(gb.janela_tampa(cfg, x - h, y - h, 2 * h, 2 * h, n, r=tecla_impressa.R + T))
            else:
                r.append(gb.furo_tampa(cfg, x, y, tact12_module.CAP_D + 2 * T + 0.5, n))
        elif n == "ky023":
            x, y, _ = a["stick"]
            pz = a["pivo"][2]
            zt = cfg.inner[2] + mt.LID
            rr = (zt - pz) * math.tan(math.radians(ky023.TILT)) + 2.0 + 1.0
            r.append(gb.furo_tampa(cfg, x, y, 2 * rr, n))
        elif n == "ky040":
            x, y, _ = a["eixo"]
            r.append(gb.furo_tampa(cfg, x, y, ky040.BUSH_D + 2 * T, n))
        elif n == "oled":
            x, y, _ = a["va_centro"]
            r.append(gb.janela_tampa(cfg, x - oled13.VA_L / 2 - 0.8, y - oled13.VA_W / 2 - 0.8, oled13.VA_L + 1.6, oled13.VA_W + 1.6, n))
        elif n == "alto_falante":
            x, y, _ = a["frente"]
            b = p.bbox()  # grade no sentido do alto-falante
            lx, ly = (24.0, 15.0) if b.xlen > b.ylen else (15.0, 24.0)
            r.append(gb.grade_tampa(cfg, x, y, lx, ly, n))
        elif n == "devkit":
            for k in ("usbc_uart", "usbc_usb"):
                if (n, k) in fechadas:
                    continue
                face = parede_mais_proxima(cfg, a[k])
                r.append(gb.porta_parede(cfg, face, a[k], cabos.USBC_PLUG_W + 2 * T, cabos.USBC_PLUG_H + 2 * T, k, r=1.0))
            if "microsd" in a and (n, "microsd") not in fechadas:
                face = parede_mais_proxima(cfg, a["microsd"])
                r.append(gb.porta_parede(cfg, face, a["microsd"], 14.0, 3.4, "microsd", r=0.8))
            for k in ("furo_1", "furo_2", "furo_3", "furo_4"):
                pil.append(a[k][:2])
        elif n == "pcm5102" and (n, "jack") not in fechadas:
            face = parede_mais_proxima(cfg, a["jack"])
            r.append(gb.furo_parede(cfg, face, a["jack"], cabos.P2_OMBRO_D + 2 * T, n + "_jack"))
        elif n.startswith("jack_") and "recorte" in a:  # PJ-324: furo M6 e parede afinada em volta do corpo
            face = parede_mais_proxima(cfg, a["recorte"])
            r.append(gb.furo_parede(cfg, face, a["recorte"], painel.PJ_ROSCA_D + 2 * T, n))
            if mt.WALL > painel.PJ_PAINEL:
                r.append(gb.rebaixo_parede(cfg, face, a["recorte"], painel.PJ_W + 2 * T + 1.0, painel.PJ_H + 2 * T + 1.0, mt.WALL - painel.PJ_PAINEL, n + "_rebaixo"))
        elif n == "usbc_painel":
            face = parede_mais_proxima(cfg, a["usbc"])
            r.append(gb.porta_parede(cfg, face, a["usbc"], cabos.USBC_PLUG_W + 2 * T, cabos.USBC_PLUG_H + 2 * T, n, r=1.0))
        elif n == "chave":
            face = parede_mais_proxima(cfg, a["recorte"]) if "recorte" in a else "-x"
            r.append(gb.furo_parede(cfg, face, a["recorte"], painel.R_CUT_D + 2 * T, n))
    return r, pil


def montar(nome):
    cfg = mt.CONFIGS[nome]()
    pecas = mt.instanciar(cfg)
    rs, pil = recortes(cfg, pecas)
    casco = gb.casco(cfg, rs, pil, cfg.bercos)
    tampa = gb.tampa(cfg, rs, gb.parafusos_tampa(cfg, pecas))
    return cfg, pecas, casco, tampa


def assembly(cfg, pecas, casco, tampa, explode: float = 0.0, cut_y: float | None = None, sem_tampa=False, cut_x: float | None = None):
    a = cq.Assembly(name=cfg.nome)
    def clip(s):
        ix, iy, iz = cfg.inner
        if cut_y is not None:  # fica a parte de trás; a vista de frente mostra o corte
            s = s.intersect(cq.Solid.makeBox(ix + 40, iy - cut_y + 20, iz + 80, cq.Vector(-20, cut_y, -40)))
        if cut_x is not None:  # fica a parte da direita; a vista de lado mostra o corte
            s = s.intersect(cq.Solid.makeBox(ix - cut_x + 20, iy + 40, iz + 80, cq.Vector(cut_x, -20, -40)))
        return s
    a.add(clip(casco), name="casco", color=cq.Color(*COLORS["case"]))
    if not sem_tampa:
        a.add(clip(tampa).moved(cq.Location(cq.Vector(0, 0, explode * 2.2))), name="tampa", color=cq.Color(*COLORS["case_top"], 1.0))
    for spec, p in pecas:
        dz = explode * (1.6 if spec.tampa else (0.0 if spec.grupo == "placa" else 0.6))
        sub = cq.Assembly(name=p.name)
        for i, (lb, s, c) in enumerate(p.items):
            s2 = clip(s) if (cut_y is not None or cut_x is not None) else s
            if s2 is None or (hasattr(s2, "Solids") and not s2.Solids()):
                continue
            sub.add(s2.moved(cq.Location(cq.Vector(0, 0, dz))), name=f"{lb}_{i}", color=cq.Color(*COLORS[c]))
        a.add(sub, name=p.name)
    return a


def relatorio(cfg, pecas, casco, tampa, probs):
    ix, iy, iz = cfg.inner
    ox, oy, oz = ix + 2 * mt.WALL, iy + 2 * mt.WALL, mt.FLOOR + iz + mt.LID
    linhas = [f"# {cfg.titulo}", "", f"Externo: {ox:.1f} × {oy:.1f} × {oz:.1f} mm (sem capas/joystick acima da tampa)",
              f"Cavidade: {ix:.1f} × {iy:.1f} × {iz:.1f} mm; fiação: {cabos.FIACAO}", ""]
    zmax = max(p.bbox().zmax for _, p in pecas)
    linhas.append(f"Ponto mais alto (controle acima da tampa): {zmax + mt.FLOOR:.1f} mm do fundo externo")
    linhas.append("")
    linhas += guia_teclas(cfg)
    linhas.append("## Checagem de folgas")
    linhas += [f"- {p}" for p in probs] or ["- nenhuma interferência ou exclusão violada"]
    linhas.append("")
    linhas.append("## Peças (caixa envolvente na cavidade)")
    for spec, p in pecas:
        b = p.bbox()
        linhas.append(f"- {p.name}: x[{b.xmin:.1f}, {b.xmax:.1f}] y[{b.ymin:.1f}, {b.ymax:.1f}] z[{b.zmin:.1f}, {b.zmax:.1f}]")
    linhas += ["", *[f"- {n}" for n in cfg.notas]]
    return "\n".join(linhas) + "\n"


def guia_teclas(cfg):
    """Regra da gaveta das capas (estimativa: o atrito não foi medido)."""
    g = tc.guia(cfg.inner[2] + mt.LID, mt.LID)
    return ["## Teclas: guia contra o tombamento (regra da gaveta; atrito estimado)", "",
            f"Altura guiada (tampa + quadro) {g['L']:.2f} mm; com μ = {tc.MU:.2f} a capa não trava enquanto ex + ey < {g['e_max']:.1f} mm "
            f"(ex, ey: afastamento da força em relação à chave). Meio da ponta da tecla alta: {g['alta_ponta']:.1f}; "
            f"canto da tecla alta: {g['alta_canto']:.1f}; canto da tecla larga: {g['larga_canto']:.1f}. "
            "Nos cantos a capa inclina na folga e apoia a aba sob o quadro; com 0,25 de curso a chave ainda deve acionar (conferir numa impressão).", ""]


def tabela_doc():
    """Regenera a seção gerada do plano a partir do registro de dimensões."""
    out = []
    for key, s in SPECS.items():
        out.append(f"### {s.title}")
        out.append("")
        out.append("Fontes: " + "; ".join(f"[{k}] {v}" for k, v in s.sources.items()))
        if s.note:
            out.append("")
            out.append(s.note)
        out.append("")
        out.append("| Parâmetro | Valor | Fonte | Como | Estado |")
        out.append("| --- | --- | --- | --- | --- |")
        for r in s.dims():
            v = f"{r.value:g} {r.unit}".strip()
            out.append(f"| `{key}.{r.name}` | {v} | {r.src} | {r.how} | {'ok' if r.ok else '**não verificado**'} |")
        out.append("")
    nv = [r for r in REGISTRY.values() if not r.ok]
    lista = ["| Parâmetro | Valor usado | Por quê |", "| --- | --- | --- |"]
    for r in nv:
        lista.append(f"| `{r.part}.{r.name}` | {r.value:g} {r.unit} | {r.how} |")
    texto = DOC.read_text(encoding="utf-8")
    for tag, corpo in (("tabela", "\n".join(out)), ("nao-verificado", "\n".join(lista))):
        a, b = f"<!-- {tag}:inicio -->", f"<!-- {tag}:fim -->"
        i, j = texto.index(a) + len(a), texto.index(b)
        texto = texto[:i] + "\n" + corpo + "\n" + texto[j:]
    DOC.write_text(texto, encoding="utf-8")
    print(f"tabela: {len(REGISTRY)} dimensões, {len(nv)} não verificadas -> {DOC}")


def main(argv):
    rapido = "--rapido" in argv
    so_doc = "--doc" in argv
    nomes = [a for a in argv if not a.startswith("--")] or list(mt.CONFIGS)
    if "--dupont" in argv:
        cabos.FIACAO = "dupont"
    if so_doc:
        for n in mt.CONFIGS:
            mt.CONFIGS[n]()  # registra parâmetros
        import gabinete  # noqa: F401
        tabela_doc()
        return
    from render import render
    import visualizar
    vis = []
    for n in nomes:
        cfg, pecas, casco, tampa = montar(n)
        ign = getattr(cfg, "ignorar", ())
        probs = verificar.checar(pecas, casco, tampa, ign)
        d = OUT / n
        d.mkdir(parents=True, exist_ok=True)
        suf = "_dupont" if cabos.FIACAO == "dupont" else ""
        rel = relatorio(cfg, pecas, casco, tampa, probs)
        (d / f"relatorio{suf}.md").write_text(rel, encoding="utf-8")
        print(rel)
        if rapido:
            render(assembly(cfg, pecas, casco, tampa, sem_tampa=True), str(d / "debug_topo.png"), "topo", ortho=True)
            continue
        if suf:
            continue
        vis.append(visualizar.dados_config(cfg, pecas, casco, tampa, probs))
        full = assembly(cfg, pecas, casco, tampa)
        full.export(str(d / f"montagem_{n}.step"))
        cq.exporters.export(casco, str(d / f"casco_{n}.step"))
        cq.exporters.export(tampa, str(d / f"tampa_{n}.step"))
        cq.exporters.export(casco, str(d / f"casco_{n}.stl"), tolerance=0.05, angularTolerance=0.2)
        cq.exporters.export(tampa.rotate((0, 0, 0), (1, 0, 0), 180), str(d / f"tampa_{n}.stl"), tolerance=0.05, angularTolerance=0.2)
        tk = tecla_impressa.build(mt.LID).shape()  # tecla das funções, em pé como imprime (topo para cima, encaixe embaixo)
        cq.exporters.export(tk, str(d / "tecla.stl"), tolerance=0.02, angularTolerance=0.1)
        zt = cfg.inner[2] + mt.LID  # capas dos acordes como imprimem (aba na mesa) e o quadro de cabeça para baixo
        for nome, grau in (("tecla_alta", 1), ("tecla_larga", 2)):
            cq.exporters.export(tc.capa(grau, zt, mt.LID), str(d / f"{nome}.stl"), tolerance=0.02, angularTolerance=0.1)
        q = tc.quadro(zt, mt.LID).shape().rotate((0, 0, 0), (1, 0, 0), 180)
        cq.exporters.export(q.translate((0, 0, -q.BoundingBox().zmin)), str(d / "quadro_teclas.stl"), tolerance=0.02, angularTolerance=0.1)
        render(full, str(d / "iso.png"), "iso", zoom=1.15)
        render(assembly(cfg, pecas, casco, tampa, sem_tampa=True), str(d / "topo_sem_tampa.png"), "topo", ortho=True, zoom=1.1)
        render(full, str(d / "topo.png"), "topo", ortho=True, zoom=1.1)
        render(full, str(d / "frente.png"), "frente", ortho=True, zoom=1.1)
        render(assembly(cfg, pecas, casco, tampa, explode=18.0), str(d / "explodido.png"), "iso", zoom=1.1)
        cy = cfg.corte_y if cfg.corte_y is not None else cfg.inner[1] / 2
        render(assembly(cfg, pecas, casco, tampa, cut_y=cy), str(d / "corte.png"), "frente", ortho=True, zoom=1.1)
        print(f"exportado em {d}")
    if vis:
        print(visualizar.gerar(vis, OUT / "visualizador.html"))


if __name__ == "__main__":
    main(sys.argv[1:])
