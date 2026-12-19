"""Teclas de acorde: bloco de 7 chaves MX (Redragon Tiger A118L-PC) com capas impressas.

Decisão do operador (2026-12-16): o arranjo v2l. Fileira da frente com os graus 1, 3, 5 e 7;
fileira de trás com 2, 4 e 6, da largura do bloco (a 2 e a 6 largas, a 4 no meio). As capas
ficam com 0,6 entre vizinhas num poço só da tampa e cada uma se apoia só na haste da chave.

A grade é a da placa perfurada (2,54): passo de 9 furos (22,86) entre as hastes da frente e 12
furos (30,48) entre as fileiras, para as chaves continuarem soldadas na mesma placa. A divisão
frente/trás do fundo deixa a capa da frente e as de trás largas com o mesmo canto até a haste
(20,54), abaixo do de uma capa 2u comum (20,73), onde a Cherry põe nivelador.

Montagem do bloco: a placa das chaves (1,5 de PETG preto, recortes de 14,0) segura as 7 chaves;
os terminais soldam na placa perfurada 5,0 abaixo, que leva os pull-ups de 10 kΩ, os resistores
da borda da frente e o 33 Ω 3 W por baixo. 4 parafusos M2 × 10 sobem por baixo da placa
perfurada, passam pela placa das chaves e prendem em porcas nas torres da tampa. O
multiplexador fica no fundo da caixa, fora de baixo da placa: nenhuma solda fica coberta.

Peças separadas para a checagem (itens da mesma peça não se conferem entre si): `tecla(grau)`
(uma por acorde), `quadro()` (a placa das chaves), `chaves()`, `placa()` e `mux()`.

Convenção (coordenadas do bloco): X = 0 na aresta esquerda da capa do grau 1, Y = 0 na frente
das capas da frente, Z = chão interno da cavidade (os Z já são os da montagem). A montagem
posiciona todas as peças do bloco com o mesmo P(x0, y0, 0).
"""

from __future__ import annotations

import math
import types

import cadquery as cq

from . import m2
from .common import Part, Spec, box, cyl, pcb, rbox
from .painel import P_PITCH, P_T, R3_D, R3_FIO, R3_L, RES_D, RES_FIO, RES_L, SPERF

