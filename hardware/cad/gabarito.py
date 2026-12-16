"""Gabarito de alcance: a tampa em escala 1:1 num PDF A4, para imprimir e testar a mão (issue #8).

O mapa de controles v2 pede segurar uma tecla da fileira da frente e alcançar os botões coloridos, que
ficam atrás da fileira de trás. O PDF desenha o contorno de cima da tampa (com os furos de verdade, do
sólido), as capas das teclas, os botões nas cores deles, o joystick, o encoder e a janela do OLED, uma
régua de 100 mm para conferir a escala e a tabela das distâncias entre centros.

    ../../build/venv/bin/python gabarito.py    # grava exports/base/gabarito_tampa_a4.pdf

Sem biblioteca de PDF: o arquivo é escrito à mão, em milímetros (Helvetica, WinAnsi).
"""

from __future__ import annotations

import math
from pathlib import Path

import build
import montagem as mt
import relatorio as rl

A4 = (210.0, 297.0)
PT = 72 / 25.4  # pontos por mm
COR = {"funcao_1": (0.62, 0.64, 0.67), "funcao_2": (0.96, 0.82, 0.16), "funcao_3": (0.86, 0.18, 0.15)}
NOME = {"funcao_1": "cinza", "funcao_2": "amarelo", "funcao_3": "vermelho"}


def _txt(s: str) -> str:
    b = s.encode("cp1252")
    return "".join(chr(c) if 32 <= c < 127 and chr(c) not in "()\\" else f"\\{c:03o}" for c in b)


class Pagina:
    def __init__(self):
        self.ops: list[str] = []

    def cor(self, rgb, fundo=False):
        self.ops.append("{:.3f} {:.3f} {:.3f} {}".format(*rgb, "rg" if fundo else "RG"))

    def linha(self, pts, w=0.2, fechar=False, preencher=None, tracejado=False):
        if preencher:
            self.cor(preencher, True)
        self.ops.append(f"{w:.2f} w" + (" [1.2 0.8] 0 d" if tracejado else " [] 0 d"))
        x, y = pts[0]
        self.ops.append(f"{x:.3f} {y:.3f} m " + " ".join(f"{x:.3f} {y:.3f} l" for x, y in pts[1:]))
        self.ops.append(("b" if preencher else "s") if fechar else "S")

    def circulo(self, cx, cy, d, **kw):
        n = 72
        self.linha([(cx + d / 2 * math.cos(2 * math.pi * i / n), cy + d / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)],
                   fechar=True, **kw)

    def ret(self, x0, y0, x1, y1, **kw):
        self.linha([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fechar=True, **kw)

    def texto(self, x, y, s, tam=3.0, negrito=False, centro=False):
        larg = 0.5 * tam * len(s) if centro else 0  # Helvetica: ≈ 0,5 da altura por caractere
        self.cor((0, 0, 0), True)
        self.ops.append(f"BT /{'F2' if negrito else 'F1'} {tam:.2f} Tf {x - larg / 2:.3f} {y:.3f} Td ({_txt(s)}) Tj ET")

    def pdf(self) -> bytes:
        conteudo = (f"{PT:.6f} 0 0 {PT:.6f} 0 0 cm 1 J 1 j\n" + "\n".join(self.ops)).encode("latin-1")
        objs = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4[0] * PT:.2f} {A4[1] * PT:.2f}] "
            f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>".encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
            f"<< /Length {len(conteudo)} >>\nstream\n".encode() + conteudo + b"\nendstream",
        ]
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        pos = []
        for i, o in enumerate(objs, 1):
            pos.append(len(out))
            out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{p:010d} 00000 n \n".encode() for p in pos)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        return bytes(out)


def _contornos(tampa, z):
    """Fios da face de cima da tampa (a de maior z com normal +Z), como polilinhas."""
    topo = max((fc for fc in tampa.Faces() if fc.normalAt().z > 0.99), key=lambda fc: fc.Center().z)
    assert abs(topo.Center().z - z) < 0.05, (topo.Center().z, z)
    linhas = []
    for e in topo.Edges():  # aresta por aresta: os fios não garantem o sentido de cada uma
        n = 1 if e.geomType() == "LINE" else max(8, int(e.Length() / 0.5))
        linhas.append([(p.x, p.y) for p in (e.positionAt(i / n) for i in range(n + 1))])
    return linhas


