"""Infraestrutura comum das peças.

- `Spec`: registra cada dimensão com a fonte de onde veio. A tabela do plano
  (`docs/plans/2026-12-15-modelo-3d.md`) é gerada deste registro, então código e
  documento não divergem. Dimensão sem fonte direta leva `ok=False` e aparece na
  lista "não verificado".
- `Part`: sólidos coloridos + volumes de exclusão (plugue, curva de cabo, dedo)
  + âncoras (pontos nomeados), em coordenadas locais da peça.
- Utilitários de geometria (caixas, cilindros, placas, barras de pinos).

Convenção local de toda peça em placa: origem no canto inferior esquerdo da PCB,
vista pelo lado dos componentes; X para a direita, Y para cima, Z=0 na face de
baixo da PCB. Exceções estão documentadas no módulo da peça.
"""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq

# ---------------------------------------------------------------- registro


@dataclass
class DimRec:
    part: str
    name: str
    value: float
    unit: str
    src: str
    how: str
    ok: bool


REGISTRY: dict[tuple[str, str], DimRec] = {}
SPECS: dict[str, "Spec"] = {}


class Spec:
    """Registro das dimensões de uma peça, com as fontes."""

    def __init__(self, key: str, title: str, sources: dict[str, str], note: str = ""):
        self.key = key
        self.title = title
        self.sources = sources
        self.note = note
        SPECS[key] = self

    def d(self, name: str, value: float, src: str, how: str = "", ok: bool = True, unit: str = "mm") -> float:
        if src not in self.sources:
            raise KeyError(f"{self.key}.{name}: fonte '{src}' não declarada")
        REGISTRY[(self.key, name)] = DimRec(self.key, name, float(value), unit, src, how, ok)
        return float(value)

    def dims(self) -> list[DimRec]:
        return [r for (k, _), r in REGISTRY.items() if k == self.key]


# ---------------------------------------------------------------- cores

COLORS = {
    "pcb_black": (0.06, 0.06, 0.07),
    "pcb_blue": (0.05, 0.22, 0.55),
    "pcb_purple": (0.36, 0.12, 0.45),
    "pcb_green": (0.05, 0.35, 0.15),
    "pcb_red": (0.62, 0.08, 0.06),
    "pcb_white": (0.88, 0.88, 0.85),
    "perfboard": (0.80, 0.55, 0.25),
    "metal": (0.78, 0.78, 0.80),
    "metal_dark": (0.45, 0.45, 0.48),
    "gold": (0.85, 0.68, 0.25),
    "plastic_black": (0.10, 0.10, 0.11),
    "plastic_white": (0.92, 0.91, 0.86),
    "plastic_beige": (0.85, 0.78, 0.62),
    "plastic_blue": (0.15, 0.35, 0.75),
    "plastic_green": (0.15, 0.55, 0.25),
    "cap_blue": (0.10, 0.20, 0.45),
    "plastic_red": (0.75, 0.12, 0.10),
    "plastic_yellow": (0.95, 0.78, 0.10),
    "cap_grey": (0.55, 0.56, 0.58),
    "glass": (0.08, 0.10, 0.12),
    "screen": (0.10, 0.45, 0.85),
    "battery_blue": (0.20, 0.40, 0.80),
    "battery_silver": (0.75, 0.76, 0.78),
    "wire_red": (0.85, 0.10, 0.10),
    "wire_black": (0.12, 0.12, 0.12),
    "ic": (0.15, 0.15, 0.16),
    "chip_ceramic": (0.70, 0.62, 0.45),
    # cores escolhidas pelo Palmer (2026-12-16): laterais creme #ffeed4, tampa terracota #83443b,
    # botões HOLD cinza #7a7a7a, SOM caramelo #a97945, MODO laranja queimado #9c5324
    "case": (1.0, 0.9333, 0.8314),
    "case_top": (0.5137, 0.2667, 0.2314),
    "fn_hold": (0.4784, 0.4784, 0.4784),
    "fn_som": (0.6627, 0.4745, 0.2706),
    "fn_modo": (0.6118, 0.3255, 0.1412),
    "keepout": (1.0, 0.3, 0.3),
}


# ---------------------------------------------------------------- geometria


def box(lx: float, ly: float, lz: float, x: float = 0, y: float = 0, z: float = 0) -> cq.Shape:
    """Caixa com o canto mínimo em (x, y, z)."""
    return cq.Solid.makeBox(lx, ly, lz, pnt=cq.Vector(x, y, z))


def cbox(lx: float, ly: float, lz: float, cx: float, cy: float, z: float = 0) -> cq.Shape:
    """Caixa centrada em XY, base em z."""
    return box(lx, ly, lz, cx - lx / 2, cy - ly / 2, z)


def rbox(lx: float, ly: float, lz: float, r: float, x: float = 0, y: float = 0, z: float = 0) -> cq.Shape:
    """Caixa com arestas verticais arredondadas (raio r), canto mínimo em (x, y, z)."""
    wp = cq.Workplane("XY").box(lx, ly, lz, centered=False)
    if r > 0:
        wp = wp.edges("|Z").fillet(min(r, lx / 2 - 1e-3, ly / 2 - 1e-3))
    return wp.val().moved(cq.Location(cq.Vector(x, y, z)))