S = Spec(
    "teclas",
    "Teclas de acorde: bloco MX da v2l (capas, placa das chaves e placa perfurada; projeto nosso)",
    {
        "decisao": "decisão do operador de 2026-12-16, passada pelo coordenador: arranjo v2l (graus 1-3-5-7 na frente, "
                   "2-4-6 atrás, da largura do bloco)",
        "grade": "placa perfurada de 2,54: cada haste cai num furo em Y e num furo ou a meio furo em X (o terminal "
                 "(−3,81; 2,54) da MX já fica a meio passo)",
        "projeto": "parâmetro de projeto (escolha nossa)",
        "comunidade": "capa MX comum de 1u com 18,2 de base (n × 19,05 − 0,85); sem desenho oficial",
    },
    note="O canto da capa até a haste fica em 99 % do de uma 2u: imprimir uma capa da frente e uma de trás larga e "
         "apertar no canto antes das 7.",
)
PASSO = S.d("PASSO", 9 * P_PITCH, "grade", "9 furos = 22,86 = 1,2u entre as hastes da frente")
FILEIRAS = S.d("ENTRE_FILEIRAS", 12 * P_PITCH, "grade", "12 furos = 30,48 entre as hastes da frente e as de trás")
VAO = S.d("VAO", 0.6, "projeto", "entre capas vizinhas (0,3 por lado) e entre o bloco e a borda do poço; conferir com duas capas impressas", ok=False)
LARGA = S.d("TRAS_LARGA", PASSO - VAO + 4 * P_PITCH, "grade", "capas 2 e 6: 32,42, haste no centro a 2 furos da haste da 1 (e a 25 furos, a 6); a 4 fica com o resto, 24,8")
_S = 2 * (FILEIRAS - VAO)  # frente + trás = 59,76
_A, _B = LARGA / 2, (PASSO - VAO) / 2
FUNDO_FRENTE = S.d("FUNDO_FRENTE", round((_S + 4 * (_A ** 2 - _B ** 2) / _S) / 2, 2), "projeto", "34,53: a capa da frente e as de trás largas com o mesmo canto até a haste (20,54)")
FUNDO_TRAS = round(_S - FUNDO_FRENTE, 2)  # 25,23
X_MAX = round(4 * PASSO - VAO, 2)  # 90,84: largura do bloco de capas
Y_MAX = round(FUNDO_FRENTE + VAO + FUNDO_TRAS, 2)  # 60,36: fundo do bloco de capas
CAPA_1U = S.d("CAPA_1U", 18.2, "comunidade", "base de uma capa MX de 1u, para comparar o canto com o de uma 2u", ok=False)
RAIO = S.d("RAIO", 1.5, "projeto", "cantos verticais da capa")
RAIO_TOPO = S.d("RAIO_TOPO", 0.6, "projeto", "borda de cima arredondada; imprime em pé com camadas de 0,12–0,16")
CONICO = S.d("CONICO", 4.0, "projeto", "laterais da capa em cone: o ponto mais largo fica na base", unit="°")
PAREDE = S.d("PAREDE", 1.2, "projeto", "parede da capa (3 perímetros de 0,4)")
TETO_FRENTE = S.d("TETO_FRENTE", 2.5, "projeto", "teto das capas da frente sobre a haste: 1 a mais que as de trás, para achar a fileira pelo tato")
TETO_TRAS = S.d("TETO_TRAS", 1.5, "projeto", "teto das capas de trás")
FOLGA_FUNDO = S.d("FOLGA_FUNDO", 2.0, "projeto", "capa a 2,0 da placa das chaves no fim de um curso de 4,0; com os 3,5 da Redragon, 2,5")
PLACA_Z = S.d("PLACA_PERF", 18.2, "projeto", "face de cima da placa perfurada; a altura da caixa (32,4) vem dela e da altura da chave")
QUADRO_BORDA = S.d("PLACA_CHAVES_BORDA", 1.2, "projeto", "placa das chaves além das capas nos lados e atrás")
BORDA_FRENTE = S.d("BORDA_FRENTE", 6.0, "projeto", "placas (das chaves e perfurada) 6,0 à frente das capas: leva os resistores da borda")
PLACA_ESQ = S.d("PLACA_PERF_ESQ", 3.5, "projeto", "placa perfurada 3,5 à esquerda das capas")
PLACA_DIR = S.d("PLACA_PERF_DIR", 1.32, "projeto", "placa perfurada 1,32 à direita das capas (95,66 de largura: cabe na 8 × 12 deitada)")
PLACA_TRAS = S.d("PLACA_PERF_TRAS", 2.0, "projeto", "placa perfurada 2,0 atrás das capas")
ESP_D = S.d("ESPACADOR_D", 4.6, "projeto", "espaçadores da placa das chaves até a placa perfurada, nos 4 parafusos do bloco")
ESP_FURO = S.d("ESPACADOR_FURO", 2.2, "projeto", "furo dos espaçadores e da placa das chaves para o M2")
PONTA = 1.5  # pontas de terminais abaixo da placa perfurada depois de cortadas (convenção do projeto)
COR_PLACA = "plastic_black"  # placa das chaves em PETG preto: pelo vão entre as capas aparece uma linha escura
GRAUS = (1, 2, 3, 4, 5, 6, 7)

SMX = Spec(
    "chave_mx",
    "Chave mecânica MX: Redragon Tiger A118L-PC (as medidas da chave vêm do padrão MX, desenhos da Cherry e da Gateron)",
    {
        "cherry": "Cherry, página 'MX Series Key Switch' de 22/01/2007 (cherrycorp.com/english/switches/key/mx.htm; cópia em "
                  "media.onlinecomponents.com/productfiles/mf-che/cherry%20mx%20series%20key%20switch.pdf): alturas, placa, "
                  "layout da PCB, recorte do nivelador",
        "mx2a": "Cherry MX2A-L1NA (MX2A Red), datasheet em pim.cherry-world.net/datasheet/23121: curso 4, pré-curso 2, 45 cN, "
                "altura 18,5, 15,63 de lado (sem desenho)",
        "gateron": "Gateron G PRO 3.0 Black, KS-9A10B060NW-Y51, desenho de 30/04/2023 (gateron.com/pages/product-specification): "
                   "a referência do padrão MX que cota a cruz, os furos e a carcaça de cima",
        "vendedor": "Redragon Tiger A118L-PC, descrição do vendedor na Amazon (B0FQYZDMXK); não verificada",
        "projeto": "parâmetro de projeto (escolha nossa)",
        "comunidade": "convenção das capas MX comerciais, sem desenho oficial",
    },
    note="A Redragon não publica desenho: as medidas da chave são as do padrão MX (Cherry e Gateron), não medidas na "
         "Redragon; medir na peça quando chegar. Compra ainda não confirmada pelo operador.",
)
_NM = "; Redragon: não medido; medir na peça quando chegar"


