"""Variantes do arranjo da tampa para o operador escolher (2026-12-16).

Parte de `montagem.base()` do commit 03f9d6a e só muda posições; não toca em `exports/base/` nem
no visualizador. Só roda nesse commit: a v2l, a escolhida, passou para `montagem.base()` e os
módulos mudaram (ver `exports/variantes/README.md`).

Uso (a partir de hardware/cad/):
    ../../build/venv/bin/python variantes.py               # todas
    ../../build/venv/bin/python variantes.py v1-fileira-frente
    ../../build/venv/bin/python variantes.py --varredura 27 26.5   # v5 em outras alturas: o que colide
Saída: exports/variantes/<nome>/topo.png e relatorio.md. `v0-base` é a base atual, para comparar:
todas as vistas de topo usam a câmera (posição, foco e escala) do topo.png da base. `v5` troca
os acordes por áreas de toque (MPR121) e baixa a tampa para 27.
"""

from __future__ import annotations

import math
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
from cadquery.vis import toVTKAssy  # noqa: E402
from vtkmodules.vtkIOImage import vtkPNGWriter  # noqa: E402
from vtkmodules.vtkRenderingCore import vtkMapper, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter  # noqa: E402
import vtkmodules.vtkRenderingOpenGL2  # noqa: E402,F401

import build  # noqa: E402
import gabinete as gb  # noqa: E402
import montagem as mt  # noqa: E402
import render as rd  # noqa: E402
import verificar  # noqa: E402
from montagem import LID, P  # noqa: E402
from parts import ky023, ky040, oled13, speaker_2030, tact12_module, tecla_impressa  # noqa: E402
from parts import cabos  # noqa: E402
from parts import teclas as tc  # noqa: E402
from parts import waveshare_p4_devkit as dk  # noqa: E402
from parts.common import Part, Spec, box, cyl, rbox  # noqa: E402
from parts.painel import P_PITCH, P_T, R3_D, R3_FIO, R3_L, RES_D, RES_FIO, RES_L, SPERF  # noqa: E402

OUT = build.OUT / "variantes"
TAMANHO = (1600, 1100)
RESSALTO = gb.TOL + gb.LIP_W  # o ressalto da tampa ocupa até 1,45 das paredes (z 24,5–26,5)
ZOOM = 1.1


# ------------------------------------------------------------------ ajudas
def peca(c, nome):
    return next(p for p in c.pecas if p.nome == nome)


def tirar(c, *prefixos):
    c.pecas[:] = [p for p in c.pecas if not p.nome.startswith(prefixos)]


def medidas(c):
    """IX, IY, IZ, ZT, x e y da aresta esquerda/frente da tecla 1."""
    ix, iy, iz = c.inner
    t = peca(c, "tecla_1")
    return ix, iy, iz, iz + LID, t.x, t.y


def fileira(c, y, pinos_frente=False):
    """3 funções + área visível do OLED da aresta esquerda da tecla 1 à direita da tecla 7,
    centradas em y, com o mesmo vão entre os quatro. OLED com rz=0 (header atrás), para a borda
    da frente da PCB poder encostar no quadro das teclas."""
    _, _, iz, zt, tx, _ = medidas(c)
    tirar(c, "funcao_", "oled")
    xa, xb = tx, tx + tc.X_MAX
    vao = (xb - xa - 3 * tecla_impressa.L - oled13.VA_L) / 3
    m = tact12_module.build("impressa", LID)
    pz = zt - LID - tecla_impressa.FOLGA_TAMPA - m.anchors["aba_topo"][2]
    sx, sy = tact12_module.SW_X0 + tact12_module.SW / 2, tact12_module.W - tact12_module.SW / 2
    cxs = []
    for i, cor in enumerate(("cap_grey", "plastic_yellow", "plastic_red")):
        cx = xa + tecla_impressa.L / 2 + i * (tecla_impressa.L + vao)
        cxs.append(cx)
        if pinos_frente:  # rz=90: global = (X − yl, Y + xl)
            c.pecas.append(P(f"funcao_{i + 1}", mt._tact(cor), cx + sy, y - sx, pz, rz=90, tampa=True, grupo="controles"))
        else:  # rz=−90: global = (X + yl, Y − xl)
            c.pecas.append(P(f"funcao_{i + 1}", mt._tact(cor), cx - sy, y + sx, pz, rz=-90, tampa=True, grupo="controles"))
    va = oled13.build().anchors["va_centro"]
    ox, oy = xb - va[0] - oled13.VA_L / 2, y - va[1]  # rz=0: global = (X + xl, Y + yl)
    c.pecas.append(P("oled", oled13.build, ox, oy, iz - oled13.TOTAL_T - 0.2, rz=0, tampa=True, grupo="controles"))
    return cxs, vao


def encoder(c, x, y, rz):
    """KY-040 com o eixo em (x, y)."""
    _, _, iz, *_ = medidas(c)
    tirar(c, "ky040")
    ex, ey = ky040.ENC_CX, ky040.W / 2  # eixo em coordenadas da PCB
    X, Y = {0: (x - ex, y - ey), 180: (x + ex, y + ey), 90: (x + ey, y - ex), -90: (x - ey, y + ex)}[rz]
    c.pecas.append(P("ky040", ky040.build, X, Y, iz - ky040.ENC_BODY_H - ky040.T, rz=rz, tampa=True, grupo="controles"))


def alto_falante(c, x, y, rz):
    """Alto-falante com o centro do cone em (x, y); rz=0: cabo para +X; ±90: ao longo de Y."""
    _, _, iz, *_ = medidas(c)
    tirar(c, "alto_falante")
    c.pecas.append(P("alto_falante", speaker_2030.build, x, y, iz - speaker_2030.H - 0.3, rz=rz, tampa=True, grupo="audio"))


def joystick(c, x, y):
    """KY-023 (rz=90) com o stick em (x, y)."""
    j = peca(c, "ky023")
    j.x, j.y = x + ky023.W / 2, y - ky023.STICK_CX


DIREITA = ("devkit", "lipo", "tecla_", "quadro_teclas", "chaves_teclas", "placa_teclas", "mux", "mhcd42", "funcao_", "oled")


def alargar(c, d):
    """Caixa d mm mais larga: tudo o que fica à direita da coluna da esquerda anda d."""
    ix, iy, iz = c.inner
    c.inner = (ix + d, iy, iz)
    for p in c.pecas:
        if p.nome.startswith(DIREITA):
            p.x += d
    c.torres = [(x + d if x > ix / 2 else x, y) for x, y in c.torres]


def aprofundar(c, e):
    """Caixa e mm mais funda: a parede de trás, os jacks e as torres de trás andam e."""
    ix, iy, iz = c.inner
    c.inner = (ix, iy + e, iz)
    for p in c.pecas:
        if p.nome.startswith("jack_"):
            p.y += e
    c.torres = [(x, y + e if y > iy / 2 else y) for x, y in c.torres]


def borda_quadro(c):
    """y da aresta de trás do quadro das teclas (a OLED e as funções não podem passar dela)."""
    *_, ty = medidas(c)
    return ty + tc.Y_MAX + tc.BORDA


def y_min_encoder_frente(c):
    """Menor y do eixo do KY-040 com rz=90 (header para a frente) atrás do joystick: a
    exclusão da fiação do header (10 além da PCB) não pode alcançar o potenciômetro de trás do
    joystick (y do stick + 8,75 + 4,5)."""
    j = peca(c, "ky023")
    pot_y = j.y + ky023.STICK_CX + ky023.BODY_L / 2 + 4.5
    return pot_y + 10.0 + ky040.ENC_CX


# ------------------------------------------------------------------ variantes
def v0_base():
    c = mt.base()
    return c, "Base atual (03f9d6a), para comparar."


def v1_fileira_frente():
    c = mt.base()
    y = max(borda_quadro(c) + 0.5 + 16.55, y_min_encoder_frente(c)) + 0.25
    fileira(c, y)
    encoder(c, 15.0, y, 90)  # na fileira e no eixo do joystick, header para a frente
    # alto-falante deitado em X atrás do encoder, encostado no ressalto da tampa à esquerda
    ys = y + ky040.L - ky040.ENC_CX + 0.5 + speaker_2030.W / 2
    alto_falante(c, RESSALTO + speaker_2030.L / 2, ys, 0)
    aprofundar(c, 1.5)  # torre de trás à esquerda atrás do canto do alto-falante
    return c, ("Fileira funções + OLED puxada para a frente até o quadro das teclas; encoder na fileira e no eixo "
               "do joystick; alto-falante atrás dele, na coluna da esquerda (1,45 à direita do eixo); caixa 1,5 mais funda.")


def v2_coluna_alinhada(base=None):
    c = (base or mt.base)()
    e = peca(c, "ky040")  # como na base: eixo no x do stick, PCB de y 48,55 a 67,55
    xc = e.x - ky040.ENC_CX
    ys = e.y + 0.5 + speaker_2030.L / 2  # alto-falante em Y logo atrás da PCB do encoder
    alto_falante(c, xc, ys, 90)  # rz=90: cabo para trás, entre a torre e os jacks
    f = peca(c, "funcao_1")
    d = ys - (f.y - (tact12_module.SW_X0 + tact12_module.SW / 2))
    for p in c.pecas:
        if p.nome.startswith(("funcao_", "oled")):
            p.y += d  # a fileira vai para o centro do alto-falante
    return c, ("Joystick, encoder e alto-falante no mesmo eixo (x 15); a fileira recua 0,8 para o centro do "
               "alto-falante; caixa igual à da base.")


def v3_fileira_frente_larga():
    c, _ = v1_fileira_frente()
    alargar(c, 6.0)
    xc = RESSALTO + speaker_2030.L / 2  # eixo da coluna = centro do alto-falante deitado
    j = peca(c, "ky023")
    joystick(c, xc, j.y + ky023.STICK_CX)
    e = peca(c, "ky040")
    encoder(c, xc, e.y + ky040.ENC_CX, 90)
    return c, ("Como a v1, com a caixa 6 mais larga: joystick, encoder e alto-falante no mesmo eixo e o joystick "
               "mais longe das teclas.")


def v4_coluna_alinhada_larga(base=None):
    c, _ = v2_coluna_alinhada(base)
    alargar(c, 6.0)
    xc = RESSALTO + speaker_2030.L / 2
    j = peca(c, "ky023")
    joystick(c, xc, j.y + ky023.STICK_CX)
    a = peca(c, "alto_falante")
    alto_falante(c, xc, a.y, 90)
    e = peca(c, "ky040")
    encoder(c, xc, e.y - ky040.W / 2, 180)
    return c, "Como a v2, com a caixa 6 mais larga: o joystick sai de perto das teclas."


# ------------------------------------------------------------------ teclas de toque (v5)
SM = Spec(
    "mpr121",
    "Módulo MPR121, 12 canais capacitivos em I²C (SmartKits, R$ 27,90)",
    {
        "smartkits": "SmartKits, R$ 27,90: a loja não publica medidas",
        "adafruit": "Adafruit 1982 (MPR121 breakout): 'Dimensions: 33mm x 19mm x 2mm', na Core Electronics "
                    "(https://core-electronics.com.au/adafruit-12-key-capacitive-touch-sensor-breakout-mpr121.html)",
        "projeto": "envelope de projeto",
    },
    note="12 pads de eletrodo numa aresta longa, alimentação e I²C na outra (arranjo do Adafruit 1982). Colado "
         "sob a tampa com fita de espuma, componentes para baixo, fios soldados nos pads.",
)
M_L = SM.d("PCB_L", 33.0, "adafruit", "33 do Adafruit 1982; o da SmartKits não tem cota", ok=False)
M_W = SM.d("PCB_W", 22.0, "projeto", "22: cobre os 19 do Adafruit e o envelope de ≈30 × 22", ok=False)
M_T = SM.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
M_COMP = SM.d("COMP_H", 1.5, "projeto", "componentes SMD sob a PCB (envelope)", ok=False)
M_FITA = SM.d("FITA", 1.0, "projeto", "fita dupla-face de espuma até a tampa")
M_PAD = SM.d("PAD_BORDA", 1.3, "adafruit", "fileiras de pads a ≈1,3 das arestas longas, passo 2,54 (foto)", ok=False)

SE = Spec(
    "toque",
    "Teclas de toque: rebaixo na tampa e eletrodo de fita de cobre por baixo",
    {
        "projeto": "parâmetros de projeto",
        "fita": "fita de cobre com adesivo condutivo (0,05–0,1 de espessura nas listagens comuns; a comprar)",
    },
)
EL_T = SE.d("ELETRODO_T", 0.1, "fita", "cobre e adesivo: envelope de 0,1", ok=False)
EL_RECUO = SE.d("ELETRODO_RECUO", 1.0, "projeto", "1 para dentro da borda da tecla (sob o fundo do rebaixo): 4 entre eletrodos vizinhos")
REBAIXO = SE.d("REBAIXO", 0.5, "projeto", "rebaixo na face de cima: a tampa de 2 fica com 1,5 sobre o eletrodo")
RAMPA = SE.d("RAMPA", 1.0, "projeto", "borda do rebaixo em rampa de 1 (≈27°): o fundo tem o tamanho do eletrodo")
FIO_D = SE.d("FIO_D", 1.6, "projeto", "fio de 26–28 AWG com isolamento, colado sob a tampa (envelope)")
SOLDA_H = SE.d("SOLDA_H", 1.5, "projeto", "solda do fio na fita: envelope 3 × 3 × 1,5")
BUS_Y = SE.d("BUS_Y", 0.1, "projeto", "feixe dos fios logo atrás da fileira de trás (0,1 além da borda da tecla)")

# x local (origem na aresta esquerda da tecla 1) do fio das teclas da ponta: a 1 sai pela
# esquerda da 2 e a 7 pela direita da 6, a mais de 4 dos eletrodos de trás
_FIO_X = {1: 5.6, 7: 3 * tc.PASSO + tc.LARG - 4.6}


def _fio_x(grau):
    """x local do fio: no meio do vão entre as de trás para a 3 e a 5; no centro para 2, 4, 6."""
    xc, *_ = tc.posicao(grau)
    if grau in (3, 5):
        j = (grau - 3) // 2  # vão entre as de trás j e j + 1 (2|4, 4|6)
        return tc.LARG / 2 + (j + 0.5) * tc.PASSO + tc.PASSO / 2
    if grau == 1:
        return _FIO_X[1]
    if grau == 7:
        return _FIO_X[7]
    return xc


def eletrodos(x0, y0, iz):
    """Fita de cobre sob a tampa, uma por tecla, e os fios até o feixe atrás da fileira de trás."""
    p = Part("eletrodos", SE)
    yb = y0 + tc.Y_MAX + BUS_Y  # frente do feixe
    xs = []
    for g in tc.GRAUS:
        xc, yc, w, d, _ = tc.posicao(g)
        r = max(tc.RAIO - EL_RECUO, 0.5)
        p.add("fita_cobre", rbox(w - 2 * EL_RECUO, d - 2 * EL_RECUO, EL_T, r, x0 + xc - w / 2 + EL_RECUO,
                                 y0 + yc - d / 2 + EL_RECUO, iz - EL_T), "gold")
        fx = x0 + _fio_x(g)
        ya = y0 + yc + d / 2 - EL_RECUO  # borda de trás do eletrodo
        p.keepout(f"solda_{g}", box(3.0, 3.0, SOLDA_H, fx - 1.5, ya - 3.0, iz - EL_T - SOLDA_H))
        p.keepout(f"fio_{g}", box(FIO_D, yb - ya, FIO_D, fx - FIO_D / 2, ya, iz - FIO_D))
        xs.append(fx)
    p.keepout("feixe", box(max(xs) - min(xs) + FIO_D, 2.0, FIO_D, min(xs) - FIO_D / 2, yb, iz - FIO_D))
    p.anchor("feixe_frente", (min(xs), yb, iz))
    return p


def mpr121():
    """Origem no canto da frente à esquerda, z = 0 embaixo dos componentes (que ficam para baixo)."""
    p = Part("mpr121", SM)
    zp = M_COMP
    p.add("pcb", box(M_L, M_W, M_T, 0, 0, zp), "pcb_blue")
    p.add("componentes", box(M_L - 10.0, M_W - 2 * (M_PAD + 2.5), M_COMP, 5.0, M_PAD + 2.5, 0), "ic")
    p.add("fita", box(M_L - 4.0, M_W - 8.0, M_FITA, 2.0, 4.0, zp + M_T), "plastic_white")
    for n, y in ((12, M_PAD), (6, M_W - M_PAD)):
        for k in range(n):
            p.add("pad", box(1.6, 1.6, 0.05, M_L / 2 + (k - (n - 1) / 2) * 2.54 - 0.8, y - 0.8, zp - 0.05), "gold")
    # fios soldados nos pads, por baixo (convenção de `cabos`: SOLDA_FOLGA além do pad); os dos
    # eletrodos sobem pela aresta da frente até o feixe sob a tampa
    zf = zp - cabos.SOLDA_FOLGA
    p.keepout("fios_eletrodos", box(12 * 2.54, M_PAD + 1.27 + 2.0, zp + M_T + M_FITA - zf, M_L / 2 - 6 * 2.54, -2.0, zf))
    p.keepout("fios_i2c", box(6 * 2.54, 2.54, cabos.SOLDA_FOLGA, M_L / 2 - 3 * 2.54, M_W - M_PAD - 1.27, zf))
    return p


def montagem_zt(zt):
    """Uma cópia de `montagem` com o topo da tampa em zt (a base usa 28,5); o resto acompanha."""
    if zt == 28.5:
        return mt
    src = (HERE / "montagem.py").read_text(encoding="utf-8")
    assert "    ZT = 28.5" in src
    nome = "montagem_zt_" + f"{zt:g}".replace(".", "_")
    m = types.ModuleType(nome)
    m.__file__ = str(HERE / "montagem.py")
    sys.modules[nome] = m
    exec(compile(src.replace("    ZT = 28.5", f"    ZT = {zt:g}"), m.__file__, "exec"), m.__dict__)
    return m


ZT_TOQUE = 27.0


def toque(c):
    """Troca os 7 acordes por áreas de toque: some tudo de `teclas.py` (capas, quadro, chaves,
    placa e multiplexador) e entram o rebaixo na tampa, a fita de cobre e o MPR121."""
    ix, iy, iz = c.inner
    zt = iz + LID
    t = peca(c, "tecla_1")
    x0, y0 = t.x, t.y
    tirar(c, "tecla_", "quadro_teclas", "chaves_teclas", "placa_teclas", "mux")
    c.pecas.append(P("eletrodos", lambda: eletrodos(x0, y0, iz), 0, 0, 0, tampa=True, grupo="controles"))
    c.rebaixos = [(x0 + xc - w / 2, y0 + yc - d / 2, w, d, f"toque_{g}") for g in tc.GRAUS for xc, yc, w, d, _ in [tc.posicao(g)]]
    # MPR121 sob a tampa, logo atrás do feixe, entre a fiação do encoder e o OLED
    e, o = peca(c, "ky040"), peca(c, "oled")
    xa, xb = e.x + 10.0, o.x - oled13.L  # encoder rz=180: fiação do header até X + 10; OLED rz=180
    ym = y0 + tc.Y_MAX + BUS_Y + 2.0 + 0.1
    c.pecas.append(P("mpr121", mpr121, (xa + xb) / 2 - M_L / 2, ym, iz - M_COMP - M_T - M_FITA, tampa=True, grupo="controles"))
    c.notas[:] = [n for n in c.notas if not n.startswith(("Teclas:", "Resistores"))]
    c.notas.append("Acordes de toque: rebaixo de 0,5 na tampa (fica 1,5 sobre o eletrodo), fita de cobre colada por baixo, "
                   "MPR121 sob a tampa atrás das teclas, no I²C do OLED (GPIO7/8).")
    c.notas.append("Sem a placa das teclas: os 7 pull-ups saem; 10 kΩ do jack, divisor da bateria (direto num ADC), 10 Ω, "
                   "5,1 kΩ e 33 Ω 3 W vão em linha nos fios, com termorretrátil (fios não são modelados).")
    return c


def v5_teclas_toque(zt=None):
    zt = ZT_TOQUE if zt is None else zt
    c, _ = v4_coluna_alinhada_larga(montagem_zt(zt).base)
    toque(c)
    return c, (f"Acordes de toque (MPR121) no arranjo da v4 (coluna alinhada, caixa 6 mais larga); topo da tampa em {zt:g} "
               "(base 28,5).")


def relatorio_toque():
    linhas = ["## Teclas de toque", "",
              "- **Detecção: MPR121 (opção A).** Um módulo de 12 canais no I²C que já existe (GPIO7/8, com o OLED): "
              "2 fios de sinal até a DEV-KIT, limiar e linha de base por canal ajustáveis no firmware, 5 canais de sobra. "
              "Fica sob a tampa, junto dos eletrodos: os 7 fios de eletrodo são curtos e não se mexem quando a caixa abre "
              "(fio que se mexe muda a capacitância de base); só alimentação e I²C descem para o fundo.",
              "- **Opção B (7× TTP223B), não modelada:** 7 placas com 3 fios cada até o multiplexador (C0–C6), sensibilidade "
              "fixa por um capacitor em cada placa e calibração só ao ligar (dedo na tecla ao ligar = tecla presa).",
              "- **Marca tátil: rebaixo de 0,5** na área de cada tecla, com a borda em rampa de 1. Ele mesmo afina a tampa para 1,5 sobre o eletrodo, e a "
              "borda guia o dedo sem nada acima da tampa. A borda elevada precisaria de suporte (a tampa imprime de cabeça "
              "para baixo, face de cima na mesa) e pega sujeira; o rebaixo também sai com o fundo em ponte nessa posição: "
              "imprimir uma tampa de teste.",
              "- **Material:** tampa em PETG (ou PLA), sem carga condutiva (nada de fibra de carbono nem metálico); eletrodo de "
              "fita de cobre com adesivo condutivo, porque aceita solda do fio direto na fita (a de alumínio não aceita).",
              "- **Sai:** SK3350, capas, quadro-guia, placa das teclas e o CD74HC4067 (o divisor da bateria vai direto num ADC, "
              "GPIO20 ou 22).", ""]
    for spec in (SM, SE):
        linhas += [f"### {spec.title}", "", "Fontes: " + "; ".join(f"[{k}] {v}" for k, v in spec.sources.items()), "",
                   "| Parâmetro | Valor | Fonte | Como | Estado |", "| --- | --- | --- | --- | --- |"]
        linhas += [f"| `{spec.key}.{r.name}` | {r.value:g} {r.unit} | {r.src} | {r.how} | {'ok' if r.ok else '**não verificado**'} |"
                   for r in spec.dims()]
        linhas.append("")
    return "\n".join(linhas) + "\n"


def varredura(zts):
    """Com a v5 em cada altura, o que colide primeiro?"""
    for zt in zts:
        cfg, _ = v5_teclas_toque(float(zt))
        cfg, pecas, casco, tampa = montar(cfg)
        print(zt, verificar.checar(pecas, casco, tampa, cfg.ignorar) or "sem conflito", flush=True)


# ------------------------------------------------------------------ acordes em bloco (v2a, v4a)
SB = Spec(
    "bloco",
    "Acordes em bloco: capas encostadas num poço só da tampa, sem divisórias (v2a, v4a)",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "grade": "placa perfurada de 2,54: as chaves das duas fileiras caem nos furos",
        "omron": "Omron B3F-4000 (o padrão 12 × 12 de teclas.py): curso 0,25 +0,2/−0,1, máximo 0,45",
    },
    note="O vão de 0,6 só vale com a folga real da saia no quadro ≤ 0,26 por lado: imprimir duas capas vizinhas e um "
         "pedaço do quadro antes das 7.",
)
B_VAO = SB.d("VAO", 0.6, "projeto", "entre capas vizinhas (0,3 por lado) e entre o bloco e a borda do poço; vale com FOLGA_GUIA ≤ 0,26", ok=False)
B_LARG = tc.PASSO - B_VAO  # 19,72
B_D = SB.d("PROFUNDIDADE", 27.34, "grade", "as duas fileiras iguais: D + vão = 27,94 = 11 furos entre as chaves; D/2 fica abaixo do limite da regra da gaveta")
B_RAIO = SB.d("RAIO", 1.5, "projeto", "cantos verticais do chapéu (maior que o raio da borda de cima)")
B_RAIO_TOPO = SB.d("RAIO_TOPO", 0.6, "projeto", "borda de cima arredondada; 0,6 em vez de 1,2 deixa a emenda vista de cima mais fina (medida nas vistas); imprime em pé com camadas de 0,12–0,16")
B_CONICO = SB.d("CONICO", 4.0, "projeto", "laterais do chapéu em cone, mais que a inclinação máxima na guia: o ponto mais largo fica na base", unit="°")
B_SEPTO = SB.d("SEPTO", 1.2, "projeto", "parede do quadro entre janelas vizinhas (3 perímetros de 0,4), escondida sob os chapéus")
B_SOBRA = (B_SEPTO + 2 * tc.FOLGA_GUIA - B_VAO) / 2  # 0,5: quanto o chapéu passa da saia
B_BASE = SB.d("CHAPEU_BASE", 0.5, "projeto", "base do chapéu acima da tampa: o quadro sobe pelo poço até 0,1 abaixo do topo da tampa")
B_CURSO = SB.d("CURSO_MAX", 0.45, "omron", "curso máximo da chave (0,25 + 0,2)", ok=False)
B_FOLGA_CURSO = SB.d("FOLGA_CURSO", 0.15, "projeto", "base do chapéu acima do quadro com a tecla no fundo")
B_ACIMA_FRENTE = SB.d("ACIMA_FRENTE", 3.0, "projeto", "topo das teclas da frente acima da tampa (base: 2,5)")
B_ACIMA_TRAS = SB.d("ACIMA_TRAS", 2.0, "projeto", "topo das de trás (base: 1,5): continuam 1 abaixo das da frente")
B_BAIXA = SB.d("PLACA_BAIXA", 1.0, "projeto", "placa 1 mais baixa que na base (11,5 abaixo do topo da tampa): a saia da 6 fica 0,45 acima da RJ45 com a tecla no fundo")
B_BORDA = SB.d("QUADRO_BORDA", 1.5, "projeto", "borda do quadro nos lados e atrás (a torre da frente à direita e a fiação do encoder limitam)")
B_ENCAIXE = SB.d("ENCAIXE", 0.15, "projeto", "folga por lado do ressalto do quadro no poço da tampa", ok=False)
B_LING = SB.d("LINGUETA", 5.0, "projeto", "largura da lingueta de encaixe (frente e trás de cada capa)")
B_LING_H = SB.d("LINGUETA_H", 6.0, "projeto", "altura das fendas ao lado da lingueta: flexão de 0,4–0,6 com 2–3 % de deformação")
B_FENDA = SB.d("FENDA", 0.6, "projeto", "largura das fendas")
B_DENTE = SB.d("DENTE", 0.6, "projeto", "quanto o dente passa da saia (0,4 sob o quadro com a capa no centro); rampa de 1 embaixo", ok=False)
B_DENTE_H = tc.ABA_T  # 1: altura do dente (o topo dele fica FOLGA_ABA abaixo do quadro)
B_COR_QUADRO = "plastic_black"  # quadro em PETG preto: pelo vão e pela borda do poço aparece uma linha escura
B_XMAX = 3 * tc.PASSO + B_LARG  # 80,68
B_YMAX = 2 * B_D + B_VAO  # 55,28
B_TRAS_X = (tc.PASSO / 2, B_XMAX - tc.PASSO / 2)  # fileira de trás: 10,16 a 70,52
# postes do quadro: 2 na borda da frente (nos vãos 1|3 e 5|7) e 2 atrás das teclas 1 e 7, ao lado da 2 e da 6,
# fora do poço (a cabeça do parafuso precisa de tampa) e, o da direita, antes do recorte da RJ45
B_POSTES = ((B_LARG + B_VAO / 2, -3.5), (B_LARG + B_VAO / 2 + 2 * tc.PASSO, -3.5), (4.0, 32.0), (76.0, 32.0))
B_LARGA = 1.5 * tc.PASSO - B_VAO  # 29,88: teclas largas da v2c (1,5 passo)
B_ESTAB_D = SB.d("ESTAB_D", 1.2, "projeto", "arame de aço (corda de piano) do estabilizador das teclas largas", ok=False)
B_ESTAB_Y = 32.0  # barra do estabilizador (y local), entre a parede da frente da tecla larga e a chave
B_ESTAB_Z = SB.d("ESTAB_Z", 3.0, "projeto", "barra do estabilizador 3 acima da placa (presilhas de 4,2 coladas na placa)")
B_ESTAB_BRACO = 2.68  # braço a 2,68 da aresta da capa (lado de dentro da saia + 0,98)


def bgeo(zt):
    zp = zt - tc.PLACA_TOPO - B_BAIXA
    z_saia = zp + tc.FOLGA_PLACA + tc.SW_CURSO
    z_h = zt + B_BASE
    z_w = z_h - B_CURSO - B_FOLGA_CURSO
    z_fb = z_saia + B_DENTE_H + tc.FOLGA_ABA
    return types.SimpleNamespace(zt=zt, iz=zt - LID, zp=zp, z_saia=z_saia, z_fb=z_fb, z_h=z_h, z_w=z_w, L=z_w - z_fb)


def _tecla(xc, yc, w, acima, sx):
    """Capa de largura w centrada em (xc, yc); a chave fica em (sx, yc)."""
    return types.SimpleNamespace(xc=xc, yc=yc, w=w, acima=acima, sx=sx)


def layout_t():
    """v2a/v4a: 4 na frente, 3 iguais atrás a meio passo; o bloco tem contorno em T."""
    t = {}
    for g in tc.GRAUS:
        if g % 2:
            x = B_LARG / 2 + (g - 1) // 2 * tc.PASSO
            t[g] = _tecla(x, B_D / 2, B_LARG, B_ACIMA_FRENTE, x)
        else:
            x = B_LARG / 2 + (g // 2 - 0.5) * tc.PASSO
            t[g] = _tecla(x, B_D + B_VAO + B_D / 2, B_LARG, B_ACIMA_TRAS, x)
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)  # borda do quadro além do chapéu
    return types.SimpleNamespace(
        nome="t", teclas=t,
        chapeus=[(0.0, 0.0, B_XMAX, B_D, B_RAIO), (B_TRAS_X[0], B_D - 4.0, B_TRAS_X[1], B_YMAX, B_RAIO)],
        quadro=[(-m, tc.PLACA_Y[0], B_XMAX + m, 35.0, 2.0), (B_TRAS_X[0] - m, 30.0, B_TRAS_X[1] + m, B_YMAX + m, 2.0)],
        postes=B_POSTES, placa_mais=[], placa_menos=[], estab=())


def layout_ret():
    """v2c: a fileira de trás ocupa a largura do bloco (1,5 / 1 / 1,5 passo): o bloco é um retângulo. As chaves
    da 2 e da 6 ficam onde estão (a meio passo), 5,08 para dentro do centro da capa; um estabilizador de arame
    mantém essas capas niveladas."""
    lay = layout_t()
    t = lay.teclas
    t[2] = _tecla(B_LARGA / 2, t[2].yc, B_LARGA, B_ACIMA_TRAS, t[2].sx)
    t[6] = _tecla(B_XMAX - B_LARGA / 2, t[6].yc, B_LARGA, B_ACIMA_TRAS, t[6].sx)
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    yp = B_YMAX + 3.3  # postes de trás: fora do poço, à esquerda do 33 Ω e do OLED
    lay.nome = "retangulo"
    lay.chapeus = [(0.0, 0.0, B_XMAX, B_YMAX, B_RAIO)]
    lay.postes = (B_POSTES[0], B_POSTES[1], (8.0, yp), (24.0, yp), (84.5, 30.0))
    lay.quadro = [(-m, tc.PLACA_Y[0], B_XMAX + m, B_YMAX + m, 2.0),
                  (B_XMAX - 1.0, 26.7, 87.3, 33.3, 1.5),  # aba do poste da direita
                  (4.7, B_YMAX, 27.3, yp + 3.0, 1.5)]  # aba dos postes de trás
    lay.placa_mais = [(81.5, 26.0, 87.3, 34.0), (4.5, B_YMAX + 1.7, 27.5, yp + 3.0)]
    lay.placa_menos = [(-4.5, 40.0, -1.0, 62.0)]  # fios do encoder descendo pela aresta da PCB dele
    lay.estab = (2, 6)
    return lay


LAY_T = layout_t()


def bpos(grau, lay=None):
    """Centro (x, y) e quanto sobe acima da tampa; mesma origem de teclas.py (aresta esquerda da 1, frente)."""
    k = (lay or LAY_T).teclas[grau]
    return k.xc, k.yc, k.acima


def _contorno(rects, folga, h, z):
    """União de retângulos arredondados (x0, y0, x1, y1, r), crescidos `folga` por lado, de z a z + h."""
    s = None
    for x0, y0, x1, y1, r in rects:
        b = rbox(x1 - x0 + 2 * folga, y1 - y0 + 2 * folga, h, r + folga, x0 - folga, y0 - folga, z)
        s = b if s is None else s.fuse(b)
    return s.clean()


def _estab_x(k):
    """x (locais do bloco) dos dois braços do estabilizador de uma tecla larga."""
    return k.xc - k.w / 2 + B_ESTAB_BRACO, k.xc + k.w / 2 - B_ESTAB_BRACO


def bcapa(grau, zt, lay=None):
    """Capa em coordenadas locais (centro em XY, z = 0 no fundo da saia; imprime nessa posição). Saia de 1,2
    guiada no quadro; chapéu 0,5 mais largo por lado, com laterais em cone e borda de cima arredondada; duas
    linguetas com dente (frente e trás) prendem a capa sob o quadro. Nas teclas largas, dois furos cegos na
    parede da frente recebem as pontas do estabilizador."""
    lay = lay or LAY_T
    k = lay.teclas[grau]
    g = bgeo(zt)
    o, pa = B_SOBRA, tc.PAREDE
    ws, ds = k.w - 2 * o, B_D - 2 * o
    zh, ztop = g.z_h - g.z_saia, zt + k.acima - g.z_saia
    teto = g.zp + tc.SW_H - g.z_saia  # o forro encosta no êmbolo em repouso
    corpo = tc._rr(ws, ds, zh + 0.01, B_RAIO - o)
    chapeu = (cq.Workplane("XY").workplane(offset=zh).sketch().rect(k.w, B_D).vertices().fillet(B_RAIO).finalize()
              .extrude(ztop - zh, taper=B_CONICO).faces(">Z").edges().fillet(B_RAIO_TOPO).val())
    corpo = corpo.fuse(chapeu)
    corpo = corpo.cut(tc._rr(ws - 2 * pa, ds - 2 * pa, teto + 0.01, max(B_RAIO - o - pa, 0.3), -0.01))
    lt = B_LING - 0.4
    for s in (-1, 1):  # linguetas na parede da frente (−1) e na de trás (+1)
        y0 = ds / 2 - pa - 0.5 if s > 0 else -ds / 2 - 0.5
        for sx in (-1, 1):
            xf = sx * (B_LING / 2 + B_FENDA / 2)
            corpo = corpo.cut(box(B_FENDA, pa + 1.0, B_LING_H, xf - B_FENDA / 2, y0, -0.01))
        dente = (cq.Workplane("YZ").polyline([(-0.05 * s, 0.0), (s * B_DENTE, B_DENTE_H), (-0.05 * s, B_DENTE_H)]).close()
                 .extrude(lt).val().moved(cq.Location(cq.Vector(-lt / 2, s * ds / 2, 0))))
        corpo = corpo.fuse(dente)
    if grau in lay.estab:  # furo cego na parede da frente: prende a ponta do arame nos dois sentidos
        zf = g.zp + B_ESTAB_Z - g.z_saia
        for xa in _estab_x(k):
            corpo = corpo.cut(cyl(B_ESTAB_D + 0.2, 0.81, xa - k.xc, -ds / 2 + pa - 0.8, zf, axis=(0, 1, 0)))
    return corpo.clean()


def btecla(grau, zt, lay=None):
    lay = lay or LAY_T
    k = lay.teclas[grau]
    g = bgeo(zt)
    p = Part(f"tecla_{grau}", SB)
    p.add("capa", bcapa(grau, zt, lay).moved(cq.Location(cq.Vector(k.xc, k.yc, g.z_saia))), "plastic_white" if grau % 2 else "plastic_black")
    p.anchor("chave", (k.sx, k.yc, g.zp))
    return p


