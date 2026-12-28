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

import fixacao  # noqa: E402
import gabinete as gb  # noqa: E402
import montagem as mt  # noqa: E402
import pinagem  # noqa: E402
import relatorio as rl  # noqa: E402
import verificar  # noqa: E402
from parts import knob_encoder, ky023, ky040, oled13, painel, tact12_module, tecla_impressa  # noqa: E402
from parts import teclas as tc  # noqa: E402
from parts import m2  # noqa: E402
from parts.common import COLORS, REGISTRY, SPECS, cyl  # noqa: E402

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
        if n.startswith("funcao_"):
            x, y, _ = a["topo_capa"]
            if "tecla" in a:  # tecla impressa: janela quadrada; a aba fica por baixo
                h = tecla_impressa.L / 2 + T
                r.append(gb.janela_tampa(cfg, x - h, y - h, 2 * h, 2 * h, n, r=tecla_impressa.R + T))
            else:
                r.append(gb.furo_tampa(cfg, x, y, tact12_module.CAP_D + 2 * T + 0.5, n))
        elif n == "ky023":
            x, y, _ = a["stick"]
            zb, iz = p.bbox().zmin, cfg.inner[2]  # raio que a capa varre na altura da tampa, inclinada até o fim, + 1,0
            rr = ky023.raio_varrido(iz - gb.LIP_H - zb, iz + mt.LID - zb) + 1.0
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
    rs += cfg.recortes  # poço das teclas e aberturas das portas
    casco = gb.casco(cfg, rs, pil, cfg.bercos)
    tampa = gb.tampa(cfg, rs, gb.parafusos_tampa(cfg, pecas))
    casco, tampa = fixacao.aplicar(cfg, casco, tampa)  # furos-piloto dos M2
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


def relatorio(cfg, pecas, casco, tampa, probs, medidas):
    ix, iy, iz = cfg.inner
    ox, oy, oz = ix + 2 * mt.WALL, iy + 2 * mt.WALL, mt.FLOOR + iz + mt.LID
    linhas = [f"# {cfg.titulo}", "", f"Externo: {ox:.2f} × {oy:.2f} × {oz:.2f} mm (sem capas/joystick acima da tampa)",
              f"Cavidade: {ix:.2f} × {iy:.2f} × {iz:.2f} mm; fiação: {cabos.FIACAO}", ""]
    zmax = max(p.bbox().zmax for _, p in pecas)
    linhas.append(f"Ponto mais alto (controle acima da tampa): {zmax + mt.FLOOR:.1f} mm do fundo externo")
    linhas.append("")
    linhas.append("## Checagem de folgas")
    linhas.append(f"Interferência entre peças, exclusões (plugues, cabos, canais de fios) e gabinete; folga mínima entre "
                  f"corpos {rl.f1(mt.FOLGA_MIN)} (alvo {rl.f1(mt.FOLGA_ALVO)}), salvo as exceções da tabela de folgas; pinagem "
                  "da proposta do firmware contra a imagem \"Pin Definitions\".")
    linhas += [f"- {p}" for p in probs] or ["- nenhuma interferência ou exclusão violada"]
    linhas.append("")
    if medidas is not None:
        linhas += rl.secoes(cfg, pecas, medidas)
    linhas.append("## Peças (caixa envolvente na cavidade)")
    for spec, p in pecas:
        b = p.bbox()
        linhas.append(f"- {p.name}: x[{b.xmin:.1f}, {b.xmax:.1f}] y[{b.ymin:.1f}, {b.ymax:.1f}] z[{b.zmin:.1f}, {b.zmax:.1f}]")
    linhas += ["", *[f"- {n}" for n in cfg.notas]]
    return "\n".join(linhas) + "\n"


def corte_canto(cfg, pecas, casco, tampa, caminho):
    """Cortes de 8 mm pelo eixo do parafuso da torre suspensa, de lado e de trás, com o parafuso desenhado."""
    from PIL import Image, ImageDraw, ImageFont

    from render import render_camera

    iz = cfg.inner[2]
    i = next(iter(cfg.suspensas))
    xc, yc = cfg.torres[i]
    fx = next(f_ for f_ in cfg.fixacoes if f_.nome == f"canto_{i + 1}")
    paraf = cyl(m2.CABECA_D, m2.CABECA_K, xc, yc, fx.zh).fuse(cyl(2.0, fx.L, xc, yc, fx.zh - fx.L))
    W, H = 1200, 900
    fonte = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    paineis = []
    for txt, eixo in (("de lado (plano x = {:.2f}), vista da direita: a frente à esquerda", "x"),
                      ("de trás (plano y = {:.2f}), vista de trás: a parede da direita à esquerda", "y")):
        def fatia(s_):
            bb = s_.BoundingBox()
            if eixo == "x":
                if bb.xmin > xc or bb.xmax < xc - 8.0:
                    return None
                q = s_.intersect(cq.Solid.makeBox(8.0, 4000, 4000, cq.Vector(xc - 8.0, -2000, -2000)))
            else:
                if bb.ymin > yc or bb.ymax < yc - 8.0:
                    return None
                q = s_.intersect(cq.Solid.makeBox(4000, 8.0, 4000, cq.Vector(-2000, yc - 8.0, -2000)))
            return q if q.Solids() else None
        a = cq.Assembly()
        for nome, sol, cor in (("casco", casco, "case"), ("tampa", tampa, "case_top"), ("parafuso", paraf, "gold")):
            f_ = fatia(sol)
            if f_ is not None:
                a.add(f_, name=nome, color=cq.Color(*COLORS[cor]))
        for _, pt in pecas:
            for k, (lb, sol, cor) in enumerate(pt.items):
                f_ = fatia(sol)
                if f_ is not None:
                    a.add(f_, name=f"{pt.name}_{lb}_{k}", color=cq.Color(*COLORS[cor]))
        foco, dire = ((xc, yc - 6.0, iz / 2), (1, 0, 0)) if eixo == "x" else ((xc - 6.0, yc, iz / 2), (0, 1, 0))
        tmp = caminho.with_name(f"_canto_{eixo}.png")
        render_camera(a, str(tmp), foco, dire, iz + 10, (W, H))
        im = Image.open(tmp).convert("RGB")
        tmp.unlink()
        t = ("Torre suspensa, corte " + txt.format(xc if eixo == "x" else yc)).replace(".", ",")
        dr = ImageDraw.Draw(im)
        bx = dr.textbbox((20, 14), t, font=fonte)
        dr.rectangle((bx[0] - 8, bx[1] - 6, bx[2] + 8, bx[3] + 6), fill=(255, 255, 255))
        dr.text((20, 14), t, fill=(20, 20, 20), font=fonte)
        paineis.append(im)
    out = Image.new("RGB", (2 * W + 10, H), "white")
    for k, im in enumerate(paineis):
        out.paste(im, (k * (W + 10), 0))
    out.save(caminho)