def fbox(lx: float, ly: float, lz: float, r: float, axis: str = "|Z", x: float = 0, y: float = 0, z: float = 0) -> cq.Shape:
    """Caixa com as arestas paralelas a `axis` arredondadas, canto mínimo em (x, y, z)."""
    wp = cq.Workplane("XY").box(lx, ly, lz, centered=False)
    if r > 0:
        wp = wp.edges(axis).fillet(r)
    return wp.val().moved(cq.Location(cq.Vector(x, y, z)))


def cyl(d: float, h: float, x: float = 0, y: float = 0, z: float = 0, axis=(0, 0, 1)) -> cq.Shape:
    """Cilindro de diâmetro d, altura h, base centrada em (x, y, z), eixo `axis`."""
    return cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*axis))


def pcb(lx: float, ly: float, t: float, r: float = 0, holes=(), x: float = 0, y: float = 0, z: float = 0) -> cq.Shape:
    """Placa lx × ly × t com cantos de raio r e furos [(x, y, d), ...] em coordenadas da placa."""
    wp = cq.Workplane("XY").box(lx, ly, t, centered=False)
    if r > 0:
        wp = wp.edges("|Z").fillet(r)
    if holes:
        cut = None
        for hx, hy, hd in holes:
            c = cq.Solid.makeCylinder(hd / 2, t + 2, cq.Vector(hx, hy, -1))
            cut = c if cut is None else cut.fuse(c)
        wp = wp.cut(cut)
    return wp.val().moved(cq.Location(cq.Vector(x, y, z)))


def compound(shapes) -> cq.Shape:
    shapes = [s for s in shapes if s is not None]
    return shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)


def pin_header(nx: int, ny: int, x0: float, y0: float, z_top: float, pitch: float = 2.54,
               body_h: float = 2.5, above: float = 8.5, below: float = 3.0, pin_w: float = 0.64,
               female: bool = False):
    """Barra de pinos macho (ou fêmea) sobre uma placa.

    (x0, y0) = centro do pino 1; colunas em +X, linhas em +Y. `z_top` = face de cima da PCB.
    `above` = ponta do pino acima da PCB; `below` = rabicho abaixo da face de cima.
    Devolve (plástico, pinos).
    """
    lx, ly = nx * pitch, ny * pitch
    body = box(lx, ly, body_h, x0 - pitch / 2, y0 - pitch / 2, z_top)
    pins = []
    for i in range(nx):
        for j in range(ny):
            px, py = x0 + i * pitch, y0 + j * pitch
            top = z_top + (body_h if female else above)
            pins.append(box(pin_w, pin_w, top - (z_top - below), px - pin_w / 2, py - pin_w / 2, z_top - below))
    return body, compound(pins)


def move(shape: cq.Shape, L: cq.Location) -> cq.Shape:
    return shape.moved(L)


def loc(x: float = 0, y: float = 0, z: float = 0, rz: float = 0, rx: float = 0, ry: float = 0) -> cq.Location:
    """Location = translação × Rz × Ry × Rx (aplica Rx primeiro)."""
    L = cq.Location(cq.Vector(x, y, z))
    if rz:
        L = L * cq.Location(cq.Vector(), cq.Vector(0, 0, 1), rz)
    if ry:
        L = L * cq.Location(cq.Vector(), cq.Vector(0, 1, 0), ry)
    if rx:
        L = L * cq.Location(cq.Vector(), cq.Vector(1, 0, 0), rx)
    return L


def tpoint(p, L: cq.Location) -> tuple[float, float, float]:
    return cq.Vertex.makeVertex(*p).moved(L).toTuple()


# ---------------------------------------------------------------- peça


class Part:
    """Sólidos coloridos + exclusões + âncoras de uma peça, em coordenadas locais."""

    def __init__(self, name: str, spec: Spec | None = None):
        self.name = name
        self.spec = spec
        self.items: list[tuple[str, cq.Shape, str]] = []
        self.keepouts: dict[str, cq.Shape] = {}
        self.anchors: dict[str, tuple[float, float, float]] = {}
        self.ignore_with: set[str] = set()  # nomes de peças com contato previsto (ex.: plugue no conector)

    def add(self, label: str, shape, color: str) -> "Part":
        if isinstance(shape, cq.Workplane):
            vals = shape.vals()
            shape = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
        self.items.append((label, shape, color))
        return self

    def keepout(self, label: str, shape) -> "Part":
        self.keepouts[label] = shape
        return self

    def anchor(self, label: str, p) -> "Part":
        self.anchors[label] = tuple(float(v) for v in p)
        return self

    def moved(self, L: cq.Location, name: str | None = None) -> "Part":
        q = Part(name or self.name, self.spec)
        q.items = [(lb, s.moved(L), c) for lb, s, c in self.items]
        q.keepouts = {k: s.moved(L) for k, s in self.keepouts.items()}
        q.anchors = {k: tpoint(p, L) for k, p in self.anchors.items()}
        q.ignore_with = set(self.ignore_with)
        return q

    def shape(self) -> cq.Shape:
        return compound([s for _, s, _ in self.items])

    def bbox(self) -> cq.BoundBox:
        return self.shape().BoundingBox()

    def assembly(self) -> cq.Assembly:
        a = cq.Assembly(name=self.name)
        for i, (lb, s, c) in enumerate(self.items):
            a.add(s, name=f"{lb}_{i}", color=cq.Color(*COLORS[c]))
        return a