def gerar(caminho: Path) -> Path:
    cfg, pecas, _, tampa = build.montar("base")
    ix, iy, iz = cfg.inner
    W, D = ix + 2 * mt.WALL, iy + 2 * mt.WALL
    ox, oy = (A4[0] - W) / 2 + mt.WALL, 120.0 + mt.WALL  # origem da cavidade na folha (frente da caixa para baixo)
    P = lambda x, y: (ox + x, oy + y)  # noqa: E731
    pg = Pagina()

    pg.texto(15, 284, "OpenChord: gabarito de alcance da tampa (escala 1:1)", 5.0, negrito=True)
    for i, s in enumerate((
        "Imprima em A4 a 100 % (tamanho real), sem \"ajustar à página\". A régua abaixo tem de medir 100 mm.",
        "Teste: segure uma tecla da fileira da frente (1, 3, 5 ou 7) e alcance os botões coloridos atrás da",
        "fileira de trás. Mapa v2: tecla primeiro e botão depois muda a oitava (cinza -1, vermelho +1) e a",
        "inversão (amarelo) daquela tecla. A mão esquerda fica no joystick e no encoder.",
    )):
        pg.texto(15, 276 - 5 * i, s, 3.2)
    pg.cor((0, 0, 0))
    pg.linha([(15, 252), (115, 252)], w=0.3)
    for k in range(11):
        pg.linha([(15 + 10 * k, 252), (15 + 10 * k, 254.5 if k % 5 else 256)], w=0.2)
    pg.texto(118, 251, "100 mm", 3.0)

    # Tampa: contorno de cima, com os furos do sólido (poço das teclas, controles, parafusos).
    pg.cor((0.15, 0.15, 0.15))
    for pts in _contornos(tampa, iz + mt.LID):
        pg.linha([P(x, y) for x, y in pts], w=0.25)

    # Capas das teclas (caixa de cada capa) com o número.
    pecas_d = {p.name: p for _, p in pecas}
    centros = {}
    for i in range(1, 8):
        b = pecas_d[f"tecla_{i}"].bbox()
        pg.cor((0.35, 0.35, 0.35))
        pg.ret(*P(b.xmin, b.ymin), *P(b.xmax, b.ymax), w=0.2, preencher=(0.93, 0.91, 0.86) if i % 2 else (0.80, 0.80, 0.80))
        centros[i] = ((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2)
        pg.texto(*P(centros[i][0], centros[i][1] - 2), str(i), 6.0, negrito=True, centro=True)

    furos = {n: (x, y, lx, ly, forma) for n, _, x, y, lx, ly, forma in rl.furos_tampa(cfg, pecas)}
    for n, rgb in COR.items():  # a tecla impressa de cada botão, um pouco menor que a janela
        x, y, lx, ly, _ = furos[n]
        pg.cor((0.1, 0.1, 0.1))
        pg.ret(*P(x - lx / 2 + 0.6, y - ly / 2 + 0.6), *P(x + lx / 2 - 0.6, y + ly / 2 - 0.6), w=0.2, preencher=rgb)
    x, y, lx, ly, _ = furos["oled"]
    pg.cor((0.1, 0.1, 0.1))
    pg.ret(*P(x - lx / 2, y - ly / 2), *P(x + lx / 2, y + ly / 2), w=0.2, preencher=(0.16, 0.36, 0.75))
    pg.texto(*P(x, y - 1.2), "OLED", 3.0, centro=True)
    for n, rot in (("ky023", "joystick"), ("ky040", "encoder")):
        x, y, lx, _, _ = furos[n]
        pg.cor((0.2, 0.2, 0.2))
        pg.circulo(*P(x, y), 27.0 if n == "ky023" else 12.0, w=0.2, preencher=(0.62, 0.62, 0.64))
        pg.texto(*P(x, y - 1.2), rot, 2.6, centro=True)
    x, y, lx, ly, _ = furos["alto_falante"]
    pg.texto(*P(x, y + ly / 2 + 1.5), "falante", 2.6, centro=True)

    # Distâncias de cada tecla da frente aos botões, centro a centro.
    pg.cor((0.5, 0.5, 0.5))
    for n in COR:
        pg.linha([P(*centros[1]), P(*furos[n][:2])], w=0.15, tracejado=True)
    y0 = 108.0
    pg.texto(15, y0, "Distância entre centros, em mm (a linha tracejada mostra as da tecla 1)", 3.4, negrito=True)
    pg.texto(15, y0 - 6, "tecla", 3.2, negrito=True)
    for j, n in enumerate(COR):
        pg.texto(45 + 32 * j, y0 - 6, NOME[n], 3.2, negrito=True)
    for k, t in enumerate((1, 3, 5, 7)):
        yy = y0 - 12 - 5.5 * k
        pg.texto(15, yy, f"{t} (frente)", 3.2)
        for j, n in enumerate(COR):
            d = math.dist(centros[t], furos[n][:2])
            pg.texto(45 + 32 * j, yy, f"{d:.1f}".replace(".", ","), 3.2)
    linhas = (
        f"Caixa {W:.2f} x {D:.2f}".replace(".", ",") + " mm; frente da caixa para baixo. Centros dos furos: seção",
        "\"Furos dos controles na tampa\" de hardware/cad/exports/base/relatorio.md.",
        "Gerado por hardware/cad/gabarito.py a partir do modelo (o mesmo sólido do STL da tampa).",
    )
    for i, s in enumerate(linhas):
        pg.texto(15, y0 - 40 - 5 * i, s, 3.0)

    caminho.write_bytes(pg.pdf())
    return caminho


if __name__ == "__main__":
    out = gerar(build.OUT / "base" / "gabarito_tampa_a4.pdf")
    print(out, f"{out.stat().st_size / 1e3:.0f} kB")
