"""Projeto do Bambu Studio para a A1 (bico 0,4, PLA, placa PEI texturizada) a partir dos STL de exports/base.

Uso (precisa de cadquery, trimesh, manifold3d, numpy, scipy, networkx e do Bambu Studio instalado):
    python impressao/gerar_3mf.py

Grava exports/impressao/openchord_A1_PLA.3mf: placa 1 de teste (encaixes em 3 folgas e os dois cantos da caixa) e
placas 2 a 5 com as peças, uma cor por placa. Depois fatia tudo pelo CLI e mostra tempo e gramas.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

import cadquery as cq
import numpy as np
import trimesh

AQUI = Path(__file__).resolve().parent
CAD = AQUI.parent
sys.path.insert(0, str(CAD))
from parts import ky040, m2, tecla_impressa as ti, teclas as tc  # noqa: E402

BASE = CAD / "exports" / "base"
OUT = CAD / "exports" / "impressao"
BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PERFIS = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
MESA, PASSO_PLACA = 256.0, 256.0 * 1.2

# slots do AMS: (cor, nome)
CORES = ["#F6DA5A", "#EEAECD", "#000000", "#FFFFFF"]
PRETO, BRANCO = 3, 4

# ------------------------------------------------------------------ ajustes por tipo de peça
CAIXA = dict(layer_height="0.2", wall_loops="3", sparse_infill_density="20%", sparse_infill_pattern="gyroid",
             seam_position="back", brim_type="outer_only", brim_width="5")
SUPORTE = dict(enable_support="1", support_type="normal(manual)", support_on_build_plate_only="0",
               support_top_z_distance="0.2", support_interface_top_layers="2")
CAIXA_TESTE = dict(CAIXA, brim_type="no_brim")
TAMPA = dict(CAIXA, wall_loops="4", sparse_infill_density="30%", brim_type="auto_brim", seam_position="aligned")
FINA = dict(layer_height="0.16", wall_loops="4", sparse_infill_density="100%", sparse_infill_pattern="zig-zag",
            brim_type="no_brim", seam_position="aligned")
PRENDE = dict(layer_height="0.2", wall_loops="4", sparse_infill_density="40%", sparse_infill_pattern="gyroid", brim_type="auto_brim", seam_position="aligned")
PLACA = dict(FINA, layer_height="0.13")  # 0,2 + 10 × 0,13 = 1,5: a espessura que o clipe da chave MX pede


# ------------------------------------------------------------------ malhas
def stl(nome):
    return trimesh.load(BASE / f"{nome}.stl")


def malha(forma):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        cq.exporters.export(cq.Workplane(obj=forma) if isinstance(forma, cq.Shape) else forma, f.name, tolerance=0.02, angularTolerance=0.1)
        return trimesh.load(f.name, file_type="stl")


def pontos(n, x, y, z):
    """n pontinhos em relevo, para saber qual folga é qual."""
    w = cq.Workplane("XY")
    for i in range(n):
        w = w.union(cq.Workplane("XY").workplane(offset=z).center(x + 2.2 * i, y).circle(0.7).extrude(0.6))
    return w


def teste_haste(n, f):
    b = cq.Workplane("XY").box(12, 12, 1.6, centered=(True, True, False)).union(pontos(n, -4.6, -4.8, 1.6))
    b = b.union(cq.Workplane("XY").workplane(offset=1.6).circle(tc.MX_BOSS_D / 2).extrude(tc.MX_ENC_PROF))
    for lx, ly in tc._cruz(0, f):
        b = b.cut(cq.Workplane("XY").workplane(offset=1.6).rect(lx, ly).extrude(5))
    return b


def teste_knob(n, f):
    r, chata = ky040.SHAFT_D / 2 + f, ky040.SHAFT_FLAT - ky040.SHAFT_D / 2 + f
    furo = cq.Workplane("XY").circle(r).extrude(7).intersect(cq.Workplane("XY").center(0, chata - 10).rect(20, 20).extrude(7))
    b = cq.Workplane("XY").rect(15, 13).extrude(5).edges("|Z").fillet(1.5).cut(furo)
    return b.union(pontos(n, -2.2, -5.2, 5))


def teste_tecla(n, f):
    e = ti.ENCAIXE + 2 * f
    b = cq.Workplane("XY").rect(10, 12).extrude(4).edges("|Z").fillet(1)
    return b.cut(cq.Workplane("XY").center(0, 1).rect(e, e).extrude(ti.PROF)).union(pontos(n, -2.2, -3.8, 4))


def teste_recorte():
    """Placa de 1,5 com recortes de 14,0, 14,1 e 14,2 (1, 2 e 3 pontos)."""
    b = cq.Workplane("XY").rect(66, 24).extrude(1.5).edges("|Z").fillet(2)
    for i, lado in enumerate((14.0, 14.1, 14.2)):
        x = -21 + 21 * i
        b = b.cut(cq.Workplane("XY").center(x, 1.5).rect(lado, lado).extrude(2)).union(pontos(i + 1, x - 2.2, -9.2, 1.5))
    return b


def teste_parafuso():
    """Torres iguais às da caixa, com furo-piloto 0,1 menor, o do modelo e 0,1 maior (1, 2 e 3 pontos)."""
    b = cq.Workplane("XY").rect(36, 13).extrude(1.6).edges("|Z").fillet(2)
    for i, d in enumerate((-0.1, 0.0, 0.1)):
        x = -11 + 11 * i
        torre = cq.Workplane("XY").center(x, 1.5).circle(3.5).extrude(9.6)
        b = b.union(torre).union(pontos(i + 1, x - 2.2, -4.8, 1.6))
        b = b.cut(cq.Workplane("XY").workplane(offset=1.6).center(x, 1.5).circle((m2.PILOTO + d) / 2).extrude(9))
        b = b.cut(cq.Workplane("XY").workplane(offset=9.6 - m2.ENTRADA).center(x, 1.5).circle(m2.FURO / 2).extrude(1))
    return b


def canto(m, x0, y0, x1, y1):
    c = trimesh.creation.box(bounds=[[x0, y0, -60], [x1, y1, 60]])
    return trimesh.boolean.intersection([m, c], engine="manifold")


def suporte_torre(casco):
    """Caixa que liga o suporte só sob a torre suspensa (canto de trás à direita)."""
    z, (x, y, _) = casco.bounds[0][2], casco.bounds[1]  # a torre acompanha o canto da caixa
    return trimesh.creation.box(bounds=[[x - 10.28, y - 10.11, z + 2.0], [x - 3.18, y - 3.21, z + 25.4]])


# ------------------------------------------------------------------ objetos: (nome, malha, ajustes, cor, x, y, giro, caixa de suporte)
def placas():
    casco, tampa = stl("casco_base"), stl("tampa_base")
    sup = suporte_torre(casco)
    c = MESA / 2
    x1, y1 = casco.bounds[1][:2]
    teste = [
        ("teste torre suspensa", canto(casco, x1 - 23.8, y1 - 25.9, x1 + 5, y1 + 5), dict(CAIXA, **SUPORTE, brim_type="no_brim"), BRANCO, 80, 165, 0, sup),
        ("teste torre comum", canto(casco, -5, -5, 14, 14), dict(CAIXA, brim_type="outer_only"), BRANCO, 120, 165, 0, None),
        ("teste tampa", canto(tampa, -5, -14, 14, 5), TAMPA, BRANCO, 152, 165, 0, None),
        ("teste recorte da chave", malha(teste_recorte()), PLACA, BRANCO, 100, 128, 0, None),
        ("teste parafuso M2", malha(teste_parafuso()), CAIXA_TESTE, BRANCO, 190, 165, 0, None),
        ("capa frente (teste)", stl("capa_mx_frente_1-3-5-7"), FINA, BRANCO, 160, 125, 0, None),
        ("capa tras larga (teste)", stl("capa_mx_tras_2"), FINA, BRANCO, 160, 90, 0, None),
    ]
    for i, f in enumerate((0.1, 0.2, 0.3)):
        teste.append((f"teste haste +{f:.2f}", malha(teste_haste(i + 1, f)), FINA, BRANCO, 76 + 18 * i, 102, 0, None))
    for i, f in enumerate((0.1, 0.15, 0.2)):
        teste.append((f"teste eixo +{f:.2f}", malha(teste_knob(i + 1, f)), FINA, BRANCO, 76 + 20 * i, 82, 0, None))
        teste.append((f"teste botao +{f:.2f}", malha(teste_tecla(i + 1, f)), FINA, BRANCO, 76 + 18 * i, 62, 0, None))
    brancas = [(f"capa {g}", stl("capa_mx_frente_1-3-5-7"), FINA, BRANCO, c - 45 + 30 * i, c + 15, 0, None) for i, g in enumerate((1, 3, 5, 7))]
    brancas += [(f"tecla {n}", stl("tecla"), FINA, BRANCO, c - 25 + 25 * i, c - 20, 0, None) for i, n in enumerate(("HOLD", "SOM", "MODO"))]
    # suportes das peças (travas, bandeja das funções, moldura do OLED e travessa do alto-falante)
    brancas += [(n.replace("_", " "), stl(n), PRENDE, BRANCO, c + x, c + y, 0, None) for n, x, y in (
        ("bandeja_funcoes", -45, 68), ("moldura_oled", 40, 70), ("travessa_som", -60, -52), ("trava_usb_carga", -25, -52),
        ("trava_pcm", -8, -52), ("trava_tda", 8, -52), ("trava_lipo_1", 28, -52), ("trava_lipo_2", 50, -52))]
    pretas = [("placa das chaves", stl("placa_chaves_mx"), PLACA, PRETO, c, c + 35, 0, None)]
    pretas += [(f"capa {g}", stl(f"capa_mx_tras_{g}"), FINA, PRETO, c + x, c - 30, 0, None) for g, x in ((2, -38), (4, 0), (6, 38))]
    pretas += [("knob do encoder", stl("knob_encoder"), FINA, PRETO, c - 30, c - 60, 0, None)]
    return [
        ("1 TESTE (imprima primeiro)", teste),
        ("2 Caixa (so depois de medir o KY-023)", [("caixa", casco, dict(CAIXA, **SUPORTE), BRANCO, c, c, 0, sup)]),
        ("3 Tampa (so depois de medir o KY-023)", [("tampa", tampa, TAMPA, PRETO, c, c, 0, None)]),
        ("4 Capas da frente, botoes e suportes", brancas),
        ("5 Placa, capas de tras, knob", pretas),
    ]


# ------------------------------------------------------------------ perfis e 3MF
def perfil(tipo, nome):
    """Perfil do sistema achatado: pai, depois os modelos de `include` (o G-code de início da A1 mora neles), depois o próprio."""
    d = json.loads((PERFIS / tipo / f"{nome}.json").read_text())
    r = perfil(tipo, d["inherits"]) if d.get("inherits") else {}
    for inc in d.get("include", []):
        r.update({k: v for k, v in json.loads((PERFIS / tipo / f"{inc}.json").read_text()).items() if k not in ("name", "type", "from", "instantiation")})
    r.update(d)
    for k in ("inherits", "include"):
        r.pop(k, None)
    r["from"] = "system"
    return r


def cli(*args):
    r = subprocess.run([BAMBU, "--debug", "1", *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def base_config(tmp):
    """project_settings.config com os perfis do sistema achatados (o CLI não resolve "inherits")."""
    for tipo, nome, arq in (("machine", "Bambu Lab A1 0.4 nozzle", "m"), ("process", "0.20mm Standard @BBL A1", "p"), ("filament", "Generic PLA @BBL A1", "f")):
        (tmp / f"{arq}.json").write_text(json.dumps(perfil(tipo, nome)))
    f = ";".join([str(tmp / "f.json")] * len(CORES))
    rc, log = cli("--arrange", 1, "--orient", 0, "--curr-bed-type", "Textured PEI Plate", "--load-settings", f"{tmp / 'm.json'};{tmp / 'p.json'}",
                  "--load-filaments", f, "--load-filament-ids", "1,2,3,4", "--allow-multicolor-oneplate", "--outputdir", tmp, "--export-3mf", "base.3mf",
                  *[BASE / f"{n}.stl" for n in ("tecla", "knob_encoder", "capa_mx_tras_2", "capa_mx_tras_4")])
    if not (tmp / "base.3mf").exists():
        sys.exit(f"o CLI não gerou o projeto base ({rc}):\n{log[-2000:]}")
    cfg = json.loads(zipfile.ZipFile(tmp / "base.3mf").read("Metadata/project_settings.config"))
    if len(cfg["machine_start_gcode"]) < 5000:
        sys.exit("o perfil da A1 veio sem o G-code de início dela (calibração e purga): não imprima")
    maquina = json.loads((tmp / "m.json").read_text())
    cfg.update({k: maquina[k] for k in maquina if k.startswith("machine_max_")})  # o CLI troca a aceleração pela metade
    cfg["filament_colour"] = CORES
    if "filament_multi_colour" in cfg:
        cfg["filament_multi_colour"] = CORES
    return cfg


def xml_malha(oid, m):
    v = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in m.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f'<object id="{oid}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'


def escrever(destino, cfg, grupos):
    recursos, itens, objs, pls, oid, ident = [], [], [], [], 1, 100
    n = len(grupos)
    colunas = math.ceil(math.sqrt(n))
    for ip, (nome_placa, lista) in enumerate(grupos):
        ox, oy = (ip % colunas) * PASSO_PLACA, -(ip // colunas) * PASSO_PLACA
        insts = []
        for nome, m, aj, cor, x, y, _, sup in lista:
            m = m.copy()
            m.merge_vertices()
            lo, hi = m.bounds
            d = -np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
            m.apply_translation(d)
            partes = [(nome, m, "normal_part")]
            if sup is not None:
                s = sup.copy()
                s.apply_translation(d)
                partes.append(("suporte so aqui", s, "support_enforcer"))
            ids = []
            for _, pm, _t in partes:
                recursos.append(xml_malha(oid, pm))
                ids.append(oid)
                oid += 1
            comp = "".join(f'<component objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>' for i in ids)
            recursos.append(f'<object id="{oid}" type="model"><components>{comp}</components></object>')
            itens.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x + ox:.4f} {y + oy:.4f} 0" printable="1"/>')
            meta = "".join(f'<metadata key={quoteattr(k)} value={quoteattr(v)}/>' for k, v in {"name": nome, "extruder": str(cor), **aj}.items())
            for i, (pn, _, tipo) in zip(ids, partes):
                meta += (f'<part id="{i}" subtype="{tipo}"><metadata key="name" value={quoteattr(pn)}/>'
                         '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/></part>')
            objs.append(f'<object id="{oid}">{meta}</object>')
            insts.append(f'<model_instance><metadata key="object_id" value="{oid}"/><metadata key="instance_id" value="0"/>'
                         f'<metadata key="identify_id" value="{ident}"/></model_instance>')
            oid += 1
            ident += 1
        pls.append(f'<plate><metadata key="plater_id" value="{ip + 1}"/><metadata key="plater_name" value={quoteattr(nome_placa)}/>'
                   f'<metadata key="locked" value="false"/>{"".join(insts)}</plate>')
    modelo = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
              'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
              '<metadata name="Application">BambuStudio-02.09.02.65</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'
              f'<metadata name="Title">OpenChord</metadata><resources>{"".join(recursos)}</resources><build>{"".join(itens)}</build></model>')
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", modelo)
        z.writestr("Metadata/model_settings.config", f'<?xml version="1.0" encoding="UTF-8"?><config>{"".join(objs)}{"".join(pls)}</config>')
        z.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    destino = OUT / "openchord_A1_PLA.3mf"
    conferir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None  # pasta para deixar o fatiamento
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        grupos = placas()
        escrever(destino, base_config(tmp), grupos)
        fat = conferir or tmp / "fatiado"
        fat.mkdir(parents=True, exist_ok=True)
        rc, log = cli("--slice", 0, "--outputdir", fat, "--export-3mf", "fatiado.3mf", destino)
        res = json.loads((fat / "result.json").read_text()) if (fat / "result.json").exists() else {}
        if rc or res.get("return_code"):
            sys.exit(f"fatiamento falhou ({rc}): {res.get('error_string')}\n{log[-3000:]}")
        for (nome, _), p in zip(grupos, res["sliced_plates"]):
            g = sum(f["total_used_g"] for f in p["filaments"])
            print(f"{nome}: {p['main_predication'] / 60:.0f} min, {g:.1f} g, aviso: {p.get('warning_message') or 'nenhum'}")
    print(f"salvo: {destino}")


if __name__ == "__main__":
    main()
