"""Mede um STEP de fabricante para conferir as cotas dos nossos modelos.

O STEP fica em `build/` (fora do git, sem licença de redistribuição); só as medidas
viram parâmetros em `parts/`. Rode com o Python do ambiente isolado:

    build/venv/bin/python hardware/cad/tools/medir_step.py listar ARQ.stp [tamanho_min]
    build/venv/bin/python hardware/cad/tools/medir_step.py secao ARQ.stp x0 x1 y0 y1 z1,z2,...

`listar`: cada sólido folha com nome (XCAF) e caixa envolvente global.
`secao`: corta os sólidos que cabem na janela XY nas alturas pedidas e mostra o
envelope da seção em cada uma (serve para achar alturas de conectores e do módulo,
que o STEP às vezes funde no sólido da placa).
"""

from __future__ import annotations

import sys

import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepBndLib import BRepBndLib
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool


def listar(path: str, minimo: float = 3.0) -> None:
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    if r.ReadFile(path) != 1:
        raise SystemExit(f"não consegui ler {path}")
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def nome(lab):
        n = TDataStd_Name()
        return n.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), n) else "?"

    out = []

    def andar(lab, loc, cam):
        if st.IsReference_s(lab):
            ref = TDF_Label()
            st.GetReferredShape_s(lab, ref)
            andar(ref, loc.Multiplied(st.GetLocation_s(lab)), cam + [nome(lab)])
            return
        if st.IsAssembly_s(lab):
            comps = TDF_LabelSequence()
            st.GetComponents_s(lab, comps)
            for i in range(1, comps.Length() + 1):
                andar(comps.Value(i), loc, cam + [nome(lab)])
            return
        b = Bnd_Box()
        BRepBndLib.Add_s(st.GetShape_s(lab).Moved(loc), b, True)
        out.append((nome(lab), "/".join(cam[-2:]), *b.Get()))

    raizes = TDF_LabelSequence()
    st.GetFreeShapes(raizes)
    for i in range(1, raizes.Length() + 1):
        andar(raizes.Value(i), TopLoc_Location(), [])
    print(len(out), "sólidos folha")
    for n, c, x0, y0, z0, x1, y1, z1 in sorted(out, key=lambda t: -(t[5] - t[2]) * (t[6] - t[3])):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        if max(dx, dy) >= minimo or dz >= 2.0:
            print(f"{n[:34]:34s} {c[:40]:40s} x[{x0:7.2f},{x1:7.2f}] y[{y0:7.2f},{y1:7.2f}] z[{z0:6.2f},{z1:6.2f}]  {dx:5.1f}×{dy:5.1f}×{dz:5.1f}")


def secao(path: str, x0: float, x1: float, y0: float, y1: float, zs: list[float]) -> None:
    shape = cq.importers.importStep(path)

    def dentro(b):
        return b.xmin >= x0 and b.xmax <= x1 and b.ymin >= y0 and b.ymax <= y1

    sel = [s for s in shape.solids().vals() if dentro(s.BoundingBox())]
    print("sólidos na janela:", len(sel))
    for z in zs:
        caixas = []
        for s in sel:
            op = BRepAlgoAPI_Section(s.wrapped, gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)))
            op.Build()
            w = cq.Shape.cast(op.Shape())
            if w.Edges():
                b = w.BoundingBox()
                caixas.append((b.xmin, b.xmax, b.ymin, b.ymax))
        if caixas:
            X0, X1 = min(c[0] for c in caixas), max(c[1] for c in caixas)
            Y0, Y1 = min(c[2] for c in caixas), max(c[3] for c in caixas)
            print(f"z={z:6.2f}: {len(caixas)} seções, envelope x[{X0:.2f},{X1:.2f}] y[{Y0:.2f},{Y1:.2f}]")
        else:
            print(f"z={z:6.2f}: nada")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "listar":
        listar(a[1], float(a[2]) if len(a) > 2 else 3.0)
    elif len(a) == 7 and a[0] == "secao":
        secao(a[1], *map(float, a[2:6]), [float(z) for z in a[6].split(",")])
    else:
        raise SystemExit(__doc__)