def bquadro(zt, lay=None):
    """Quadro-guia: placa sob a tampa com uma janela por tecla e um ressalto que sobe pelo poço até 0,1 abaixo
    do topo da tampa (septos de 1,2 entre janelas, escondidos sob os chapéus); postes até a placa perfurada.
    Impresso em PETG preto (ou grafite), de cabeça para baixo (topo do ressalto na mesa): pelo vão entre as
    capas e pela borda do poço só aparece o topo dele, escuro."""
    lay = lay or LAY_T
    g = bgeo(zt)
    c = tc.FOLGA_GUIA
    q = _contorno(lay.quadro, 0.0, g.iz - g.z_fb, g.z_fb).fuse(_contorno(lay.chapeus, B_VAO - B_ENCAIXE, g.z_w - g.iz, g.iz))
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        q = q.cut(tc._rr(k.w - 2 * B_SOBRA + 2 * c, B_D - 2 * B_SOBRA + 2 * c, g.z_w - g.z_fb + 2, B_RAIO - B_SOBRA + c,
                         g.z_fb - 1).moved(cq.Location(cq.Vector(k.xc, k.yc, 0))))
    p = Part("quadro_teclas", SB)
    for i, (x, y) in enumerate(lay.postes):
        q = q.fuse(cyl(tc.FIXA_D, g.iz - g.zp, x, y, g.zp))
        p.anchor(f"fixa_{i}", (x, y, g.iz))
    for x, y in lay.postes:
        q = q.cut(cyl(tc.FIXA_FURO, g.z_w - g.zp + 2, x, y, g.zp - 1))
    p.add("quadro", q.clean(), B_COR_QUADRO)
    return p


def bchaves(zt, lay=None):
    """As 7 SK3350 (no centro das capas, menos as das teclas largas da v2c), terminais até 1,5 abaixo da placa."""
    lay = lay or LAY_T
    g = bgeo(zt)
    p = Part("chaves_teclas", tc.SW)
    zb = g.zp - P_T
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        xc, yc = k.sx, k.yc
        p.add("corpo", box(tc.SW_L, tc.SW_L, tc.SW_CORPO_H, xc - tc.SW_L / 2, yc - tc.SW_L / 2, g.zp), "metal_dark")
        p.add("embolo", cyl(tc.SW_EMBOLO_D, tc.SW_H - tc.SW_CORPO_H, xc, yc, g.zp + tc.SW_CORPO_H), "plastic_black")
        for sx in (-1, 1):
            for sy in (-1, 1):
                p.add("terminal", box(0.7, 0.4, P_T + tc.PONTA + 1.0, xc + sx * tc.SW_PX / 2 - 0.35, yc + sy * tc.SW_PY / 2 - 0.2,
                                      zb - tc.PONTA), "metal")
        p.anchor(f"grau_{gr}", (xc, yc, g.zp + tc.SW_H))
    return p