def _mx(nome, v, src, como):
    return SMX.d(nome, v, src, como + _NM, ok=False)


MX_HASTE = _mx("HASTE", 10.2, "cherry", "topo da haste acima da face de cima da placa: 0,60 pol da PCB menos 0,197 pol da PCB à placa")
MX_TOPO = _mx("CARCACA_TOPO", 6.6, "gateron", "11,60 (topo da carcaça acima da base) − 5,00; Cherry: 0,46 − 0,197 pol")
MX_BAIXO = _mx("PLACA_A_PCB", 5.0, "gateron", "5,00 da face de cima da placa à base da carcaça, que assenta na placa perfurada; Cherry: 0,197 +0,012 pol")
MX_PINO = _mx("TERMINAIS", 3.3, "cherry", "0,13 pol abaixo da base; cortados a 1,5 abaixo da placa perfurada")
MX_POSTE = _mx("POSTE", 2.7, "gateron", "pino central 2,70 abaixo da base")
MX_POSTE_D = _mx("POSTE_D", 3.85, "gateron", "pino central Ø3,85; furo Ø4,00 ± 0,10")
MX_RECORTE = _mx("RECORTE", 14.0, "gateron", "recorte da placa 14,00 +0,05/−0,02; Cherry: 0,551 ± 0,002 pol")
MX_PLACA_T = _mx("PLACA_T", 1.5, "gateron", "placa de 1,50 +0,01/−0,05; Cherry: 0,06 ± 0,004 pol")
MX_CURSO = _mx("CURSO_MX", 4.0, "gateron", "curso total do padrão MX, 4,0 (Cherry 0,16 −0,015 pol): a capa é desenhada para ele")
MX_CARC_X = _mx("CARCACA_X", 15.9, "gateron", "carcaça de cima 15,90 × 15,70 na base; MX2A: 15,63")
MX_CARC_Y = _mx("CARCACA_Y", 15.7, "gateron", "idem")
MX_CORPO = _mx("CORPO", 14.0, "gateron", "carcaça de baixo 14,00 ± 0,05 (passa no recorte)")
MX_ABAS = _mx("TRAVAS", 14.9, "gateron", "travas sob a placa: 14,90")
MX_CRUZ = _mx("CRUZ", 4.0, "gateron", "cruz 4,00 +0,05/−0,1 nos dois sentidos")
MX_CRUZ_X = _mx("CRUZ_BARRA_Y", 1.3, "gateron", "barra no sentido Y: 1,30 ± 0,04 de largura")
MX_CRUZ_Y = _mx("CRUZ_BARRA_X", 1.1, "gateron", "barra no sentido X: 1,10 ± 0,04 de espessura")
CURSO = SMX.d("CURSO", 3.5, "vendedor", "curso total 3,5 ± 0,3; pré-curso 2,0 ± 0,5; 50 ± 5 gf", ok=False)
MX_TOPO_W = SMX.d("CARCACA_TOPO_W", 11.0, "projeto", "largura do topo da carcaça, só para a vista (o desenho não cota)", ok=False)
MX_ABERTURA = SMX.d("ABERTURA", 6.0, "comunidade", "abertura no topo da carcaça por onde a haste da capa desce no fim do curso (não cotada)", ok=False)
MX_BOSS_D = SMX.d("HASTE_CAPA_D", 5.5, "comunidade", "haste da capa Ø5,5 em volta da cruz", ok=False)
MX_ENC_PROF = SMX.d("ENCAIXE_PROF", 3.4, "projeto", "encaixe de 3,4: a haste da capa fica 0,2 acima da carcaça em repouso (a cruz sobe 3,6)")
MX_ENC_FOLGA = SMX.d("ENCAIXE_FOLGA", 0.1, "projeto", "encaixe 0,10 maior que a cruz em cada medida (4,10 × 1,20 e 1,40 × 4,10); ajustar com uma capa de teste", ok=False)
MX_T = ((-3.81, 2.54), (2.54, 5.08))  # [cherry, gateron] terminais (grade de 1,27); sem pinos plásticos (3 pinos)
NOME = "Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5)"