def exportar_teclas(cfg, d):
    """STLs das capas (de cabeça para baixo, como imprimem; uma por tipo), da placa das chaves (placa na mesa) e de um
    espaçador (os 4 são iguais)."""
    zt, lay = cfg.bloco_zt, cfg.bloco_lay
    tipos = {}
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        tipos.setdefault((round(k.w, 2), round(k.dp, 2), gr % 2, k.rot % 180), []).append(gr)
    for chave, grs in tipos.items():
        nome = f"capa_mx_{'frente' if chave[2] else 'tras'}_{'-'.join(map(str, grs))}"
        s = tc.capa(grs[0], zt, lay).rotate((0, 0, 0), (1, 0, 0), 180)
        cq.exporters.export(s.translate((0, 0, -s.BoundingBox().zmin)), str(d / f"{nome}.stl"), tolerance=0.02, angularTolerance=0.1)
    itens = tc.quadro(zt, lay).items
    q = itens[0][1]
    cq.exporters.export(q.translate((0, 0, -q.BoundingBox().zmin)), str(d / "placa_chaves_mx.stl"), tolerance=0.02, angularTolerance=0.1)
    e = next(s for nome, s, _ in itens if nome == "espacador")
    bb = e.BoundingBox()
    cq.exporters.export(e.translate((-bb.center.x, -bb.center.y, -bb.zmin)), str(d / "espacador.stl"), tolerance=0.02, angularTolerance=0.1)


SUPORTES = ("trava_", "bandeja_", "moldura_", "travessa_")


def exportar_suporte(p, d):
    """Peça de suporte na posição de impressão, sem apoio: as travas em degrau deitadas de lado; as outras, com a face
    maior na mesa (a trava do TDA1308 de cabeça para baixo, com o dente para cima)."""
    s = p.shape()
    if p.name.startswith("trava_lipo"):
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    elif p.name == "trava_tda":
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    b = s.BoundingBox()
    s = s.translate((-b.center.x, -b.center.y, -b.zmin))
    cq.exporters.export(s, str(d / f"{p.name}.stl"), tolerance=0.02, angularTolerance=0.1)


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
        probs += verificar.parafusos_pegam(cfg, casco, tampa)
        medidas = None if rapido else verificar.medir_folgas(cfg, pecas, casco, tampa, mt.FOLGA_ALVO)
        if medidas is not None:
            probs += verificar.checar_folgas(medidas, mt.FOLGA_MIN)
        probs += pinagem.conferir()  # proposta do firmware × "Pin Definitions"
        d = OUT / n
        d.mkdir(parents=True, exist_ok=True)
        suf = "_dupont" if cabos.FIACAO == "dupont" else ""
        rel = relatorio(cfg, pecas, casco, tampa, probs, medidas)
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
        for _, t_ in pecas:  # travas, bandeja, moldura e travessa: deitadas como imprimem
            if t_.name.startswith(SUPORTES):
                exportar_suporte(t_, d)
        kn = mt.knob_medidas(cfg.bloco_zt)  # knob de cabeça para baixo, como imprime (topo na mesa)
        ks = knob_encoder.solido(kn["altura"], kn["rebaixo"]).rotate((0, 0, 0), (1, 0, 0), 180)
        cq.exporters.export(ks.translate((0, 0, -ks.BoundingBox().zmin)), str(d / "knob_encoder.stl"), tolerance=0.02,
                            angularTolerance=0.1)
        exportar_teclas(cfg, d)
        render(full, str(d / "iso.png"), "iso", zoom=1.15)
        render(assembly(cfg, pecas, casco, tampa, sem_tampa=True), str(d / "topo_sem_tampa.png"), "topo", ortho=True, zoom=1.1)
        render(full, str(d / "topo.png"), "topo", ortho=True, zoom=1.1)
        render(full, str(d / "frente.png"), "frente", ortho=True, zoom=1.1)
        render(assembly(cfg, pecas, casco, tampa, explode=18.0), str(d / "explodido.png"), "iso", zoom=1.1)
        cy = cfg.corte_y if cfg.corte_y is not None else cfg.inner[1] / 2
        render(assembly(cfg, pecas, casco, tampa, cut_y=cy), str(d / "corte.png"), "frente", ortho=True, zoom=1.1)
        if cfg.suspensas:
            corte_canto(cfg, pecas, casco, tampa, d / "corte_canto.png")
        print(f"exportado em {d}")
    if vis:
        print(visualizar.gerar(vis, OUT / "visualizador.html"))


if __name__ == "__main__":
    main(sys.argv[1:])