def bplaca(zt, recorte, lay=None, zp=None):
    """Placa das teclas como em teclas.placa(), mais funda (até 2 atrás do bloco) e 1 mais baixa; os 10 kΩ nas
    faixas entre a chave e a saia das teclas da frente, os da borda da frente sob o quadro, o 33 Ω 3 W por
    baixo na aresta de trás e as porcas dos postes."""
    lay = lay or LAY_T
    zp = bgeo(zt).zp if zp is None else zp  # v2e-mx: placa mais baixa, fora da conta da tampa
    zb = zp - P_T
    p = Part("placa_teclas", SPERF)
    (xa, xb), ya, yb = getattr(lay, "placa_x", tc.PLACA_X), tc.PLACA_Y[0], getattr(lay, "ymax", B_YMAX) + 2.0
    pl = box(xb - xa, yb - ya, P_T, xa, ya, zb)
    for x0, y0, x1, y1 in lay.placa_mais:
        pl = pl.fuse(box(x1 - x0, y1 - y0, P_T, x0, y0, zb))
    rx, ry = recorte
    pl = pl.cut(box(xb - rx + 1, yb - ry + 1, P_T + 2, rx, ry, zb - 1))
    for x0, y0, x1, y1 in lay.placa_menos:
        pl = pl.cut(box(x1 - x0, y1 - y0, P_T + 2, x0, y0, zb - 1))
    p.add("placa", pl.clean(), "perfboard")

    def deitado(rotulo, xc, y, d, l, fio, furos, cor, em_cima=True):
        dx = furos * P_PITCH / 2
        zc = zp + d / 2 if em_cima else zb - d / 2
        p.add(rotulo, cyl(d, l, xc - l / 2, y, zc, axis=(1, 0, 0)), cor)
        p.add("terminal", cyl(fio, 2 * dx, xc - dx, y, zc, axis=(1, 0, 0)), "metal")
        z0, z1 = (zb - tc.PONTA, zc) if em_cima else (zc, zp + 1.0)
        for x in (xc - dx, xc + dx):
            p.add("terminal", cyl(fio, z1 - z0, x, y, z0), "metal")

    faixa = getattr(lay, "faixa", (tc.SW_L / 2 + B_D / 2 - B_SOBRA - tc.PAREDE) / 2)  # meio da faixa livre entre a chave e a saia
    n10 = getattr(lay, "r10k_n", 8)  # v2k: 7 no 2º bloco (o 8º é o do jack, só no 1º)
    for gr in (1, 3, 5, 7):
        k = lay.teclas[gr]
        ys = getattr(k, "sy", k.yc)
        fm, fp = faixa if isinstance(faixa, tuple) else (faixa, faixa)
        for yr_ in (ys + fp, ys - fm):
            if n10 > 0:
                deitado("r10k", k.sx, yr_, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
            n10 -= 1
    res = getattr(lay, "resistores", [(r_, x_, -3.2) for r_, x_ in (("r100k", 6.75), ("r100k", 28.0), ("r10", 39.65), ("r5k1", 51.3))])
    for rotulo, xc, yr in res:
        deitado(rotulo, xc, yr, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    r33 = getattr(lay, "r33", (37.5, yb - 2.0))
    if r33:
        deitado("r33_3w", r33[0], r33[1], R3_D, R3_L, R3_FIO, 8, "plastic_blue", em_cima=False)
    for x, y in (lay.postes if getattr(lay, "parafuso_de_baixo", False) else ()):
        p.add("cabeca_parafuso", cyl(M2_DK, M2_K, x, y, zb - M2_K), "metal")  # ISO 7045
    for x, y in (() if getattr(lay, "parafuso_de_baixo", False) else tuple(lay.postes) + tuple(getattr(lay, "espacadores", ()))):
        p.add("porca", cq.Workplane("XY").polygon(6, 4.6).extrude(1.6).val().moved(cq.Location(cq.Vector(x, y, zb - 1.6))), "metal")
    return p


def bestab(grau, zt, lay):
    """Estabilizador de arame de uma tecla larga: barra em X presa em 2 presilhas coladas na placa, à frente da
    chave, e dois braços curtos cujas pontas entram nas fendas da parede da frente da capa. A barra só gira
    junto: as duas pontas descem juntas e a capa não inclina em X."""
    g = bgeo(zt)
    k = lay.teclas[grau]
    xa, xb = _estab_x(k)
    z = g.zp + B_ESTAB_Z
    yf = k.yc - B_D / 2 + B_SOBRA + tc.PAREDE  # face de dentro da parede da frente
    yt = yf - 0.6  # ponta do arame dentro da fenda
    d = B_ESTAB_D
    p = Part(f"estab_{grau}", SB)
    p.add("arame", cyl(d, xb - xa, xa, B_ESTAB_Y, z, axis=(1, 0, 0)), "metal")
    for x in (xa, xb):
        p.add("arame", cyl(d, B_ESTAB_Y - yt, x, yt, z, axis=(0, 1, 0)), "metal")
    for x in (xa + 2.2, xb - 2.2):  # presilha de pressão: furo do arame com a boca aberta em cima (0,85 d)
        cl = box(2.4, 2.4, z + 1.2 - g.zp, x - 1.2, B_ESTAB_Y - 1.2, g.zp)
        cl = cl.cut(cyl(d + 0.1, 3.0, x - 1.5, B_ESTAB_Y, z, axis=(1, 0, 0))).cut(box(3.0, 0.85 * d, 2.0, x - 1.5, B_ESTAB_Y - 0.425 * d, z))
        p.add("presilha", cl, "plastic_black")
    return p


def bpoco(zt, lay=None):
    """Poço da tampa: o contorno do bloco crescido VAO por lado, passando a tampa inteira."""
    iz = zt - LID
    return _contorno((lay or LAY_T).chapeus, B_VAO, LID + gb.LIP_H + 2, iz - gb.LIP_H - 1)


def bloco(c, lay=None):
    """Troca os 7 acordes pelo bloco: mesma origem (aresta esquerda da tecla 1, frente das teclas), um poço só
    na tampa no lugar das 7 janelas."""
    lay = lay or LAY_T
    ix, iy, iz = c.inner
    zt = iz + LID
    t, d = peca(c, "tecla_1"), peca(c, "devkit")
    x0, y0 = t.x, t.y
    rj = (d.x + dk.RJ45_X0 - mt.GAP - x0, d.y + dk.RJ45_Y - dk.RJ45_W / 2 - mt.GAP - y0)  # como em montagem.base()
    tirar(c, "tecla_", "quadro_teclas", "chaves_teclas", "placa_teclas", "mux")
    for g in tc.GRAUS:
        c.pecas.append(P(f"tecla_{g}", (lambda g=g: btecla(g, zt, lay)), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("quadro_teclas", lambda: bquadro(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("chaves_teclas", lambda: bchaves(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("mux", lambda: tc.mux(zt - B_BAIXA, LID), x0, y0, 0, tampa=True, grupo="controles"))  # placa 1 mais baixa
    c.pecas.append(P("placa_teclas", lambda: bplaca(zt, rj, lay), x0, y0, 0, tampa=True, grupo="controles"))
    for g in lay.estab:
        c.pecas.append(P(f"estab_{g}", (lambda g=g: bestab(g, zt, lay)), x0, y0, 0, tampa=True, grupo="controles"))
    c.recortes_extra = [gb.Recorte("tampa", bpoco(zt, lay).moved(cq.Location(cq.Vector(x0, y0, 0))), "poco_teclas")]
    c.notas[:] = [n for n in c.notas if not n.startswith("Teclas:")]
    c.notas.append("Teclas em bloco: capas com 0,6 entre vizinhas num poço só da tampa; o quadro-guia sobe pelo poço e cada "
                   "capa prende nele por 2 linguetas; parafusos M2 da tampa até porcas sob a placa. Quadro em PETG preto "
                   "(ou grafite): o vão entre as capas e a borda do poço leem como uma linha escura.")
    c.bloco, c.bloco_xy, c.bloco_lay = zt, (x0, y0), lay
    return c


def v2a_bloco_teclas():
    c, _ = v2_coluna_alinhada()
    bloco(c)
    return c, ("Como a v2, com os acordes em bloco: capas encostadas (0,6 entre elas) num poço só da tampa, sem divisórias; "
               "as duas fileiras com 27,34 de fundo até perto da fileira funções + OLED; caixa igual à da v2.")


def v4a_bloco_teclas():
    c, _ = v4_coluna_alinhada_larga()
    bloco(c)
    return c, ("Como a v4 (caixa 6 mais larga), com os acordes em bloco como na v2a. O passo das teclas fica em 20,32: o "
               "seguinte na grade (22,86) faria o bloco 10 mais largo, e a v4 só tem 6.")


def ky040_fios_por_baixo():
    """KY-040 sem o header em ângulo reto: os 5 fios soldados nos furos do header, saindo por baixo da PCB."""
    p = ky040.build()
    p.items = [it for it in p.items if not it[0].startswith("hdr_")]
    p.keepouts.pop("hdr_dupont", None)
    p.keepout("fios_baixo", box(2.4, 5 * 2.54, cabos.SOLDA_FOLGA, 0.3, ky040.W / 2 - 6.35, -cabos.SOLDA_FOLGA))
    return p


def v2c_bloco_tras_largo():
    c, _ = v2_coluna_alinhada()
    peca(c, "ky040").build = ky040_fios_por_baixo  # os pinos do header cairiam sob a tecla 2
    bloco(c, layout_ret())
    c.notas.append("Encoder sem o header em ângulo reto: os 5 fios saem por baixo da PCB, junto da aresta (a placa das teclas "
                   "tem um recorte ali).")
    return c, ("Como a v2a, com a fileira de trás da largura do bloco (1,5 / 1 / 1,5 passo): o bloco vira um retângulo. As "
               "teclas largas 2 e 6 levam estabilizador de arame; os parafusos do quadro saem de baixo delas; o encoder "
               "perde o header em ângulo reto.")


def guia_bloco(zt, c=None):
    """Excursão lateral das capas na guia e regra da gaveta."""
    g = bgeo(zt)
    c = tc.FOLGA_GUIA if c is None else c
    th = 2 * c / g.L  # inclinação máxima na folga
    hb = g.z_h - g.z_w  # base do chapéu acima do topo da guia
    hr = hb + B_ACIMA_FRENTE - B_BASE - B_RAIO_TOPO  # alto da parte reta do chapéu da frente
    return types.SimpleNamespace(g=g, c=c, th=th, hb=hb, hr=hr, base=c + th * hb, reta=c + th * hr,
                                 giro=c * (B_D / 2) / (B_D / 2 - B_SOBRA) - c, emax=g.L / (2 * tc.MU),
                                 cmax=B_VAO / (2 * (1 + 2 * hb / g.L)))


F_DEDO = 3.0  # N: força de um toque firme (estimativa nossa, para a conta do estabilizador)


def estab_conta(zt, lay):
    """Inclinação da tecla larga com o estabilizador, apertada no meio da lateral de fora."""
    k = lay.teclas[2]
    xa, xb = _estab_x(k)
    vao = xb - xa
    e = k.sx - (k.xc - k.w / 2)  # chave até a aresta de fora
    P_ = F_DEDO * e / vao  # binário que o arame segura
    a = B_ESTAB_Y - (k.yc - B_D / 2 + B_SOBRA + tc.PAREDE - 0.6)  # braço
    d = B_ESTAB_D
    J, I = math.pi * d ** 4 / 32, math.pi * d ** 4 / 64
    tor = P_ * a * a * vao / (80000 * J)  # torção da barra (aço, G = 80 GPa)
    fle = 2 * P_ * a ** 3 / (3 * 200000 * I)  # flexão dos braços (E = 200 GPa)
    folga = 0.15  # presilhas e fendas (0,05 + 2 × 0,05)
    return types.SimpleNamespace(e=e, vao=vao, P=P_, a=a, tor=tor, fle=fle, folga=folga, incl=(tor + fle + folga) / vao)


def relatorio_bloco(zt, lay=None):
    lay = lay or LAY_T
    k = guia_bloco(zt)
    g, b = k.g, tc.guia(zt, LID)
    k25, kmax = guia_bloco(zt, 0.25), guia_bloco(zt, 0.30)
    ec = B_LARG / 2 + B_D / 2
    eps = lambda dd: 3 * tc.PAREDE * dd / (2 * B_LING_H ** 2)  # noqa: E731  deformação da lingueta
    f = lambda v: f"{v:.2f}".replace(".", ",")  # noqa: E731
    f1 = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
    xs = ", ".join(f(lay.teclas[gr].sx) for gr in (1, 3, 5, 7))
    xt = ", ".join(f(lay.teclas[gr].sx) for gr in (2, 4, 6))
    sobra_reta = B_VAO - 2 * k.reta
    larg = " × ".join(f(lay.teclas[gr].w) for gr in (2, 4, 6))
    linhas = [
        "## Teclas em bloco: vão, guia e regra da gaveta", "",
        f"- **Capas:** {f(B_LARG)} × {f(B_D)} (na fileira de trás: {larg} de largura), passo 20,32 (base: 18,3 × 24 na "
        f"frente e 18,3 × 15 atrás); topo {f1(B_ACIMA_FRENTE)} (frente) e {f1(B_ACIMA_TRAS)} (trás) acima da tampa; borda de "
        f"cima com raio {f1(B_RAIO_TOPO)}; laterais do chapéu em cone de {B_CONICO:g}°; cantos com raio {f1(B_RAIO)}.",
        f"- **Vão:** {f1(B_VAO)} entre capas vizinhas (0,3 por lado), nas duas direções, e o mesmo entre o bloco e a borda do "
        "poço. Pelo vão aparece o topo do quadro, 0,1 abaixo da tampa e impresso em PETG preto: o contorno de cada tecla e "
        "do bloco lê como uma linha escura, sem faixa da cor da tampa.",
        f"- **Guia:** saia de {f1(tc.PAREDE)} numa janela do quadro com folga {f(k.c)} por lado. Sem divisórias, a tampa "
        f"não guia mais; o quadro sobe pelo poço (ressalto) até {f1(g.z_w)}, 0,1 abaixo do topo da tampa, e a placa "
        f"desce {f1(B_BAIXA)}: altura guiada L = {f(g.L)} (base: {f(b['L'])}, com a janela da tampa). Os septos de "
        f"{f1(B_SEPTO)} entre janelas ficam sob os chapéus (o chapéu passa {f1(B_SOBRA)} da saia).",
        f"- **Inclinação máxima na folga:** θ = 2c/L = {k.th:.3f}".replace(".", ",") + f" rad ({f1(math.degrees(k.th))}°).",
        f"- **Excursão lateral na base do chapéu** ({f1(k.hb)} acima do topo da guia): c + θ·{f1(k.hb)} = {f(k.base)} por capa; "
        f"duas vizinhas inclinadas uma para a outra (dedo no vão): {f(2 * k.base)} < {f1(B_VAO)}, sobram {f(B_VAO - 2 * k.base)}. "
        f"O giro em Z soma {f(k.giro)} no canto. Vale também entre as fileiras (mesma guia).",
        f"- **Por que o cone:** com laterais retas o ponto mais largo seria o alto da parte reta do chapéu da frente "
        f"({f1(k.hr)} acima da guia): {f(k.reta)} por capa, {f(2 * k.reta)} juntas, "
        + (f"só {f(sobra_reta)} de sobra. " if sobra_reta >= 0 else f"{f(-sobra_reta)} além do vão: as capas se tocariam. ")
        + f"Com {B_CONICO:g}° (> {f1(math.degrees(k.th))}°) a lateral recua mais do que a inclinação avança.",
        f"- **Vão mínimo que a guia pede:** 2c(1 + 2·{f1(k.hb)}/L) = {f(2 * k.base)} com c = {f(k.c)}. O {f1(B_VAO)} aguenta folga "
        f"real até {f(k.cmax)} por lado (inclinação {f1(math.degrees(2 * k.cmax / g.L))}°, ainda abaixo do cone). Com 0,25: "
        f"{f(2 * k25.base)} (sobram {f(B_VAO - 2 * k25.base)}); com 0,30: {f(2 * kmax.base)}, as capas se tocam. "
        "Medir a folga no teste impresso antes das 7.",
        f"- **Regra da gaveta** (μ = {f1(tc.MU)}, estimado): e_max = L/(2μ) = {f1(k.emax)} (base {f1(b['e_max'])}). Meio da "
        f"borda da frente ou de trás: {f1(B_D / 2)} (passa; base {f1(b['alta_ponta'])}); meio da lateral: {f1(B_LARG / 2)}; "
        f"canto: {f1(ec)} (base {f1(b['alta_canto'])}), na mesma razão da base ({f(ec / k.emax)} × "
        f"{f(b['alta_canto'] / b['e_max'])}). No canto a capa inclina na folga, o dente de trás apoia sob o quadro e "
        "ela empurra o êmbolo como alavanca, como na base: confirmar no teste impresso.",
        f"- **Retenção:** o chapéu é mais largo que a janela, então a capa não passa por baixo como a da base. Cada uma "
        f"tem 2 linguetas de {f1(B_LING)} (frente e trás, fendas de {f1(B_LING_H)}) com dente de {f1(B_DENTE)} e rampa: "
        f"entra por cima com o quadro já preso, prende {f1(B_DENTE - k.c)} sob o quadro e fica {f1(tc.FOLGA_ABA)} abaixo "
        f"dele em repouso. Para entrar a lingueta flexiona {f1(B_DENTE - k.c)}–{f1(B_DENTE)}: {100 * eps(B_DENTE - k.c):.0f}–"
        f"{100 * eps(B_DENTE):.0f} % de deformação (PETG). As linguetas de trás da fileira da frente e as da frente da de "
        "trás ficam desencontradas (10,16), então não se cruzam sob o septo.",
        f"- **Altura:** base do chapéu {f1(B_BASE)} acima da tampa; no fundo do curso ({f(B_CURSO)}) fica "
        f"{f(B_FOLGA_CURSO)} acima do quadro. Saia {f(tc.FOLGA_PLACA)} acima da placa com 0,25 de curso.",
        f"- **Chaves:** x {xs} (frente) e {xt} (trás); y {f(lay.teclas[1].yc)} e {f(lay.teclas[2].yc)}. Entre as "
        "fileiras 27,94 (11 furos) e 10,16 (4 furos): todas nos furos da placa. (Na base as fileiras ficam a 22,0, 8,66 "
        "furos: fora da grade.)",
        f"- **Folgas da placa {f1(B_BAIXA)} mais baixa:** saia da 6 a {f(g.z_saia - 17.85)} da RJ45 em repouso e "
        f"{f(g.z_saia - B_CURSO - 17.85)} no fundo; pontas dos terminais a {f(g.zp - P_T - tc.PONTA - 13.0)} da exclusão da "
        "LiPo inchada (13).",
        "- **Funções não apertadas.** Cada uma é guiada pela própria janela da tampa (tecla impressa com aba sob a tampa); "
        "num poço só elas perderiam a guia e pediriam um segundo quadro sobre 3 módulos separados, para ganhar 2,35 de "
        "largura por tecla (15,35 em vez de 13 no passo atual de 15,95). São botões de função de cores diferentes, "
        "alinhados com o OLED: ficam como estão.", "",
    ]
    if lay.estab:
        s = estab_conta(zt, lay)
        k2 = lay.teclas[2]
        canto = s.e + B_D / 2
        linhas += [
            "## Teclas largas (2 e 6) e estabilizador", "",
            f"- **Tamanho:** {f(k2.w)} × {f(B_D)} (1,5 passo − vão); a 4 fica com {f(lay.teclas[4].w)}. As chaves da 2 e da 6 "
            f"ficam onde já estavam (x {f(k2.sx)} e {f(lay.teclas[6].sx)}), {f(abs(k2.sx - k2.xc))} para dentro do centro da capa.",
            f"- **Sem estabilizador trava:** da chave à lateral de fora são {f1(s.e)} (> e_max {f1(k.emax)}); no canto de fora, "
            f"{f1(canto)} ({f(canto / k.emax)} × e_max; nas teclas normais 1,69 ×). A lateral só passaria com μ ≤ "
            f"{f(g.L / (2 * s.e))}.",
            f"- **Correção: estabilizador de arame** de aço Ø{f1(B_ESTAB_D)} em U, por dentro da capa: barra em X a "
            f"{f1(B_ESTAB_Z)} acima da placa, presa em 2 presilhas de pressão impressas coladas na placa à frente da chave, e "
            f"braços de {f(s.a)} cujas pontas entram em furos cegos da parede da frente da capa. Montagem: o arame engata "
            "na capa, a capa desce pela janela e a barra entra nas presilhas por cima. "
            f"As duas pontas descem juntas, então a capa não inclina em X e a regra da gaveta fica só em Y "
            f"({f1(B_D / 2)} < {f1(k.emax)}, também no canto).",
            f"- **Conta do arame** (toque de {f1(F_DEDO)} N no meio da lateral de fora, estimativa): binário de {f(s.P)} N nas "
            f"pontas ({f1(s.vao)} entre elas); torção da barra {f(s.tor)} + flexão dos braços {f(s.fle)} + folgas "
            f"{f(s.folga)} = {f(s.tor + s.fle + s.folga)} de diferença entre as pontas: inclinação de "
            f"{f1(math.degrees(s.incl))}°, abaixo dos {f1(math.degrees(k.th))}° que travam a saia no quadro.",
            "- **Por que não as outras saídas:** chave no centro da capa cabe na 2 (x 14,94 está na grade) mas não na 6, "
            "cujo centro cai sobre a RJ45 (o corpo da chave iria até x 104,2 contra a RJ45 a partir de 100,8, e a placa é "
            "cortada ali); uma segunda chave em paralelo pede 12,7 entre centros na grade, e a capa só tem 12,3 de espaço "
            "útil, além de a da 6 cair de novo sobre a RJ45; pino ou poste guia não segura a inclinação em X (o pino "
            "inclina junto no tubo, como a saia).",
            "- **Parafusos do quadro:** os 2 de lado da v2a (x 4 e 76, y 32) cairiam sob a 2 e a 6. Foram para trás do "
            "bloco (x 8 e 24, y 58,6: à esquerda do 33 Ω e do OLED) e para a direita do bloco (x 84,5, y 30, sobre a "
            "LiPo e antes da RJ45); os 2 da frente ficam. São 5 parafusos M2 em 3 lados do bloco; o quadro também se "
            "encaixa no poço (0,15 por lado), então fica firme. A placa ganha abas sob os postes novos.",
            "- **Sob os cantos novos:** o canto de trás à esquerda cobre os pinos em ângulo reto e a fiação do header do "
            "encoder (x 30,5–40,5, y 51,7–64,4, z 19,3–22,5): o header sai e os 5 fios são soldados por baixo da PCB, "
            "descendo pela aresta (a placa das teclas tem um recorte de 2,5 ali). Joystick (até x 28,5 e y 46,5), torres "
            "(cantos da caixa), fileira de funções (y ≥ 75,2) e OLED (x ≥ 78,3, y ≥ 66,1) ficam fora; a aba de trás do "
            "quadro (y até 69,6) passa por cima do 33 Ω (sob a placa) e à esquerda do header do OLED; a checagem passa.",
            "- **Profundidades:** ficam 27,34 nas duas fileiras. A da frente não pode passar de 27,8 (regra da gaveta) e as "
            "fileiras ficam a 11 furos; uma fileira de trás mais rasa, como no original, só devolveria tampa entre o bloco e "
            "a fileira de funções.", "",
        ]
    for spec in (SB,):
        linhas += [f"### {spec.title}", "", "Fontes: " + "; ".join(f"[{kk}] {v}" for kk, v in spec.sources.items()), "",
                   "| Parâmetro | Valor | Fonte | Como | Estado |", "| --- | --- | --- | --- | --- |"]
        linhas += [f"| `{spec.key}.{r.name}` | {r.value:g} {r.unit} | {r.src} | {r.how} | {'ok' if r.ok else '**não verificado**'} |"
                   for r in spec.dims()]
        linhas.append("")
    return "\n".join(linhas) + "\n"


def exportar_bloco(zt, d, lay=None):
    """STLs das capas (em pé, z = 0 no fundo da saia), do quadro (de cabeça para baixo) e das presilhas."""
    lay = lay or LAY_T
    capas = [("capa_frente_1-3-5-7", 1)]
    capas += [("capa_tras_4", 4), ("capa_tras_larga_2-6", 2)] if lay.estab else [("capa_tras_2-4-6", 2)]
    for nome, grau in capas:
        cq.exporters.export(bcapa(grau, zt, lay), str(d / f"{nome}.stl"), tolerance=0.02, angularTolerance=0.1)
    q = bquadro(zt, lay).items[0][1].rotate((0, 0, 0), (1, 0, 0), 180)
    cq.exporters.export(q.translate((0, 0, -q.BoundingBox().zmin)), str(d / "quadro_teclas.stl"), tolerance=0.02, angularTolerance=0.1)
    if lay.estab:
        pr = next(s for lb, s, _ in bestab(lay.estab[0], zt, lay).items if lb == "presilha")
        cq.exporters.export(pr.translate((0, 0, -pr.BoundingBox().zmin)), str(d / "presilha_estab_x4.stl"), tolerance=0.02, angularTolerance=0.1)


# ------------------------------------------------------------------ chaves mecânicas MX (v2e-mx)
SMX = Spec(
    "chave_mx",
    "Chave mecânica MX (Gateron Red; Cherry MX Red como referência) presa no quadro-guia, que vira a placa (plate)",
    {
        "cherry": "Cherry, página 'MX Series Key Switch' de 22/01/2007 (cherrycorp.com/english/switches/key/mx.htm; cópia em "
                  "media.onlinecomponents.com/productfiles/mf-che/cherry%20mx%20series%20key%20switch.pdf): alturas, placa, "
                  "layout da PCB, recorte do nivelador",
        "mx2a": "Cherry MX2A-L1NA (MX2A Red), datasheet em pim.cherry-world.net/datasheet/23121: curso 4, pré-curso 2, 45 cN, "
                "altura 18,5, 15,63 de lado (sem desenho)",
        "gateron": "Gateron G PRO 3.0 Black, KS-9A10B060NW-Y51, desenho de 30/04/2023 (gateron.com/pages/product-specification). "
                   "A G PRO 3.0 Red não tem desenho publicado: mesma série e carcaça, outra mola (45 gf)",
        "projeto": "parâmetro de projeto (escolha nossa)",
        "comunidade": "convenção das capas MX comerciais, sem desenho oficial",
    },
    note="Alturas e encaixes só dos desenhos da Cherry e da Gateron; nada medido em foto do HiChord.",
)
MX_HASTE = SMX.d("HASTE", 10.2, "cherry", "topo da haste acima da face de cima da placa: 0,60 pol da PCB menos 0,197 pol da PCB à placa (a Gateron não cota; na escala do desenho dá o mesmo)")
MX_TOPO = SMX.d("CARCACA_TOPO", 6.6, "gateron", "11,60 (topo da carcaça acima da base) − 5,00; Cherry: 0,46 − 0,197 pol")
MX_BAIXO = SMX.d("PLACA_A_PCB", 5.0, "gateron", "5,00 da face de cima da placa à base da carcaça, que assenta na PCB; Cherry: 0,197 +0,012 pol")
MX_PINO = SMX.d("TERMINAIS", 3.3, "cherry", "0,13 pol abaixo da base; cortados a 1,5 abaixo da placa perfurada, como o resto do projeto")
MX_POSTE = SMX.d("POSTE", 2.7, "gateron", "pino central 2,70 abaixo da base")
MX_POSTE_D = SMX.d("POSTE_D", 3.85, "gateron", "pino central Ø3,85; furo Ø4,00 ± 0,10")
MX_RECORTE = SMX.d("RECORTE", 14.0, "gateron", "recorte da placa 14,00 +0,05/−0,02; Cherry: 0,551 ± 0,002 pol, raio 0,3 máx.")
MX_PLACA_T = SMX.d("PLACA_T", 1.5, "gateron", "placa de 1,50 +0,01/−0,05; Cherry: 0,06 ± 0,004 pol")
MX_CURSO = SMX.d("CURSO", 4.0, "gateron", "curso total 4,0; Cherry 0,16 −0,015 pol; MX2A: 4")
MX_PRE = SMX.d("PRE_CURSO", 2.0, "gateron", "2,0 ± 0,6; Cherry 0,08 ± 0,024 pol; MX2A: 2")
MX_CARC_X = SMX.d("CARCACA_X", 15.9, "gateron", "carcaça de cima 15,90 × 15,70 na base; MX2A: 15,63")
MX_CARC_Y = SMX.d("CARCACA_Y", 15.7, "gateron", "idem")
MX_CORPO = SMX.d("CORPO", 14.0, "gateron", "carcaça de baixo 14,00 ± 0,05 (passa no recorte)")
MX_ABAS = SMX.d("TRAVAS", 14.9, "gateron", "travas sob a placa: 14,90")
MX_CRUZ = SMX.d("CRUZ", 4.0, "gateron", "cruz 4,00 +0,05/−0,1 nos dois sentidos")
MX_CRUZ_X = SMX.d("CRUZ_BARRA_Y", 1.3, "gateron", "barra no sentido Y: 1,30 ± 0,04 de largura")
MX_CRUZ_Y = SMX.d("CRUZ_BARRA_X", 1.1, "gateron", "barra no sentido X: 1,10 ± 0,04 de espessura")
MX_TOPO_W = SMX.d("CARCACA_TOPO_W", 11.0, "projeto", "largura do topo da carcaça, só para a vista (o desenho não cota)", ok=False)
MX_ABERTURA = SMX.d("ABERTURA", 6.0, "comunidade", "abertura no topo da carcaça por onde a haste da capa desce no fim do curso (não cotada)", ok=False)
MX_BOSS_D = SMX.d("HASTE_CAPA_D", 5.5, "comunidade", "haste da capa Ø5,5 em volta da cruz", ok=False)
MX_ENC_PROF = SMX.d("ENCAIXE_PROF", 3.4, "projeto", "encaixe de 3,4: a haste da capa fica 0,2 acima da carcaça em repouso (a cruz sobe 3,6)")
MX_ENC_FOLGA = SMX.d("ENCAIXE_FOLGA", 0.1, "projeto", "encaixe 0,10 maior que a cruz em cada medida (4,10 × 1,20 e 1,40 × 4,10); ajustar com uma capa de teste", ok=False)
MX_TETO_FRENTE = SMX.d("TETO_FRENTE", 2.5, "projeto", "teto das capas da frente sobre a haste: 1 a mais que as de trás, mesmo degrau de 1 entre as fileiras")
MX_TETO_TRAS = SMX.d("TETO_TRAS", 1.5, "projeto", "teto das capas de trás")
MX_FOLGA_FUNDO = SMX.d("FOLGA_FUNDO", 0.3, "projeto", "parede da capa 0,3 acima da placa com a tecla no fundo")
MX_PLACA = SMX.d("PLACA_PERF", 16.3, "projeto", "face de cima da placa perfurada (era 17,0): pontas dos terminais 0,2 e porcas 0,1 acima da reserva de inchaço da LiPo (13,0)")
MX_T = ((-3.81, 2.54), (2.54, 5.08))  # terminais (Gateron e Cherry, grade de 1,27); pinos plásticos ±5,08 cortados (3 pinos)
MX_FIXA = 5.08


def mxgeo(zt, lay=None):
    zp = getattr(lay, "mx_zp", MX_PLACA)
    pl = zp + MX_BAIXO
    return types.SimpleNamespace(zt=zt, iz=zt - LID, zp=zp, P=pl, topo=pl + MX_TOPO, haste=pl + MX_HASTE,
                                 zc=pl + MX_CURSO + getattr(lay, "mx_folga_fundo", MX_FOLGA_FUNDO))


def _mx_teto(grau):
    return MX_TETO_FRENTE if grau % 2 else MX_TETO_TRAS


def _mx_rot(lay, grau):
    """Giro da chave em graus. v2e: fileira da frente com os terminais para trás (+y); a de trás girada 180°
    (terminais para a frente, longe do conector PoE da DEV-KIT). Outros layouts dizem o giro em cada tecla."""
    return getattr(lay.teclas[grau], "rot", 0 if grau % 2 else 180)


def _rxy(rot, x, y):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[rot]


def _rwh(rot, w, h):
    return (h, w) if rot in (90, 270) else (w, h)


def _mx_dp(k):
    return getattr(k, "dp", B_D)


def _mx_cruz(rot, f=0.0):
    """As 2 barras da cruz (largura em X, em Y), crescidas f, no giro da chave."""
    return [_rwh(rot, a + f, b + f) for a, b in ((MX_CRUZ, MX_CRUZ_Y), (MX_CRUZ_X, MX_CRUZ))]


def mxcapa(grau, zt, lay):
    """Capa da MX em coordenadas locais (centro em XY, z = 0 na base da parede em repouso): mesmo chapéu do bloco
    (raio 1,5, cone de 4°, borda de 0,6), oca com parede de 1,2, haste Ø5,5 com encaixe em cruz sob o teto."""
    k = lay.teclas[grau]
    g = mxgeo(zt, lay)
    dp = _mx_dp(k)
    h = g.haste + _mx_teto(grau) - g.zc
    hi = g.haste - g.zc  # face de baixo do teto = topo da cruz
    pa = tc.PAREDE
    ext = (cq.Workplane("XY").sketch().rect(k.w, dp).vertices().fillet(B_RAIO).finalize()
           .extrude(h, taper=B_CONICO).faces(">Z").edges().fillet(B_RAIO_TOPO).val())
    oco = (cq.Workplane("XY").workplane(offset=-0.01).sketch().rect(k.w - 2 * pa, dp - 2 * pa).vertices()
           .fillet(B_RAIO - pa).finalize().extrude(hi + 0.01, taper=B_CONICO).val())
    sx = k.sx - k.xc
    zb = hi - MX_ENC_PROF
    corpo = ext.cut(oco).fuse(cyl(MX_BOSS_D, MX_ENC_PROF + 0.5, sx, getattr(k, "sy", k.yc) - k.yc, zb))
    sy = getattr(k, "sy", k.yc) - k.yc
    for lx, ly in _mx_cruz(_mx_rot(lay, grau), MX_ENC_FOLGA):
        corpo = corpo.cut(box(lx, ly, MX_ENC_PROF + 0.01, sx - lx / 2, sy - ly / 2, zb - 0.01))
    return corpo.clean()


def mxtecla(grau, zt, lay):
    k = lay.teclas[grau]
    g = mxgeo(zt, lay)
    p = Part(f"tecla_{grau}", SMX)
    p.add("capa", mxcapa(grau, zt, lay).moved(cq.Location(cq.Vector(k.xc, k.yc, g.zc))), "plastic_white" if grau % 2 else "plastic_black")
    p.anchor("chave", (k.sx, getattr(k, "sy", k.yc), g.haste))
    return p


def mxchaves(zt, lay):
    """As 7 MX: carcaça de baixo pelo recorte da placa até a placa perfurada, travas sob a placa, carcaça de cima,
    cruz, pino central e os 2 terminais (cortados a 1,5 abaixo da placa perfurada)."""
    g = mxgeo(zt, lay)
    p = Part("chaves_teclas", SMX)
    zb = g.zp - P_T - tc.PONTA
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        x, y, rot = k.sx, getattr(k, "sy", k.yc), _mx_rot(lay, gr)
        p.add("corpo", box(MX_CORPO, MX_CORPO, MX_BAIXO, x - MX_CORPO / 2, y - MX_CORPO / 2, g.zp), "plastic_white")
        tw, th = _rwh(rot, MX_ABAS, 5.0)
        p.add("travas", box(tw, th, 1.2, x - tw / 2, y - th / 2, g.P - MX_PLACA_T - 1.2), "plastic_white")
        cw, ch = _rwh(rot, MX_CARC_X, MX_CARC_Y)
        carc = (cq.Workplane("XY").workplane(offset=g.P).rect(cw, ch).workplane(offset=MX_TOPO)
                .rect(MX_TOPO_W, MX_TOPO_W).loft().val().moved(cq.Location(cq.Vector(x, y, 0))))
        p.add("carcaca", carc.cut(cyl(MX_ABERTURA, 4.6, x, y, g.topo - 4.5)), "cap_grey")
        for lx, ly in _mx_cruz(rot):
            p.add("haste", box(lx, ly, g.haste - g.topo + 4.0, x - lx / 2, y - ly / 2, g.topo - 4.0), "plastic_red")
        p.add("poste", cyl(MX_POSTE_D, MX_POSTE, x, y, g.zp - MX_POSTE), "plastic_white")
        for dx, dy in MX_T:
            dx, dy = _rxy(rot, dx, dy)
            p.add("terminal", cyl(1.0, g.zp - zb, x + dx, y + dy, zb), "metal")
        p.anchor(f"grau_{gr}", (x, y, g.haste))
    return p


def mxquadro(zt, lay):
    """O quadro-guia vira a placa das chaves: 1,5 de PETG preto com um recorte de 14,0 por chave; postes até a tampa
    (impressos de pé, placa na mesa) e espaçadores de 3,5 até a placa perfurada."""
    g = mxgeo(zt, lay)
    zq = g.P - MX_PLACA_T
    q = _contorno(lay.quadro, 0.0, MX_PLACA_T, zq)
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        q = q.cut(box(MX_RECORTE, MX_RECORTE, MX_PLACA_T + 2, k.sx - MX_RECORTE / 2, getattr(k, "sy", k.yc) - MX_RECORTE / 2, zq - 1))
    p = Part("quadro_teclas", SMX)
    for i, (x, y) in enumerate(lay.postes):
        if getattr(lay, "postes_na_tampa", False):  # v2i: a torre é da tampa; aqui só o furo
            p.anchor(f"parafuso_baixo_{i}", (x, y, g.zp - P_T))
            continue
        q = q.fuse(cyl(tc.FIXA_D, g.iz - zq, x, y, zq))
        p.anchor(f"fixa_{i}", (x, y, g.iz))
    for x, y in lay.postes:
        q = q.cut(cyl(tc.FIXA_FURO, g.iz - zq + 2, x, y, zq - 1))
    p.add("quadro", q.clean(), B_COR_QUADRO)
    esp = tuple(getattr(lay, "espacadores", ()))  # só entre as placas: parafuso M2 × 8 da placa das chaves à porca
    for x, y in tuple(lay.postes) + esp:
        p.add("espacador", cyl(tc.FIXA_D, zq - g.zp, x, y, g.zp).cut(cyl(tc.FIXA_FURO, zq - g.zp + 2, x, y, g.zp - 1)), "plastic_white")
    for x, y in esp:
        p.add("parafuso", cyl(3.8, 1.3, x, y, g.P), "metal")
    return p


def bloco_mx(c, lay=None):
    """Como bloco(), com as MX: o quadro-guia é a placa, as chaves soldam na placa perfurada 5,0 abaixo (Cherry)."""
    lay = lay or layout_t()
    ix, iy, iz = c.inner
    zt = iz + LID
    t, d = peca(c, "tecla_1"), peca(c, "devkit")
    x0, y0 = t.x, t.y
    fr = getattr(lay, "rj_folga", mt.GAP)  # v2l: 2,0
    rj = (d.x + dk.RJ45_X0 - fr - x0, d.y + dk.RJ45_Y - dk.RJ45_W / 2 - fr - y0)  # como em montagem.base()
    if getattr(lay, "sem_recorte", False):  # a DEV-KIT não fica embaixo: recorte fora da placa
        rj = (tc.PLACA_X[1] + 0.5, B_YMAX + 2.5)
    tirar(c, "tecla_", "quadro_teclas", "chaves_teclas", "placa_teclas", "mux")
    for g in tc.GRAUS:
        c.pecas.append(P(f"tecla_{g}", (lambda g=g: mxtecla(g, zt, lay)), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("quadro_teclas", lambda: mxquadro(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("chaves_teclas", lambda: mxchaves(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    zp = mxgeo(zt, lay).zp
    if not getattr(lay, "mux_chao", False):
        c.pecas.append(P("mux", lambda: tc.mux(zp + tc.PLACA_TOPO, LID), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("placa_teclas", lambda: bplaca(zt, rj, lay, zp), x0, y0, 0, tampa=True, grupo="controles"))
    c.recortes_extra = [gb.Recorte("tampa", bpoco(zt, lay).moved(cq.Location(cq.Vector(x0, y0, 0))), "poco_teclas")]
    c.notas[:] = [n for n in c.notas if not n.startswith("Teclas:")]
    c.notas.append("Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; "
                   "o quadro-guia (PETG preto) é a placa das chaves; as chaves soldam na placa perfurada 5,0 abaixo; "
                   "parafusos M2 da tampa até porcas sob a placa perfurada.")
    c.bloco, c.bloco_xy, c.bloco_lay, c.mx = zt, (x0, y0), lay, True
    return c


def v2e_mx():
    c, _ = v2_coluna_alinhada()
    bloco_mx(c)
    return c, ("Como a v2a (fileira de trás com 3 teclas a meio passo), com chaves mecânicas MX (Gateron Red): o quadro-guia "
               "vira a placa, as chaves soldam na placa perfurada, as capas impressas encaixam na cruz. Caixa igual à da v2; "
               "as teclas sobem mais acima da tampa (4 de curso).")


def _itens(pecas, nome):
    return next(p for _, p in pecas if p.name == nome)


def _sobre(a, b):
    return a.xmin < b.xmax and b.xmin < a.xmax and a.ymin < b.ymax and b.ymin < a.ymax


def folga_sobre(pecas, alvo, nomes, dz=0.0, pular=()):
    """Menor (zmin do item − zmax do alvo) entre os itens das peças `nomes` que ficam sobre o alvo (em XY)."""
    m = (math.inf, "")
    for _, p in pecas:
        if p.name not in nomes and not any(p.name.startswith(n) for n in nomes if n.endswith("_")):
            continue
        for lb, s, _c in p.items:
            if lb in pular:
                continue
            bb = s.BoundingBox()
            if _sobre(bb, alvo) and bb.zmax > alvo.zmax - 1e-6:
                d = bb.zmin + (dz if p.name.startswith("tecla_") else 0.0) - alvo.zmax
                m = min(m, (d, f"{p.name}.{lb}"))
    return m


def folgas_mx(cfg, pecas):
    f = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
    dev = _itens(pecas, "devkit")
    rj = next(s for lb, s, _ in dev.items if lb == "rj45").BoundingBox()
    lipo = _itens(pecas, "lipo")
    inch, cel = lipo.keepouts["inchaco"].BoundingBox(), next(s for lb, s, _ in lipo.items if lb == "celula").BoundingBox()
    baixo = ("chaves_teclas", "placa_teclas", "mux", "quadro_teclas")
    li = folga_sobre(pecas, inch, baixo)
    rjv = folga_sobre(pecas, rj, baixo + ("tecla_",), pular=("placa",))  # a placa perfurada tem o recorte da RJ45
    rjf = folga_sobre(pecas, rj, ("tecla_",), -MX_CURSO)
    ch = _itens(pecas, "chaves_teclas")
    x6 = max(bb.xmax for bb in (s.BoundingBox() for lb, s, _ in ch.items if lb == "corpo")
             if bb.ymin < rj.ymax and rj.ymin < bb.ymax)  # carcaça da tecla 6, na faixa em Y da RJ45
    p4 = (math.inf, "")
    for lb, s, _ in dev.items:
        bb = s.BoundingBox()
        if lb == "rj45":
            continue
        p4 = min(p4, folga_sobre(pecas, bb, ("chaves_teclas",)) + (lb,))
    p4b = min((folga_sobre(pecas, s.BoundingBox(), ("placa_teclas", "mux"), pular=("placa",)) + (lb,) for lb, s, _ in dev.items if lb != "rj45"))
    lado = (f"a carcaça de baixo da tecla 6 termina em x {f(x6)}, {f(rj.xmin - x6)} antes dele" if x6 < rj.xmin
            else f"a carcaça de baixo da tecla 6 passa por cima dele (até x {f(x6)})")
    return [
        f"- **LiPo:** o mais baixo sobre ela é `{li[1]}`, {f(li[0])} acima da reserva de inchaço (z {f(inch.zmax)}), "
        f"{f(li[0] + inch.zmax - cel.zmax)} acima da célula.",
        f"- **RJ45 (z até {f(rj.zmax)}):** {lado}; "
        f"por cima, o mais baixo é `{rjv[1]}`, {f(rjv[0])} acima (a placa perfurada tem o recorte da RJ45, {f(mt.GAP)} "
        f"afastado dela); com a tecla 6 no fundo, a capa fica {f(rjf[0])} acima.",
        f"- **DEV-KIT (P4) sob a fileira de trás:** o mais baixo das chaves (`{p4[1]}`) fica {f(p4[0])} acima de `{p4[2]}`; "
        f"o que pende da placa perfurada (porcas, 33 Ω, multiplexador) fica {f(p4b[0])} acima de `{p4b[2]}` (`{p4b[1]}`).",
    ]


def relatorio_mx(cfg, pecas):
    zt = cfg.bloco
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = lambda v: f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")  # noqa: E731
    tf, tt = g.haste + MX_TETO_FRENTE, g.haste + MX_TETO_TRAS
    h = tf - g.zc
    cone = math.tan(math.radians(B_CONICO)) * h
    piv = g.P + 3.0  # ponto de giro da haste: dentro da carcaça (estimativa para a conta, não cotado)
    th = math.degrees(math.atan((B_VAO / 2 + cone) / (tf - piv)))
    e_fr = math.hypot(B_LARG / 2, B_D / 2)
    linhas = [
        "## Teclas MX (Gateron Red)", "",
        f"- **Caixa:** igual à da v2, externo {f(cfg.inner[0] + 2 * mt.WALL)} × {f(cfg.inner[1] + 2 * mt.WALL)} × "
        f"{f(zt + mt.FLOOR)} (altura); com as teclas, {f(tf + mt.FLOOR)} do fundo externo ao topo das da frente (o joystick "
        f"continua sendo o ponto mais alto). Topo da tampa em {f(zt)}. O que muda são as alturas sob a tampa: placa perfurada "
        f"em {f(g.zp)} (era 17,0), placa das chaves (quadro) em {f(g.P)}, topo da haste em {f(g.haste)}.",
        f"- **Topo das teclas:** frente {f(tf)} ({f(tf - zt)} acima da tampa), trás {f(tt)} ({f(tt - zt)} acima). No fundo "
        f"(−{f(MX_CURSO)}): frente {f(tf - MX_CURSO)} ({f(tf - MX_CURSO - zt)} acima), trás {f(tt - MX_CURSO)} "
        f"({f(tt - MX_CURSO - zt)} acima): o dedo não chega na borda do poço.",
        "- **Fixação:** o quadro-guia vira a placa das chaves (recorte 14,0, placa 1,5, as duas medidas da Cherry e da "
        "Gateron) e os terminais soldam na placa perfurada, 5,0 abaixo da face de cima da placa (Cherry 0,197 pol). "
        "As 2 placas mais os 4 postes formam um sanduíche: os pull-ups já estão na placa perfurada e não há fio por chave.",
        "- **Grade de 2,54 (centro da chave num furo):** pino central (0; 0) na grade, furar Ø4,0; terminal (2,54; 5,08) na "
        "grade, alargar para Ø1,5; terminal (−3,81; 2,54) a meio passo em X (1,27 fora): furo de Ø1,5 entre 2 furos da "
        "placa (une os 2 pads; nenhum deles é usado); pinos plásticos (±5,08; 0) na grade, mas cortados (modo 3 pinos), "
        "porque a placa das chaves já alinha. A fileira de trás vai girada 180° (terminais para a frente), longe do "
        "conector PoE da DEV-KIT.",
        f"- **Capa:** {f(B_LARG)} × {f(B_D)}, mesmo chapéu do bloco (raio 1,5, cone de 4°, borda de 0,6); parede de 1,2 que "
        f"desce até {f(g.zc)} ({f(MX_CURSO + MX_FOLGA_FUNDO)} acima da placa, {f(MX_FOLGA_FUNDO)} no fundo); teto de "
        f"{f(MX_TETO_FRENTE)} (frente) e {f(MX_TETO_TRAS)} (trás) sobre a haste; haste Ø5,5 com encaixe em cruz de "
        f"{f(MX_CRUZ + MX_ENC_FOLGA)} × {f(MX_CRUZ_Y + MX_ENC_FOLGA)} e {f(MX_CRUZ_X + MX_ENC_FOLGA)} × {f(MX_CRUZ + MX_ENC_FOLGA)}, "
        f"{f(MX_ENC_PROF)} de fundo (cruz da Gateron 4,00 × 1,10 / 1,30 ± 0,04; folga de {f(MX_ENC_FOLGA)} por medida, a "
        "acertar numa capa de teste: FDM costuma fechar furos). Imprime de cabeça para baixo (topo na mesa, STL já virado).",
        f"- **Balanço e travamento (frente e trás, 1 passo):** a capa só toca a haste, sem guia no quadro: não há gaveta "
        f"para travar. Para encostar na vizinha a capa teria de inclinar {f(th)}° (vão de {f(B_VAO)} mais o recuo do cone, "
        f"{f(cone)} no topo, girando 3 acima da placa, dentro da carcaça: estimativa); a folga da haste não está em nenhum "
        f"desenho, então isso fica para conferir com as chaves na mão. O canto "
        f"fica a {f(e_fr)} da haste (a aresta de trás a {f(B_D / 2)}), abaixo do limite em que a Cherry põe nivelador "
        "(kits só de 1×2 para cima, tabela 'Leveling mechanism kits').",
        "",
        "### Teclas largas da v2c com MX (não modelada)", "",
        "- **Centradas (sem nivelador):** 29,88 × 27,34 = 1,57 × 1,44 unidades de 19,05: abaixo do 1×2 da Cherry, não "
        "precisam de nivelador. A 2 cabe; a 6 centrada (x 98,24) põe a carcaça de baixo até x 105,2 sobre a RJ45 "
        "(x ≥ 100,8, z até 17,9): a base dela teria de subir a 18,2, 1,9 acima da placa perfurada desta variante.",
        "- **Chave 5,08 para dentro (onde está na v2c), sem nivelador:** aresta de fora a 20,02 da haste, mais que a "
        "meia largura de uma tecla 2u (19,05): pela regra da Cherry precisa de nivelador; sem ele, apertar na aresta "
        "de fora faz a capa girar na haste (a conta de travamento pede o comprimento da guia da haste, que nenhum "
        "desenho dá).",
        "- **Com nivelador de placa (Cherry, kit 1×2, A = 0,94 pol = 23,9 entre os furos, recorte 0,262 × 0,53 pol):** "
        "na 6, o furo da direita cai em x 106,9–113,5, sobre a RJ45, e a carcaça do nivelador desce abaixo da placa "
        "(o desenho não cota quanto): de novo a placa perfurada teria de subir ~1,9.",
        "- **Resultado:** a fileira de trás larga funciona com MX só com tudo 1,9 mais alto (teclas 7,4 / 6,4 acima da "
        "tampa, ou a caixa 1,9 mais alta mantendo 5,5 / 4,5). Por isso esta variante sai da v2a.",
        "",
        "### Folgas (medidas no modelo, em repouso salvo indicação)", "",
    ]
    linhas += folgas_mx(cfg, pecas)
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


def _mx_comum(lay_zt, lay):
    """Tabelas comuns às variantes MX: Cherry × Gateron, lista de peças e as medidas da chave."""
    f = lambda v: f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")  # noqa: E731
    linhas = []
    linhas += [
        "",
        "### Cherry × Gateron, item a item", "",
        "| Item | Cherry (2007 / MX2A) | Gateron G PRO 3.0 | Usado |",
        "| --- | --- | --- | --- |",
        "| Topo da carcaça acima da base | 0,46 pol = 11,7 | 11,60 | 11,6 |",
        "| Placa à base da carcaça (PCB) | 0,197 +0,012 pol = 5,0 +0,3 | 5,00 | 5,0 |",
        "| Haste acima da base | 0,60 pol = 15,2 | não cotada (≈ 15,2 na escala) | 15,2 |",
        "| Terminais abaixo da base | 0,13 pol = 3,3 | não cotados (pino central 2,70) | 3,3, cortados a 3,1 |",
        "| Recorte da placa | 0,551 ± 0,002 pol = 14,0 | 14,00 +0,05/−0,02 | 14,0 |",
        "| Espessura da placa | 0,06 ± 0,004 pol = 1,5 | 1,50 +0,01/−0,05 | 1,5 |",
        "| Curso total | 0,16 −0,015 pol = 4,0; MX2A 4 | 4,0 | 4,0 |",
        "| Pré-curso | 0,08 ± 0,024 pol = 2,0; MX2A 2 | 2,0 ± 0,6 | — |",
        "| Força | MX2A Red 45 cN | Red 45 ± 15 gf (loja; o desenho é da Black, 60) | — |",
        "| Lado da carcaça de cima | MX2A 15,63 | 15,90 × 15,70 | 15,9 × 15,7 |",
        "| Altura total | MX2A 18,5 (= 15,2 + 3,3) | 11,60 + 2,70 + haste | — |",
        "| Layout da PCB | (−3,81; 2,54), (2,54; 5,08), centro Ø4 (grade de 0,05 pol) | o mesmo, grade de 1,27; furos Ø1,5, Ø1,7, Ø4,0 | igual |",
        "| Cruz | não cotada | 4,00 × 1,10 / 1,30 | Gateron |",
        "",
        "Concordam em tudo o que os dois desenhos cotam. Só a Cherry cota a haste e os terminais; só a Gateron cota a cruz, "
        "os furos e a carcaça de cima.",
        "",
        "### Lista de peças: o que muda", "",
        "- **Sai:** 7 SK3350 (chave tátil 12 × 12).",
        f"- **Entra:** 7 {getattr(lay, 'mx_nome', 'Gateron Red (MX, linear; compra ainda não confirmada pelo operador)')}; 7 capas impressas (4 brancas, 3 pretas); o "
        "quadro-guia vira placa de 1,5 com 7 recortes de 14,0 (PETG preto); "
        f"{len(lay.postes)} espaçadores de 3,5 (impressos ou de náilon "
        + (f"M2); {lay.parafusos_txt}." if getattr(lay, "parafusos_txt", None) else
         f"M2); parafusos M2 × 16 (até {f(lay_zt - mxgeo(lay_zt, lay).zp + P_T + 1.6):s} do topo da tampa à porca)."),
        "- **Ficam:** os 7 pull-ups de 10 kΩ (a MX fecha para o GND como a SK3350), o multiplexador e a placa perfurada "
        "(furada para as chaves).",
        "",
        f"### {getattr(lay, 'mx_titulo', SMX.title)}", "",
        *([lay.mx_nota, ""] if getattr(lay, "mx_nota", None) else []),
        "Fontes: " + "; ".join(f"[{k}] {v}" for k, v in SMX.sources.items()), "",
        "| Parâmetro | Valor | Fonte | Como | Estado |", "| --- | --- | --- | --- | --- |",
    ]
    linhas += [f"| `{SMX.key}.{r.name}` | {r.value:g} {r.unit} | {r.src} | {r.how} | {'ok' if r.ok else '**não verificado**'} |"
               for r in SMX.dims()]
    return linhas




def _afundar(pecas, curso=MX_CURSO):
    """Cópia das peças com as capas e as hastes das chaves no fim do curso."""
    m = cq.Location(cq.Vector(0, 0, -curso))
    out = []
    for spec, p in pecas:
        if p.name.startswith(("tecla_", "chaves_teclas")):
            it = [(lb, s.moved(m) if (p.name.startswith("tecla_") or lb == "haste") else s, c) for lb, s, c in p.items]
            p = types.SimpleNamespace(name=p.name, items=it)
        out.append((spec, p))
    return out


def _fatia(s, y0, y1):
    bb = s.BoundingBox()
    if bb.ymin > y1 or bb.ymax < y0:
        return None
    r = s.intersect(cq.Solid.makeBox(4000, y1 - y0, 4000, cq.Vector(-2000, y0, -2000)))
    return r if r.Solids() else None


def corte_mx(cfg, pecas, casco, tampa, caminho):
    """Corte pelo centro das chaves de cada fileira (fatia de 6, a face cortada para a câmera), em repouso e no fundo.
    A fileira da frente é vista de frente (terminais atrás do corte); a de trás, de trás (terminais girados para a
    frente), com X invertido."""
    from PIL import Image, ImageDraw, ImageFont
    x0, y0 = cfg.bloco_xy
    lay = cfg.bloco_lay
    g = mxgeo(cfg.bloco, lay)
    curso = getattr(lay, "mx_curso", MX_CURSO)
    W, H = 1600, 620
    bx_ = getattr(lay, "xmax", B_XMAX)
    cx, cz = x0 + bx_ / 2, g.P - 2.8
    fonte = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    paineis = []
    tras = ("trás (2-4-6), vista de frente", 1) if _mx_rot(lay, 2) == 0 else ("trás (2-4-6), vista de trás, X invertido", -1)
    for fila, gr, lado in (("frente (1-3-5-7), vista de frente", 1, 1), (tras[0], 2, tras[1])):
        yc = y0 + getattr(lay.teclas[gr], "sy", lay.teclas[gr].yc)
        ya, yb = (yc, yc + 6.0) if lado > 0 else (yc - 6.0, yc)
        topo_ = g.haste + _mx_teto(gr)
        for fundo in (False, True):
            a = cq.Assembly()
            for nome, sol, cor in (("casco", casco, build.COLORS["case"]), ("tampa", tampa, build.COLORS["case_top"])):
                f_ = _fatia(sol, ya, yb)
                if f_ is not None:
                    a.add(f_, name=nome, color=cq.Color(*cor))
            for _, pt in (_afundar(pecas, curso) if fundo else pecas):
                for i, (lb, sol, cor) in enumerate(pt.items):
                    f_ = _fatia(sol, ya, yb)
                    if f_ is not None:
                        a.add(f_, name=f"{pt.name}_{lb}_{i}", color=cq.Color(*build.COLORS[cor]))
            ren, win = _cena(a)
            ren.GradientBackgroundOff()
            ren.SetBackground(0.62, 0.66, 0.72)  # fundo escuro: as capas brancas aparecem
            win.SetSize(W, H)
            cam = ren.GetActiveCamera()
            cam.ParallelProjectionOn()
            cam.SetFocalPoint(cx, yc, cz)
            cam.SetPosition(cx, yc - lado * 600, cz)
            cam.SetViewUp(0, 0, 1)
            cam.SetParallelScale((bx_ + 30) * H / W / 2)
            ren.ResetCameraClippingRange()
            win.Render()
            w2i = vtkWindowToImageFilter()
            w2i.SetInput(win)
            w2i.Update()
            tmp = caminho.with_name(f"_corte_{gr}_{int(fundo)}.png")
            wr = vtkPNGWriter()
            wr.SetFileName(str(tmp))
            wr.SetInputConnection(w2i.GetOutputPort())
            wr.Write()
            win.Finalize()
            im = Image.open(tmp).convert("RGB")
            tmp.unlink()
            t = topo_ - (curso if fundo else 0.0)
            txt = (f"{fila}; {f'no fundo (−{curso:.1f})' if fundo else 'em repouso'}: topo {t:.1f} ({t - cfg.bloco:+.1f} da tampa)").replace(".", ",")
            dr = ImageDraw.Draw(im)
            bx = dr.textbbox((20, 14), txt, font=fonte)
            dr.rectangle((bx[0] - 8, bx[1] - 6, bx[2] + 8, bx[3] + 6), fill=(255, 255, 255))
            dr.text((20, 14), txt, fill=(20, 20, 20), font=fonte)
            paineis.append(im)
    out = Image.new("RGB", (2 * W + 10, 2 * H + 10), "white")
    for i, im in enumerate(paineis):
        out.paste(im, ((i % 2) * (W + 10), (i // 2) * (H + 10)))
    out.save(caminho)


def _fatia_x(s, x0, x1):
    bb = s.BoundingBox()
    if bb.xmin > x1 or bb.xmax < x0:
        return None
    r = s.intersect(cq.Solid.makeBox(x1 - x0, 4000, 4000, cq.Vector(x0, -2000, -2000)))
    return r if r.Solids() else None


def corte_portas(cfg, pecas, casco, tampa, caminho):
    """v2k: cortes de lado (fatia de 6 em X) pela USB-A e pela RJ45: o 2º bloco, a DEV-KIT embaixo dele e as portas
    atrás, na parede de trás."""
    from PIL import Image, ImageDraw, ImageFont
    d = peca(cfg, "devkit")
    ix, iy, iz = cfg.inner
    W, H = 1600, 620
    fonte = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    paineis = []
    for rot, yl in (("USB-A", dk.USBA_Y1), ("RJ45", dk.RJ45_Y)):
        xc = d.x - yl  # rz=90
        a = cq.Assembly()
        for nome, sol, cor in (("casco", casco, build.COLORS["case"]), ("tampa", tampa, build.COLORS["case_top"])):
            f_ = _fatia_x(sol, xc, xc + 6.0)
            if f_ is not None:
                a.add(f_, name=nome, color=cq.Color(*cor))
        for _, pt in pecas:
            for i, (lb, sol, cor) in enumerate(pt.items):
                f_ = _fatia_x(sol, xc, xc + 6.0)
                if f_ is not None:
                    a.add(f_, name=f"{pt.name}_{lb}_{i}", color=cq.Color(*build.COLORS[cor]))
        ren, win = _cena(a)
        ren.GradientBackgroundOff()
        ren.SetBackground(0.62, 0.66, 0.72)
        win.SetSize(W, H)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        cam.SetFocalPoint(xc, iy / 2, iz / 2)
        cam.SetPosition(xc + 600, iy / 2, iz / 2)  # de +X: a frente à esquerda
        cam.SetViewUp(0, 0, 1)
        cam.SetParallelScale((iy + 16) * H / W / 2)
        ren.ResetCameraClippingRange()
        win.Render()
        w2i = vtkWindowToImageFilter()
        w2i.SetInput(win)
        w2i.Update()
        tmp = caminho.with_name(f"_portas_{rot}.png")
        wr = vtkPNGWriter()
        wr.SetFileName(str(tmp))
        wr.SetInputConnection(w2i.GetOutputPort())
        wr.Write()
        win.Finalize()
        im = Image.open(tmp).convert("RGB")
        tmp.unlink()
        txt = f"corte de lado em x = {xc:.1f}, pela {rot}: frente à esquerda, parede de trás à direita".replace(".", ",")
        dr = ImageDraw.Draw(im)
        bx = dr.textbbox((20, 14), txt, font=fonte)
        dr.rectangle((bx[0] - 8, bx[1] - 6, bx[2] + 8, bx[3] + 6), fill=(255, 255, 255))
        dr.text((20, 14), txt, fill=(20, 20, 20), font=fonte)
        paineis.append(im)
    out = Image.new("RGB", (W, 2 * H + 10), "white")
    for i, im in enumerate(paineis):
        out.paste(im, (0, i * (H + 10)))
    out.save(caminho)


def corte_canto(cfg, pecas, casco, tampa, caminho):
    """v2l: cortes pelo eixo do parafuso da torre suspensa (canto de trás à direita), de lado e de trás, com o
    parafuso desenhado."""
    from PIL import Image, ImageDraw, ImageFont
    ix, iy, iz = cfg.inner
    i = next(iter(cfg.suspensas))
    xc, yc = cfg.torres[i]
    r = next(r_ for r_ in cfg.m2 if r_[0] == f"canto_{i + 1}")
    zh, L = r[4], r[5]
    paraf = cyl(M2_DK, M2_K, xc, yc, zh).fuse(cyl(2.0, L, xc, yc, zh - L))
    W, H = 1200, 900
    fonte = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    paineis = []
    for rot, eixo in (("de lado (plano x = {:.2f}), vista da direita: a frente à esquerda", "x"),
                      ("de trás (plano y = {:.2f}), vista de trás: a parede da direita à esquerda", "y")):
        def fat(s_):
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
        for nome, sol, cor in (("casco", casco, build.COLORS["case"]), ("tampa", tampa, build.COLORS["case_top"]),
                               ("parafuso", paraf, "metal")):
            f_ = fat(sol)
            if f_ is not None:
                a.add(f_, name=nome, color=cq.Color(*(build.COLORS[cor] if isinstance(cor, str) else cor)))
        for _, pt in pecas:
            for k, (lb, sol, cor) in enumerate(pt.items):
                f_ = fat(sol)
                if f_ is not None:
                    a.add(f_, name=f"{pt.name}_{lb}_{k}", color=cq.Color(*build.COLORS[cor]))
        ren, win = _cena(a)
        ren.GradientBackgroundOff()
        ren.SetBackground(0.62, 0.66, 0.72)
        win.SetSize(W, H)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        if eixo == "x":
            fx, fy = xc, yc - 6.0
            cam.SetFocalPoint(fx, fy, iz / 2)
            cam.SetPosition(fx + 600, fy, iz / 2)
        else:
            fx, fy = xc - 6.0, yc
            cam.SetFocalPoint(fx, fy, iz / 2)
            cam.SetPosition(fx, fy + 600, iz / 2)
        cam.SetViewUp(0, 0, 1)
        cam.SetParallelScale((iz + 10) / 2)
        ren.ResetCameraClippingRange()
        win.Render()
        w2i = vtkWindowToImageFilter()
        w2i.SetInput(win)
        w2i.Update()
        tmp = caminho.with_name(f"_canto_{eixo}.png")
        wr = vtkPNGWriter()
        wr.SetFileName(str(tmp))
        wr.SetInputConnection(w2i.GetOutputPort())
        wr.Write()
        win.Finalize()
        im = Image.open(tmp).convert("RGB")
        tmp.unlink()
        txt = ("Torre suspensa, corte " + rot.format(xc if eixo == "x" else yc)).replace(".", ",")
        dr = ImageDraw.Draw(im)
        bx = dr.textbbox((20, 14), txt, font=fonte)
        dr.rectangle((bx[0] - 8, bx[1] - 6, bx[2] + 8, bx[3] + 6), fill=(255, 255, 255))
        dr.text((20, 14), txt, fill=(20, 20, 20), font=fonte)
        paineis.append(im)
    out = Image.new("RGB", (2 * W + 10, H), "white")
    for k, im in enumerate(paineis):
        out.paste(im, (k * (W + 10), 0))
    out.save(caminho)


def exportar_mx(zt, d, lay):
    """STLs das capas (de cabeça para baixo, prontas para imprimir; uma por tipo) e da placa das chaves (placa na
    mesa, postes para cima)."""
    tipos = {}
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        chave = (round(k.w, 2), round(_mx_dp(k), 2), gr % 2, _mx_rot(lay, gr) % 180, round(k.sx - k.xc, 2),
                 round(getattr(k, "sy", k.yc) - k.yc, 2))
        tipos.setdefault(chave, []).append(gr)
    for chave, grs in tipos.items():
        nome = f"capa_mx_{'frente' if chave[2] else 'tras'}_{'-'.join(map(str, grs))}"
        s = mxcapa(grs[0], zt, lay).rotate((0, 0, 0), (1, 0, 0), 180)
        cq.exporters.export(s.translate((0, 0, -s.BoundingBox().zmin)), str(d / f"{nome}.stl"), tolerance=0.02, angularTolerance=0.1)
    q = mxquadro(zt, lay).items[0][1]
    cq.exporters.export(q.translate((0, 0, -q.BoundingBox().zmin)), str(d / "placa_chaves_mx.stl"), tolerance=0.02, angularTolerance=0.1)


# ------------------------------------------------------------------ folga mínima entre corpos (v2i)
def _dist(a, b):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value() if d.IsDone() else -1.0


def _bb_dist(a, b):
    dx = max(a.xmin - b.xmax, b.xmin - a.xmax, 0.0)
    dy = max(a.ymin - b.ymax, b.ymin - a.ymax, 0.0)
    dz = max(a.zmin - b.zmax, b.zmin - a.zmax, 0.0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def folgas_minimas(pecas, limite=2.0, juntas=(), extras=(), so=None):
    """Menor distância entre os corpos de cada par de peças (sólido a sólido), para os pares que ficam abaixo
    de `limite`. `juntas`: pares montados um no outro (prefixos), fora da conta. `extras`: (nome, [(rótulo,
    sólido)]) a medir também (casco, canal de fios...). Devolve {(a, b): (d, rótulo_a, rótulo_b)}."""
    def junta(a, b):
        return any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in juntas)
    lst = [(p.name, [(lb, sol, sol.BoundingBox()) for lb, s, _ in p.items for sol in (list(s.Solids()) or [s])])
           for _, p in pecas]
    lst += [(n, [(lb, sol, sol.BoundingBox()) for lb, s in its for sol in (list(s.Solids()) or [s])]) for n, its in extras]
    out = {}
    for i, (a, ia) in enumerate(lst):
        for b, ib in lst[i + 1:]:
            if junta(a, b) or (so and not (a.startswith(so) or b.startswith(so))):
                continue
            best = (limite, None, None)
            for la, sa, ba in ia:
                for lb, sb, bb in ib:
                    if _bb_dist(ba, bb) >= best[0]:
                        continue
                    d = _dist(sa, sb)
                    if 0 <= d < best[0]:
                        best = (d, la, lb)
            if best[1] is not None:
                out[(a, b)] = best
    return out


# ------------------------------------------------------------------ v2h-mx-largo: MX na fileira de trás larga
SMXL = Spec(
    "mx_largo",
    "v2h-mx-largo: MX com a fileira de trás larga (v2c), teclas da frente mais fundas",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "cherry": "Cherry, 'MX Series Key Switch' (2007): kits de nivelador só para capas de 1×2 para cima",
        "comunidade": "capa MX comum de 1u com 18,2 de base (n × 19,05 − 0,85); sem desenho oficial",
    },
    note="A proporção 2:1 veio de uma foto em perspectiva (estimativa do colega), só como norte; nada foi medido nela.",
)
MXL_DF = SMXL.d("FUNDO_FRENTE", 32.74, "projeto", "capas da frente: 1,75 passo de 19,05 menos o vão (33,34 − 0,6); a de trás fica com 21,94")
MXL_DB = 2 * B_D - MXL_DF  # 21,94: o bloco continua com 55,28
MXL_ZP = SMXL.d("PLACA_PERF", 18.2, "projeto", "placa perfurada 0,3 acima da RJ45 (17,9): a carcaça de baixo da tecla 6, centrada, passa por cima dela")
MXL_ZT = SMXL.d("TOPO_TAMPA", 30.4, "projeto", "1,9 acima da v2 (28,5): as teclas ficam 5,5 / 4,5 acima da tampa, como na v2e")
MXL_FOLGA_CARC = SMXL.d("FOLGA_CARCACA", 0.25, "projeto", "por lado, entre a parede da capa e a carcaça de cima (15,70) com a tecla no fundo")
MXL_CAPA_1U = SMXL.d("CAPA_1U", 18.2, "comunidade", "base de uma capa MX de 1u, para comparar distâncias até a haste", ok=False)
MXL_FAIXA = (4 * P_PITCH, 6 * P_PITCH)  # pull-ups: 4 furos à frente da haste, 6 atrás (o espaçador de trás do multiplexador)


def layout_mx_largo(df=None):
    """v2c (fileira de trás larga, bloco retangular) com as MX: hastes no centro de cada capa, nos dois sentidos;
    fundo da frente df, o de trás o resto dos 54,68. A 6 gira 90°: terminais para −x, fora da RJ45."""
    df = MXL_DF if df is None else df
    db = 2 * B_D - df
    lay = layout_ret()
    for g in tc.GRAUS:
        k = lay.teclas[g]
        k.yc, k.dp = (df / 2, df) if g % 2 else (df + B_VAO + db / 2, db)
        k.sx, k.sy, k.rot = k.xc, k.yc, 0
    lay.teclas[6].rot = 90
    lay.estab = ()
    lay.nome = "mx_largo"
    lay.mx_zp = MXL_ZP
    lay.faixa = MXL_FAIXA
    o = lay.teclas[1]
    gx = lambda n: o.sx + n * P_PITCH  # noqa: E731  grade a partir da haste da tecla 1
    gy = lambda n: o.sy + n * P_PITCH  # noqa: E731
    lay.resistores = [("r100k", gx(-1), gy(-7)), ("r100k", gx(7), gy(-7)), ("r10", gx(12), gy(-7)), ("r5k1", gx(17), gy(-7))]
    lay.r33 = (gx(11), gy(15))
    return lay


def v2h_mx_largo():
    c, _ = v2_coluna_alinhada(montagem_zt(MXL_ZT).base)
    peca(c, "ky040").build = ky040_fios_por_baixo  # os pinos do header cairiam sob a tecla 2
    bloco_mx(c, layout_mx_largo())
    c.mx_rel = relatorio_mx_largo
    c.notas.append("Encoder sem o header em ângulo reto: os 5 fios saem por baixo da PCB, junto da aresta (a placa das teclas "
                   "tem um recorte ali).")
    return c, ("Como a v2c (fileira de trás da largura do bloco, 1,5 / 1 / 1,5 passo), com chaves MX (Gateron Red) no centro "
               "de cada capa e as teclas da frente mais fundas que as de trás; caixa 1,9 mais alta que a v2 para a tecla 6 "
               "passar por cima da RJ45.")


def _canto(w, d):
    return math.hypot(w / 2, d / 2)


def relatorio_mx_largo(cfg, pecas):
    zt = cfg.bloco
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = lambda v: f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")  # noqa: E731
    u = 19.05
    tf, tt = g.haste + MX_TETO_FRENTE, g.haste + MX_TETO_TRAS
    df, db = lay.teclas[1].dp, lay.teclas[2].dp
    kw = lay.teclas[2].w
    dmin = MX_CARC_Y + 2 * tc.PAREDE + 2 * MXL_FOLGA_CARC
    cap = lambda n: n * u - (u - MXL_CAPA_1U)  # noqa: E731
    c1, c15, c175, c2 = (_canto(cap(n), MXL_CAPA_1U) for n in (1, 1.5, 1.75, 2))
    cf, cw, cm = _canto(B_LARG, df), _canto(kw, db), _canto(B_LARG, db)
    h = tf - g.zc
    cone = math.tan(math.radians(B_CONICO)) * h
    th = math.degrees(math.atan((B_VAO / 2 + cone) / (tf - (g.P + 3.0))))
    ix, iy = cfg.inner[0] + 2 * mt.WALL, cfg.inner[1] + 2 * mt.WALL
    sep = lay.teclas[2].sy - lay.teclas[1].sy
    x0 = cfg.bloco_xy[0]

    def prop(dfr):
        dt = 2 * B_D - dfr
        return (f"{f(dfr)} / {f(dt)}: capa de trás com {f(dt - 2 * tc.PAREDE)} por dentro para a carcaça "
                f"de {f(MX_CARC_Y)} ({f((dt - 2 * tc.PAREDE - MX_CARC_Y) / 2)} por lado); a da frente com "
                f"{f((dfr + B_VAO) / u)}u e canto a {f(_canto(B_LARG, dfr))} da haste")

    linhas = [
        "## Teclas MX na fileira de trás larga (v2h)", "",
        f"- **Caixa:** externo {f(ix)} × {f(iy)} × **{f(zt + mt.FLOOR)}** de altura (v2: 30,5; +{f(zt - 28.5)}). Do fundo "
        f"externo ao topo das teclas da frente: {f(tf + mt.FLOOR)}. Topo da tampa em {f(zt)}.",
        "- **Tampa:** um poço só, retangular, do tamanho do bloco mais 0,6 por lado; nenhuma tira de tampa entre as teclas; "
        f"entre as capas só o vão de {f(B_VAO)}; embaixo, a placa das chaves (o quadro-guia em PETG preto) em {f(g.P)}, que é "
        "o que aparece pelos vãos.",
        f"- **Alturas:** placa perfurada em {f(g.zp)} (0,3 acima da RJ45), placa das chaves em {f(g.P)}, topo da haste em "
        f"{f(g.haste)}. Teclas em repouso: frente {f(tf)} ({f(tf - zt)} acima da tampa), trás {f(tt)} ({f(tt - zt)}); no fundo "
        f"(−{f(MX_CURSO)}): {f(tf - MX_CURSO)} ({f(tf - MX_CURSO - zt)}) e {f(tt - MX_CURSO)} ({f(tt - MX_CURSO - zt)}).",
        f"- **Por que +{f(zt - 28.5)}:** com a 6 centrada (x {f(x0 + lay.teclas[6].sx)}), a carcaça de baixo dela vai até "
        f"x {f(x0 + lay.teclas[6].sx + MX_CORPO / 2)}, sobre a RJ45 (x ≥ 100,8, z até 17,9): a base dela, que é a face da "
        "placa perfurada, tem de ficar acima de 17,9. O novo arranjo não muda isso: a haste de trás anda 2,7 para trás e a "
        "carcaça continua sobre a RJ45 em Y (46,1–62,3).",
        "",
        "### Proporção frente : trás", "",
        f"O bloco continua com {f(B_YMAX)} de fundo: frente + trás = {f(2 * B_D)}. Fundo mínimo da capa de trás: carcaça de cima "
        f"{f(MX_CARC_Y)} + 2 paredes de {f(tc.PAREDE)} + {f(MXL_FOLGA_CARC)} por lado = {f(dmin)}.", "",
        f"- **2:1 — {prop(2 * B_D * 2 / 3)}.** Descartada: a capa de trás não cabe (precisa de {f(dmin)}); e a da frente fica "
        f"com o canto de uma 2u ({f(c2)}), onde a Cherry põe nivelador.",
        f"- **1,9:1 — {prop(2 * B_D * 1.9 / 2.9)}.** Descartada: a de trás cabe, mas a da frente fica a 98 % do canto de uma "
        "2u: precisaria de nivelador nas 4 da frente, que cairia nas faixas dos pull-ups, e a Cherry não cota a altura da "
        "carcaça do nivelador sob a placa (a pilha não dá para conferir).",
        f"- **1,67:1 — {prop(2 * B_D * 1.67 / 2.67)}.** Descartada: entre 1,75u (sem nivelador em qualquer teclado) e 2u (com); "
        "sem referência para isso, só com teste físico.",
        f"- **Escolhida, {f(df / db)}:1 — {prop(df)}.** A da frente tem o passo de uma 1,75u ({f(df + B_VAO)} = 1,75 × 19,05), a de trás do meio "
        f"fica quase quadrada ({f(B_LARG)} × {f(db)}) e as largas, retângulos de {f(kw)} × {f(db)} ({f(kw / db)}:1). Se uma "
        f"capa de teste de 36 de fundo não travar apertada no canto, é um número só (`mx_largo.FUNDO_FRENTE`).",
        "",
        "### Hastes no centro e grade", "",
        f"- As hastes ficam no centro de cada capa, nos dois sentidos. A distância entre as fileiras é frente/2 + 0,6 + "
        f"trás/2 = {f(sep)} = 11 furos para qualquer proporção: as duas fileiras continuam na grade e só andam "
        f"{f(lay.teclas[1].sy - B_D / 2)} para trás em relação à v2c.",
        "- Em X: passo de 20,32 (8 furos); a 4 a meio passo (4 furos); a 2 e a 6 centradas, a 5,08 (2 furos) das 1 e 7.",
        "- O defeito da base (fileiras a 22,0 = 8,66 furos) não existe no bloco: aqui são 27,94. Nesta variante também os "
        f"pull-ups (4 furos à frente e 6 atrás da haste; 6 atrás para não pegar o espaçador do multiplexador), os 4 resistores "
        "da borda da frente (7 furos à frente da fileira, a −1, 7, 12 e 17 furos da tecla 1) e o 33 Ω (11; 15 furos) caem nos "
        "furos.",
        "- Fica fora da grade só o que é da chave: o terminal (−3,81; 2,54), a meio passo, como na v2e. A 6 vai girada 90° "
        "(terminais para −x): assim nada dela desce sobre a RJ45; o pino central fica a 0,6 da borda dela.",
        "",
        "### Nivelador (estabilizador)", "",
        "A guia da haste da MX não está em nenhum desenho, então a regra da gaveta (e ≤ L / 2μ) não dá um número absoluto. "
        f"Ela foi calibrada pela prática: capas de 1u a 1,75u funcionam sem nivelador e a Cherry só vende kits de 1×2 para "
        f"cima. Distância do canto até a haste (capas comuns com {f(MXL_CAPA_1U)} de base, não verificado):", "",
        "| Capa | Tamanho | Canto até a haste | Nivelador |",
        "| --- | --- | --- | --- |",
        f"| 1u comum | {f(cap(1))} × {f(MXL_CAPA_1U)} | {f(c1)} | não |",
        f"| 1,5u comum | {f(cap(1.5))} × {f(MXL_CAPA_1U)} | {f(c15)} | não |",
        f"| 1,75u comum | {f(cap(1.75))} × {f(MXL_CAPA_1U)} | {f(c175)} | não |",
        f"| 2u comum | {f(cap(2))} × {f(MXL_CAPA_1U)} | {f(c2)} | sim (Cherry, kit 1×2, 0,94 pol) |",
        f"| Frente (1-3-5-7) | {f(B_LARG)} × {f(df)} | {f(cf)} | não: {f(cf - c175)} acima da 1,75u (é {f(B_LARG - MXL_CAPA_1U)} mais larga), {f(c2 - cf)} abaixo da 2u |",
        f"| Trás larga (2, 6) | {f(kw)} × {f(db)} | {f(cw)} | não: abaixo da 1,75u |",
        f"| Trás do meio (4) | {f(B_LARG)} × {f(db)} | {f(cm)} | não |",
        "",
        "Nenhuma tecla leva nivelador; o que fica para testar é a capa da frente apertada no canto (a primeira capa impressa "
        "serve). Com a frente de 36, o canto iria a "
        f"{f(_canto(B_LARG, 36.0))} ({100 * _canto(B_LARG, 36.0) / c2:.0f} % de uma 2u) e o nivelador de placa da Cherry "
        "(furos a 23,9 em Y) entraria nas 4 da frente, sobre a LiPo e o multiplexador, não sobre a RJ45.",
        "",
        f"- **Balanço:** a capa só toca a haste. Para encostar na vizinha teria de inclinar {f(th)}° (vão de {f(B_VAO)} mais o "
        f"recuo do cone, {f(cone)} no topo; giro estimado 3 acima da placa). A folga da haste não está em desenho.",
        "- **Capas:** mesmo chapéu da v2e (raio 1,5, cone de 4°, borda de 0,6, parede de 1,2, teto 2,5 / 1,5), encaixe em cruz "
        "de 4,1 × 1,2 e 1,4 × 4,1 com 3,4 de fundo; a da 6 tem a cruz girada 90°. STLs: uma por tipo (frente; trás 2, 4 e 6).",
        "",
        "### Folgas (medidas no modelo, em repouso salvo indicação)", "",
    ]
    linhas += folgas_mx(cfg, pecas)
    xr = x0 + lay.teclas[6].sx
    linhas += [
        f"- **Abaixo da folga do projeto:** a carcaça de baixo da 6 fica {f(g.zp - 17.9)} acima da RJ45 ({f(mt.GAP)} é a "
        "folga mínima do projeto). A RJ45 tem 13,3 acima da PCB da DEV-KIT (desenho da Waveshare), sobre pilares de 3,0. "
        f"Com {f(mt.GAP)}, a caixa subiria {f(zt - 28.5 + mt.GAP - (g.zp - 17.9))} em vez de {f(zt - 28.5)}.",
        f"- **Furo do pino central da 6:** Ø4,0 em x {f(xr)} vai até x {f(xr + 2.0)}; o recorte da RJ45 na placa perfurada "
        f"começa em x {f(100.8 - mt.GAP)}: sobram {f(100.8 - mt.GAP - xr - 2.0)}. Fazer como entalhe aberto para o recorte "
        "(a chave fica presa na placa das chaves; o pino só centra).",
    ]
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


# ------------------------------------------------------------------ v2i: fixação só com M2 (kit 6/8/10/12 + porcas)
SM2 = Spec(
    "m2",
    "Fixação da v2i: só parafusos M2 cabeça panela Phillips de 6, 8, 10 e 12 e porcas sextavadas M2",
    {
        "iso4032": "ISO 4032 / DIN 934, porca sextavada M2: s = 4,0 (entre faces), m = 1,6 (altura)",
        "iso7045": "ISO 7045, parafuso cabeça panela Phillips M2: cabeça Ø4,0 (dk), altura 1,6 (k)",
        "iso261": "ISO 261: passo grosso do M2 = 0,4",
        "kit": "kit do operador: 10 de cada comprimento (6/8/10/12) e 50 porcas",
        "projeto": "parâmetro de projeto",
    },
)
M2_S = SM2.d("PORCA_S", 4.0, "iso4032", "entre faces")
M2_M = SM2.d("PORCA_M", 1.6, "iso4032", "altura")
M2_DK = SM2.d("CABECA_D", 4.0, "iso7045", "diâmetro da cabeça")
M2_K = SM2.d("CABECA_K", 1.6, "iso7045", "altura da cabeça")
M2_P = SM2.d("PASSO", 0.4, "iso261", "passo")
M2_FURO = SM2.d("FURO", 2.4, "projeto", "furo passante do M2 nas peças impressas")
M2_BOLSO = SM2.d("BOLSO_S", 4.2, "projeto", "sextavado da porca presa: 0,1 de folga por face; altura 1,8; rasgo lateral para entrar")
M2_TORRE = SM2.d("TORRE_TAMPA_D", 7.4, "projeto", "torres da tampa que prendem o bloco e pilares da DEV-KIT: 1,3 de parede no canto do sextavado")
M2_APOIO = SM2.d("APOIO", 1.2, "projeto", "material entre a porca e a peça presa (o que segura a porca quando aperta)")
M2_KIT = (6, 8, 10, 12)


def _hex(s, h, x, y, z):
    return cq.Workplane("XY").polygon(6, s / math.cos(math.radians(30))).extrude(h).val().moved(cq.Location(cq.Vector(x, y, z)))


def _bolso(x, y, zn, d, r):
    """Sextavado para a porca com a face de baixo em zn e um rasgo até fora da peça (raio r) no sentido d."""
    s, h = M2_BOLSO, M2_M + 0.2
    b = _hex(s, h, x, y, zn - 0.1)
    dx, dy = d
    if dx:
        b = b.fuse(box(r + 1.0, s, h, x if dx > 0 else x - r - 1.0, y - s / 2, zn - 0.1))
    else:
        b = b.fuse(box(s, r + 1.0, h, x - s / 2, y if dy > 0 else y - r - 1.0, zn - 0.1))
    return b


def fixacoes_m2(c, lay):
    """Lista dos parafusos da v2i: (nome, x, y, sentido, z sob a cabeça, comprimento, z da porca, onde, pilha)."""
    ix, iy, iz = c.inner
    zt = iz + LID
    g = mxgeo(zt, lay)
    x0, y0 = c.bloco_xy
    out = []
    zt_t = iz - gb.LIP_H - 0.2  # topo das torres dos cantos
    for i, (x, y) in enumerate(c.torres):
        zh = zt - 1.2  # rebaixo da cabeça na tampa
        zs = getattr(c, "suspensas", {}).get(i)
        if zs is not None:  # v2l: torre suspensa; a porca logo acima do piso, o parafuso mais curto que não sai embaixo
            zn = zs + MXE_PISO + 0.1
            L = min(L_ for L_ in M2_KIT if zs <= zh - L_ <= zn)
            out.append((f"canto_{i + 1}", x, y, -1, zh, L, zn, (1 if x < ix / 2 else -1, 0), "torre suspensa do canto",
                        f"tampa {f2(LID - 1.2)} sob a cabeça + ressalto da tampa {f2(gb.LIP_H)} + folga 0,2 + topo da torre "
                        f"{f2(round(zt_t - zn - M2_M, 2))}"))
            continue
        out.append((f"canto_{i + 1}", x, y, -1, zh, 8, zt_t - M2_APOIO - 0.4 - M2_M, (1 if x < ix / 2 else -1, 0), "torre do canto",
                    f"tampa {f2(LID - 1.2)} sob a cabeça + ressalto da tampa {f2(gb.LIP_H)} + folga 0,2 + topo da torre "
                    f"{f2(M2_APOIO + 0.4)}"))
    out += _m2_bloco(c, lay, (x0, y0))
    d = peca(c, "devkit")
    zpcb = d.z + dk.PCB_T
    for i, (xl, yl) in enumerate(((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))):
        if int(d.rz) == 90:
            x, y = d.x - yl, d.y + xl
            sen = (1 if yl > 28 else -1, 0)
        elif int(d.rz) == 0:  # v2l: rasgo para fora da placa, em x
            x, y = d.x + xl, d.y + yl
            sen = (-1 if xl < 42.5 else 1, 0)
        else:  # rz=180: rasgo para fora da placa, em x
            x, y = d.x - xl, d.y - yl
            sen = (1 if xl < 42.5 else -1, 0)
        out.append((f"devkit_{i + 1}", x, y, -1, zpcb, 6, d.z - M2_APOIO - M2_M, sen, "DEV-KIT no pilar",
                    f"PCB da DEV-KIT {f2(dk.PCB_T)} + topo do pilar {f2(M2_APOIO)}"))
    return out


def _m2_bloco(c, lay, xy, pref="bloco", onde="bloco das teclas na torre da tampa"):
    """Parafusos de um bloco MX: M2 × 10 de baixo, pela placa perfurada, até a porca na torre da tampa."""
    g = mxgeo(c.inner[2] + LID, lay)
    x0, y0 = xy
    zb = g.zp - P_T
    out = []
    for i, (x, y) in enumerate(lay.postes):
        d = (-1, 0) if x < 0 else ((1, 0) if x > B_XMAX else (0, 1))
        if getattr(lay, "postes_dir", None):
            d = lay.postes_dir[i]
        out.append((f"{pref}_{i + 1}", x0 + x, y0 + y, 1, zb, 10, g.P + M2_APOIO, d, onde,
                    f"placa perfurada {f2(P_T)} + espaçador {f2(g.P - MX_PLACA_T - g.zp)} + placa das chaves {f2(MX_PLACA_T)} + "
                    f"base da torre {f2(M2_APOIO)}"))
    return out


def f2(v):
    return f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")


def _rosca(r):
    """Rosca dentro da porca e quanto passa dela."""
    _, _, _, sen, zh, L, zn, *_ = r
    tip = zh + sen * L
    lo, hi = (tip, zh) if sen < 0 else (zh, tip)
    eng = max(0.0, min(hi, zn + M2_M) - max(lo, zn))
    passa = (zn - tip) if sen < 0 else (tip - zn - M2_M)
    return eng, passa


def porcas_m2(lista, tampa):
    p = Part("porcas_tampa" if tampa else "porcas_fundo", SM2)
    for nome, x, y, sen, zh, L, zn, *_ in lista:
        if nome.startswith("bloco") == tampa:
            p.add("porca", _hex(M2_S, M2_M, x, y, zn).cut(cyl(2.0, M2_M + 1, x, y, zn - 0.5)), "metal")
    return p


def fixar_m2(cfg, pecas, casco, tampa):
    """Casco e tampa da v2i com as porcas presas: torres dos cantos (o furo do inserto vira sextavado com rasgo),
    pilares da DEV-KIT de Ø7,4 e torres na tampa para o bloco (parafuso de baixo, porca em cima)."""
    ix, iy, iz = cfg.inner
    zt_t = iz - gb.LIP_H - 0.2
    r = M2_TORRE / 2
    bosses, susp = [], []
    for nome, x, y, sen, zh, L, zn, d, onde, *_ in cfg.m2:
        tip = zh + sen * L
        if onde.startswith("torre suspensa"):
            # sem a torre de baixo; um bloco do canto (a torre Ø7 e o quadrante até as duas paredes) de zs ao topo
            zs = zn - MXE_PISO - 0.1
            casco = casco.cut(cyl(gb.BOSS_D + 0.02, zs, x, y, 0.0))
            rb = gb.BOSS_D / 2
            b = cyl(gb.BOSS_D, zt_t - zs, x, y, zs).fuse(box(ix + 0.5 - (x - rb), iy + 0.5 - y, zt_t - zs, x - rb, y, zs))
            b = b.fuse(box(ix + 0.5 - x, iy + 0.5 - (y - rb), zt_t - zs, x, y - rb, zs))
            susp.append(b.intersect(box(ix - x + rb, iy - y + rb, zt_t - zs, x - rb, y - rb, zs)))  # a parte na cavidade
            casco = casco.fuse(b)
            casco = casco.cut(cyl(M2_FURO, zt_t - zs + 1.0, x, y, zs - 0.5)).cut(_bolso(x, y, zn, d, gb.BOSS_D / 2))
        elif nome.startswith("canto"):
            casco = casco.fuse(cyl(gb.INSERT_D + 0.2, 6.0, x, y, zt_t - 6.0))  # o furo do inserto volta a ser cheio
            casco = casco.cut(cyl(M2_FURO, zt_t - tip + 1.0, x, y, tip - 0.5)).cut(_bolso(x, y, zn, d, gb.BOSS_D / 2))
        elif nome.startswith("devkit"):
            casco = casco.fuse(cyl(M2_TORRE, mt.STANDOFF, x, y, 0))
            casco = casco.cut(cyl(M2_FURO, mt.STANDOFF + mt.FLOOR + 1.0, x, y, -mt.FLOOR - 0.5)).cut(_bolso(x, y, zn, d, r))
        else:
            zp = zn - M2_APOIO  # face de cima da placa das chaves
            b = cyl(M2_TORRE, iz - zp + 0.5, x, y, zp)
            bosses.append(b)
            tampa = tampa.fuse(b)
            tampa = tampa.cut(cyl(M2_FURO, tip + 0.4 - zp + 0.5, x, y, zp - 0.5)).cut(_bolso(x, y, zn, d, r))
    cfg._bosses, cfg._suspensas = bosses, susp
    return casco.clean(), tampa.clean()


# ------------------------------------------------------------------ v2i-mx-folgada: v2h com folga e montagem à mão
SMXF = Spec(
    "mx_folgada",
    "v2i-mx-folgada: o arranjo da v2h com 1,5 de folga mínima entre corpos (alvo 2,0) e montagem à mão",
    {"projeto": "parâmetro de projeto (escolha nossa)",
     "vendedor": "Redragon Tiger A118L-PC, descrição do vendedor na Amazon (B0FQYZDMXK); não verificada"},
    note="Primeiro protótipo: a caixa cresce em X (e 1,5 em Y) para nada ficar justo; a altura é a da v2h.",
)
MXF_MIN = SMXF.d("FOLGA_MIN", 1.5, "projeto", "folga mínima entre corpos (alvo 2,0); a checagem falha abaixo disso")
MXF_ALVO = SMXF.d("FOLGA_ALVO", 2.0, "projeto", "folga usada para posicionar o que se moveu")
MXF_DX = SMXF.d("DX_BLOCO", 8.0, "projeto", "bloco, LiPo, MH-CD42, funções e OLED 8 para a direita: a torre da esquerda do bloco a 2 do joystick")
MXF_DY = SMXF.d("DY_CAIXA", 1.5, "projeto", "caixa 1,5 mais funda: alto-falante a 2,0 do encoder (era 0,5)")
MXF_CANAL = SMXF.d("CANAL", 10.0, "projeto", "canal de fios entre a placa das teclas e a DEV-KIT, do fundo à tampa")
MXF_FUNDO = SMXF.d("SAIA", 2.0, "projeto", "capa a 2,0 da placa das chaves com 4,0 de curso (v2h: 0,3): a saia sobe 1,7; com os 3,5 da Redragon, 2,5")
MXF_CURSO = SMXF.d("CURSO", 3.5, "vendedor", "curso total 3,5 ± 0,3 (a Gateron tinha 4,0)", ok=False)
MXF_NOME = "Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5)"
MXF_VAO = SMXF.d("VAO_FUNCOES", 2.5, "projeto", "entre os módulos das funções e o OLED (v2h: 0,95 e 0,3)")


def mux_chao():
    """CD74HC4067 no fundo, CI para cima, sobre fita dupla-face de espuma; os fios soldam por cima. Origem no
    canto, comprido em Y. Sai de baixo da placa das teclas: nenhuma solda fica coberta."""
    p = Part("mux", tc.SX)
    w, l, t, f = tc.MX_W, tc.MX_L, tc.MX_T, 1.0
    p.add("fita", box(w - 4.0, l - 8.0, f, 2.0, 4.0, 0), "plastic_white")
    p.add("mux_pcb", box(w, l, t, 0, 0, f), "pcb_purple")
    p.add("mux_ci", box(5.3, 8.2, tc.MX_CI, w / 2 - 2.65, l / 2 - 4.1, f + t), "ic")
    p.add("cap100n", box(tc.C_W, tc.C_T, tc.C_H, w / 2 - tc.C_W / 2, l - tc.C_T - 0.5, f + t), "chip_ceramic")
    p.keepout("fios", box(w, l, 4.0, 0, 0, f + t))  # soldas e fios por cima
    return p


def layout_mx_folgado():
    """v2h sem mudar as teclas: postes a 2,0 das capas, os 2 da frente só entre as placas, um poste novo à
    esquerda; capa 1,7 mais curta; sem recorte da RJ45; multiplexador fora da placa."""
    lay = layout_mx_largo()
    lay.nome = "mx_folgado"
    lay.mx_folga_fundo = MXF_FUNDO  # capa desenhada para 4,0 de curso; com 3,5 sobra mais
    lay.mx_curso = MXF_CURSO
    lay.mx_nome = MXF_NOME
    lay.parafusos_txt = "4 parafusos M2 × 10 de baixo até as porcas presas nas torres da tampa (tabela de parafusos acima)"
    lay.mx_titulo = "Medidas do padrão MX usadas para a Redragon Tiger A118L-PC (desenhos da Cherry e da Gateron)"
    lay.mx_nota = ("Para a Redragon, todas as medidas de chave desta tabela vêm do padrão MX: não medidas; medir na peça "
                   "quando chegar. A posição dos 3 pinos: não verificado; segue o padrão MX pela descrição do vendedor. "
                   "Placa de 1,5 e recorte de 14,0: padrão MX (desenho da Cherry).")
    lay.sem_recorte = True
    lay.mux_chao = True
    r = M2_TORRE / 2  # torre da tampa, onde fica a porca
    yp, xd, xe = B_YMAX + MXF_ALVO + r, B_XMAX + MXF_ALVO + r, -(MXF_ALVO + r)
    lay.postes = ((xe, 27.0), (8.0, yp), (24.0, yp), (xd, 30.0))  # M2 × 10 de baixo até a porca na torre da tampa
    lay.espacadores = ()  # as 7 chaves já prendem uma placa na outra
    lay.postes_na_tampa = True
    lay.parafuso_de_baixo = True
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    lay.quadro = [(-m, tc.PLACA_Y[0], B_XMAX + m, B_YMAX + m, 2.0),
                  (B_XMAX - 1.0, 26.0, xd + r + 0.3, 34.0, 1.5),
                  (4.0, B_YMAX, 28.0, yp + r + 0.3, 1.5),
                  (xe - r - 0.3, 23.0, 0.0, 31.0, 1.5)]
    lay.placa_mais = [(81.5, 26.5, xd + 3.0, 33.5), (4.5, B_YMAX + 1.7, 27.5, yp + 3.0), (xe - 3.0, 23.5, -3.0, 30.5)]
    return lay


def _bb(p):
    return p.build().moved(mt.loc(p.x, p.y, p.z, rz=p.rz, rx=p.rx, ry=p.ry), p.nome).bbox()


def v2i_mx_folgada():
    c, _ = v2_coluna_alinhada(montagem_zt(MXL_ZT).base)
    peca(c, "ky040").build = ky040_fios_por_baixo
    alargar(c, MXF_DX)
    aprofundar(c, MXF_DY)
    for p in c.pecas:
        if p.nome.startswith(("alto_falante", "funcao_", "oled")):
            p.y += MXF_DY  # alto-falante 2,0 atrás do encoder; a fileira continua no centro dele
    lay = layout_mx_folgado()
    bloco_mx(c, lay)
    x0, y0 = c.bloco_xy
    # funções e OLED com 2,5 entre os módulos
    x = _bb(peca(c, "funcao_1")).xmax
    for n in ("funcao_2", "funcao_3", "oled"):
        p = peca(c, n)
        b = _bb(p)
        p.x += x + MXF_VAO - b.xmin
        x = b.xmax + x + MXF_VAO - b.xmin
    # LiPo 2,0 do MH-CD42 e 2,0 da parede da frente; jacks 2,0 entre si e da torre
    lp = peca(c, "lipo")
    lp.x += 1.0
    lp.y += 1.0
    peca(c, "pcm5102").x += 0.5
    peca(c, "jack_audio").x += 1.0
    peca(c, "jack_midi").x += 2.0
    # TDA1308 sai de baixo do joystick (estava a 1,1 da HW-189): fundo, atrás da LiPo, ao lado da PCM5102
    yl = _bb(lp).ymax + 1.0 + MXF_ALVO  # 1,0 da reserva de inchaço
    t = peca(c, "tda1308")
    t.x, t.y = _bb(peca(c, "pcm5102")).xmax + MXF_ALVO + 0.5, yl
    # multiplexador no fundo, comprido em X, sob a fileira de trás
    xm = _bb(t).xmax + 4.0 + tc.MX_L
    c.pecas.append(P("mux", mux_chao, xm, yl, 0, rz=90, grupo="controles"))
    # DEV-KIT girada 90° (portas para trás, header de 40 pinos virado para o canal), à direita do canal
    xq = x0 + max(r[2] for r in lay.placa_mais + [q[:4] for q in lay.quadro])  # aresta direita do bloco
    ix, iy, iz = c.inner
    X = xq + MXF_ALVO + MXF_CANAL + MXF_ALVO + dk.PCB_W  # rz=90: global = (X − yl, Y + xl)
    Y = (iy - (dk.LEN_OVER_PORTS + dk.BTN_OUT)) / 2 + dk.BTN_OUT
    d = peca(c, "devkit")
    d.x, d.y, d.rz = X, Y, 90
    zb = d.z
    xa, xb = xq + MXF_ALVO, xq + MXF_ALVO + MXF_CANAL
    ya, yb = 9.0, iy - 9.0

    def devkit_canal():
        p = dk.build()  # o canal vai junto, em coordenadas da DEV-KIT (yl = X − x, xl = y − Y)
        p.keepout("canal_fios", box(yb - ya, xb - xa, iz - 1.0, ya - Y, X - xb, 0.5 - zb))
        return p
    d.build = devkit_canal
    nx = X + dk.USBC_OUT + MXF_ALVO
    c.inner = (nx, iy, iz)
    c.torres = [(nx - 4.5 if x > ix / 2 else x, y) for x, y in c.torres]
    c.m2 = fixacoes_m2(c, lay)
    c.pecas.append(P("porcas_tampa", lambda: porcas_m2(c.m2, True), 0, 0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("porcas_fundo", lambda: porcas_m2(c.m2, False), 0, 0, 0, grupo="placa"))
    c.fixacao = fixar_m2
    c.mx_rel = relatorio_mx_folgada
    c.folga_min = MXF_MIN
    c.explodir = True
    c.canal = (xa, xb, ya, yb)
    c.notas.append("Multiplexador no fundo (fita de espuma), sob a fileira de trás; a placa das teclas não tem nada "
                   "colado por baixo.")
    c.notas.append("DEV-KIT girada 90°, à direita, com o header de 40 pinos virado para o canal de fios; USB-A e RJ45 "
                   "para a parede de trás, sem nada por cima.")
    return c, (f"Como a v2h com a {MXF_NOME} (as mesmas teclas MX, a fileira de trás larga, 32,74 / 21,94, um poço só, a placa das chaves "
               "preta), com folga mínima de 1,5 entre corpos (alvo 2,0), nada sobre conectores e montagem à mão: a "
               "DEV-KIT sai de baixo do bloco para a direita, com um canal de fios de 10 entre os dois.")


EXC_MXF = {
    ("tecla_", "tecla_"): "vão de 0,6 entre capas: o arranjo pedido",
    ("tampa", "tecla_"): "capa no poço: 0,6 até a borda, o arranjo pedido",
    ("lipo_reserva", "paredes"): "é a reserva de inchaço (espaço vazio, não corpo); a célula fica a 2,5 da parede",
    ("alto_falante", "paredes"): "é o fio do alto-falante (no modelo, um toco reto de 8 atrás do corpo); ele dobra. O corpo fica a 8,45 da parede",
}


def _exc(a, b, exc):
    for (x, y), m in exc.items():
        if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
            return m
    return None


def _medir(cfg, pecas, casco, tampa, limite, so=None):
    """Folgas entre corpos em repouso e com as teclas no fundo (o menor dos dois); paredes, tampa, a reserva de
    inchaço da LiPo e a RJ45 entram como corpos à parte."""
    ix, iy, iz = cfg.inner
    ex = [("paredes", [("paredes", casco.intersect(box(ix + 20, iy + 20, iz + 10, -10, -10, 0.3)))]),
          ("tampa", [("tampa", tampa)])]
    for _, p in pecas:
        if p.name == "lipo":
            ex.append(("lipo_reserva", [("inchaco", p.keepouts["inchaco"])]))
        if p.name == "devkit":
            ex.append(("rj45", [(lb, s) for lb, s, _ in p.items if lb == "rj45"]))
            ex.append(("usb_a", [(lb, s) for lb, s, _ in p.items if lb in ("usb_a_0", "usb_a_1")]))
    if getattr(cfg, "_bosses", None):
        ex.append(("torres_tampa", [("torre", b) for b in cfg._bosses]))
    if getattr(cfg, "_suspensas", None):  # v2l: a torre suspensa à parte (paredes × USB-A e × DEV-KIT são juntas)
        ex.append(("torre_suspensa", [("torre", b) for b in cfg._suspensas]))
    j = [("placa_teclas", "chaves_teclas"), ("quadro_teclas", "chaves_teclas"), ("quadro_teclas", "placa_teclas"),
         ("tecla_", "chaves_teclas"), ("paredes", "jack_"), ("paredes", "chave"), ("paredes", "usbc_painel"),
         ("paredes", "devkit"), ("paredes", "rj45"), ("lipo_reserva", "lipo"), ("rj45", "devkit"), ("paredes", "tampa"),
         ("paredes", "usb_a"), ("usb_a", "devkit"), ("usb_a", "rj45"),
         ("porcas_", ""), ("torres_tampa", "tampa"), ("torres_tampa", "quadro_teclas"), ("torre_suspensa", "paredes"),
         ("torre_suspensa", "tampa")]
    j += [("tampa", p.name) for sp, p in pecas if sp.tampa and not p.name.startswith("tecla_")]
    if not getattr(cfg.bloco_lay, "mux_chao", False):
        j.append(("mux", "placa_teclas"))  # v2h: o multiplexador é colado sob a placa
    out = {}
    for est, pc in (("repouso", pecas), ("fundo", _afundar(pecas, getattr(cfg.bloco_lay, "mx_curso", MX_CURSO)))):
        for k, v in folgas_minimas(pc, limite, j, ex, so).items():
            if est == "fundo" and not any(n.startswith(("tecla_", "chaves_teclas")) for n in k):
                continue
            if k not in out or v[0] < out[k][0]:
                out[k] = v + (est,)
    return out


def acesso_parafusos(cfg, pecas):
    """Haste Ø6 no eixo de cada parafuso, do lado da cabeça: menor distância até o que está no caminho. Cantos: tampa
    fechada; DEV-KIT: tampa aberta (só o fundo); bloco: tampa de cabeça para baixo (só o que vai nela)."""
    out = []
    for nome, x, y, sen, zh, *_ in cfg.m2:
        z0 = zh - sen * M2_K  # face da cabeça do lado da chave
        h = cyl(6.0, 80.0, x, y, z0) if sen < 0 else cyl(6.0, 80.0, x, y, z0 - 80.0)
        hb = h.BoundingBox()
        best = (99.0, "")
        for sp, p in pecas:
            if p.name.startswith("porcas_") or (nome.startswith("devkit") and sp.tampa) or (nome.startswith("bloco") and not sp.tampa):
                continue
            for lb, s_, _ in p.items:
                bz = s_.BoundingBox()
                if (p.name == "devkit" and lb == "pcb") or lb == "cabeca_parafuso" or (bz.zmin >= z0 if sen > 0 else bz.zmax <= z0):
                    continue  # só o que fica do lado da chave de fenda
                if _bb_dist(s_.BoundingBox(), hb) < best[0]:
                    dd = _dist(s_, h)
                    if 0 <= dd < best[0]:
                        best = (dd, f"{p.name}.{lb}")
        out.append((nome, x, y, best[0], best[1]))
    return out


def _tabela_m2(cfg):
    grupos = {}
    for rec in cfg.m2:
        nome, x, y, sen, zh, L, zn, d, onde, pilha = rec
        grupos.setdefault((L, onde), []).append(rec)
    linhas = [
        "### Parafusos e porcas (só M2 do kit)", "",
        "Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø4,0 × 1,6) e porca sextavada M2 (ISO 4032 / DIN 934: "
        "s = 4,0, m = 1,6; passo 0,4, ISO 261). Cada porca fica num sextavado impresso de 4,2 com rasgo de lado: entra de "
        "lado com pinça, não gira e não cai; entre ela e a peça presa ficam 1,2 a 1,6 de plástico, que seguram o aperto.", "",
        "| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    usados = {}
    for (L, onde), v in grupos.items():
        eng, passa = _rosca(v[0])
        ok_ = "a porca inteira" if eng >= M2_M - 1e-6 else "**menos que a porca**"
        linhas.append(f"| M2 × {L} | {len(v)} | {onde} | {'de cima' if v[0][3] < 0 else 'de baixo'} | {v[0][9]} | "
                      f"{f2(eng)} ({ok_}) | {f2(passa)} ({f2(round(passa / M2_P, 1))} fios) |")
        usados[L] = usados.get(L, 0) + len(v)
    fora = [L for L in usados if L not in M2_KIT or usados[L] > 10]
    linhas += ["", "**Kit:** " + "; ".join(f"M2 × {L}: {usados.get(L, 0)} de 10" for L in M2_KIT)
               + f"; porcas: {len(cfg.m2)} de 50." + (f" **Fora do kit: {fora}.**" if fora or len(cfg.m2) > 50 else ""), "",
               "**Sem M2 (ou sem parafuso):**", "",
               "- DEV-KIT: os furos são Ø3,0 (desenho da Waveshare, para M2,5). O M2 passa com 0,5 de folga por lado e a "
               "cabeça de Ø4,0 apoia num anel de 0,5 em volta do furo: segura a placa parada; uma arruela M2 (fora do "
               "kit) daria mais apoio.",
               "- Encoder KY-040: preso pela porca da própria bucha, que vem com ele. Jacks PJ-324: porca M6 de cada jack. "
               "Gangorra: encaixe de pressão.",
               "- Joystick (furos Ø3,2, para M3), OLED (Ø2,5), funções, HW-189, PCM5102, TDA1308 e MH-CD42: berço "
               "impresso ou fita, como na base (berços ainda não modelados); fora da conta do kit. O M2 passa nos furos "
               "do joystick e do OLED, se um dia forem parafusados.",
               "- Multiplexador: fita de espuma. Placa das chaves e placa perfurada: as 7 chaves prendem uma na outra; "
               "os 4 M2 do bloco passam pelas duas.", ""]
    return linhas


def acesso_solda(pecas, suf=""):
    """Menor distância de um terminal sob a placa perfurada (chaves e resistores) até uma porca ou o 33 Ω."""
    pl = next(p for _, p in pecas if p.name == "placa_teclas" + suf)
    ch = next(p for _, p in pecas if p.name == "chaves_teclas" + suf)
    obs = [(lb, s) for lb, s, _ in pl.items if lb in ("porca", "r33_3w", "cabeca_parafuso")]
    r33 = [s for lb, s in obs if lb == "r33_3w"]
    yr = [(b.BoundingBox().ymin + b.BoundingBox().ymax) / 2 for b in r33]
    best = (99.0, "")
    for dono, p in (("chave", ch), ("resistor", pl)):
        for lb, s, _ in p.items:
            bb = s.BoundingBox()
            if lb != "terminal" or any(abs((bb.ymin + bb.ymax) / 2 - y) < 0.3 for y in yr):
                continue  # os terminais do próprio 33 Ω
            for lo, o in obs:
                if _bb_dist(s.BoundingBox(), o.BoundingBox()) < best[0]:
                    dd = _dist(s, o)
                    if 0 <= dd < best[0]:
                        best = (dd, f"terminal de {dono} × {lo}")
    return best


def _redragon(cfg, pecas, f):
    """Seção da chave da v2i: o que o vendedor diz, a montagem, a folga no fim do curso e as medidas do padrão MX."""
    zt = cfg.inner[2] + LID
    g = mxgeo(zt, cfg.bloco_lay)
    fund = []
    for c_ in (3.2, MXF_CURSO, 3.8, MX_CURSO):
        pc = dict((p.name, p) for _, p in _afundar(pecas, c_))
        caps = [(gr, [s for lb, s, _ in pc[f"tecla_{gr}"].items if lb == "capa"][0].BoundingBox()) for gr in (1, 2)]
        saia = min(b.zmin for _, b in caps) - g.P
        fund.append(f"| {f(c_)}{' (nominal)' if c_ == MXF_CURSO else (' (Gateron, para comparar)' if c_ == MX_CURSO else '')} | "
                    f"{f(saia)} | {f(caps[0][1].zmax - zt)} | {f(caps[1][1].zmax - zt)} |")
    pad = [("Topo da haste acima da placa", MX_HASTE, "Cherry 0,60 − 0,197 pol"),
           ("Topo da carcaça acima da placa", MX_TOPO, "Gateron 11,60 − 5,00"),
           ("Placa à base da carcaça (face da placa perfurada)", MX_BAIXO, "Cherry 0,197 pol; Gateron 5,00"),
           ("Terminais abaixo da base", MX_PINO, "Cherry 0,13 pol"),
           ("Pino central abaixo da base / diâmetro", f"{f(MX_POSTE)} / Ø{f(MX_POSTE_D)}", "Gateron"),
           ("Carcaça de cima", f"{f(MX_CARC_X)} × {f(MX_CARC_Y)}", "Gateron (MX2A: 15,63)"),
           ("Carcaça de baixo / travas", f"{f(MX_CORPO)} / {f(MX_ABAS)}", "Gateron"),
           ("Cruz / barras", f"{f(MX_CRUZ)} / {f(MX_CRUZ_Y)} e {f(MX_CRUZ_X)}", "Gateron"),
           ("Posição dos 3 pinos (centro Ø4, T1 −3,81; 2,54, T2 2,54; 5,08)", "padrão MX",
            "não verificado; segue o padrão MX pela descrição do vendedor")]
    return [
        "### Chave: Redragon Tiger A118L-PC", "",
        "- **Do vendedor (Amazon B0FQYZDMXK, não verificado):** haste em cruz MX, linear, 3 pinos (sem pinos plásticos "
        "de fixação), POM, lente difusora para LED SMD, 50 ± 5 gf (60 gf no fim), curso total 3,5 ± 0,3, pré-curso "
        "2,0 ± 0,5. A Gateron Red sai da compra.",
        "- **Fixação:** placa de 1,5 com recorte de 14,0, o padrão MX do desenho da Cherry (0,06 ± 0,004 pol e "
        "0,551 ± 0,002 pol; a Gateron cota o mesmo). Os 3 pinos (pino central e 2 terminais) entram nos furos da "
        "placa perfurada nas posições do padrão MX; sem pinos plásticos, não há furo para eles.",
        f"- **Fim do curso (medido nas capas do modelo):** a capa é a mesma desenhada para 4,0; com {f(MXF_CURSO)} "
        "ela para mais alto:", "",
        "| Curso | Saia da capa até a placa das chaves | Topo da frente acima da tampa | Topo de trás acima da tampa |",
        "| --- | --- | --- | --- |",
        *fund,
        "",
        "- **Medidas que vêm do padrão MX, não da Redragon** (a Redragon não publica desenho): não medidas; medir na "
        "peça quando chegar. Os desenhos da Cherry e da Gateron continuam como fonte do padrão MX (tabela "
        "Cherry × Gateron abaixo).", "",
        "| Medida | Valor | Fonte do padrão | Estado |", "| --- | --- | --- | --- |",
        *[f"| {a} | {b if isinstance(b, str) else f(b)} | {c_} | não medido; medir na peça quando chegar |"
          for a, b, c_ in pad[:-1]],
        f"| {pad[-1][0]} | {pad[-1][1]} | Cherry e Gateron | {pad[-1][2]} |",
        "",
    ]


def relatorio_mx_folgada(cfg, pecas):
    zt = cfg.inner[2] + LID
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = lambda v: f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")  # noqa: E731
    ix, iy, iz = cfg.inner
    W, FL = mt.WALL, mt.FLOOR
    fm = cfg.folgas_medidas
    criticas = (("RJ45", "rj45"), ("DEV-KIT (P4)", "devkit"), ("LiPo (célula)", "lipo"),
                ("LiPo (reserva de inchaço)", "lipo_reserva"), ("Multiplexador", "mux"), ("Jacks", "jack_"),
                ("Encoder", "ky040"), ("OLED", "oled"))
    h = montar(v2h_mx_largo()[0])
    _, ph, ch_, th = h
    lin_t = []
    for rot, nome in criticas:
        vals = []
        for cf, pc, ca, ta in ((h[0], ph, ch_, th), (cfg, pecas, cfg._casco, cfg._tampa)):
            m = _medir(cf, pc, ca, ta, 40.0, so=nome)
            ok_ = (lambda n_: n_.startswith(nome)) if nome.endswith("_") else (lambda n_: n_ == nome)
            k, v = min(((k_, v_) for k_, v_ in m.items() if ok_(k_[0]) or ok_(k_[1])), key=lambda kv: kv[1][0])
            o = k[1] if ok_(k[0]) else k[0]
            ol = v[2] if ok_(k[0]) else v[1]
            vals.append(f"{f(v[0])} (`{o}.{ol}`{', tecla no fundo' if v[3] == 'fundo' else ''})")
        lin_t.append(f"| {rot} | {vals[0]} | {vals[1]} |")
    baixo = sorted(((v[0], a, b, v) for (a, b), v in fm.items() if v[0] < MXF_ALVO), key=lambda t_: t_[0])
    sob = [f"| `{a}.{v[1]}` × `{b}.{v[2]}` | {f(d)}{' (tecla no fundo)' if v[3] == 'fundo' else ''} | "
           f"{_exc(a, b, EXC_MXF) or ('**abaixo de 1,5**' if d < MXF_MIN else 'entre 1,5 e 2,0')} |" for d, a, b, v in baixo]
    par = acesso_parafusos(cfg, pecas)
    sol = acesso_solda(pecas)
    lp = next(p for _, p in pecas if p.name == "lipo")
    lb_ = lp.keepouts["inchaco"].BoundingBox()
    xa, xb, ya, yb = cfg.canal
    linhas = [
        "## v2i: o arranjo da v2h com folga para montar à mão", "",
        f"- **Caixa:** externo **{f(ix + 2 * W)} × {f(iy + 2 * W)} × {f(iz + LID + FL)}**; cavidade {f(ix)} × {f(iy)} × "
        f"{f(iz)} (v2h: 127 × 110,5 × 32,4; cavidade 123 × 106,5 × 28,4).",
        f"  - X +{f(ix - 123)}: {f(MXF_DX)} para afastar o bloco do joystick e do encoder; o resto é a DEV-KIT de lado "
        f"(56 de PCB, girada 90°), o canal de fios de {f(MXF_CANAL)} e {f(MXF_ALVO)} de folga de cada lado.",
        f"  - Y +{f(MXF_DY)}: o alto-falante, atrás do encoder, ficava a 0,5 dele e não tinha para onde ir.",
        f"  - Z igual à v2h: com a LiPo sob a fileira da frente, a placa perfurada em {f(g.zp)} deixa 2,0 entre o "
        "que desce dela (cabeças dos M2 e terminais) e a reserva de inchaço; mais alto não ganha nada.",
        f"- **Chave:** {MXF_NOME}. As teclas como na v2h: fileira de trás larga (1,5 / 1 / 1,5), frente 32,74 / trás 21,94, "
        "hastes no centro, um poço só na tampa, nenhuma tampa entre as teclas, só o vão de 0,6 entre as capas e a "
        "placa das chaves preta embaixo. A única mudança nelas: a saia da capa ficou 1,7 mais curta (por dentro do "
        "poço), desenhada para parar 2,0 acima da placa com 4,0 de curso (na v2h, 0,3); com os 3,5 da Redragon "
        "sobra mais (abaixo).",
        "",
        *_redragon(cfg, pecas, f),
        "### O que mudou", "",
        "- **DEV-KIT:** sai de baixo do bloco. Girada 90°, à direita: USB-A e RJ45 para a parede de trás, o header de "
        "40 pinos virado para o canal. Nenhuma tecla, chave ou placa fica sobre um conector dela; a placa perfurada "
        "perdeu o recorte da RJ45.",
        f"- **Canal de fios:** x {f(xa)}–{f(xb)}, y {f(ya)}–{f(yb)}, do fundo até 0,5 da tampa (exclusão na checagem: "
        "nada entra nele). Passam ali os fios da placa das teclas e da tampa até o header de 40 pinos, com folga "
        "para abrir a tampa.",
        "- **Multiplexador:** sai de baixo da placa perfurada (cobria as soldas da tecla 1) e vai para o fundo, sob "
        "a fileira de trás, colado com fita de espuma, CI para cima.",
        "- **TDA1308:** sai de baixo do joystick (ficava a 1,1 da HW-189) para o fundo, ao lado da PCM5102.",
        "- **Fixação do bloco:** os postes viram 4 torres da tampa (Ø7,4, a 2,0 das capas: esquerda, direita e 2 "
        "atrás), com a porca presa dentro; o M2 × 10 entra por baixo da placa perfurada e passa pelo espaçador e pela "
        "placa das chaves. Nenhuma cabeça de parafuso aparece na tampa perto das teclas. Os 2 espaçadores da frente "
        "saíram: as 7 chaves já prendem uma placa na outra.",
        f"- **Funções e OLED:** {f(MXF_VAO)} entre os módulos (v2h: 0,95 entre as capas e 0,3 até o OLED).",
        "- **Jacks:** 2,0 entre eles e da torre de trás. **LiPo:** 2,0 do MH-CD42 e da parede da frente.",
        "- **Furos:** sem entalhes; nenhum furo a menos de 1 de uma aresta: os M2 do bloco a 1,8 da borda da placa "
        "perfurada e 2,8 da placa das chaves; os furos das chaves e dos resistores a 2,8 ou mais; os sextavados das "
        "porcas deixam 1,07 de parede nas torres dos cantos (Ø7) e 1,27 nas torres da tampa e nos pilares (Ø7,4).",
        "",
        "### Folgas críticas (menor folga entre corpos, v2h → v2i)", "",
        "| Par | v2h | v2i |", "| --- | --- | --- |",
        *lin_t,
        "",
        "Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo. Paredes e tampa entram como corpos; "
        "o que é montado um no outro (chave na placa, capa na haste, peça na parede ou na tampa) fica de fora.",
        "",
        f"### Pares abaixo de {f(MXF_ALVO)} na v2i", "",
        "| Par | Folga | Por quê |", "| --- | --- | --- |",
        *sob,
        "",
        "### Montagem à mão", "",
        f"- **Soldas sob a placa perfurada:** nada colado por baixo; o mais perto de um terminal é {sol[1]}, a "
        f"{f(sol[0])}.",
        "- **Chave de fenda (distância do eixo do parafuso até o que está mais perto no caminho da chave; cantos com a "
        "tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo). Passa uma haste de "
        "diâmetro até o dobro desse número:**",
        *[f"  - {n} (x {f(x)}, y {f(y)}): {f(d + 3.0)} até `{o}`" if o else f"  - {n} (x {f(x)}, y {f(y)}): livre"
          for n, x, y, d, o in par],
        f"- **LiPo:** sai e entra por cima com a tampa aberta (o bloco vai com a tampa). Reserva de inchaço em x "
        f"{f(lb_.xmin)}–{f(lb_.xmax)}, y {f(lb_.ymin)}–{f(lb_.ymax)}; as folgas dela estão na tabela acima.",
        "",
        *_tabela_m2(cfg),
        "### Ordem de montagem", "",
        "1. Imprimir caixa, tampa (com as 4 torres do bloco), placa das chaves (PETG preto), 4 espaçadores e as 7 capas.",
        "2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres dos cantos e 4 nos pilares da DEV-KIT (caixa "
        "aberta), 4 nas torres da tampa.",
        "3. Placa perfurada: soldar os resistores (pull-ups de 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo).",
        "4. Encaixar as 7 chaves na placa das chaves (recorte 14,0); pôr os 4 espaçadores; descer a perfurada com os 3 "
        "pinos de cada chave (pino central e 2 terminais) nos furos; virar e soldar os terminais por baixo.",
        "5. Soldar na perfurada os fios das teclas (7 sinais, GND e 3,3 V), compridos o bastante para o canal.",
        "6. Fundo: DEV-KIT nos pilares (4 × M2 × 6, de cima), HW-189 no berço, gangorra e jacks nas paredes, MH-CD42, "
        "PCM5102, TDA1308 e o multiplexador com fita; fios do fundo até o header de 40 pinos pelo canal.",
        "7. Tampa de cabeça para baixo: joystick, encoder, alto-falante, funções e OLED; o bloco, também de cabeça para "
        "baixo, sobre as 4 torres; 4 × M2 × 10 pela placa perfurada até as porcas.",
        "8. Fios da tampa até o header, com a tampa em pé ao lado da caixa; LiPo no lugar e o conector no MH-CD42.",
        "9. Fechar a tampa (os fios descem pelo canal), 4 × M2 × 8 nos cantos, de cima; encaixar as capas nas hastes.",
        "",
        "### Não verificado", "",
        "- Medidas dos módulos sem desenho: multiplexador (≈ 40,5 × 17,6), TDA1308 (20 × 20 de um anúncio parecido), "
        "MH-CD42 e HW-189; as folgas deles valem para esses envelopes.",
        "- Comprimento dos fios entre a tampa e o fundo (folga de serviço no canal): a definir na montagem.",
        "- As outras pendências da chave e da capa são as da v2h (abaixo).",
        "",
    ]
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


# ------------------------------------------------------------------ v2j-mx-funda: a DEV-KIT atrás do bloco, caixa funda
SMXJ = Spec(
    "mx_funda",
    "v2j: a DEV-KIT atrás do bloco das teclas, portas na parede da esquerda; caixa mais funda que larga",
    {
        "projeto": "parâmetro de projeto",
        "fio": "fio de silicone 26 AWG: diâmetro externo típico de catálogo 1,3–1,4 (não conferido no fio comprado)",
        "empacotamento": "feixe solto de fios redondos num canal: ocupação ≈ 0,5 da seção (regra prática; o máximo "
                         "teórico é 0,91)",
    },
)
MXJ_W = SMXJ.d("CAVIDADE_X", 123.9, "projeto", "joystick (27) + 2 + torre da esquerda do bloco + bloco (placa perfurada 85,5) + 2")
MXJ_X0 = SMXJ.d("BLOCO_X0", 39.9, "projeto", "aresta esquerda da tecla 1: a torre da esquerda do bloco a 2,0 do joystick")
MXJ_Y0 = SMXJ.d("BLOCO_Y0", 11.4, "projeto", "frente da tecla 1: as torres da frente do bloco a 2,0 da parede")
MXJ_VAO = SMXJ.d("VAO_FUNCOES", 2.0, "projeto", "entre os módulos das funções e o OLED")
MXJ_FIO_D = SMXJ.d("FIO_D", 1.4, "fio", "diâmetro externo do fio 26 AWG de silicone", ok=False)
MXJ_OCUP = SMXJ.d("OCUPACAO", 0.5, "empacotamento", "fração da seção do canal ocupada pelos fios", ok=False)
MXJ_TORRE_C = SMXJ.d("TORRE_CANTO", 3.5, "projeto", "a torre do canto de trás à esquerda (Ø7) com o centro a 3,5 das duas "
                     "paredes, colada nelas: a parede de trás fica mais perto da DEV-KIT do que com o centro a 4,5")


def _rxy(rz, x, y):
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), -90: (0, -1)}[int(rz)]
    return c * x - s * y, s * x + c * y


def _pos(c, nome, x=None, y=None, rz=None, xmax=None, ymax=None):
    """Põe a peça com a caixa envolvente começando em (x, y) (ou terminando em xmax/ymax)."""
    p = peca(c, nome)
    if rz is not None:
        p.rz = rz
    b = _bb(p)
    if x is not None:
        p.x += x - b.xmin
    if xmax is not None:
        p.x += xmax - b.xmax
    if y is not None:
        p.y += y - b.ymin
    if ymax is not None:
        p.y += ymax - b.ymax
    return p


def layout_mx_fundo():
    """v2i com as 4 torres do bloco na frente (2), à esquerda e atrás à direita: o lado direito e o canto de trás à
    esquerda (onde fica o header da DEV-KIT) ficam sem torre."""
    lay = layout_mx_folgado()
    lay.nome = "mx_fundo"
    r = M2_TORRE / 2
    yf = -(MXF_ALVO + r)  # torres da frente
    xe = -(MXF_ALVO + r)  # torre da esquerda
    yp = B_YMAX + MXF_ALVO + r  # torre de trás
    lay.postes = ((xe, 30.0), (17.5, yf), (70.0, yf), (78.0, yp))
    lay.postes_dir = ((-1, 0), (-1, 0), (1, 0), (0, 1))
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    lay.quadro = [(-m, tc.PLACA_Y[0], B_XMAX + m, B_YMAX + m, 2.0),
                  (xe - r, 26.0, 0.0, 34.0, 1.5),
                  (13.5, yf - r, 21.5, 0.0, 1.5), (66.0, yf - r, 74.0, 0.0, 1.5),
                  (74.0, B_YMAX, 82.0, yp + r, 1.5)]
    lay.placa_mais = [(xe - 3.0, 26.5, -3.0, 33.5), (13.5, yf - 3.0, 21.5, tc.PLACA_Y[0] + 1.0),
                      (66.0, yf - 3.0, 74.0, tc.PLACA_Y[0] + 1.0), (74.0, B_YMAX + 1.7, 82.0, yp + 3.0)]
    lay.r33 = (9.86 + 19 * P_PITCH, 16.37 + 15 * P_PITCH)  # sobre o TDA1308, longe do multiplexador
    return lay


def _ocupacao(cfg, pecas, passo=1.0):
    """Grade de ocupação da cavidade (passo em mm): caixas envolventes de cada item e de cada exclusão das peças,
    torres, pilares, berço, aba e torres da tampa."""
    import numpy as np
    ix, iy, iz = cfg.inner
    nx, ny, nz = int(math.ceil(ix / passo)), int(math.ceil(iy / passo)), int(math.ceil(iz / passo))
    occ = np.zeros((nx, ny, nz), dtype=bool)

    def marca(x0, x1, y0, y1, z0, z1):
        a = [max(0, int(math.floor(v / passo))) for v in (x0, y0, z0)]
        b = [min(n, int(math.ceil(v / passo))) for v, n in ((x1, nx), (y1, ny), (z1, nz))]
        if all(bb > aa for aa, bb in zip(a, b)):
            occ[a[0]:b[0], a[1]:b[1], a[2]:b[2]] = True

    for _, p in pecas:
        for _lb, s, _c in p.items:
            b = s.BoundingBox()
            marca(b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
        for s in p.keepouts.values():
            b = s.BoundingBox()
            marca(b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
    r = gb.BOSS_D / 2
    for x, y in cfg.torres:
        marca(x - r, x + r, y - r, y + r, 0, iz)
    for nome, x, y, *_ in getattr(cfg, "m2", []):
        if nome.startswith("devkit"):
            marca(x - M2_TORRE / 2, x + M2_TORRE / 2, y - M2_TORRE / 2, y + M2_TORRE / 2, 0, mt.STANDOFF)
    for b in getattr(cfg, "_bosses", []):
        bb = b.BoundingBox()
        marca(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)
    for x0, y0, lx, ly, h, _ in cfg.bercos:
        marca(x0, x0 + lx, y0, y0 + ly, 0, h)
    w = gb.TOL + gb.LIP_W  # aba da tampa junto das paredes
    for a in ((0, w, 0, iy), (ix - w, ix, 0, iy), (0, ix, 0, w), (0, ix, iy - w, iy)):
        marca(*a, iz - gb.LIP_H, iz)
    return occ


def _maior_caixa(livre, passo):
    """Maior caixa vazia (volume) na grade: para cada faixa de z, o maior retângulo livre em planta."""
    import numpy as np
    nx, ny, nz = livre.shape
    best = (0.0, None)
    acc = {}
    for z0 in range(nz):
        m = np.ones((nx, ny), dtype=bool)
        for z1 in range(z0, nz):
            m &= livre[:, :, z1]
            if not m.any():
                break
            h = z1 - z0 + 1
            # maior retângulo de uns: histograma por coluna
            alt = np.zeros(ny, dtype=int)
            for i in range(nx):
                alt = np.where(m[i], alt + 1, 0)
                pilha = []
                for j in range(ny + 1):
                    a = alt[j] if j < ny else 0
                    ini = j
                    while pilha and pilha[-1][1] >= a:
                        ini, aa = pilha.pop()
                        area = aa * (j - ini)
                        if area * h > best[0]:
                            best = (area * h, (i - aa + 1, i + 1, ini, j, z0, z1 + 1))
                    pilha.append((ini, a))
    return best


def vazios(cfg, pecas, n=3, passo=2.0):
    """As n maiores caixas vazias da cavidade (sem sobreposição): volume em cm³ e limites em mm."""
    occ = _ocupacao(cfg, pecas, passo)
    livre = ~occ
    out = []
    for _ in range(n):
        v, c_ = _maior_caixa(livre, passo)
        if not c_:
            break
        i0, i1, j0, j1, k0, k1 = c_
        livre[i0:i1, j0:j1, k0:k1] = False
        out.append((v * passo ** 3 / 1000.0, tuple(t * passo for t in (i0, i1, j0, j1, k0, k1))))
    return out


def _criticas(variantes, criticas, f):
    """Linhas da tabela de folgas críticas: uma coluna por variante (rotulo, cfg, pecas, casco, tampa)."""
    lin = []
    for rot, nome in criticas:
        vals = []
        for _r, cf, pc, ca, ta in variantes:
            m = _medir(cf, pc, ca, ta, 40.0, so=nome)
            ok_ = (lambda n_: n_.startswith(nome)) if nome.endswith("_") else (lambda n_: n_ == nome)
            cand = [(k_, v_) for k_, v_ in m.items() if ok_(k_[0]) or ok_(k_[1])]
            if not cand:
                vals.append("—")
                continue
            k, v = min(cand, key=lambda kv: kv[1][0])
            o = k[1] if ok_(k[0]) else k[0]
            ol = v[2] if ok_(k[0]) else v[1]
            vals.append(f"{f(v[0])} (`{o}.{ol}`{', tecla no fundo' if v[3] == 'fundo' else ''})")
        lin.append(f"| {rot} | " + " | ".join(vals) + " |")
    return lin


CONECTORES = ("rj45", "usb_a_", "hdr40_", "usbc_", "fpc", "poe_", "jmp_", "spk_", "sh4_", "sh2_", "microsd")


def sobre_conectores(pecas):
    """Para cada conector da DEV-KIT: o que fica acima dele em planta e a folga na vertical."""
    dev = next(p for _, p in pecas if p.name == "devkit")
    out = []
    for pref in CONECTORES:
        its = [s.BoundingBox() for lb, s, _ in dev.items if lb.startswith(pref) and "lingua" not in lb]
        if not its:
            continue
        best = None
        for cb in its:
            prisma = box(cb.xlen, cb.ylen, 100.0, cb.xmin, cb.ymin, cb.zmax)  # tudo o que fica acima, em planta
            for sp, p in pecas:
                if p.name in ("devkit", "porcas_fundo"):
                    continue
                for lb, s, _ in p.items:
                    b = s.BoundingBox()
                    if not _sobre(b, cb) or b.zmax <= cb.zmax:
                        continue
                    i = s.intersect(prisma)
                    if i.Volume() > 1e-3:
                        d = i.BoundingBox().zmin - cb.zmax
                        if best is None or d < best[0]:
                            best = (d, f"{p.name}.{lb}")
        out.append((pref.rstrip("_"), best))
    return out


def _degrau(cfg, pecas):
    """Quanto a tampa poderia descer atrás do canal (tampa em degrau) mantendo 2,0 entre o que vai nela e o que fica
    embaixo, e entre a face de baixo da tampa e o que fica no fundo."""
    ya = cfg.canal[3]
    iz = cfg.inner[2]
    cima = [(lb, s.BoundingBox()) for sp, p in pecas if sp.tampa and p.name in ("oled", "funcao_1", "funcao_2", "funcao_3",
                                                                                "alto_falante") for lb, s, _ in p.items]
    baixo = [(f"{p.name}.{lb}", s.BoundingBox()) for sp, p in pecas if not sp.tampa and not p.name.startswith("porcas_")
             for lb, s, _ in p.items if s.BoundingBox().ymax > ya]
    m = (iz - max(b.zmax for _, b in baixo), "face de baixo da tampa × " + max(baixo, key=lambda t_: t_[1].zmax)[0])
    for _, a in cima:
        for nb, b in baixo:
            if _sobre(a, b) and a.zmin >= b.zmax and a.zmin - b.zmax < m[0]:
                m = (a.zmin - b.zmax, nb)
    return m[0] - MXF_ALVO, m[1]


def _razao_vazio(cfg, bx, deg):
    x0, x1, y0, y1, z0, z1 = bx
    ya = cfg.canal[3]
    d = peca(cfg, "devkit")
    if y0 >= d.y - 1.0:
        return ("atrás da DEV-KIT, junto da parede de trás", f"a torre do canto de trás à esquerda fica a {f2(MXF_ALVO)} do "
                "canto da DEV-KIT e leva a parede de trás junto; a faixa atrás da placa sobra")
    if y0 >= ya - 4.0 and z0 >= 18.0:
        return ("sob a tampa, sobre a faixa das portas e atrás da OLED", "a faixa sobre a RJ45 e as USB-A fica sem módulo "
                "(regra); atrás da OLED a tampa tem mais área que os módulos")
    if x0 >= d.x - 1.0:
        return ("à direita da DEV-KIT, atrás do bloco, sob as funções", "área do fundo que sobra: a largura vem do "
                "joystick + bloco e a profundidade do bloco + DEV-KIT")
    if y0 >= ya - 4.0:
        return ("sobre a DEV-KIT, sob a OLED, as funções e o alto-falante", "tampa plana: a altura vem do bloco das "
                "teclas, e sobre a DEV-KIT os componentes são baixos. Uma tampa em degrau atrás do canal poderia descer "
                f"{f2(round(deg[0], 1))} (limite: `{deg[1]}`)")
    if y1 <= ya + 1.0:
        return ("sob a fileira de trás do bloco e sob o encoder", f"a placa perfurada é uma só, em {f2(16.6)}, por causa "
                "da LiPo sob a fileira da frente; sob a de trás fica só o multiplexador, e o encoder fica na tampa")
    return ("no fundo, entre módulos", "área do fundo que sobra")


def relatorio_mx_funda(cfg, pecas):
    zt = cfg.inner[2] + LID
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = f2
    ix, iy, iz = cfg.inner
    W, FL = mt.WALL, mt.FLOOR
    ox, oy, oz = ix + 2 * W, iy + 2 * W, iz + LID + FL
    fm = cfg.folgas_medidas
    criticas = (("RJ45", "rj45"), ("USB-A", "usb_a"), ("DEV-KIT (P4)", "devkit"), ("LiPo (célula)", "lipo"),
                ("LiPo (reserva de inchaço)", "lipo_reserva"), ("Multiplexador", "mux"), ("Jacks", "jack_"),
                ("Encoder", "ky040"), ("OLED", "oled"))
    vs = []
    for rot, fn in (("v2h", v2h_mx_largo), ("v2i", v2i_mx_folgada)):
        c_ = fn()[0]
        c_, p_, ca_, ta_ = montar(c_)
        vs.append((rot, c_, p_, ca_, ta_))
    vs.append(("v2j", cfg, pecas, cfg._casco, cfg._tampa))
    d = peca(cfg, "devkit")
    lin_t = _criticas(vs, criticas, f)
    baixo = sorted(((v[0], a, b, v) for (a, b), v in fm.items() if v[0] < MXF_ALVO), key=lambda t_: t_[0])
    capas = [t_ for t_ in baixo if t_[1].startswith("tecla_")]
    sob = ([f"| capa × capa e capa × poço da tampa ({len(capas)} pares) | {f(min(t_[0] for t_ in capas))} | o vão de 0,6 do "
            "arranjo pedido |"] if capas else [])
    sob += [f"| `{a}.{v[1]}` × `{b}.{v[2]}` | {f(d)}{' (tecla no fundo)' if v[3] == 'fundo' else ''} | "
            f"{_exc(a, b, EXC_MXF) or ('**abaixo de 1,5**' if d < MXF_MIN else 'entre 1,5 e 2,0')} |" for d, a, b, v in baixo
            if not a.startswith("tecla_")]
    par = acesso_parafusos(cfg, pecas)
    sol = acesso_solda(pecas)
    lp = next(p for _, p in pecas if p.name == "lipo")
    lb_ = lp.keepouts["inchaco"].BoundingBox()
    xa, xb, ya, yb = cfg.canal
    za, zb_ = cfg.canal_z
    # canal: fios que descem da tampa (o bloco vai com ela) até o header
    fios = [("Teclas: 7 sinais, GND e 3,3 V da placa perfurada ao multiplexador", 9), ("OLED (I2C): VCC, GND, SDA, SCL", 4),
            ("3 funções: 3 sinais, VCC e GND em comum", 5), ("Encoder: CLK, DT, SW, VCC, GND", 5),
            ("Alto-falante: 2 fios", 2)]
    n = sum(k for _, k in fios)
    a1 = math.pi / 4 * MXJ_FIO_D ** 2
    areq = n * a1 / MXJ_OCUP
    dv = next(p for _, p in pecas if p.name == "devkit")
    zdp = dv.keepouts["hdr40_dupont"].BoundingBox().zmax  # fiação soldada nos pinos: ponta do pino + folga da solda
    hcan = zb_ - zdp
    wreq = areq / hcan
    vz = vazios(cfg, pecas, 3, 1.0)
    deg = _degrau(cfg, pecas)
    ob, ky = _bb(peca(cfg, "oled")), _bb(peca(cfg, "ky040"))
    fx = max(_bb(peca(cfg, f"funcao_{i}")).xmax for i in (1, 2, 3))
    af = _bb(peca(cfg, "alto_falante"))
    conn = sobre_conectores(pecas)
    d = peca(cfg, "devkit")
    linhas = [
        "## v2j: a DEV-KIT atrás do bloco, caixa funda e quase quadrada", "",
        f"- **Caixa:** externo **{f(ox)} × {f(oy)} × {f(oz)}** (L × P × A); cavidade {f(ix)} × {f(iy)} × {f(iz)}. "
        f"L/P = **{ox / oy:.2f}**".replace(".", ",") + " (v2h: 127 × 110,5; v2i: 207,66 × 112).",
        f"  - Largura: joystick (27) + {f(MXF_ALVO)} + torre da esquerda do bloco (Ø7,4) + {f(MXF_ALVO)} + bloco (placa "
        f"perfurada de 85,5) + {f(MXF_ALVO)} da parede.",
        f"  - Profundidade: torres da frente do bloco ({f(MXF_ALVO)} da parede) + bloco + {f(MXF_ALVO)} + DEV-KIT (56) + "
        f"{f(iy - d.y)}: a torre do canto de trás à esquerda (Ø7, centro a {f(MXJ_TORRE_C)} das paredes) fica a "
        f"{f(MXF_ALVO)} do canto arredondado da placa.",
        f"  - Altura igual à v2h/v2i: a LiPo (12 + 1 de reserva) fica sob a fileira da frente e a placa perfurada em "
        f"{f(g.zp - P_T)}–{f(g.zp)} deixa {f(MXF_ALVO)} entre a reserva e as cabeças dos M2.",
        f"  - O que impede o quadrado (faltam {f(oy - ox)}): a DEV-KIT não pode ir sob o bloco (o header de 40 pinos e "
        "os conectores das bordas ficariam sob as teclas) nem ao lado dele (seria a v2i), e a torre do canto de trás à "
        f"esquerda tem de ficar atrás da placa. Quadrado só com {f(oy)} de largura ou {f(oy - ox)} a menos de fundo.",
        f"- **Chave:** {MXF_NOME}, com as teclas da v2i (fileira de trás larga, 32,74 / 21,94, um poço só, vão de 0,6, "
        "placa das chaves preta).",
        "",
        *_redragon(cfg, pecas, f),
        "### Arranjo", "",
        "- **DEV-KIT: girada 180°, atrás do bloco.** USB-A e RJ45 na parede da esquerda, atrás da coluna do joystick e do "
        "encoder, com aberturas na parede; o header de 40 pinos na borda da frente, logo atrás do bloco; as USB-C "
        "(fechadas, por dentro) na borda de trás.",
        "  - Girada 0° (portas na parede da direita): o header fica na borda de trás. A faixa sobre ele (com os fios) "
        "não pode ter módulo, e a fileira OLED + funções (33,5) mais o alto-falante (20) já ocupam os 56 da placa: a "
        "caixa ficaria cerca de 9 mais funda.",
        "  - Girada 90° ou −90° (portas na parede de trás ou da frente): os 88 da placa ficam no sentido da "
        "profundidade e a caixa passa de 160 de fundo; com as portas para a frente, elas dariam no bloco.",
        "  - Girada 180°: o header fica logo atrás do bloco, sob o canal de fios que a tampa já precisa; nada da tampa "
        "passa sobre a RJ45, as USB-A ou o header.",
        "- **Tampa:** joystick na frente à esquerda (polegar), encoder atrás dele, teclas na frente à direita. Atrás das "
        f"teclas, o canal de fios; atrás dele, a fileira alinhada OLED + 3 funções ({f(MXJ_VAO)} entre os módulos; a "
        "área visível da OLED e as capas no mesmo eixo) e o alto-falante 2030 atrás das funções, grade do tamanho "
        "dele. Áreas da tampa sem módulo:",
        f"  - faixa sobre as portas, atrás do encoder: {f(round(ob.xmin))} × {f(round(iy - ky.ymax))} (regra: nada "
        "sobre a RJ45 e as USB-A);",
        f"  - atrás da OLED: {f(round(ob.xmax - ob.xmin))} × {f(round(iy - ob.ymax))};",
        f"  - à direita das funções e do alto-falante: {f(round(ix - fx))} × {f(round(af.ymin - ob.ymin))} e "
        f"{f(round(ix - af.xmax))} × {f(round(iy - af.ymin))}.",
        "  - A profundidade vem da DEV-KIT (56,8) e não dos módulos da tampa: atrás do canal sobram cerca de "
        f"{f(round(ix - ob.xmin))} × {f(round(iy - ob.ymin))} para OLED, 3 funções e alto-falante.",
        f"- **Bloco:** 4 torres da tampa com porca presa (M2 × 10 de baixo): 2 na frente, 1 à esquerda (entre o "
        "joystick e o encoder) e 1 atrás à direita; nenhuma sobre o header. A placa perfurada e a placa das chaves "
        "têm um recorte na frente à direita para a torre do canto.",
        "- **Fundo:** LiPo sob a fileira da frente; TDA1308 ao lado dela, sob a tecla 7; HW-189 na parede da esquerda e "
        "MH-CD42 atrás dela, sob o joystick e o encoder; multiplexador sob a fileira de trás, na frente do header; "
        "jacks na parede da direita, sob a borda de trás do bloco; PCM5102 atrás do bloco, à direita da DEV-KIT; "
        "gangorra na parede da direita, atrás da PCM5102.",
        "",
        "### Conectores da DEV-KIT: o que fica acima de cada um", "",
        "| Conector | Acima dele (em planta) | Folga na vertical |", "| --- | --- | --- |",
        *[f"| {k} | {'nada' if b is None else '`' + b[1] + '`'} | {'—' if b is None else f(b[0])} |" for k, b in conn],
        "",
        "Medido no sólido de cada peça, não na caixa envolvente. Nada da tampa nem do bloco fica sobre a RJ45, as USB-A "
        "ou o header. Os conectores que não usamos (FPC, SH, microSD) e as USB-C de dentro ficam sob a OLED, as funções "
        "ou o alto-falante, com a folga na vertical da tabela; com a tampa aberta, tudo fica livre.",
        "",
        "### Folgas críticas (menor folga entre corpos)", "",
        "| Par | v2h | v2i | v2j |", "| --- | --- | --- | --- |",
        *lin_t,
        "",
        "Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes e tampa entram como corpos.",
        "",
        f"### Pares abaixo de {f(MXF_ALVO)} na v2j", "",
        "| Par | Folga | Por quê |", "| --- | --- | --- |",
        *sob,
        "",
        "### Canal de fios", "",
        f"- **Onde:** sobre o header de 40 pinos, entre a placa perfurada e a fileira OLED + funções: x {f(xa)}–{f(xb)}, "
        f"y {f(ya)}–{f(yb)} ({f(yb - ya)} de largura), z {f(za)}–{f(zb_)} (exclusão na checagem: nada entra nele).",
        f"- **Fios que descem da tampa por ele** (o bloco e os módulos vão com a tampa):",
        *[f"  - {t}: {k}" for t, k in fios],
        f"  - total: **{n} fios**. Os do fundo (multiplexador 7, joystick 5, PCM5102 5, MIDI 2, 5 V e GND 2) chegam ao "
        "header pelo fundo, pelos lados, sem subir no canal.",
        f"- **Cálculo:** fio 26 AWG de silicone, Ø{f(MXJ_FIO_D)} (valor típico de catálogo; não verificado), "
        f"{f(a1)} mm² cada; ocupação {f(MXJ_OCUP)} (feixe solto; não verificado) → seção necessária "
        f"{n} × {f(round(a1, 2))} / {f(MXJ_OCUP)} = **{f(round(areq, 1))} mm²**.",
        f"  - Ao longo do header os fios correm em x acima da fiação soldada nos pinos (ponta do pino + folga da solda, "
        f"até {f(round(zdp, 2))}): altura livre {f(round(hcan, 1))} → largura "
        f"mínima {f(round(areq, 1))} / {f(round(hcan, 1))} = **{f(round(wreq, 1))}**. O canal tem {f(yb - ya)}: o header "
        f"(5,08) e {f(MXF_ALVO)} de cada lado.",
        f"  - Na descida (seção em planta) há {f(round((xb - xa) * (yb - ya)))} mm² para {f(round(areq, 1))}.",
        "",
        "### Maiores vazios internos", "",
        "Caixas vazias calculadas numa grade de 1 mm sobre as caixas envolventes de cada sólido e de cada exclusão "
        "(fios, plugues, reserva de inchaço, canal); a de cima não conta na de baixo.", "",
        "| # | Volume | Tamanho (x × y × z) | Onde | Por que existe |", "| --- | --- | --- | --- | --- |",
        *[f"| {i + 1} | {f(round(v, 1))} cm³ | {f(b[1] - b[0])} × {f(b[3] - b[2])} × {f(b[5] - b[4])} (x {f(b[0])}–{f(b[1])}, "
          f"y {f(b[2])}–{f(b[3])}, z {f(b[4])}–{f(b[5])}) | {_razao_vazio(cfg, b, deg)[0]} | {_razao_vazio(cfg, b, deg)[1]} |"
          for i, (v, b) in enumerate(vz)],
        "",
        "Nenhum dos três diminui a caixa se for preenchido: a largura vem do joystick + bloco, a profundidade do bloco + "
        "DEV-KIT + torre, a altura do bloco com a LiPo embaixo. O que diminuiria: uma tampa em degrau atrás do canal "
        f"({f(round(deg[0], 1))} mais baixa ali) ou uma LiPo mais fina sob o bloco.",
        "",
        "### Montagem à mão", "",
        f"- **Soldas sob a placa perfurada:** nada colado por baixo; o mais perto de um terminal é {sol[1]}, a "
        f"{f(sol[0])}.",
        "- **Chave de fenda (distância do eixo do parafuso até o que está mais perto no caminho da chave; cantos com a "
        "tampa fechada, DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo). Passa uma haste de "
        "diâmetro até o dobro desse número:**",
        *[f"  - {n_} (x {f(x)}, y {f(y)}): {f(dd + 3.0)} até `{o}`" if o else f"  - {n_} (x {f(x)}, y {f(y)}): livre"
          for n_, x, y, dd, o in par],
        f"- **LiPo:** sai e entra por cima com a tampa aberta (o bloco vai com a tampa). Reserva de inchaço em x "
        f"{f(lb_.xmin)}–{f(lb_.xmax)}, y {f(lb_.ymin)}–{f(lb_.ymax)}.",
        "- **DEV-KIT:** entra de cima, reta: as portas ficam a 0,5 da parede, atrás das aberturas, sem passar por elas.",
        "",
        *_tabela_m2(cfg),
        "### Ordem de montagem", "",
        "1. Imprimir caixa, tampa (com as 4 torres do bloco), placa das chaves (PETG preto), 4 espaçadores e as 7 capas.",
        "2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres dos cantos e 4 nos pilares da DEV-KIT, 4 nas "
        "torres da tampa.",
        "3. Placa perfurada: soldar os 10 kΩ, os 4 resistores da borda da frente e o 33 Ω por baixo.",
        "4. Chaves na placa das chaves (recorte 14,0); os 4 espaçadores; descer a perfurada com os 3 pinos de cada chave "
        "nos furos; virar e soldar. Soldar os 9 fios das teclas na borda de trás da perfurada.",
        "5. Fundo: HW-189 no berço, MH-CD42, LiPo (ainda sem ligar), TDA1308, multiplexador com fita; jacks e gangorra na "
        "parede da direita com as porcas.",
        "6. DEV-KIT de cima nos pilares (4 × M2 × 6), portas contra as aberturas da esquerda; PCM5102 à direita dela. "
        "Fios do fundo até o header pelos lados.",
        "7. Tampa de cabeça para baixo: joystick, encoder, OLED, funções e alto-falante; o bloco sobre as 4 torres, "
        "4 × M2 × 10 pela placa perfurada até as porcas.",
        "8. Com a tampa em pé atrás da caixa, os fios da tampa descem pelo canal até o header e os 9 das teclas até o "
        "multiplexador; ligar a LiPo no MH-CD42.",
        "9. Fechar a tampa, 4 × M2 × 8 nos cantos, de cima; encaixar as capas nas hastes.",
        "",
        "### Não verificado", "",
        "- Medidas dos módulos sem desenho: multiplexador (≈ 40,5 × 17,6), TDA1308 (20 × 20 de um anúncio parecido), "
        "MH-CD42 e HW-189; as folgas deles valem para esses envelopes.",
        f"- Diâmetro do fio ({f(MXJ_FIO_D)}) e a ocupação do feixe ({f(MXJ_OCUP)}) do cálculo do canal.",
        "- Aberturas da RJ45 e das USB-A na parede: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o "
        "plugue na peça.",
        "- As outras pendências da chave e da capa são as da v2h (abaixo).",
        "",
    ]
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


def v2j_mx_funda():
    c, _ = v2_coluna_alinhada(montagem_zt(MXL_ZT).base)
    peca(c, "ky040").build = ky040_fios_por_baixo
    ix0, iy0, iz = c.inner
    lay = layout_mx_fundo()
    W = MXJ_W
    lay.placa_menos = [(W - 4.5 - 3.5 - MXF_ALVO - MXJ_X0, -7.0, 90.0, 10.0 - MXJ_Y0)]  # torre do canto da frente à direita
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    xn = W - 4.5 - 3.5 - MXF_ALVO - MXJ_X0  # o quadro também passa longe dela
    lay.quadro[0] = (-m, tc.PLACA_Y[0], xn, B_YMAX + m, 2.0)
    lay.quadro.append((xn - 1.0, 10.0 - MXJ_Y0, B_XMAX + m, B_YMAX + m, 2.0))
    t = peca(c, "tecla_1")
    t.x, t.y = MXJ_X0, MXJ_Y0
    # DEV-KIT girada 180°: USB-A e RJ45 na parede da esquerda, header de 40 pinos na borda da frente, logo atrás do
    # bloco (global = (X − xl, Y − yl))
    zt = iz + LID
    g = mxgeo(zt, lay)
    yb = MXJ_Y0 + B_YMAX + 2.0  # aresta de trás da placa perfurada
    X = dk.LEN_OVER_PORTS + mt.GAP
    Y = yb + MXF_ALVO + dk.PCB_W
    d = peca(c, "devkit")
    d.x, d.y, d.rz = X, Y, 180
    # torre do canto de trás à esquerda a 2,0 do canto arredondado (R3) da DEV-KIT
    rt, rc = gb.BOSS_D / 2, dk.PCB_R
    xc, yc_ = X - dk.PCB_L + rc, Y - rc  # centro do arco do canto
    yt = yc_ + math.sqrt((rt + rc + MXF_ALVO) ** 2 - (xc - MXJ_TORRE_C) ** 2)
    D = round(yt + MXJ_TORRE_C, 2)
    c.inner = (W, D, iz)
    c.torres = [(4.5, 4.5), (W - 4.5, 4.5), (MXJ_TORRE_C, D - MXJ_TORRE_C), (W - 4.5, D - 4.5)]
    bloco_mx(c, lay)
    # aberturas da RJ45 e das USB-A na parede da esquerda: a face de cada porta + TOL por lado
    zp = d.z + dk.PCB_T
    for nome, yl_, w_, h_ in (("rj45", dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), ("usb_a_0", dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                              ("usb_a_1", dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)):
        c.recortes_extra.append(gb.porta_parede(c, "-x", (0.0, Y - yl_, zp + h_ / 2), w_ + 2 * gb.TOL, h_ + 2 * gb.TOL,
                                                f"porta_{nome}"))
    # canal de fios sobre o header: da placa perfurada até a frente das funções, do header até 0,5 da tampa
    hx0, hx1 = X - dk.HDR_X0 - dk.HDR_LEN, X - dk.HDR_X0
    hy1 = Y - dk.HDR_Y0  # trás do header
    ca = (hx0 - MXF_ALVO, hx1 + MXF_ALVO, yb + MXF_ALVO, hy1 + MXF_ALVO)
    zc0 = d.z + dk.PCB_T + dk.HDR_BODY_H
    zd = d.z

    def devkit_v2j():
        p = dk.build()
        xa, xb, ya, yb_ = ca
        p.keepout("canal_fios", box(xb - xa, yb_ - ya, iz - 0.5 - zc0, X - xb, Y - yb_, zc0 - zd))
        for k, (yc, w, h) in {"rj45": (dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), "usb_a_0": (dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                              "usb_a_1": (dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)}.items():
            p.keepout(f"{k}_plugue", box(30.0, w - 2.0, h - 2.0, dk.LEN_OVER_PORTS + mt.GAP + mt.WALL + 0.5, yc - w / 2 + 1.0, dk.PCB_T + 1.0))
        return p
    d.build = devkit_v2j
    # fileira atrás do canal: OLED à esquerda (sobre a DEV-KIT), as 3 funções à direita, pinos para a frente (canal)
    yl = hy1 + MXF_ALVO  # frente dos módulos
    pz = peca(c, "funcao_1").z
    sx, sy = tact12_module.SW_X0 + tact12_module.SW / 2, tact12_module.W - tact12_module.SW / 2
    va = oled13.build().anchors["va_centro"]
    o = peca(c, "oled")
    o.rz = 180
    xr = X - dk.RJ45_X0 + MXF_ALVO + 0.3  # 2 da RJ45 em planta
    _pos(c, "oled", x=xr, y=yl)
    ob = _bb(o)
    cy = o.y - va[1]  # rz=180: a área visível fica em y = Y − va_y
    x = ob.xmax + MXJ_VAO
    for i in range(3):
        f_ = peca(c, f"funcao_{i + 1}")
        f_.rz, f_.z = 90, pz
        f_.x, f_.y = 0.0, 0.0
        b = _bb(f_)
        # rz=90: a capa fica em (X − sy, Y + sx); o centro da capa no eixo da OLED
        f_.y = cy - sx
        b = _bb(f_)
        f_.x += x - b.xmin
        x = _bb(f_).xmax + MXJ_VAO
    dy = yl - min(_bb(peca(c, n_)).ymin for n_ in ("oled", "funcao_1", "funcao_2", "funcao_3"))
    for n_ in ("oled", "funcao_1", "funcao_2", "funcao_3"):  # a fileira inteira fora do canal
        peca(c, n_).y += max(dy, 0.0)
    # alto-falante atrás das funções, cabo para a direita
    fb = _bb(peca(c, "funcao_1"))
    alto_falante(c, 0.0, 0.0, 0)
    a = peca(c, "alto_falante")
    _pos(c, "alto_falante", x=fb.xmin, y=max(_bb(peca(c, f"funcao_{i}")).ymax for i in (1, 2, 3)) + MXF_ALVO)
    # fundo
    hw = c.bercos[0]  # HW-189 como na v2i, no berço da base
    _pos(c, "mhcd42", x=MXF_ALVO, rz=-90, y=hw[1] + hw[3] + MXF_ALVO)
    lp = _pos(c, "lipo", x=_bb(peca(c, "ky023")).xmax + MXF_ALVO, y=1.5)
    lp.y += 1.0  # a célula a 2,5 da parede (a reserva de inchaço a 1,5)
    yc0 = lp.y + 1.0 + MXF_ALVO  # atrás da reserva de inchaço
    # TDA1308 ao lado da LiPo, sob a tecla 7, perto dos jacks (a torre do canto da frente fica na frente dele)
    _pos(c, "tda1308", x=_bb(lp).xmax + MXF_ALVO, y=4.5 + 3.5 + MXF_ALVO)
    c.pecas[:] = [p for p in c.pecas if p.nome != "mux"]
    c.pecas.append(P("mux", mux_chao, 0, 0, 0, rz=90, grupo="controles"))
    _pos(c, "mux", xmax=MXJ_X0 + lay.r33[0] - 10.16 - MXF_ALVO, y=yc0)  # à esquerda do 33 Ω
    # áudio: jacks na parede da direita, sob a borda de trás do bloco; PCM5102 atrás do bloco; gangorra na parede
    # da direita, atrás da PCM5102
    for nome, y_ in (("jack_audio", yc0), ("jack_midi", None)):
        j = peca(c, nome)
        j.rz = 90
        if y_ is None:
            y_ = _bb(peca(c, "jack_audio")).ymax + MXF_ALVO
        _pos(c, nome, xmax=W + 5.5, y=y_)
    xpil = X - dk.HOLE_INSET + M2_TORRE / 2  # pilar da DEV-KIT (Ø7,4) passa 0,2 da borda da placa
    _pos(c, "pcm5102", rz=90, x=xpil + MXF_ALVO, y=_bb(peca(c, "jack_midi")).ymax + MXF_ALVO)
    _pos(c, "chave", rz=90, xmax=W + 6.0, y=_bb(peca(c, "pcm5102")).ymax + MXF_ALVO)
    c.m2 = fixacoes_m2(c, lay)
    c.pecas.append(P("porcas_tampa", lambda: porcas_m2(c.m2, True), 0, 0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("porcas_fundo", lambda: porcas_m2(c.m2, False), 0, 0, 0, grupo="placa"))
    c.fixacao = fixar_m2
    c.mx_rel = relatorio_mx_funda
    c.folga_min = MXF_MIN
    c.explodir = True
    c.canal = ca
    c.canal_z = (zc0, iz - 0.5)
    c.stl_caixa = True
    c.notas[:] = [n for n in c.notas if not n.startswith(("Alto-falante preso", "Encoder na coluna"))]
    c.notas.append("Encoder na coluna da esquerda, atrás do joystick, com o eixo alinhado ao stick; funções e OLED numa "
                   "fileira atrás do canal de fios; alto-falante sob a tampa, atrás das funções, tocando para cima por "
                   "uma grade.")
    c.notas.append("DEV-KIT girada 180°, atrás do bloco: USB-A e RJ45 na parede da esquerda, o header de 40 pinos na "
                   "borda da frente, sob o canal de fios; nada sobre a RJ45, as USB-A e o header.")
    return c, (f"Como a v2i com a {MXF_NOME}, numa caixa funda e quase quadrada: a DEV-KIT passa para trás do bloco, "
               "girada 180°, com USB-A e RJ45 na parede da esquerda e o header de 40 pinos logo atrás das teclas, "
               "sob o canal de fios; OLED e funções numa fileira atrás do canal, alto-falante atrás das funções.")


# ------------------------------------------------------------------ v2k-14-teclas: um segundo bloco de 7 sobre a DEV-KIT
SMXK = Spec(
    "mx_14",
    "v2k: a v2i com um segundo bloco de 7 teclas MX sobre a DEV-KIT; portas atrás do bloco, header no canal entre os blocos",
    {
        "projeto": "parâmetro de projeto",
        "modelo": "CD74HC4067: C0–C6 graus 1–7 e C9 divisor da bateria (parts/teclas.py e plano do modelo 3D)",
    },
)
MXK_D = SMXK.d("CAVIDADE_Y", 108.0, "projeto", "a da v2i: bloco + fileira OLED/funções atrás dele; alto-falante atrás do encoder")
MXK_FIOS_TAMPA = SMXK.d("FIOS_TAMPA", 16, "projeto", "OLED 4 + funções 5 + encoder 5 + alto-falante 2, da tampa ao header", unit="fios")
MXK_FIOS_BLOCO = SMXK.d("FIOS_BLOCO", 9, "projeto", "por bloco: 7 sinais, GND e 3,3 V até o multiplexador", unit="fios")
MXK_CANAIS = {1: "C0", 2: "C1", 3: "C2", 4: "C3", 5: "C4", 6: "C5", 7: "C6",
              8: "C7", 9: "C8", 10: "C10", 11: "C11", 12: "C12", 13: "C13", 14: "C14"}


def layout_mx_14(n):
    """Bloco da v2k: torres da tampa na frente (2) e atrás (2), nenhuma do lado do canal. Bloco 1: as de trás à
    esquerda (a OLED fica atrás à direita); bloco 2: 7 pull-ups só, sem os resistores da borda e sem o 33 Ω."""
    lay = layout_mx_folgado()
    lay.nome = f"mx_14_{n}"
    r = M2_TORRE / 2
    yf, yp = -(MXF_ALVO + r), B_YMAX + MXF_ALVO + r
    xb = 24.0 if n == 1 else 78.0
    lay.postes = ((17.5, yf), (70.0, yf), (8.0, yp), (xb, yp))
    lay.postes_dir = ((-1, 0), (1, 0), (0, 1), (0, 1))
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    lay.quadro = [(-m, tc.PLACA_Y[0], B_XMAX + m, B_YMAX + m, 2.0),
                  (13.5, yf - r, 21.5, 0.0, 1.5), (66.0, yf - r, 74.0, 0.0, 1.5),
                  (4.0, B_YMAX, 12.0, yp + r, 1.5), (xb - 4.0, B_YMAX, xb + 4.0, yp + r, 1.5)]
    lay.placa_mais = [(13.5, yf - 3.0, 21.5, tc.PLACA_Y[0] + 1.0), (66.0, yf - 3.0, 74.0, tc.PLACA_Y[0] + 1.0),
                      (4.0, B_YMAX + 1.7, 12.0, yp + 3.0), (xb - 4.0, B_YMAX + 1.7, xb + 4.0, yp + 3.0)]
    if n == 2:
        lay.resistores, lay.r33, lay.r10k_n = [], None, 7
        lay.parafusos_txt = "4 parafusos M2 × 10 de baixo até as porcas presas nas torres da tampa"
    return lay


def bloco_mx_2(c, lay, x0, y0):
    """Segundo bloco MX (teclas 8–14), igual ao primeiro, com peças e poço próprios."""
    zt = c.inner[2] + LID
    zp = mxgeo(zt, lay).zp
    rj = (tc.PLACA_X[1] + 0.5, B_YMAX + 2.5)  # sem recorte
    for g in tc.GRAUS:
        c.pecas.append(P(f"tecla_{g + 7}", (lambda g=g: mxtecla(g, zt, lay)), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("quadro_teclas_2", lambda: mxquadro(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("chaves_teclas_2", lambda: mxchaves(zt, lay), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("placa_teclas_2", lambda: bplaca(zt, rj, lay, zp), x0, y0, 0, tampa=True, grupo="controles"))
    c.recortes_extra.append(gb.Recorte("tampa", bpoco(zt, lay).moved(cq.Location(cq.Vector(x0, y0, 0))), "poco_teclas_2"))
    c.ignorar.append(("placa_teclas_2", "chaves_teclas_2"))
    c.bloco2_xy, c.bloco2_lay = (x0, y0), lay
    return c


def _sob_bloco2(pecas):
    """Menor folga na vertical entre o 2º bloco e o que fica embaixo dele na DEV-KIT (sólido a sólido, em planta)."""
    dev = next(p for _, p in pecas if p.name == "devkit")
    bl = [(f"{p.name}.{lb}", s) for _, p in pecas if p.name in ("placa_teclas_2", "chaves_teclas_2") for lb, s, _ in p.items]
    best = (99.0, "", "")
    for lb, s, _ in dev.items:
        cb = s.BoundingBox()
        prisma = box(cb.xlen, cb.ylen, 100.0, cb.xmin, cb.ymin, cb.zmax)
        for nb, sb in bl:
            b = sb.BoundingBox()
            if not _sobre(b, cb) or b.zmax <= cb.zmax:
                continue
            i = sb.intersect(prisma)
            if i.Volume() > 1e-3 and i.BoundingBox().zmin - cb.zmax < best[0]:
                best = (i.BoundingBox().zmin - cb.zmax, f"devkit.{lb}", nb)
    return best


def _perto(pecas, nomes, rotulos):
    """Menor distância entre os itens das peças `nomes` e os itens da DEV-KIT com os rótulos dados."""
    dev = next(p for _, p in pecas if p.name == "devkit")
    alvo = [(lb, s) for lb, s, _ in dev.items if lb in rotulos]
    best = (99.0, "")
    for _, p in pecas:
        if p.name not in nomes:
            continue
        for lb, s, _ in p.items:
            for _la, a in alvo:
                if _bb_dist(s.BoundingBox(), a.BoundingBox()) < best[0]:
                    dd = _dist(s, a)
                    if 0 <= dd < best[0]:
                        best = (dd, f"{p.name}.{lb}")
    return best


def _razao_vazio_k(cfg, bx):
    x0, x1, y0, y1, z0, z1 = bx
    d = peca(cfg, "devkit")
    xd = d.x - dk.PCB_W
    x2 = cfg.bloco2_xy[0] - 3.5
    if x0 >= d.x - 2.0 and y0 >= cfg.bloco2_xy[1] + B_YMAX:
        return ("atrás do 2º bloco, à direita da DEV-KIT, do fundo à tampa", "o 2º bloco (85,5) é mais largo que a DEV-KIT "
                "(56): à direita dela, atrás do bloco, nada precisa de lugar; na tampa, ao lado da faixa das portas")
    if x0 >= x2 - 3.0 and z0 >= 5.0:
        return ("sob o 2º bloco, sobre a DEV-KIT", "a altura do 2º bloco é a do 1º (mesma tampa), que fica sobre a LiPo; "
                "sob ele, os componentes da DEV-KIT são baixos (FPC até 10,2)")
    if y0 >= cfg.bloco_xy[1] + B_YMAX and x1 <= xd + 1.0:
        return ("no fundo, atrás do 1º bloco, sob as funções e a OLED", "a profundidade vem da tampa (bloco + fileira "
                "OLED/funções atrás dele; alto-falante atrás do encoder); no fundo, atrás do bloco, só os jacks")
    if y1 <= cfg.bloco_xy[1] + 10.0:
        return ("na frente, sob a borda da frente dos blocos", "faixa das torres da frente dos blocos (a 2,0 da parede)")
    return ("no fundo, entre módulos", "área do fundo que sobra: a caixa vem da tampa")


def relatorio_mx_14(cfg, pecas):
    zt = cfg.inner[2] + LID
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = f2
    ix, iy, iz = cfg.inner
    W, FL = mt.WALL, mt.FLOOR
    ox, oy, oz = ix + 2 * W, iy + 2 * W, iz + LID + FL
    fm = cfg.folgas_medidas
    d = peca(cfg, "devkit")
    criticas = (("RJ45", "rj45"), ("USB-A", "usb_a"), ("DEV-KIT (P4)", "devkit"), ("LiPo (célula)", "lipo"),
                ("LiPo (reserva de inchaço)", "lipo_reserva"), ("Multiplexador", "mux"), ("Jacks", "jack_"),
                ("Encoder", "ky040"), ("OLED", "oled"), ("Placa perfurada do 2º bloco", "placa_teclas_2"))
    c_ = v2i_mx_folgada()[0]
    c_, p_, ca_, ta_ = montar(c_)
    lin_t = _criticas([("v2i", c_, p_, ca_, ta_), ("v2k", cfg, pecas, cfg._casco, cfg._tampa)], criticas, f)
    exc = dict(EXC_MXF)
    exc[("alto_falante", "paredes")] = ("é o fio do alto-falante (no modelo, um toco reto de 8 atrás do corpo); ele "
                                        "dobra. O corpo fica 8 mais longe da parede")
    baixo = sorted(((v[0], a, b, v) for (a, b), v in fm.items() if v[0] < MXF_ALVO), key=lambda t_: t_[0])
    capas = [t_ for t_ in baixo if t_[1].startswith("tecla_")]
    sob = ([f"| capa × capa e capa × poço da tampa ({len(capas)} pares, nos 2 blocos) | {f(min(t_[0] for t_ in capas))} | "
            "o vão de 0,6 do arranjo pedido |"] if capas else [])
    sob += [f"| `{a}.{v[1]}` × `{b}.{v[2]}` | {f(dd)}{' (tecla no fundo)' if v[3] == 'fundo' else ''} | "
            f"{_exc(a, b, exc) or ('**abaixo de 1,5**' if dd < MXF_MIN else 'entre 1,5 e 2,0')} |" for dd, a, b, v in baixo
            if not a.startswith("tecla_")]
    # 2º bloco: o que desce mais (terminais) e as contas de altura se ele ficasse sobre as portas
    ch2 = next(p for _, p in pecas if p.name == "chaves_teclas_2")
    zl = min(s.BoundingBox().zmin for lb, s, _ in ch2.items if lb == "terminal")
    dv = next(p for _, p in pecas if p.name == "devkit")
    topo_ = {lb: s.BoundingBox().zmax for lb, s, _ in dv.items}
    zw = cfg.canal_z[0]
    alt = [("USB-A (topo)", max(topo_["usb_a_0"], topo_["usb_a_1"])), ("RJ45 (topo)", topo_["rj45"]),
           ("fiação soldada no header (ponta do pino + folga da solda)", zw)]
    lin_h = [f"| {rot} | {f(round(z, 2))} | {f(round(z + MXF_MIN - zl, 2))} / {f(round(z + MXF_ALVO - zl, 2))} | "
             f"{f(round(oz + z + MXF_MIN - zl, 2))} / {f(round(oz + z + MXF_ALVO - zl, 2))} |" for rot, z in alt]
    sv = _sob_bloco2(pecas)
    pa = _perto(pecas, ("placa_teclas_2", "chaves_teclas_2", "quadro_teclas_2"), ("usb_a_0", "usb_a_1"))
    pr = _perto(pecas, ("placa_teclas_2", "chaves_teclas_2", "quadro_teclas_2"), ("rj45",))
    conn = sobre_conectores(pecas)
    par = acesso_parafusos(cfg, pecas)
    sol1, sol2 = acesso_solda(pecas), acesso_solda(pecas, "_2")
    lp = next(p for _, p in pecas if p.name == "lipo")
    lb_ = lp.keepouts["inchaco"].BoundingBox()
    xa, xb, ya, yb = cfg.canal
    za, zb_ = cfg.canal_z
    n, areq, wc = cfg.fios_canal
    n = int(n)
    a1 = math.pi / 4 * MXJ_FIO_D ** 2
    hcan = zb_ - za
    dx0, dx1, dy0, dy1 = cfg.descida
    a18 = 2 * MXK_FIOS_BLOCO * a1 / MXJ_OCUP
    vz = vazios(cfg, pecas, 3, 1.0)
    x2, y2 = cfg.bloco2_xy
    linhas = [
        "## v2k: 14 teclas, o 2º bloco sobre a DEV-KIT", "",
        f"- **Caixa:** externo **{f(ox)} × {f(oy)} × {f(oz)}** (L × P × A); cavidade {f(ix)} × {f(iy)} × {f(iz)}; "
        f"L/P = {ox / oy:.2f}".replace(".", ",") + " (v2i: 207,66 × 112 × 32,4).",
        f"  - Largura: joystick + {f(MXF_ALVO)} + bloco 1 (placa perfurada 85,5) + {f(MXF_ALVO)} + canal de {f(wc)} sobre o "
        f"header + {f(MXF_ALVO)} + bloco 2 (85,5) + {f(MXF_ALVO)} da parede. Os blocos perderam as torres dos lados "
        "(ficaram 2 na frente e 2 atrás em cada um).",
        f"  - Profundidade: a da v2i ({f(MXK_D)}) + {f(round(iy - MXK_D, 2))}: os blocos foram {f(MXJ_Y0 - 8.0)} para trás "
        "para as torres da frente caberem, e a fiação atrás das funções (4) chega na parede.",
        f"  - Altura: a da v2i. O 2º bloco fica sobre a DEV-KIT, mas a USB-A, a RJ45 e o header ficam fora dele "
        f"(conta na seção seguinte); embaixo dele só há peças baixas: a menor folga na vertical é {f(round(sv[0], 2))} (`{sv[2]}` sobre "
        f"`{sv[1]}`).",
        f"- **Chave:** {MXF_NOME}, nos dois blocos; teclas, capas e placa das chaves iguais às da v2i (fileira de trás "
        "larga, 32,74 / 21,94, um poço por bloco, vão de 0,6, placa preta).",
        "",
        "### Altura se o 2º bloco ficasse sobre as portas", "",
        f"O que desce mais no bloco são os terminais das chaves, em {f(round(zl, 2))} (a placa perfurada fica em "
        f"{f(round(g.zp - P_T, 2))}). Para passar sobre cada peça:", "",
        "| Sobre | Topo | A caixa sobe (1,5 / 2,0 de folga) | Altura externa (1,5 / 2,0) |", "| --- | --- | --- | --- |",
        *lin_h,
        f"| **v2k (portas atrás do bloco, header no canal)** | — | 0 | **{f(oz)}** |",
        "",
        f"Com o bloco sobre as USB-A, a caixa iria a cerca de 40. A estimativa de ~34 (1,6 a mais) só vale para o que "
        f"tiver até {f(round(zl + 1.6 - MXF_ALVO, 2))} de topo sob o bloco: não passa sobre nenhuma das três. Por isso a "
        "alternativa: a DEV-KIT fica girada 90° como na v2i, "
        f"mas com as portas a 0,5 da parede de trás, atrás do 2º bloco (a placa perfurada a {f(round(pa[0], 2))} das "
        f"USB-A e a {f(round(pr[0], 2))} da RJ45), e o header de 40 pinos sob o canal entre os blocos, 2,0 em planta da "
        "placa perfurada do 2º bloco.",
        "",
        "### Arranjo", "",
        f"- **DEV-KIT:** girada 90° (portas para a parede de trás, header virado para o 1º bloco), x {f(round(d.x - dk.PCB_W, 2))}–"
        f"{f(round(d.x, 2))}, y {f(round(d.y, 2))}–{f(round(d.y + dk.LEN_OVER_PORTS, 2))}. Na v2i as portas ficavam 9,8 "
        "para dentro da parede de trás, sem abertura; agora ficam a 0,5, com aberturas do tamanho de cada porta + 0,25 "
        "por lado e a exclusão dos plugues para fora.",
        f"- **2º bloco:** tecla 8 em x {f(x2)}, y {f(y2)}; as teclas na mesma linha das do 1º. A placa perfurada e a "
        "placa das chaves têm um recorte na frente à direita, para a torre do canto (como na v2j).",
        "- **Tampa:** joystick e encoder na coluna da esquerda, alto-falante atrás do encoder (como na v2i); 3 funções e "
        "OLED numa fileira atrás do 1º bloco, com as capas no eixo da área visível. Atrás do 2º bloco a tampa fica sem "
        "módulo: na faixa das portas, nada passa a 2 da USB-A (topo em 20,76) abaixo da tampa (28,4).",
        "- **Fundo:** LiPo sob a fileira da frente do 1º bloco; TDA1308 atrás dela, sob o 33 Ω; multiplexador sob a fileira "
        "de trás, com a ponta direita sob a descida dos fios; HW-189, MH-CD42 e gangorra na coluna da esquerda; jacks na "
        "parede de trás; PCM5102 sob o 2º bloco, à direita da DEV-KIT.",
        "",
        "### Conectores da DEV-KIT: o que fica acima de cada um", "",
        "| Conector | Acima dele (em planta) | Folga na vertical |", "| --- | --- | --- |",
        *[f"| {k} | {'nada' if b is None else '`' + b[1] + '`'} | {'—' if b is None else f(round(b[0], 2))} |" for k, b in conn],
        "",
        "### Elétrica: canais do multiplexador (CD74HC4067)", "",
        "No modelo (`parts/teclas.py`): C0–C6 = graus 1–7 do 1º bloco, C9 = divisor da bateria; livres: C7, C8, C10–C15.", "",
        "| Teclas | Canais |", "| --- | --- |",
        "| 1–7 (1º bloco) | C0–C6 |", "| 8–14 (2º bloco) | C7, C8, C10, C11, C12, C13, C14 |",
        "| divisor da bateria | C9 |", "| livre | C15 |",
        "",
        "Cada tecla do 2º bloco fecha o seu canal para o GND, com um pull-up de 10 kΩ na 2ª placa perfurada (7 no total). "
        "O firmware pula o C9 na varredura das teclas.",
        "",
        "### Folgas críticas (menor folga entre corpos)", "",
        "| Par | v2i | v2k |", "| --- | --- | --- |",
        *lin_t,
        "",
        "Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes e tampa entram como corpos.",
        "",
        f"### Pares abaixo de {f(MXF_ALVO)} na v2k", "",
        "| Par | Folga | Por quê |", "| --- | --- | --- |",
        *sob,
        "",
        "### Canal e fios", "",
        f"- **Canal:** entre os blocos, sobre o header: x {f(round(xa, 2))}–{f(round(xb, 2))} ({f(wc)} de largura), "
        f"y {f(round(ya, 2))}–{f(round(yb, 2))}, z {f(round(za, 2))}–{f(round(zb_, 2))} (da fiação soldada no header até 0,5 "
        "da tampa; exclusão na checagem).",
        f"- **Descida dos fios das teclas:** os 9 de cada bloco cruzam o canal e descem entre a 1ª placa perfurada e a "
        f"DEV-KIT até o multiplexador: x {f(round(dx0, 2))}–{f(round(dx1, 2))}, y {f(round(dy0, 2))}–{f(round(dy1, 2))} "
        "(exclusões `fios_blocos_travessa` e `fios_blocos_descida`).",
        f"- **Fios da tampa para o fundo:** OLED 4, funções 5, encoder 5, alto-falante 2 (até o header) e 9 + 9 dos "
        f"blocos (até o multiplexador): **{n} fios**.",
        f"- **Cálculo:** fio 26 AWG de silicone, Ø{f(MXJ_FIO_D)} (valor típico; não verificado), {f(round(a1, 2))} mm²; "
        f"ocupação {f(MXJ_OCUP)} (não verificado) → {n} × {f(round(a1, 2))} / {f(MXJ_OCUP)} = **{f(round(areq, 1))} mm²**. "
        f"Altura livre no canal {f(round(hcan, 2))} → largura **{f(round(areq / hcan, 2))}**, arredondada para {f(wc)} "
        "(o header com 2,0 de cada lado pediria 9,08).",
        f"- **Descida:** os 18 fios das teclas pedem {f(round(a18, 1))} mm²; a descida tem "
        f"{f(round((dx1 - dx0) * (dy1 - dy0)))} mm² em planta.",
        "",
        "### Maiores vazios internos", "",
        "Caixas vazias numa grade de 1 mm sobre as caixas envolventes de cada sólido e de cada exclusão; a de cima não "
        "conta na de baixo.", "",
        "| # | Volume | Tamanho (x × y × z) | Onde | Por que existe |", "| --- | --- | --- | --- | --- |",
        *[f"| {i + 1} | {f(round(v, 1))} cm³ | {f(b[1] - b[0])} × {f(b[3] - b[2])} × {f(b[5] - b[4])} (x {f(b[0])}–{f(b[1])}, "
          f"y {f(b[2])}–{f(b[3])}, z {f(b[4])}–{f(b[5])}) | {_razao_vazio_k(cfg, b)[0]} | {_razao_vazio_k(cfg, b)[1]} |"
          for i, (v, b) in enumerate(vz)],
        "",
        "Nenhum diminui a caixa se for preenchido: a largura vem do joystick + 2 blocos + canal, a profundidade do bloco "
        "+ fileira OLED/funções, a altura do 1º bloco sobre a LiPo (o 2º acompanha, na mesma tampa).",
        "",
        "### Montagem à mão", "",
        f"- **Soldas sob as placas perfuradas:** o mais perto de um terminal é {sol1[1]}, a {f(round(sol1[0], 2))} (1º bloco) "
        f"e {sol2[1]}, a {f(round(sol2[0], 2))} (2º bloco).",
        "- **Chave de fenda (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, "
        "DEV-KIT com a tampa aberta, blocos com a tampa de cabeça para baixo):**",
        *[f"  - {n_} (x {f(round(x, 2))}, y {f(round(y, 2))}): {f(round(dd + 3.0, 2))} até `{o}`" if o else
          f"  - {n_} (x {f(round(x, 2))}, y {f(round(y, 2))}): livre" for n_, x, y, dd, o in par],
        f"- **LiPo:** sai por cima com a tampa aberta. Reserva de inchaço em x {f(lb_.xmin)}–{f(lb_.xmax)}, "
        f"y {f(lb_.ymin)}–{f(lb_.ymax)}.",
        "",
        *_tabela_m2(cfg),
        "### Lista de peças: o que entra em relação à v2i", "",
        f"- 7 {MXF_NOME} a mais (14 no total).",
        "- 7 capas impressas a mais (4 brancas, 3 pretas; os mesmos STLs das capas).",
        "- 7 resistores de 10 kΩ 1/4 W (pull-ups do 2º bloco).",
        "- 1 placa perfurada 8 × 12 a mais: a placa de um bloco (85,5 × 63,3) não cabe duas vezes na mesma.",
        "- 1 placa das chaves a mais (PETG preto, `placa_chaves_mx_2.stl`, com o recorte da torre do canto).",
        "- 9 fios do 2º bloco ao multiplexador (7 sinais, GND, 3,3 V), uns 15 cm cada com a folga para abrir a tampa "
        "(estimativa; medir na montagem).",
        "- 4 parafusos M2 × 10 e 4 porcas M2 a mais, do kit.",
        "",
        "### Ordem de montagem", "",
        "1. Imprimir caixa, tampa (com as 8 torres dos blocos), as 2 placas das chaves (PETG preto) e as 14 capas.",
        "2. Porcas M2 nos sextavados, de lado, com pinça: 4 nos cantos, 4 nos pilares da DEV-KIT, 8 nas torres da tampa.",
        "3. Placa perfurada 1: 8 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo. Placa 2: 7 × 10 kΩ.",
        "4. Em cada bloco: chaves na placa das chaves, descer a perfurada com os 3 pinos de cada chave nos furos, virar e "
        "soldar; soldar os 9 fios (compridos, até o multiplexador).",
        "5. Fundo: HW-189 no berço, MH-CD42, LiPo (sem ligar), TDA1308, multiplexador com fita, PCM5102; gangorra e jacks "
        "com as porcas.",
        "6. DEV-KIT de cima nos pilares (4 × M2 × 6), portas contra as aberturas da parede de trás; 7 fios do "
        "multiplexador ao header pelo fundo.",
        "7. Tampa de cabeça para baixo: encoder, alto-falante, funções e OLED; os 2 blocos nas torres, 8 × M2 × 10 pelas "
        "placas perfuradas.",
        "8. Tampa em pé atrás da caixa: os fios da tampa descem pelo canal até o header; os 18 das teclas cruzam o canal e "
        "descem ao lado da DEV-KIT até o multiplexador; LiPo no MH-CD42.",
        "9. Fechar a tampa, 4 × M2 × 8 nos cantos; encaixar as capas.",
        "",
        "### Não verificado", "",
        "- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102).",
        f"- Diâmetro do fio ({f(MXJ_FIO_D)}) e ocupação do feixe ({f(MXJ_OCUP)}).",
        "- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.",
        "- As pendências da chave e da capa são as da v2h (abaixo).",
        "",
    ]
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


def v2k_14_teclas():
    c, _ = v2_coluna_alinhada(montagem_zt(MXL_ZT).base)
    peca(c, "ky040").build = ky040_fios_por_baixo
    _, _, iz = c.inner
    l1, l2 = layout_mx_14(1), layout_mx_14(2)
    y0 = MXJ_Y0
    yo = y0 + B_YMAX + 2.0 + MXF_ALVO  # frente da OLED: 2,0 atrás da placa perfurada
    # fundo da caixa: o da v2i, ou o que a fiação atrás das funções pede (4 atrás do módulo)
    fl = _bb(peca(c, "funcao_1"))
    D = max(MXK_D, math.ceil((yo + 9.15 + (fl.ymax - fl.ymin) + 4.0) * 10) / 10)
    x1 = _bb(peca(c, "ky023")).xmax + MXF_ALVO - tc.PLACA_X[0]  # placa perfurada a 2,0 do joystick
    pb1 = x1 + tc.PLACA_X[1]  # aresta direita da 1ª placa perfurada
    # canal entre os blocos, sobre o header: largura pelo feixe que cruza da tampa para o fundo
    zw = mt.STANDOFF + dk.PCB_T + dk.HDR_BODY_H + 6.0 + cabos.SOLDA_FOLGA  # fiação soldada nos pinos do header
    n = MXK_FIOS_TAMPA + 2 * MXK_FIOS_BLOCO
    areq = n * math.pi / 4 * MXJ_FIO_D ** 2 / MXJ_OCUP
    wc = max(2 * P_PITCH + 2 * MXF_ALVO, math.ceil(areq / (iz - 0.5 - zw) * 10) / 10)
    xc0, xc1 = pb1 + MXF_ALVO, pb1 + MXF_ALVO + wc
    pb2 = xc1 + MXF_ALVO
    x2 = pb2 - tc.PLACA_X[0]
    W = round(x2 + tc.PLACA_X[1] + MXF_ALVO, 2)
    # torre do canto da frente à direita: recorte nas placas do 2º bloco, como na v2j
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    xn = W - 4.5 - 3.5 - MXF_ALVO - x2
    l2.placa_menos = [(xn, -7.0, 90.0, 10.0 - y0)]
    l2.quadro[0] = (-m, tc.PLACA_Y[0], xn, B_YMAX + m, 2.0)
    l2.quadro.append((xn - 1.0, 10.0 - y0, B_XMAX + m, B_YMAX + m, 2.0))
    c.inner = (W, D, iz)
    c.torres = [(4.5, 4.5), (W - 4.5, 4.5), (4.5, D - 4.5), (W - 4.5, D - 4.5)]
    # DEV-KIT girada 90° como na v2i (rz=90: global = (X − yl, Y + xl)): portas a 0,5 da parede de trás, o header de
    # 40 pinos na borda direita do canal, a 2,0 do 2º bloco
    d = peca(c, "devkit")
    X = pb2 - MXF_ALVO + dk.HDR_Y0
    Y = D - 0.5 - dk.LEN_OVER_PORTS
    d.x, d.y, d.rz = X, Y, 90
    t = peca(c, "tecla_1")
    t.x, t.y = x1, y0
    bloco_mx(c, l1)  # (tira o multiplexador, que volta abaixo, no fundo)
    bloco_mx_2(c, l2, x2, y0)
    # fundo
    hw = c.bercos[0]
    mh = _pos(c, "mhcd42", x=MXF_ALVO, rz=-90, y=hw[1] + hw[3] + MXF_ALVO)
    lp = _pos(c, "lipo", x=_bb(peca(c, "ky023")).xmax + MXF_ALVO, y=1.5)
    lp.y += 1.0  # a célula a 2,5 da parede (a reserva de inchaço a 1,5)
    yc0 = lp.y + 1.0 + MXF_ALVO  # atrás da reserva de inchaço
    _pos(c, "chave", y=_bb(mh).ymax + 8.0 + MXF_ALVO)  # depois dos fios do MH-CD42
    xj = _bb(peca(c, "chave")).xmax + 8.0 + MXF_ALVO  # depois dos fios da gangorra
    for nome in ("jack_audio", "jack_midi"):
        _pos(c, nome, x=xj, ymax=D + 5.5)
        xj = _bb(peca(c, nome)).xmax + MXF_ALVO
    tda = _pos(c, "tda1308", x=_bb(peca(c, "ky023")).xmax + MXF_ALVO, y=yc0)
    tb = _bb(tda)
    k = round(((tb.xmin + tb.xmax) / 2 - x1 - 9.86) / P_PITCH)
    k = max(k, math.ceil((_bb(peca(c, "ky040")).xmax + MXF_ALVO + 4 * P_PITCH - x1 - 9.86) / P_PITCH))  # longe do encoder
    l1.r33 = (9.86 + k * P_PITCH, 16.37 + 15 * P_PITCH)  # 33 Ω sobre o TDA1308
    c.pecas[:] = [p for p in c.pecas if p.nome != "mux"]
    c.pecas.append(P("mux", mux_chao, 0, 0, 0, rz=90, grupo="controles"))
    xpcb = X - dk.PCB_W  # aresta esquerda da DEV-KIT
    mx_ = _pos(c, "mux", xmax=xpcb - MXF_ALVO, y=yc0)  # a ponta direita sob a descida dos fios
    mb = _bb(mx_)
    # PCM5102 sob o 2º bloco, à direita da DEV-KIT (do pilar dela)
    xpil = X - dk.HOLE_INSET + M2_TORRE / 2
    _pos(c, "pcm5102", rz=0, x=max(X + dk.USBC_OUT, xpil) + MXF_ALVO, y=yc0)
    # tampa: alto-falante atrás do encoder (como na v2i); 3 funções + OLED atrás do 1º bloco
    ky = _bb(peca(c, "ky040"))
    _pos(c, "alto_falante", x=5.0, y=ky.ymax + MXF_ALVO)
    x = _bb(peca(c, "alto_falante")).xmax + MXF_ALVO
    for nome in ("funcao_1", "funcao_2", "funcao_3", "oled"):
        _pos(c, nome, x=x, y=yo + (0.0 if nome == "oled" else 9.15))  # 9,15: capas no eixo da área visível (v2i)
        x = _bb(peca(c, nome)).xmax + MXJ_VAO
    # aberturas das portas na parede de trás e exclusões: canal sobre o header, fios dos blocos até o multiplexador,
    # plugues para fora da parede
    zp = d.z + dk.PCB_T
    for nome, yl_, w_, h_ in (("rj45", dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), ("usb_a_0", dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                              ("usb_a_1", dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)):
        c.recortes_extra.append(gb.porta_parede(c, "+y", (X - yl_, D, zp + h_ / 2), w_ + 2 * gb.TOL, h_ + 2 * gb.TOL,
                                                f"porta_{nome}"))
    ya, yb = Y + dk.HDR_X0 - MXF_ALVO, Y + dk.HDR_X0 + dk.HDR_LEN + MXF_ALVO
    yf0, yf1 = mb.ymin, mb.ymax  # faixa da descida, sobre o multiplexador
    zd = d.z

    def loc_box(xa_, xb_, ya_, yb_, za_, zb_):  # caixa global → coordenadas da DEV-KIT (xl = y − Y, yl = X − x)
        return box(yb_ - ya_, xb_ - xa_, zb_ - za_, ya_ - Y, X - xb_, za_ - zd)

    def devkit_v2k():
        p = dk.build()
        p.keepout("canal_fios", loc_box(xc0, xc1, ya, yb, zw, iz - 0.5))
        p.keepout("fios_blocos_travessa", loc_box(pb1 + 0.5, pb2 - 0.5, yf0, yf1, zw, zw + 4.0))
        p.keepout("fios_blocos_descida", loc_box(pb1 + 0.5, xpcb - 0.5, yf0, yf1, mb.zmax + 4.0, zw + 4.0))
        for k_, (yc, w, h) in {"rj45": (dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), "usb_a_0": (dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                               "usb_a_1": (dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)}.items():
            p.keepout(f"{k_}_plugue", box(30.0, w - 2.0, h - 2.0, dk.LEN_OVER_PORTS + mt.GAP + mt.WALL + 0.5, yc - w / 2 + 1.0,
                                          dk.PCB_T + 1.0))
        return p
    d.build = devkit_v2k
    c.m2 = fixacoes_m2(c, l1) + _m2_bloco(c, l2, c.bloco2_xy, "bloco2", "2º bloco na torre da tampa")
    c.pecas.append(P("porcas_tampa", lambda: porcas_m2(c.m2, True), 0, 0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("porcas_fundo", lambda: porcas_m2(c.m2, False), 0, 0, 0, grupo="placa"))
    c.fixacao = fixar_m2
    c.mx_rel = relatorio_mx_14
    c.folga_min = MXF_MIN
    c.explodir = True
    c.stl_caixa = True
    c.canal, c.canal_z, c.descida = (xc0, xc1, ya, yb), (zw, iz - 0.5), (pb1 + 0.5, xpcb - 0.5, yf0, yf1)
    c.fios_canal = (n, areq, wc)
    c.notas[:] = [n_ for n_ in c.notas if not n_.startswith(("Alto-falante preso", "Encoder na coluna"))]
    c.notas.append("Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED "
                   "numa fileira atrás do 1º bloco.")
    c.notas.append("DEV-KIT girada 90° como na v2i, sob o 2º bloco: USB-A e RJ45 na parede de trás, atrás do bloco; o "
                   "header de 40 pinos sob o canal de fios entre os blocos.")
    return c, (f"A v2i com 14 teclas: um segundo bloco de 7 {MXF_NOME} (fileira de trás larga, 32,74 / 21,94, poço "
               "próprio, placa das chaves preta) à direita do primeiro, sobre a DEV-KIT. A DEV-KIT fica girada 90° como "
               "na v2i, com as portas atrás do segundo bloco, abertas na parede de trás, e o header de 40 pinos sob o "
               "canal de fios entre os dois blocos.")


# ------------------------------------------------------------------ v2l-mx-espaco: v2h com capas maiores e margem
SMXE = Spec(
    "mx_espaco",
    "v2l-mx-espaco: o arranjo da v2h com capas maiores (passo de 22,86) e margem em volta do bloco, nas regras da v2i",
    {"projeto": "parâmetro de projeto (escolha nossa)",
     "grade": "placa perfurada de 2,54: cada haste cai num furo em Y e num furo ou a meio furo em X (o terminal "
              "(−3,81; 2,54) da MX já fica a meio passo, v2e)"},
    note="O passo e as capas andam em múltiplos de 2,54 para as chaves continuarem soldadas na mesma placa perfurada.",
)
MXE_PASSO = SMXE.d("PASSO", 9 * P_PITCH, "grade", "9 furos = 22,86 = 1,2u (v2h: 8 furos = 20,32): o passo seguinte na grade; 10 furos (25,4) faria o bloco 20 mais largo")
MXE_FILAS = SMXE.d("ENTRE_FILEIRAS", 12 * P_PITCH, "grade", "12 furos = 30,48 entre as hastes da frente e as de trás (v2h: 11 = 27,94)")
MXE_LARGA = SMXE.d("TRAS_LARGA", MXE_PASSO - B_VAO + 4 * P_PITCH, "grade", "capas 2 e 6: 32,42, haste no centro a 2 furos da haste da 1 (e a 25 furos, a 6); a 4 fica com o resto, 24,8")
_S = 2 * (MXE_FILAS - B_VAO)  # frente + trás = 59,76
_A, _B = MXE_LARGA / 2, (MXE_PASSO - B_VAO) / 2
MXE_DF = SMXE.d("FUNDO_FRENTE", round((_S + 4 * (_A ** 2 - _B ** 2) / _S) / 2, 2), "projeto", "34,53: a capa da frente e as de trás largas com o mesmo canto até a haste (20,54), abaixo do de uma 2u (20,73)")
MXE_DB = round(_S - MXE_DF, 2)  # 25,23
MXE_XMAX = round(4 * MXE_PASSO - B_VAO, 2)  # 90,84
MXE_YMAX = round(MXE_DF + B_VAO + MXE_DB, 2)  # 60,36
MXE_TORRES_X = (18.5, 72.3, 24.0, 44.0)  # torres da tampa do bloco (x local): as da frente entre os resistores da borda; as de trás à direita da descida dos fios e à esquerda da OLED
MXE_PISO = SMXE.d("PISO_SUSPENSA", 0.6, "projeto", "piso sob o sextavado da torre suspensa do canto de trás à direita: 3 camadas de 0,2; só segura a porca até o parafuso entrar")


def layout_mx_espaco():
    """v2l: o bloco da v2h (fileira de trás larga, uma capa por chave, haste no centro) com passo de 22,86 e as duas
    fileiras 2,54 mais fundas; torres da tampa como na v2k (2 na frente, 2 atrás); recorte da RJ45 a 2,0."""
    lay = layout_mx_folgado()
    lay.nome = "mx_espaco"
    p, wf = MXE_PASSO, MXE_PASSO - B_VAO
    w4 = MXE_XMAX - 2 * MXE_LARGA - 2 * B_VAO
    yf_, yb_ = MXE_DF / 2, MXE_DF + B_VAO + MXE_DB / 2
    t = {}
    for g in tc.GRAUS:
        if g % 2:
            xc = wf / 2 + (g - 1) // 2 * p
            k = _tecla(xc, yf_, wf, B_ACIMA_FRENTE, xc)
            k.dp = MXE_DF
        else:
            xc, w = {2: (MXE_LARGA / 2, MXE_LARGA), 4: (MXE_LARGA + B_VAO + w4 / 2, w4), 6: (MXE_XMAX - MXE_LARGA / 2, MXE_LARGA)}[g]
            k = _tecla(xc, yb_, w, B_ACIMA_TRAS, xc)
            k.dp = MXE_DB
        k.sy, k.rot = k.yc, 0
        t[g] = k
    t[6].rot = 90  # como na v2h
    lay.teclas = t
    lay.xmax, lay.ymax = MXE_XMAX, MXE_YMAX
    lay.placa_x = (tc.PLACA_X[0], MXE_XMAX + (tc.PLACA_X[1] - B_XMAX))
    lay.chapeus = [(0.0, 0.0, MXE_XMAX, MXE_YMAX, B_RAIO)]
    lay.sem_recorte = False
    lay.rj_folga = MXF_ALVO  # recorte da RJ45 (e das USB-A) na placa perfurada a 2,0
    o = t[1]
    gx = lambda n: o.sx + n * P_PITCH  # noqa: E731
    gy = lambda n: o.sy + n * P_PITCH  # noqa: E731
    lay.resistores = [("r100k", gx(-1), gy(-7)), ("r100k", gx(7), gy(-7)), ("r10", gx(12), gy(-7)), ("r5k1", gx(17), gy(-7))]
    lay.r33 = (gx(0), gy(16))  # sobre o multiplexador, no fundo; 16 furos: o terminal da 2 (5,08 atrás da haste) fica fora dele
    r = M2_TORRE / 2
    yf, yp = -(MXF_ALVO + r), MXE_YMAX + MXF_ALVO + r
    xa, xb, xc_, xd = MXE_TORRES_X
    lay.postes = ((xa, yf), (xb, yf), (xc_, yp), (xd, yp))
    lay.postes_dir = ((-1, 0), (1, 0), (0, 1), (0, 1))
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    lay.quadro = [(-m, tc.PLACA_Y[0], MXE_XMAX + m, MXE_YMAX + m, 2.0),
                  (xa - 4.0, yf - r, xa + 4.0, 0.0, 1.5), (xb - 4.0, yf - r, xb + 4.0, 0.0, 1.5),
                  (xc_ - 4.0, MXE_YMAX, xc_ + 4.0, yp + r, 1.5), (xd - 4.0, MXE_YMAX, xd + 4.0, yp + r, 1.5)]
    lay.placa_mais = [(xa - 4.0, yf - 3.0, xa + 4.0, tc.PLACA_Y[0] + 1.0), (xb - 4.0, yf - 3.0, xb + 4.0, tc.PLACA_Y[0] + 1.0),
                      (xc_ - 4.0, MXE_YMAX + 1.7, xc_ + 4.0, yp + 3.0), (xd - 4.0, MXE_YMAX + 1.7, xd + 4.0, yp + 3.0)]
    lay.placa_menos = []
    return lay


def _margens(cfg, pecas):
    """Margens vistas na tampa: do poço das teclas até a borda externa (frente, direita), até o furo da função ou a
    janela da OLED mais perto (atrás) e até o furo do joystick ou do encoder (esquerda)."""
    lay = cfg.bloco_lay
    x0, y0 = cfg.bloco_xy
    xm, ym = getattr(lay, "xmax", B_XMAX), getattr(lay, "ymax", B_YMAX)
    pa, pb, qa, qb = x0 - B_VAO, x0 + xm + B_VAO, y0 - B_VAO, y0 + ym + B_VAO
    zt = cfg.inner[2] + LID
    an = {p.name: p.anchors for _, p in pecas}
    tras = []
    for n_ in ("funcao_1", "funcao_2", "funcao_3"):
        x, y, _ = an[n_]["topo_capa"]
        r = (tact12_module.CAP_D + 2 * gb.TOL + 0.5) / 2
        if x + r > pa and x - r < pb:
            tras.append(y - r)
    x, y, _ = an["oled"]["va_centro"]
    if x + oled13.VA_L / 2 > pa and x - oled13.VA_L / 2 < pb:
        tras.append(y - oled13.VA_W / 2 - 0.8)
    sx, sy, _ = an["ky023"]["stick"]
    rr = (zt - an["ky023"]["pivo"][2]) * math.tan(math.radians(ky023.TILT)) + 3.0
    ex, ey, _ = an["ky040"]["eixo"]
    esq = max(sx + rr, ex + (ky040.BUSH_D + 2 * gb.TOL) / 2)
    return {"frente": qa + mt.WALL, "direita": cfg.inner[0] + mt.WALL - pb, "atrás": min(tras) - qb, "esquerda": pa - esq}


def _razao_vazio_l(cfg, bx):
    x0, x1, y0, y1, z0, z1 = bx
    d = peca(cfg, "devkit")
    yb = cfg.bloco_xy[1] + cfg.bloco_lay.ymax
    if x0 >= d.x - 2.0 and y0 >= yb:
        return ("sobre a DEV-KIT, sob as funções e a OLED", "a fileira fica na tampa (funções a partir de 20,5, OLED de "
                "17,0); embaixo, fora do header e das portas, a DEV-KIT só tem peças baixas (até 10,2)")
    if x1 <= 31.0 and y0 >= 60.0:
        return ("na coluna da esquerda, entre a gangorra e os jacks, sob o alto-falante", "a profundidade vem da DEV-KIT e "
                "da fileira da tampa; nesse canto o fundo só tem a gangorra (com os fios) e os jacks na parede de trás")
    if z1 <= 16.0:
        return ("sobre o MH-CD42, a PCM5102 e o multiplexador", "os módulos do fundo são baixos (4 a 7,6); em cima, o "
                "joystick desce até 12,4 e a placa perfurada (terminais) até 15,1")
    return ("no fundo, entre módulos", "área do fundo que sobra")


def relatorio_mx_espaco(cfg, pecas):
    zt = cfg.inner[2] + LID
    lay = cfg.bloco_lay
    g = mxgeo(zt, lay)
    f = f2
    ix, iy, iz = cfg.inner
    ox, oy, oz = ix + 2 * mt.WALL, iy + 2 * mt.WALL, iz + LID + mt.FLOOR
    fm = cfg.folgas_medidas
    d = peca(cfg, "devkit")
    x0, y0 = cfg.bloco_xy
    ch, *_ = v2h_mx_largo()
    ch, ph, cah, tah = montar(ch)
    lh = ch.bloco_lay
    hx, hy = ch.inner[0] + 2 * mt.WALL, ch.inner[1] + 2 * mt.WALL
    criticas = (("RJ45", "rj45"), ("USB-A", "usb_a"), ("DEV-KIT (P4)", "devkit"), ("Carcaças das chaves", "chaves_teclas"),
                ("Placa perfurada", "placa_teclas"), ("LiPo (célula)", "lipo"), ("LiPo (reserva de inchaço)", "lipo_reserva"),
                ("Multiplexador", "mux"), ("Jacks", "jack_"), ("Joystick", "ky023"), ("Encoder", "ky040"), ("OLED", "oled"))
    lin_t = _criticas([("v2h", ch, ph, cah, tah), ("v2l", cfg, pecas, cfg._casco, cfg._tampa)], criticas, f)
    mh, ml = _margens(ch, ph), _margens(cfg, pecas)
    baixo = sorted(((v[0], a, b, v) for (a, b), v in fm.items() if v[0] < MXF_ALVO), key=lambda t_: t_[0])
    capas = [t_ for t_ in baixo if t_[1].startswith("tecla_") or (t_[1] == "tampa" and t_[2].startswith("tecla_"))]
    sob = ([f"| capa × capa e capa × poço da tampa ({len(capas)} pares) | {f(min(t_[0] for t_ in capas))} | o vão de 0,6 "
            "do arranjo pedido |"] if capas else [])
    sob += [f"| `{a}.{v[1]}` × `{b}.{v[2]}` | {f(dd)}{' (tecla no fundo)' if v[3] == 'fundo' else ''} | "
            f"{_exc(a, b, EXC_MXF) or ('**abaixo de 1,5**' if dd < MXF_MIN else 'entre 1,5 e 2,0')} |" for dd, a, b, v in baixo
            if (dd, a, b, v) not in capas]
    # teclas: v2h × v2l
    u = 19.05
    c2u = _canto(2 * u - (u - MXL_CAPA_1U), MXL_CAPA_1U)
    kh, kl = lh.teclas, lay.teclas

    def cap(k):
        return f"{f(k.w)} × {f(_mx_dp(k))}"
    lin_k = [
        f"| Passo entre as hastes da frente | {f(tc.PASSO)} (8 furos, {f(tc.PASSO / u)}u) | {f(MXE_PASSO)} (9 furos, {f(MXE_PASSO / u)}u) |",
        f"| Entre as fileiras (haste a haste) | {f(kh[2].sy - kh[1].sy)} (11 furos) | {f(kl[2].sy - kl[1].sy)} (12 furos) |",
        f"| Capa da frente (1-3-5-7) | {cap(kh[1])} | {cap(kl[1])} |",
        f"| Capas de trás largas (2, 6) | {cap(kh[2])} | {cap(kl[2])} |",
        f"| Capa de trás do meio (4) | {cap(kh[4])} | {cap(kl[4])} |",
        f"| Proporção frente : trás (fundo) | {f(_mx_dp(kh[1]) / _mx_dp(kh[2]))}:1 | {f(_mx_dp(kl[1]) / _mx_dp(kl[2]))}:1 |",
        f"| Bloco (capas) | {f(B_XMAX)} × {f(B_YMAX)} | {f(lay.xmax)} × {f(lay.ymax)} |",
        f"| Poço da tampa | {f(B_XMAX + 2 * B_VAO)} × {f(B_YMAX + 2 * B_VAO)} | {f(lay.xmax + 2 * B_VAO)} × {f(lay.ymax + 2 * B_VAO)} |",
        f"| Canto mais longe da haste (2u comum: {f(c2u)}) | {f(max(_canto(k.w, _mx_dp(k)) for k in kh.values()))} (frente) | "
        f"{f(max(_canto(k.w, _mx_dp(k)) for k in kl.values()))} (frente e trás largas) |",
        f"| Placa perfurada | {f(tc.PLACA_X[1] - tc.PLACA_X[0])} × {f(B_YMAX + 2.0 - tc.PLACA_Y[0])} | "
        f"{f(lay.placa_x[1] - lay.placa_x[0])} × {f(lay.ymax + 2.0 - tc.PLACA_Y[0])} (cabe na 8 × 12, deitada) |",
    ]
    lin_m = [f"| {k_.capitalize()} | {f(mh[k_])} | {f(ml[k_])} |" for k_ in ("frente", "direita", "atrás", "esquerda")]
    # RJ45: o que a v2h pedia e o que a v2l fez
    rj_top = d.z + dk.PCB_T + dk.RJ45_TOP
    zh = mxgeo(ch.inner[2] + LID, lh).zp
    sub = [(a_, round(a_ - (zh - rj_top), 2)) for a_ in (MXF_MIN, MXF_ALVO)]
    # torre do canto de trás à direita: o fundo que ela pediria, atrás das USB-A e do canto da PCB da DEV-KIT
    rt = gb.BOSS_D / 2
    lp_p = peca(cfg, "lipo")
    cx_ = dk.LEN_OVER_PORTS + mt.GAP - dk.PCB_L + dk.PCB_R - 4.5  # do centro do arco do canto da PCB ao da torre, em x
    dt = max(d.y + dk.USBA_Y1 + dk.USBA_PITCH + dk.USBA_W / 2 + MXF_ALVO + rt + 4.5,
             d.y + dk.PCB_W - dk.PCB_R + math.sqrt((dk.PCB_R + rt + MXF_ALVO) ** 2 - cx_ ** 2) + 4.5)
    # subindo a caixa em vez de tirar a RJ45 de baixo da tecla 6: a largura que o fundo e o bloco pediriam (conta)
    hw = cfg.bercos[0]
    wf = (hw[0] + hw[2] + MXF_ALVO + (lambda b: b.xmax - b.xmin)(_bb(peca(cfg, "pcm5102"))) + MXF_ALVO
          + (lambda b: b.xmax - b.xmin)(_bb(lp_p)) + MXF_ALVO + 4.5 + rt)
    wr = max(wf, x0 + lay.placa_x[1] + MXF_ALVO)
    conn = sobre_conectores(pecas)
    zt_t = iz - gb.LIP_H - 0.2
    zu_ = d.z + dk.PCB_T + dk.USBA_TOP
    r4 = next(r_ for r_ in cfg.m2 if r_[8].startswith("torre suspensa"))
    zs_ = r4[6] - MXE_PISO - 0.1
    e4, p4 = _rosca(r4)
    fs_ = min(((_dist(so, ts), f"{pt.name}.{lb}") for ts in cfg._suspensas for _, pt in pecas if not pt.name.startswith("porcas_")
               for lb, so, _ in pt.items if _bb_dist(so.BoundingBox(), ts.BoundingBox()) < 4.0), default=(99.0, "nada"))
    par = acesso_parafusos(cfg, pecas)
    sol = acesso_solda(pecas)
    lp = next(p for _, p in pecas if p.name == "lipo")
    lb_ = lp.keepouts["inchaco"].BoundingBox()
    a1 = math.pi / 4 * MXJ_FIO_D ** 2
    dx0, dx1, dy0, dy1, dz0, dz1 = cfg.descida
    fx0, fx1, fy0, fy1, fz0, fz1 = cfg.faixa_fios
    nb, nt = int(MXK_FIOS_BLOCO), int(MXK_FIOS_TAMPA)
    vz = vazios(cfg, pecas, 3, 1.0)
    linhas = [
        "## v2l: a v2h com capas maiores e margem em volta do bloco", "",
        f"- **Caixa:** externo **{f(ox)} × {f(oy)} × {f(oz)}** (L × P × A); cavidade {f(ix)} × {f(iy)} × {f(iz)}; "
        f"L/P = {ox / oy:.2f}".replace(".", ",") + f" (v2h: {f(hx)} × {f(hy)} × 32,4; +{f(ox - hx)} de largura, "
        f"+{f(oy - hy)} de fundo, a mesma altura).",
        f"  - Largura: joystick + 2,0 + placa perfurada ({f(lay.placa_x[1] - lay.placa_x[0])}); a parede da direita vem da "
        f"RJ45, que fica à direita da tecla 6 ({f(round(cfg.rj_gx, 2))} de lado da carcaça de baixo dela, 2,0 na diagonal), "
        "com a DEV-KIT e as portas a 0,5 da parede, como na v2h.",
        f"  - Fundo: torres da frente do bloco a 2,0 da parede; bloco {f(lay.ymax)}; atrás dele, as torres de trás (Ø7,4, "
        "2,0 de cada lado) e a fileira das funções com 4 de fiação até a parede.",
        "  - Altura: a da v2h; a RJ45 saiu de baixo da tecla 6 (abaixo).",
        f"- **Chave:** {MXF_NOME}, como na v2i; capas, placa das chaves (PETG preto) e um poço só, como na v2h.",
        "",
        "### Teclas: v2h × v2l", "",
        "| | v2h | v2l |", "| --- | --- | --- |",
        *lin_k,
        "",
        "- **Largura:** a placa perfurada manda: as hastes andam de furo em furo (2,54). O passo seguinte ao da v2h é o de 9 "
        "furos, 22,86 = 1,2u: +2,54 por tecla, o bloco +10,16. Os +3 a 4 sugeridos não caem na grade; 10 furos (+5,08 por "
        "tecla) deixariam o bloco 20,3 mais largo que o da v2h, o dobro.",
        f"- **Fundo:** as fileiras ficam a 12 furos (v2h: 11), +2,54. A divisão frente/trás deixa a capa da frente e as de "
        f"trás largas com o mesmo canto até a haste, {f(_canto(kl[1].w, _mx_dp(kl[1])))}, abaixo do de uma 2u ({f(c2u)}), "
        "onde a Cherry põe nivelador. Com +2,54 em cada fileira (35,28 / 24,48), o canto da frente iria a "
        f"{f(_canto(kl[1].w, MXL_DF + P_PITCH))}, além do de uma 2u.",
        f"- **Risco:** {f(100 * _canto(kl[1].w, _mx_dp(kl[1])) / c2u)} % do canto de uma 2u (v2h: "
        f"{f(100 * _canto(kh[1].w, _mx_dp(kh[1])) / c2u)} %). A v2h descartou 98 % por pedir nivelador: imprimir uma capa "
        "da frente e uma de trás larga e apertar no canto antes de fechar o resto. Se travar, a saída sem nivelador é "
        "voltar as fileiras para 11 furos com o passo novo (frente 22,26 × 32,74, canto 19,82; a caixa 2,54 menos funda).",
        "- **Grade:** passo de 9 furos; a 2 e a 6 com a haste no centro a 2 e a 25 furos da 1; a 4 a 13,5 furos (meio "
        "furo em X: o terminal (−3,81; 2,54) dela cai num furo e o (2,54; 5,08) entre dois, o contrário das outras). A 6 "
        "continua girada 90°, como na v2h. Pull-ups a 4 furos à frente e 6 atrás da haste (no meio entre as carcaças das "
        "fileiras); resistores da borda da frente e 33 Ω na grade.",
        "",
        "### Margens na tampa (do poço das teclas)", "",
        "| Até | v2h | v2l |", "| --- | --- | --- |",
        *lin_m,
        "",
        "Frente e direita: até a borda externa. Atrás: até o furo da função ou a janela da OLED mais perto. Esquerda: até "
        "o furo do joystick ou do encoder.",
        "",
        "### RJ45: o defeito da v2h", "",
        f"Na v2h a carcaça de baixo da tecla 6 ficava 0,35 acima da RJ45 (topo em {f(round(rj_top, 2))}). Duas saídas:", "",
        "| Saída | Folga 1,5 | Folga 2,0 |", "| --- | --- | --- |",
        f"| Subir a caixa (a RJ45 continua sob a tecla 6) | +{f(sub[0][1])} → {f(32.4 + sub[0][1])} | +{f(sub[1][1])} → "
        f"{f(32.4 + sub[1][1])} |",
        f"| Tirar a RJ45 de baixo da tecla 6 (v2l) | +0 → {f(oz)} | +0 → **{f(oz)}** |",

        "",
        f"Escolhida a que não sobe: a DEV-KIT continua deitada com as portas na parede da direita, e a RJ45 fica "
        f"{f(round(cfg.rj_gx, 2))} à direita da carcaça da tecla 6 (2,0 na diagonal, ela está 0,35 abaixo). Custa largura: "
        "a DEV-KIT anda com a parede. A placa perfurada tem o recorte da RJ45 e das USB-A a 2,0; a parede da direita tem "
        "as aberturas delas (a v2h não tinha).",
        "",
        f"Largura: subindo, a cavidade poderia ter uns {f(round(wr, 1))} (o fundo: berço da HW-189, PCM5102, LiPo e a "
        f"torre, com 2,0 entre si; conta, não montada) em vez de {f(ix)}: a v2l troca {f(round(ix - wr, 1))} de largura "
        f"por {f(sub[1][1])} de altura.",
        "",
        "### Conectores da DEV-KIT: o que fica acima de cada um", "",
        "| Conector | Acima dele (em planta) | Folga na vertical |", "| --- | --- | --- |",
        *[f"| {k} | {'nada' if b is None else '`' + b[1] + '`'} | {'—' if b is None else f(round(b[0], 2))} |" for k, b in conn],
        "",
        "### Folgas críticas (menor folga entre corpos)", "",
        "| Par | v2h | v2l |", "| --- | --- | --- |",
        *lin_t,
        "",
        "Medida sólido a sólido (OCCT), em repouso e com as teclas no fundo; paredes e tampa entram como corpos.",
        "",
        f"### Pares abaixo de {f(MXF_ALVO)} na v2l", "",
        "| Par | Folga | Por quê |", "| --- | --- | --- |",
        *sob,
        "",
        "### Fios", "",
        f"Fio 26 AWG de silicone, Ø{f(MXJ_FIO_D)} (valor típico; não verificado), {f(round(a1, 2))} mm²; ocupação do feixe "
        f"{f(MXJ_OCUP)} (não verificado).", "",
        "| Feixe | Fios | Área pedida | Onde passa | Área livre |", "| --- | --- | --- | --- | --- |",
        f"| Teclas → multiplexador (7 sinais, GND, 3,3 V) | {nb} | {f(round(nb * a1 / MXJ_OCUP, 1))} mm² | descida atrás da "
        f"placa perfurada, x {f(round(dx0, 2))}–{f(round(dx1, 2))}, sobre o multiplexador | "
        f"{f(round((dx1 - dx0) * (dy1 - dy0)))} mm² em planta |",
        f"| Tampa → header (OLED 4, funções 5, encoder 5, alto-falante 2) | {nt} | {f(round(nt * a1 / MXJ_OCUP, 1))} mm² | "
        f"faixa atrás da descida, x {f(round(fx0, 2))}–{f(round(fx1, 2))}, y {f(round(fy0, 2))}–{f(round(fy1, 2))}, z "
        f"{f(round(fz0, 2))}–{f(round(fz1, 2))} | {f(round((fy1 - fy0) * (fz1 - fz0)))} mm² de seção |",
        "",
        "As duas são exclusões na checagem (`fios_bloco_descida`, `fios_tampa_faixa`). Os 7 fios do multiplexador ao header "
        "vão pelo fundo, por cima da borda esquerda da DEV-KIT. Nenhum canal precisou alargar a caixa: a descida cabe "
        "entre a placa perfurada e a fileira da tampa, e a faixa, sob as funções.",
        "",
        "### Maiores vazios internos", "",
        "Caixas vazias numa grade de 1 mm sobre as caixas envolventes de cada sólido e de cada exclusão; a de cima não "
        "conta na de baixo.", "",
        "| # | Volume | Tamanho (x × y × z) | Onde | Por que existe |", "| --- | --- | --- | --- | --- |",
        *[f"| {i + 1} | {f(round(v, 1))} cm³ | {f(b[1] - b[0])} × {f(b[3] - b[2])} × {f(b[5] - b[4])} (x {f(b[0])}–{f(b[1])}, "
          f"y {f(b[2])}–{f(b[3])}, z {f(b[4])}–{f(b[5])}) | {_razao_vazio_l(cfg, b)[0]} | {_razao_vazio_l(cfg, b)[1]} |"
          for i, (v, b) in enumerate(vz)],
        "",
        "Nenhum diminui a caixa se for preenchido: a largura vem do bloco e da RJ45 ao lado dele, o fundo do bloco e da "
        "fileira da tampa, a altura da v2h.",
        "",
        "### Torres da tampa", "",
        "- 4 parafusos nos cantos, todos a 4,5 / 4,5 das paredes de dentro. O canto de trás à direita fica sobre a USB-A "
        f"de trás e o canto da DEV-KIT (a PCB a {f(round(iy - d.y - dk.PCB_W, 2))} da parede de trás): uma torre do fundo "
        f"ali, a 2,0 das USB-A e do canto da PCB, pediria a cavidade com {f(round(dt, 2))} de fundo "
        f"(+{f(round(dt - iy, 2))}). Por isso a torre desse canto é **suspensa**: a torre Ø7 e o quadrante até as duas "
        f"paredes, só de z {f(zs_)} a {f(zt_t)} ({f(round(zt_t - zs_, 2))} de altura), fundida nas paredes de trás e "
        f"da direita; a face de baixo fica {f(round(fs_[0], 2))} acima de `{fs_[1]}` (topo das USB-A em z "
        f"{f(round(zu_, 2))}) e a PCB da DEV-KIT {f(round(zs_ - d.z - dk.PCB_T, 2))} abaixo dela.",
        f"  - Porca M2 num sextavado com piso de {f(MXE_PISO)} (3 camadas) e rasgo para a esquerda (para dentro da "
        f"caixa); entre a porca e o topo da torre, {f(round(zt_t - r4[6] - M2_M - 0.1, 2))} de plástico (o que segura o "
        f"aperto; nas outras torres, 1,5). Parafuso **M2 × {r4[5]}** de cima: rosca dentro da porca {f(round(e4, 2))} "
        f"(a porca inteira, {f(round(e4 / M2_P))} fios), a ponta {f(round(p4, 2))} abaixo da porca e "
        f"{f(round(r4[4] - r4[5] - zs_, 2))} acima da face de baixo da torre: não sai dela ({f(round(r4[4] - r4[5] - zu_, 2))} "
        "acima das USB-A). Um M2 × 8 passaria 0,44 acima das USB-A.",
        "  - Imprimir: a face de baixo da torre suspensa é um balanço de 8 × 8 preso em duas paredes: suporte só "
        "embaixo dela (o fundo da caixa fica livre ali). Não há espaço para rampa de 45°: logo abaixo estão a USB-A e a "
        "parede da direita com a abertura dela.",
        "  - A torre do meio da parede da direita (y 48,05, a da v2l anterior) saiu: com os 4 cantos presos ela não "
        "segura nada a mais; a parede da direita fica como a da esquerda, um parafuso em cada ponta.",
        f"- Bloco: 4 torres na tampa, como na v2k: 2 na frente (x {f(lay.postes[0][0])} e {f(lay.postes[1][0])} do bloco, "
        f"entre os resistores da borda) e 2 atrás (x {f(lay.postes[2][0])} e {f(lay.postes[3][0])}, à direita da descida "
        "dos fios e à esquerda da OLED).",
        "",
        "### Montagem à mão", "",
        f"- **Soldas sob a placa perfurada:** o mais perto de um terminal é {sol[1]}, a {f(round(sol[0], 2))}.",
        "- **Chave de fenda (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, "
        "DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo):**",
        *[f"  - {n_} (x {f(round(x, 2))}, y {f(round(y, 2))}): {f(round(dd + 3.0, 2))} até `{o}`" if o else
          f"  - {n_} (x {f(round(x, 2))}, y {f(round(y, 2))}): livre" for n_, x, y, dd, o in par],
        f"- **LiPo:** sai por cima com a tampa aberta. Reserva de inchaço em x {f(lb_.xmin)}–{f(lb_.xmax)}, "
        f"y {f(lb_.ymin)}–{f(lb_.ymax)}.",
        "",
        *_tabela_m2(cfg),
        "### Lista de peças: o que muda", "",
        "- Em relação à v2h: as 7 chaves passam a ser a Redragon (como na v2i); capas maiores (os 4 STLs novos); a placa "
        f"das chaves maior (`placa_chaves_mx.stl`); a placa perfurada de {f(lay.placa_x[1] - lay.placa_x[0])} × "
        f"{f(lay.ymax + 2.0 - tc.PLACA_Y[0])}, ainda cortada de uma 8 × 12; caixa e tampa novas (`caixa.stl`, `tampa.stl`).",
        "- Parafusos e porcas M2 do kit (tabela acima); nada novo a comprar.",
        "",
        "### Ordem de montagem", "",
        "1. Imprimir caixa, tampa (com as 4 torres do bloco), a placa das chaves (PETG preto) e as 7 capas; antes, uma capa "
        "da frente e uma de trás larga para o teste do canto.",
        "2. Porcas M2 nos sextavados, de lado, com pinça: 4 nas torres da caixa (a do canto de trás à direita na torre "
        "suspensa, entrando pela esquerda), 4 nos pilares da DEV-KIT, 4 nas torres da tampa.",
        "3. Placa perfurada: 8 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo; chaves na placa das chaves, descer a "
        "perfurada, virar e soldar; soldar os 9 fios (compridos, até o multiplexador).",
        "4. Fundo: HW-189 no berço, MH-CD42, TDA1308, PCM5102, LiPo (sem ligar), multiplexador com fita; gangorra e jacks com as porcas.",
        "5. DEV-KIT de cima nos pilares (4 × M2 × 6), portas nas aberturas da parede da direita; fios do multiplexador ao header.",
        "6. Tampa de cabeça para baixo: encoder, alto-falante, funções e OLED; o bloco nas torres, 4 × M2 × 10 pela placa perfurada.",
        "7. Tampa em pé atrás da caixa: fios da tampa pela faixa até o header; os do bloco descem atrás da placa até o "
        "multiplexador; LiPo no MH-CD42.",
        "8. Fechar a tampa: 3 × M2 × 8 nos cantos e 1 × M2 × 6 no de trás à direita (o mais curto; um M2 × 8 ali "
        "desce até 0,44 das USB-A); encaixar as capas.",
        "",
        "### Não verificado", "",
        "- O canto das capas (20,54, 99 % de uma 2u): teste com a capa impressa (acima).",
        f"- Torre suspensa: o piso de {f(MXE_PISO)} sob a porca e o balanço impressos com suporte; o aperto do M2 × 6 "
        f"sobre {f(round(zt_t - r4[6] - M2_M - 0.1, 2))} de plástico (conferir na primeira caixa).",
        "- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102).",
        f"- Diâmetro do fio ({f(MXJ_FIO_D)}) e ocupação do feixe ({f(MXJ_OCUP)}).",
        "- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.",
        "- As pendências da chave e da capa são as da v2h (abaixo).",
        "",
        *_redragon(cfg, pecas, f),
    ]
    return "\n".join(linhas + _mx_comum(zt, lay)) + "\n\n"


def v2l_mx_espaco():
    c, _ = v2_coluna_alinhada(montagem_zt(MXL_ZT).base)
    peca(c, "ky040").build = ky040_fios_por_baixo
    _, _, iz = c.inner
    lay = layout_mx_espaco()
    zt = iz + LID
    g = mxgeo(zt, lay)
    m = B_BORDA - (B_SOBRA - tc.FOLGA_GUIA)
    x0 = _bb(peca(c, "ky023")).xmax + MXF_ALVO - lay.placa_x[0]  # placa perfurada a 2,0 do joystick
    y0 = MXJ_Y0  # torres da frente do bloco a 2,0 da parede
    d = peca(c, "devkit")
    zpcb = d.z + dk.PCB_T
    # RJ45 fora de baixo da tecla 6: a carcaça de baixo dela (de zp para cima) a 2,0 da RJ45, de lado
    dz = g.zp - (zpcb + dk.RJ45_TOP)
    gx_ = math.sqrt(max(MXF_ALVO ** 2 - dz ** 2, 0.0))
    X = x0 + lay.teclas[6].sx + MX_CORPO / 2 + gx_ - dk.RJ45_X0
    # USB-A atrás da placa das chaves (a borda de trás dela fica 0,94 acima do topo das USB-A): 2,0 na diagonal
    dzq = (g.P - MX_PLACA_T) - (zpcb + dk.USBA_TOP)
    yq = y0 + MXE_YMAX + m
    Y = yq + math.sqrt(max(MXF_ALVO ** 2 - dzq ** 2, 0.0)) - (dk.USBA_Y1 - dk.USBA_W / 2)
    W = round(X + dk.LEN_OVER_PORTS + mt.GAP, 2)
    # fileira da tampa: a OLED 2,0 atrás da placa das chaves; as funções 2,0 atrás das torres de trás do bloco
    yo = max(yq + MXF_ALVO, y0 + MXE_YMAX + MXF_ALVO + M2_TORRE + MXF_ALVO - 9.15)
    fl = _bb(peca(c, "funcao_1"))
    # fundo: a DEV-KIT a 2,0 da parede de trás, ou a fiação atrás das funções (4 atrás do módulo, como na v2k)
    D = round(max(Y + dk.PCB_W + MXF_ALVO, yo + 9.15 + (fl.ymax - fl.ymin) + 4.0), 2)
    c.inner = (W, D, iz)
    rt = gb.BOSS_D / 2
    # 4 torres nos cantos; a de trás à direita fica sobre a USB-A e o canto da DEV-KIT: suspensa das duas paredes,
    # com a face de baixo 2,0 acima do topo das USB-A
    c.torres = [(4.5, 4.5), (W - 4.5, 4.5), (4.5, D - 4.5), (W - 4.5, D - 4.5)]
    c.suspensas = {3: round(zpcb + dk.USBA_TOP + MXF_ALVO, 2)}
    d.x, d.y, d.rz = X, Y, 0
    t = peca(c, "tecla_1")
    t.x, t.y = x0, y0
    bloco_mx(c, lay)  # (tira o multiplexador, que volta abaixo, no fundo)
    # fundo, coluna da esquerda: HW-189 a 2,0 da torre do canto; MH-CD42 atrás dela; gangorra depois dos fios dele
    hw = c.bercos[0]
    dy_hw = max(0.0, 4.5 + rt + MXF_ALVO - (hw[1] + 0.5))  # a HW-189 fica 0,5 dentro do berço
    if dy_hw:
        peca(c, "usbc_painel").y += dy_hw
        b5 = hw[5]
        c.bercos[0] = (hw[0], hw[1] + dy_hw, hw[2], hw[3], hw[4], (b5[0], b5[1] + dy_hw, b5[2], b5[3], b5[4]))
        hw = c.bercos[0]
    mh = _pos(c, "mhcd42", x=MXF_ALVO, rz=-90, y=hw[1] + hw[3] + MXF_ALVO)
    _pos(c, "chave", y=_bb(mh).ymax + 8.0 + MXF_ALVO)
    # jacks na parede de trás, como na v2i
    xj = 4.5 + rt + MXF_ALVO
    for nome in ("jack_audio", "jack_midi"):
        _pos(c, nome, x=xj, ymax=D + 5.5)
        xj = _bb(peca(c, nome)).xmax + MXF_ALVO
    # fundo, sob o bloco: TDA1308 e PCM5102 à direita da HW-189; LiPo a 2,0 das torres da direita; multiplexador à
    # esquerda da DEV-KIT, sob a borda de trás da placa perfurada
    xh = hw[0] + hw[2] + MXF_ALVO  # 2,0 do berço da HW-189
    tda = _pos(c, "tda1308", x=xh, y=MXF_ALVO)
    pcm = _pos(c, "pcm5102", rz=0, x=xh, y=_bb(tda).ymax + MXF_ALVO)
    lp = _pos(c, "lipo", xmax=W - 4.5 - rt - MXF_ALVO, y=1.5)
    lp.y += 1.0  # a célula a 2,5 da parede (a reserva de inchaço a 1,5)
    c.pecas[:] = [p for p in c.pecas if p.nome != "mux"]
    c.pecas.append(P("mux", mux_chao, 0, 0, 0, rz=0, grupo="controles"))
    mx_ = _pos(c, "mux", xmax=X + dk.HOLE_INSET - M2_TORRE / 2 - MXF_ALVO, y=_bb(pcm).ymax + MXF_ALVO)  # 2,0 do pilar
    mb = _bb(mx_)
    # tampa: alto-falante 2,0 atrás do encoder (v2i); 3 funções + OLED numa fileira atrás do bloco, a OLED 2,0 à
    # esquerda das USB-A e 2,0 atrás da placa das chaves; as funções 2,0 atrás das torres de trás do bloco
    ky = _bb(peca(c, "ky040"))
    _pos(c, "alto_falante", x=5.0, y=ky.ymax + MXF_ALVO)
    ol = _bb(peca(c, "oled"))
    larg = 3 * (fl.xmax - fl.xmin) + (ol.xmax - ol.xmin) + 3 * MXJ_VAO
    x = min(x0, X + dk.USBA_X0 - MXF_ALVO - larg)
    for nome in ("funcao_1", "funcao_2", "funcao_3", "oled"):
        _pos(c, nome, x=x, y=yo + (0.0 if nome == "oled" else 9.15))  # 9,15: capas no eixo da área visível (v2i)
        x = _bb(peca(c, nome)).xmax + MXJ_VAO
    # aberturas das portas na parede da direita; exclusões: plugues para fora, descida dos fios do bloco até o
    # multiplexador e a faixa dos fios da tampa até o header
    for nome, yl_, w_, h_ in (("rj45", dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), ("usb_a_0", dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                              ("usb_a_1", dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)):
        c.recortes_extra.append(gb.porta_parede(c, "+x", (W, Y + yl_, zpcb + h_ / 2), w_ + 2 * gb.TOL, h_ + 2 * gb.TOL,
                                                f"porta_{nome}"))
    yb = y0 + MXE_YMAX + 2.0  # aresta de trás da placa perfurada
    jz = max(_bb(peca(c, n_)).zmax for n_ in ("jack_audio", "jack_midi"))
    fz = min(_bb(peca(c, n_)).zmin for n_ in ("funcao_1", "funcao_2", "funcao_3"))
    desc = (mb.xmin, mb.xmax, yb - 1.0, yb + 3.0, mb.zmax + 4.0, g.zp - P_T - tc.PONTA - 0.1)
    faixa = (ky.xmax, X + dk.HDR_X0, mb.ymax + MXF_ALVO, D - 0.5, jz + MXF_ALVO, fz - 0.2)
    zd = d.z

    def loc_box(xa_, xb_, ya_, yb_, za_, zb_):  # caixa global → coordenadas da DEV-KIT (rz=0)
        return box(xb_ - xa_, yb_ - ya_, zb_ - za_, xa_ - X, ya_ - Y, za_ - zd)

    def devkit_v2l():
        p = dk.build()
        p.keepout("fios_bloco_descida", loc_box(*desc))
        p.keepout("fios_tampa_faixa", loc_box(*faixa))
        for k_, (yc, w, h) in {"rj45": (dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), "usb_a_0": (dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                               "usb_a_1": (dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)}.items():
            p.keepout(f"{k_}_plugue", box(30.0, w - 2.0, h - 2.0, dk.LEN_OVER_PORTS + mt.GAP + mt.WALL + 0.5, yc - w / 2 + 1.0,
                                          dk.PCB_T + 1.0))
        return p
    d.build = devkit_v2l
    c.m2 = fixacoes_m2(c, lay)
    c.pecas.append(P("porcas_tampa", lambda: porcas_m2(c.m2, True), 0, 0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("porcas_fundo", lambda: porcas_m2(c.m2, False), 0, 0, 0, grupo="placa"))
    c.fixacao = fixar_m2
    c.mx_rel = relatorio_mx_espaco
    c.folga_min = MXF_MIN
    c.explodir = True
    c.stl_caixa = True
    c.descida, c.faixa_fios, c.rj_gx = desc, faixa, gx_
    c.notas[:] = [n_ for n_ in c.notas if not n_.startswith(("Alto-falante preso", "Encoder na coluna"))]
    c.notas.append("Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED "
                   "numa fileira atrás do bloco.")
    c.notas.append("DEV-KIT como na v2h (deitada, portas na parede da direita), agora com as aberturas da RJ45 e das USB-A; "
                   "a RJ45 fica à direita da tecla 6, não embaixo dela.")
    return c, (f"A v2h com capas maiores: passo de 22,86 (9 furos, 1,2u) e fileiras 2,54 mais fundas, a mesma tampa (alto-"
               f"falante em cima à esquerda, funções e OLED numa fileira atrás do bloco, encoder na coluna da esquerda, 3 "
               f"teclas atrás de 4), com a {MXF_NOME} e as regras da v2i (folga de 1,5 a 2,0, porcas M2 presas).")


VARIANTES = {
    "v0-base": v0_base,
    "v1-fileira-frente": v1_fileira_frente,
    "v2-coluna-alinhada": v2_coluna_alinhada,
    "v3-fileira-frente-larga": v3_fileira_frente_larga,
    "v4-coluna-alinhada-larga": v4_coluna_alinhada_larga,
    "v5-teclas-toque": v5_teclas_toque,
    "v2a-bloco-teclas": v2a_bloco_teclas,
    "v4a-bloco-teclas": v4a_bloco_teclas,
    "v2c-bloco-tras-largo": v2c_bloco_tras_largo,
    "v2e-mx": v2e_mx,
    "v2h-mx-largo": v2h_mx_largo,
    "v2i-mx-folgada": v2i_mx_folgada,
    "v2j-mx-funda": v2j_mx_funda,
    "v2k-14-teclas": v2k_14_teclas,
    "v2l-mx-espaco": v2l_mx_espaco,
}


# ------------------------------------------------------------------ montagem, checagem e vista
def montar(cfg):
    pecas = mt.instanciar(cfg)
    rs, pil = build.recortes(cfg, pecas)
    for x, y, lx, ly, nome in getattr(cfg, "rebaixos", []):  # áreas de toque: rebaixo na face de cima
        f = cq.Workplane().add(rbox(lx, ly, REBAIXO + 1.0, tc.RAIO, x, y, cfg.inner[2] + LID - REBAIXO)).edges("<Z")
        rs.append(gb.Recorte("tampa", f.chamfer(REBAIXO, RAMPA).val(), nome))
    rs += getattr(cfg, "recortes_extra", [])  # acordes em bloco: o poço da tampa
    casco = gb.casco(cfg, rs, pil, cfg.bercos)
    tampa = gb.tampa(cfg, rs, gb.parafusos_tampa(cfg, pecas))
    if getattr(cfg, "fixacao", None):  # v2i: porcas M2 presas no casco e na tampa
        casco, tampa = cfg.fixacao(cfg, pecas, casco, tampa)
    return cfg, pecas, casco, tampa


def _cena(assy):
    ren = vtkRenderer()
    for a in toVTKAssy(assy, edges=False, tolerance=0.02, angularTolerance=0.15):
        ren.AddActor(a)
    for act in ren.GetActors():
        pr = act.GetProperty()
        pr.SetSpecular(0.25)
        pr.SetSpecularPower(20)
        pr.SetAmbient(0.25)
        pr.SetDiffuse(0.85)
    vtkMapper.SetResolveCoincidentTopologyToPolygonOffset()
    ren.SetBackground(0.97, 0.97, 0.96)
    ren.SetBackground2(0.80, 0.83, 0.88)
    ren.GradientBackgroundOn()
    ren.SetUseFXAA(True)
    win = vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*TAMANHO)
    win.AddRenderer(ren)
    return ren, win


def camera_da_base(assy):
    """A mesma conta de render.render(..., "topo", ortho=True, zoom=1.1) para a base."""
    ren, win = _cena(assy)
    ren.ResetCamera()
    cam = ren.GetActiveCamera()
    fp = cam.GetFocalPoint()
    d, up = rd.VIEWS["topo"]
    dist = cam.GetDistance()
    cam.SetPosition(fp[0] + d[0] * dist, fp[1] + d[1] * dist, fp[2] + d[2] * dist)
    cam.SetViewUp(*up)
    cam.ParallelProjectionOn()
    ren.ResetCamera()
    cam.Zoom(ZOOM)
    par = {"foco": cam.GetFocalPoint(), "pos": cam.GetPosition(), "up": cam.GetViewUp(), "escala": cam.GetParallelScale()}
    win.Finalize()
    return par


def topo(assy, caminho, par):
    ren, win = _cena(assy)
    cam = ren.GetActiveCamera()
    cam.ParallelProjectionOn()
    cam.SetFocalPoint(*par["foco"])
    cam.SetPosition(*par["pos"])
    cam.SetViewUp(*par["up"])
    cam.SetParallelScale(par["escala"])
    ren.ResetCameraClippingRange()
    win.Render()
    w2i = vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtkPNGWriter()
    wr.SetFileName(str(caminho))
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()
    win.Finalize()


def camera_teclas(cfg, par):
    """Close das teclas: mesma direção e mesmo foco em Z da vista de topo, centrada no bloco."""
    x0, y0 = cfg.bloco_xy
    lay = cfg.bloco_lay
    cx, cy = x0 + getattr(lay, "xmax", B_XMAX) / 2, y0 + getattr(lay, "ymax", B_YMAX) / 2
    fz = par["foco"][2]
    dz = par["pos"][2] - fz
    return {"foco": (cx, cy, fz), "pos": (cx, cy, fz + dz), "up": par["up"], "escala": B_YMAX / 2 + 6.0}


def main(nomes):
    base = montar(mt.base())
    par = camera_da_base(build.assembly(*base))
    for n in nomes or list(VARIANTES):
        cfg, troca = VARIANTES[n]()
        cfg.nome, cfg.titulo = n, f"Variante {n}"
        cfg, pecas, casco, tampa = montar(cfg)
        probs = verificar.checar(pecas, casco, tampa, cfg.ignorar)
        if getattr(cfg, "folga_min", None):  # v2i: folga mínima entre corpos, com as exceções justificadas
            cfg._casco, cfg._tampa = casco, tampa
            cfg.folgas_medidas = _medir(cfg, pecas, casco, tampa, 2.0)
            probs += [f"folga {a}.{v[1]} × {b}.{v[2]}: {v[0]:.2f} < {cfg.folga_min}" for (a, b), v in cfg.folgas_medidas.items()
                      if v[0] < cfg.folga_min and not _exc(a, b, EXC_MXF)]
        d = OUT / n
        d.mkdir(parents=True, exist_ok=True)
        rel = build.relatorio(cfg, pecas, casco, tampa, probs)
        if getattr(cfg, "rebaixos", None):  # sem capas, a regra da gaveta não se aplica
            a, b = rel.index("## Teclas: guia"), rel.index("## Checagem")
            rel = rel[:a] + relatorio_toque() + rel[b:]
        if getattr(cfg, "mx", False):  # chaves MX: sem guia no quadro, outra conta
            a, b = rel.index("## Teclas: guia"), rel.index("## Checagem")
            rel = rel[:a] + getattr(cfg, "mx_rel", relatorio_mx)(cfg, pecas) + rel[b:]
            exportar_mx(cfg.bloco, d, cfg.bloco_lay)
            if getattr(cfg, "bloco2_lay", None):  # v2k: a placa das chaves do 2º bloco (recorte da torre do canto)
                q = mxquadro(cfg.bloco, cfg.bloco2_lay).items[0][1]
                cq.exporters.export(q.translate((0, 0, -q.BoundingBox().zmin)), str(d / "placa_chaves_mx_2.stl"),
                                    tolerance=0.02, angularTolerance=0.1)
            if getattr(cfg, "stl_caixa", False):  # v2j: caixa e tampa novas (aberturas das portas, torres)
                cq.exporters.export(casco, str(d / "caixa.stl"), tolerance=0.05, angularTolerance=0.2)
                cq.exporters.export(tampa.rotate((0, 0, 0), (1, 0, 0), 180), str(d / "tampa.stl"), tolerance=0.05,
                                    angularTolerance=0.2)
        elif getattr(cfg, "bloco", None):  # acordes em bloco: outra guia, outra conta
            a, b = rel.index("## Teclas: guia"), rel.index("## Checagem")
            rel = rel[:a] + relatorio_bloco(cfg.bloco, cfg.bloco_lay) + rel[b:]
            exportar_bloco(cfg.bloco, d, cfg.bloco_lay)
        (d / "relatorio.md").write_text(f"{troca}\n\n{rel}", encoding="utf-8")
        assy = build.assembly(cfg, pecas, casco, tampa)
        topo(assy, d / "topo.png", camera_da_base(assy) if getattr(cfg, "explodir", False) else par)
        if getattr(cfg, "bloco", None):
            topo(assy, d / "close_teclas.png", camera_teclas(cfg, par))
        if getattr(cfg, "mx", False):
            cb = cfg
            if getattr(cfg, "bloco2_xy", None):  # v2k: o corte passa pelo 2º bloco, sobre a DEV-KIT
                cb = types.SimpleNamespace(bloco=cfg.bloco, bloco_xy=cfg.bloco2_xy, bloco_lay=cfg.bloco2_lay)
                corte_portas(cfg, pecas, casco, tampa, d / "corte_portas.png")
            corte_mx(cb, pecas, casco, tampa, d / "corte_tecla.png")
            if getattr(cfg, "suspensas", None):  # v2l: a torre suspensa do canto de trás à direita
                corte_canto(cfg, pecas, casco, tampa, d / "corte_canto.png")
        if getattr(cfg, "explodir", False):
            rd.render(build.assembly(cfg, pecas, casco, tampa, explode=18.0), str(d / "explodido.png"), "iso", zoom=1.0)
        print(n, cfg.inner, "OK" if not probs else probs, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--varredura"]:
        varredura(sys.argv[2:])
    else:
        main(sys.argv[1:])