SX = Spec(
    "cd74hc4067",
    "Módulo multiplexador CD74HC4067 16 canais (SmartKits SK3048)",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-multiplexador-cd74hc4067-16-canais (SK3048, R$ 8,90: 'Aproximadamente 17,6mm x 40,5mm', ≈2,3 g, 2–6 V)",
        "projeto": "a listagem não dá furos nem alturas: suposição nossa",
    },
    note="C0–C6: graus 1–7; C9: divisor da bateria; C15: clique do joystick. SIG no GPIO20 (pino 13); proposta do firmware (PR #6). No fundo da caixa, CI para cima, sobre fita dupla-face de espuma, ligado por fios.",
)
MUX_L = SX.d("PCB_L", 40.5, "smartkits", "≈40,5 ('aproximadamente')", ok=False)
MUX_W = SX.d("PCB_W", 17.6, "smartkits", "≈17,6 ('aproximadamente')", ok=False)
MUX_T = SX.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
MUX_CI = SX.d("CI_H", 2.0, "projeto", "CI SSOP-24 ≈8,2 × 5,3 × 2", ok=False)
MUX_FURO_D = SX.d("FURO_D", 3.0, "smartkits", "2 furos no lado das 8 vias: Ø medido na foto do anúncio", ok=False)
MUX_FURO_X = SX.d("FURO_X", 2.5, "smartkits", "centro dos furos à borda comprida, pela foto", ok=False)
MUX_FURO_Y = SX.d("FURO_Y", 2.5, "smartkits", "centro dos furos às pontas, pela foto", ok=False)

SC = Spec(
    "cap100n",
    "Capacitor cerâmico 100 nF radial (só o do multiplexador está modelado)",
    {"generico": "capacitor cerâmico radial genérico; nenhuma listagem escolhida ainda"},
)
C_W = SC.d("W", 5.0, "generico", "envelope 5 × 2,5 × 5", ok=False)
C_T = SC.d("T", 2.5, "generico", "idem", ok=False)
C_H = SC.d("H", 5.0, "generico", "idem", ok=False)


# ------------------------------------------------------------------ arranjo
def _tecla(xc, yc, w, dp, rot=0):
    """Capa w × dp centrada em (xc, yc), com a haste da chave no centro e o giro da chave em graus."""
    return types.SimpleNamespace(xc=xc, yc=yc, w=w, dp=dp, sx=xc, sy=yc, rot=rot)


def layout(torres_x=(18.5, 72.3, 24.0, 44.0), folga=2.0):
    """O arranjo v2l. `torres_x`: x (do bloco) das 4 torres da tampa que prendem o bloco: as 2 da frente entre os
    resistores da borda, as 2 de trás à direita da descida dos fios e à esquerda da OLED; `folga`: entre elas e as
    capas."""
    wf = PASSO - VAO
    w4 = X_MAX - 2 * LARGA - 2 * VAO
    yf, yb = FUNDO_FRENTE / 2, FUNDO_FRENTE + VAO + FUNDO_TRAS / 2
    t = {}
    for g in GRAUS:
        if g % 2:
            xc = wf / 2 + (g - 1) // 2 * PASSO
            t[g] = _tecla(xc, yf, wf, FUNDO_FRENTE)
        else:
            xc, w = {2: (LARGA / 2, LARGA), 4: (LARGA + VAO + w4 / 2, w4), 6: (X_MAX - LARGA / 2, LARGA)}[g]
            t[g] = _tecla(xc, yb, w, FUNDO_TRAS)
    t[6].rot = 90  # terminais da 6 para −x
    o = t[1]

    def gx(n):  # grade da placa perfurada a partir da haste da tecla 1
        return o.sx + n * P_PITCH

    def gy(n):
        return o.sy + n * P_PITCH

    r = m2.TORRE_D / 2
    yf_, yp = -(folga + r), Y_MAX + folga + r
    xa, xb, xc, xd = torres_x
    m = QUADRO_BORDA
    return types.SimpleNamespace(
        teclas=t, xmax=X_MAX, ymax=Y_MAX,
        placa_x=(-PLACA_ESQ, X_MAX + PLACA_DIR), placa_y=(-BORDA_FRENTE, Y_MAX + PLACA_TRAS),
        chapeus=[(0.0, 0.0, X_MAX, Y_MAX, RAIO)],
        # postes: os 4 parafusos do bloco (M2 × 10 de baixo até a porca na torre da tampa) e o rasgo de cada porca
        postes=((xa, yf_), (xb, yf_), (xc, yp), (xd, yp)), postes_dir=((-1, 0), (1, 0), (0, 1), (0, 1)),
        quadro=[(-m, -BORDA_FRENTE, X_MAX + m, Y_MAX + m, 2.0),
                (xa - 4.0, yf_ - r, xa + 4.0, 0.0, 1.5), (xb - 4.0, yf_ - r, xb + 4.0, 0.0, 1.5),
                (xc - 4.0, Y_MAX, xc + 4.0, yp + r, 1.5), (xd - 4.0, Y_MAX, xd + 4.0, yp + r, 1.5)],
        placa_mais=[(xa - 4.0, yf_ - 3.0, xa + 4.0, -BORDA_FRENTE + 1.0), (xb - 4.0, yf_ - 3.0, xb + 4.0, -BORDA_FRENTE + 1.0),
                    (xc - 4.0, Y_MAX + 1.7, xc + 4.0, yp + 3.0), (xd - 4.0, Y_MAX + 1.7, xd + 4.0, yp + 3.0)],
        # pull-ups: 4 furos à frente da haste e 6 atrás (no meio entre as carcaças das fileiras)
        faixa=(4 * P_PITCH, 6 * P_PITCH),
        resistores=[("r100k", gx(-1), gy(-7)), ("r100k", gx(7), gy(-7)), ("r10", gx(12), gy(-7)), ("r5k1", gx(17), gy(-7))],
        r33=(gx(0), gy(16)),  # sobre o multiplexador, no fundo; o terminal da 2 (5,08 atrás da haste) fica fora dele
    )


def geo(zt):
    """Alturas do bloco: zp = face de cima da placa perfurada, P = face de cima da placa das chaves, topo da carcaça,
    topo da haste e zc = base da parede da capa em repouso."""
    zp = PLACA_Z
    pl = zp + MX_BAIXO
    return types.SimpleNamespace(zt=zt, zp=zp, P=pl, topo=pl + MX_TOPO, haste=pl + MX_HASTE, zc=pl + MX_CURSO + FOLGA_FUNDO)


def teto(grau):
    return TETO_FRENTE if grau % 2 else TETO_TRAS


def canto(w, d):
    """Distância do centro (a haste) ao canto de uma capa w × d."""
    return math.hypot(w / 2, d / 2)


def _rxy(rot, x, y):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[rot]


def _rwh(rot, w, h):
    return (h, w) if rot in (90, 270) else (w, h)


def _cruz(rot, f=0.0):
    """As 2 barras da cruz (largura em X, em Y), crescidas f, no giro da chave."""
    return [_rwh(rot, a + f, b + f) for a, b in ((MX_CRUZ, MX_CRUZ_Y), (MX_CRUZ_X, MX_CRUZ))]


def contorno(rects, folga, h, z):
    """União de retângulos arredondados (x0, y0, x1, y1, r), crescidos `folga` por lado, de z a z + h."""
    s = None
    for x0, y0, x1, y1, r in rects:
        b = rbox(x1 - x0 + 2 * folga, y1 - y0 + 2 * folga, h, r + folga, x0 - folga, y0 - folga, z)
        s = b if s is None else s.fuse(b)
    return s.clean()


# ------------------------------------------------------------------ peças
def capa(grau, zt, lay):
    """Capa em coordenadas locais (centro em XY, z = 0 na base da parede em repouso; imprime de cabeça para baixo):
    raio 1,5, cone de 4°, borda de 0,6, oca com parede de 1,2, haste Ø5,5 com encaixe em cruz sob o teto."""
    k = lay.teclas[grau]
    g = geo(zt)
    h = g.haste + teto(grau) - g.zc
    hi = g.haste - g.zc  # face de baixo do teto = topo da cruz
    ext = (cq.Workplane("XY").sketch().rect(k.w, k.dp).vertices().fillet(RAIO).finalize()
           .extrude(h, taper=CONICO).faces(">Z").edges().fillet(RAIO_TOPO).val())
    oco = (cq.Workplane("XY").workplane(offset=-0.01).sketch().rect(k.w - 2 * PAREDE, k.dp - 2 * PAREDE).vertices()
           .fillet(RAIO - PAREDE).finalize().extrude(hi + 0.01, taper=CONICO).val())
    sx, sy = k.sx - k.xc, k.sy - k.yc
    zb = hi - MX_ENC_PROF
    corpo = ext.cut(oco).fuse(cyl(MX_BOSS_D, MX_ENC_PROF + 0.5, sx, sy, zb))
    for lx, ly in _cruz(k.rot, MX_ENC_FOLGA):
        corpo = corpo.cut(box(lx, ly, MX_ENC_PROF + 0.01, sx - lx / 2, sy - ly / 2, zb - 0.01))
    return corpo.clean()


def tecla(grau, zt, lay):
    k = lay.teclas[grau]
    g = geo(zt)
    p = Part(f"tecla_{grau}", S)
    p.add("capa", capa(grau, zt, lay).moved(cq.Location(cq.Vector(k.xc, k.yc, g.zc))), "plastic_white" if grau % 2 else "plastic_black")
    p.anchor("chave", (k.sx, k.sy, g.haste))
    return p


def chaves(zt, lay):
    """As 7 chaves: carcaça de baixo pelo recorte da placa até a placa perfurada, travas sob a placa, carcaça de cima,
    cruz, pino central e os 2 terminais (cortados a 1,5 abaixo da placa perfurada)."""
    g = geo(zt)
    p = Part("chaves_teclas", SMX)
    zb = g.zp - P_T - PONTA
    for gr in GRAUS:
        k = lay.teclas[gr]
        x, y, rot = k.sx, k.sy, k.rot
        p.add("corpo", box(MX_CORPO, MX_CORPO, MX_BAIXO, x - MX_CORPO / 2, y - MX_CORPO / 2, g.zp), "plastic_white")
        tw, th = _rwh(rot, MX_ABAS, 5.0)
        p.add("travas", box(tw, th, 1.2, x - tw / 2, y - th / 2, g.P - MX_PLACA_T - 1.2), "plastic_white")
        cw, ch = _rwh(rot, MX_CARC_X, MX_CARC_Y)
        carc = (cq.Workplane("XY").workplane(offset=g.P).rect(cw, ch).workplane(offset=MX_TOPO)
                .rect(MX_TOPO_W, MX_TOPO_W).loft().val().moved(cq.Location(cq.Vector(x, y, 0))))
        p.add("carcaca", carc.cut(cyl(MX_ABERTURA, 4.6, x, y, g.topo - 4.5)), "cap_grey")
        for lx, ly in _cruz(rot):
            p.add("haste", box(lx, ly, g.haste - g.topo + 4.0, x - lx / 2, y - ly / 2, g.topo - 4.0), "plastic_red")
        p.add("poste", cyl(MX_POSTE_D, MX_POSTE, x, y, g.zp - MX_POSTE), "plastic_white")
        for dx, dy in MX_T:
            dx, dy = _rxy(rot, dx, dy)
            p.add("terminal", cyl(1.0, g.zp - zb, x + dx, y + dy, zb), "metal")
        p.anchor(f"grau_{gr}", (x, y, g.haste))
    return p


def quadro(zt, lay):
    """Placa das chaves: 1,5 de PETG preto com um recorte de 14,0 por chave e os furos dos 4 parafusos do bloco, com
    os espaçadores até a placa perfurada."""
    g = geo(zt)
    zq = g.P - MX_PLACA_T
    q = contorno(lay.quadro, 0.0, MX_PLACA_T, zq)
    for gr in GRAUS:
        k = lay.teclas[gr]
        q = q.cut(box(MX_RECORTE, MX_RECORTE, MX_PLACA_T + 2, k.sx - MX_RECORTE / 2, k.sy - MX_RECORTE / 2, zq - 1))
    p = Part("quadro_teclas", SMX)
    for i, (x, y) in enumerate(lay.postes):
        p.anchor(f"parafuso_baixo_{i}", (x, y, g.zp - P_T))
        q = q.cut(cyl(ESP_FURO, MX_PLACA_T + 2, x, y, zq - 1))
    p.add("quadro", q.clean(), COR_PLACA)
    for x, y in lay.postes:
        p.add("espacador", cyl(ESP_D, zq - g.zp, x, y, g.zp).cut(cyl(ESP_FURO, zq - g.zp + 2, x, y, g.zp - 1)), "plastic_white")
    return p


def placa(zt, recorte, lay):
    """Placa perfurada: os 9 × 10 kΩ deitados por cima entre as carcaças das fileiras, os resistores da borda da frente,
    o 33 Ω 3 W por baixo e as cabeças dos 4 parafusos do bloco. `recorte` = (x, y) do bloco a partir de onde sai o
    canto de trás à direita (a RJ45 e as USB-A da DEV-KIT embaixo)."""
    g = geo(zt)
    zp = g.zp
    zb = zp - P_T
    p = Part("placa_teclas", SPERF)
    (xa, xb), (ya, yb) = lay.placa_x, lay.placa_y
    pl = box(xb - xa, yb - ya, P_T, xa, ya, zb)
    for x0, y0, x1, y1 in lay.placa_mais:
        pl = pl.fuse(box(x1 - x0, y1 - y0, P_T, x0, y0, zb))
    rx, ry = recorte
    pl = pl.cut(box(xb - rx + 1, yb - ry + 1, P_T + 2, rx, ry, zb - 1))
    p.add("placa", pl.clean(), "perfboard")

    def deitado(rotulo, xc, y, d, l, fio, furos, cor, em_cima=True):
        """Resistor deitado em X, terminais em xc ± furos/2 passos."""
        dx = furos * P_PITCH / 2
        zc = zp + d / 2 if em_cima else zb - d / 2
        p.add(rotulo, cyl(d, l, xc - l / 2, y, zc, axis=(1, 0, 0)), cor)
        p.add("terminal", cyl(fio, 2 * dx, xc - dx, y, zc, axis=(1, 0, 0)), "metal")
        z0, z1 = (zb - PONTA, zc) if em_cima else (zc, zp + 1.0)
        for x in (xc - dx, xc + dx):
            p.add("terminal", cyl(fio, z1 - z0, x, y, z0), "metal")

    fm, fp = lay.faixa
    for gr in (1, 3, 5, 7):  # 7 pull-ups das teclas e o 10 kΩ do jack
        k = lay.teclas[gr]
        for yr in (k.sy + fp, k.sy - fm):
            deitado("r10k", k.sx, yr, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    # o 9º: pull-up do clique do joystick (C15 do multiplexador), 4 furos atrás da haste da 1, perto do joystick
    deitado("r10k", lay.teclas[1].sx, lay.teclas[1].sy + fm, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    for rotulo, xc, yr in lay.resistores:
        deitado(rotulo, xc, yr, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    deitado("r33_3w", lay.r33[0], lay.r33[1], R3_D, R3_L, R3_FIO, 8, "plastic_blue", em_cima=False)
    for x, y in lay.postes:
        p.add("cabeca_parafuso", m2.cabeca(x, y, zb - m2.CABECA_K), "metal")
    return p


def poco(lay, z0, h):
    """Poço da tampa: o contorno do bloco de capas crescido VAO por lado, de z0 a z0 + h."""
    return contorno(lay.chapeus, VAO, h, z0)


def mux():
    """CD74HC4067 no fundo, CI para cima, parafusado pelos 2 furos da placa (lado das 8 vias, +X aqui); os fios soldam
    por cima. Origem no canto, comprido em Y."""
    p = Part("mux", SX)
    w, l, t, f = MUX_W, MUX_L, MUX_T, 0.0
    furos = [(w - MUX_FURO_X, y, MUX_FURO_D) for y in (MUX_FURO_Y, l - MUX_FURO_Y)]
    p.add("mux_pcb", pcb(w, l, t, 0, furos), "pcb_blue")
    p.add("mux_ci", box(5.3, 8.2, MUX_CI, w / 2 - 2.65, l / 2 - 4.1, f + t), "ic")
    p.add("cap100n", box(C_W, C_T, C_H, w / 2 - C_W / 2 - 2.0, l - C_T - 0.5, f + t), "chip_ceramic")
    p.keepout("fios", box(w, l, 4.0, 0, 0, f + t))  # soldas e fios por cima
    return p


def afundar(pecas, curso=CURSO):
    """Cópia das peças com as capas e as hastes das chaves no fim do curso."""
    m = cq.Location(cq.Vector(0, 0, -curso))
    out = []
    for spec, p in pecas:
        if p.name.startswith(("tecla_", "chaves_teclas")):
            it = [(lb, s.moved(m) if (p.name.startswith("tecla_") or lb == "haste") else s, c) for lb, s, c in p.items]
            p = types.SimpleNamespace(name=p.name, items=it, keepouts={}, anchors=p.anchors)
        out.append((spec, p))
    return out
