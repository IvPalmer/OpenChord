"""Teclas de acorde: bloco de 7 chaves MX (Redragon Tiger A118L-PC) com capas impressas.

Decisão do operador (2026-12-16): o arranjo v2l. Fileira da frente com os graus 1, 3, 5 e 7;
fileira de trás com 2, 4 e 6, da largura do bloco (a 2 e a 6 largas, a 4 no meio). As capas
ficam com 0,6 entre vizinhas num poço só da tampa e cada uma se apoia só na haste da chave.

As hastes ficam numa grade de 2,54: passo de 9 (22,86) na frente e 12 (30,48) entre as fileiras. A divisão
frente/trás do fundo deixa a capa da frente e as de trás largas com o mesmo canto até a haste
(20,54), abaixo do de uma capa 2u comum (20,73), onde a Cherry põe nivelador.

Montagem do bloco (sem placa de circuito): a placa das chaves (PETG preto numa peça só, com nervuras,
espaçadores, canaleta e berços) segura as 7 chaves; cada terminal recebe o seu fio direto. Um fio de GND passa
pelas 7 chaves e cada tecla tem um fio até o multiplexador, pela canaleta entre as fileiras. Não há resistor nas
teclas: o firmware liga o pull-up interno do SIG. Os 4 resistores que ficam no meio de fios (2 × 100 kΩ da
bateria, 10 Ω e 33 Ω do MIDI) encaixam nos berços da frente. 4 parafusos M2 × 10 sobem por baixo dos
espaçadores e prendem direto nas torres da tampa. O multiplexador fica no fundo da caixa.

Peças separadas para a checagem (itens da mesma peça não se conferem entre si): `tecla(grau)`
(uma por acorde), `quadro()` (a placa das chaves), `chaves()`, `resistores()` e `mux()`.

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
from .painel import R3_D, R3_FIO, R3_L, RES_D, RES_FIO, RES_L, SRES

S = Spec(
    "teclas",
    "Teclas de acorde: bloco MX da v2l (capas e placa das chaves; projeto nosso)",
    {
        "decisao": "decisão do operador de 2026-12-16, passada pelo coordenador: arranjo v2l (graus 1-3-5-7 na frente, "
                   "2-4-6 atrás, da largura do bloco)",
        "grade": "grade de 2,54 das hastes",
        "projeto": "parâmetro de projeto (escolha nossa)",
        "comunidade": "capa MX comum de 1u com 18,2 de base (n × 19,05 − 0,85); sem desenho oficial",
    },
    note="O canto da capa até a haste fica em 99 % do de uma 2u: imprimir uma capa da frente e uma de trás larga e "
         "apertar no canto antes das 7.",
)
P_PITCH = S.d("GRADE", 2.54, "grade", "passo da grade das hastes")
PASSO = S.d("PASSO", 9 * P_PITCH, "grade", "9 passos = 22,86 = 1,2u entre as hastes da frente")
FILEIRAS = S.d("ENTRE_FILEIRAS", 12 * P_PITCH, "grade", "12 passos = 30,48 entre as hastes da frente e as de trás")
VAO = S.d("VAO", 0.6, "projeto", "entre capas vizinhas (0,3 por lado) e entre o bloco e a borda do poço; conferir com duas capas impressas", ok=False)
LARGA = S.d("TRAS_LARGA", PASSO - VAO + 4 * P_PITCH, "grade", "capas 2 e 6: 32,42, haste no centro a 2 passos da haste da 1 (e a 25, a 6); a 4 fica com o resto, 24,8")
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
PLACA_Z = S.d("BLOCO", 18.2, "projeto", "base da carcaça das chaves; a altura da caixa (32,4) vem dela e da altura da chave")
QUADRO_BORDA = S.d("PLACA_CHAVES_BORDA", 1.2, "projeto", "placa das chaves além das capas nos lados e atrás")
BORDA_FRENTE = S.d("BORDA_FRENTE", 6.0, "projeto", "placa das chaves 6,0 à frente das capas: leva os berços dos resistores")
PLACA_ESQ = S.d("BLOCO_ESQ", 3.5, "projeto", "espaço do bloco 3,5 à esquerda das capas (saída dos fios)")
PLACA_DIR = S.d("BLOCO_DIR", 1.32, "projeto", "espaço do bloco 1,32 à direita das capas")
PLACA_TRAS = S.d("BLOCO_TRAS", 2.0, "projeto", "espaço do bloco 2,0 atrás das capas")
ESP_D = S.d("ESPACADOR_D", 5.0, "projeto", "espaçadores nos 4 parafusos do bloco, impressos com a placa das chaves")
ESP_FURO = S.d("ESPACADOR_FURO", 2.2, "projeto", "furo dos espaçadores e da placa das chaves para o M2")
ESP_ABAIXO = S.d("ESPACADOR_ABAIXO", 1.6, "projeto", "o espaçador desce 1,6 além da base das chaves: o M2 × 10 morde 3,4 na torre")
NERV_T = S.d("NERVURA_T", 2.4, "projeto", "nervuras sob a placa das chaves (6 perímetros de 0,4)")
NERV_H = S.d("NERVURA_H", 4.9, "projeto", "altura das nervuras sob a placa; param acima das soldas")
CANAL_W = S.d("CANALETA_W", 5.8, "projeto", "canaleta dos 7 fios das teclas, entre as fileiras")
GANCHO = S.d("GANCHO", 2.7, "projeto", "ganchos alternados da canaleta: sobram 3,1 para o fio entrar de lado")
FENDA_W = S.d("FENDA_W", 2.0, "projeto", "fendas das nervuras e da canaleta por onde passa um fio")
FENDA_H = S.d("FENDA_H", 3.8, "projeto", "fundo das fendas: sobra 1,1 de nervura junto da placa")
BERCO_T = S.d("BERCO_T", 1.2, "projeto", "paredes dos berços dos resistores (3 perímetros)")
BERCO_FOLGA = S.d("BERCO_FOLGA", 0.15, "projeto", "berço 0,15 mais largo que o corpo máximo do resistor: entra justo, com um pingo de cola quente se ficar solto; conferir na peça", ok=False)
FIO_Z = 2.2  # os fios das teclas soldam 2,2 abaixo da base das chaves, perto da ponta dos terminais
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
        "teste": "peças de teste impressas na A1 em PLA, encaixadas à mão (2027-01-01)",
    },
    note="A Redragon não publica desenho: as medidas da chave são as do padrão MX (Cherry e Gateron), não medidas na "
         "Redragon; medir na peça quando chegar. Compra ainda não confirmada pelo operador.",
)
_NM = "; Redragon: não medido; medir na peça quando chegar"


def _mx(nome, v, src, como):
    return SMX.d(nome, v, src, como + _NM, ok=False)


MX_HASTE = _mx("HASTE", 10.2, "cherry", "topo da haste acima da face de cima da placa: 0,60 pol da PCB menos 0,197 pol da PCB à placa")
MX_TOPO = _mx("CARCACA_TOPO", 6.6, "gateron", "11,60 (topo da carcaça acima da base) − 5,00; Cherry: 0,46 − 0,197 pol")
MX_BAIXO = _mx("PLACA_A_PCB", 5.0, "gateron", "5,00 da face de cima da placa à base da carcaça; Cherry: 0,197 +0,012 pol")
MX_PINO = _mx("TERMINAIS", 3.3, "cherry", "0,13 pol abaixo da base, inteiros")
MX_POSTE = _mx("POSTE", 2.7, "gateron", "pino central 2,70 abaixo da base")
MX_POSTE_D = _mx("POSTE_D", 3.85, "gateron", "pino central Ø3,85; furo Ø4,00 ± 0,10")
MX_RECORTE = SMX.d("RECORTE", 14.2, "teste", "janela de 3 pontos na tira de teste (14,0, 14,1 e 14,2 quase iguais, escolha incerta); o padrão é 14,00 +0,05/−0,02 (Gateron); confirmar com a placa das chaves inteira", ok=False)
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
MX_ENC_FOLGA = SMX.d("ENCAIXE_FOLGA", 0.2, "teste", "encaixe 0,20 maior que a cruz em cada medida (4,20 × 1,30 e 1,50 × 4,20): haste de 2 pontos na Redragon")
MX_T = ((-3.81, 2.54), (2.54, 5.08))  # [cherry, gateron] terminais (grade de 1,27); sem pinos plásticos (3 pinos)
NOME = "Redragon Tiger A118L-PC (MX, linear 50 gf, curso 3,5)"

SX = Spec(
    "cd74hc4067",
    "Módulo multiplexador CD74HC4067 16 canais (SmartKits SK3048)",
    {
        "medido": "peça na mão, paquímetro (2027-01-01)",
        "smartkits": "https://www.smartkits.com.br/modulo-multiplexador-cd74hc4067-16-canais (SK3048, R$ 8,90: 'Aproximadamente 17,6mm x 40,5mm', ≈2,3 g, 2–6 V)",
        "projeto": "a listagem não dá furos nem alturas: suposição nossa",
    },
    note="C0–C6: graus 1–7; C9: divisor da bateria; C15: clique do joystick. SIG no GPIO20 (pino 13); proposta do firmware (PR #6). No fundo da caixa, CI para cima, em dois postes impressos (M2 × 6), ligado por fios.",
)
MUX_L = SX.d("PCB_L", 40.53, "medido", "comprimento")
MUX_W = SX.d("PCB_W", 17.78, "medido", "largura")
MUX_T = SX.d("PCB_T", 0.94, "medido", "espessura da placa")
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
    """O arranjo v2l. `torres_x`: x (do bloco) das 4 torres da tampa que prendem o bloco: as 2 da frente ao lado
    dos berços dos resistores, as 2 de trás à direita da descida dos fios e à esquerda da OLED; `folga`: entre elas e as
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

    def gx(n):  # grade a partir da haste da tecla 1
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
        # postes: os 4 parafusos do bloco (M2 × 10 de baixo até a torre da tampa)
        postes=((xa, yf_), (xb, yf_), (xc, yp), (xd, yp)),
        quadro=[(-m, -BORDA_FRENTE, X_MAX + m, Y_MAX + m, 2.0),
                (xa - 4.0, yf_ - r, xa + 4.0, 0.0, 1.5), (xb - 4.0, yf_ - r, xb + 4.0, 0.0, 1.5),
                (xc - 4.0, Y_MAX, xc + 4.0, yp + r, 1.5), (xd - 4.0, Y_MAX, xd + 4.0, yp + r, 1.5)],
        # berços dos resistores do meio dos fios, na borda da frente: (rótulo, x, y, corpo Ø, corpo L, fio Ø)
        bercos=[("r100k", gx(0) + 1.0, gy(-7) + 0.6, RES_D, RES_L, RES_FIO), ("r100k", gx(0) + 1.0, gy(-5) + 0.6, RES_D, RES_L, RES_FIO),
                ("r10", gx(9), gy(-6), RES_D, RES_L, RES_FIO), ("r33_3w", gx(18) + 0.2, gy(-6), R3_D, R3_L, R3_FIO)],
    )


def geo(zt):
    """Alturas do bloco: zp = base da carcaça das chaves, P = face de cima da placa das chaves, topo da carcaça,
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
    """As 7 chaves: carcaça de baixo pelo recorte da placa, travas sob a placa, carcaça de cima,
    cruz, pino central e os 2 terminais."""
    g = geo(zt)
    p = Part("chaves_teclas", SMX)
    zb = g.zp - MX_PINO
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


def terminais(lay, grau):
    """(GND, sinal) da chave do grau, no bloco: o terminal do lado de fora da fileira vai ao GND."""
    k = lay.teclas[grau]
    a, b = [(k.sx + dx, k.sy + dy) for dx, dy in (_rxy(k.rot, *t) for t in MX_T)]
    return (a, b) if grau % 2 else (b, a)


def canaleta(lay):
    """(y0, y1) da canaleta dos fios, no meio entre as fileiras."""
    yc = (lay.teclas[1].sy + lay.teclas[2].sy) / 2
    return yc - CANAL_W / 2, yc + CANAL_W / 2


def _nervuras(zt, lay):
    """Nervuras, canaleta, ganchos e berços sob a placa, já com as fendas dos fios."""
    g = geo(zt)
    zq = g.P - MX_PLACA_T
    zb = zq - NERV_H
    t = NERV_T
    ya, yb = canaleta(lay)
    k = lay.teclas

    def bl(x0, x1, y0, y1, z0=zb, z1=zq + 0.2):
        return box(x1 - x0, y1 - y0, z1 - z0, x0, y0, z0)

    xf = [(k[a].sx + k[a + 2].sx) / 2 for a in (1, 3, 5)]
    xt = [(k[2].sx + k[4].sx) / 2, (k[4].sx + k[6].sx) / 2]
    yf, yt = -BORDA_FRENTE + 1.0, lay.ymax - t + 0.4
    s = [bl(1.0, lay.xmax - 1.0, yf, yf + t), bl(1.0, k[6].sx + 6.0, yt, yt + t),
         bl(1.0, lay.xmax - 1.0, ya - 1.8, ya), bl(1.0, lay.xmax - 1.0, yb, yb + 1.8)]
    s += [bl(x - t / 2, x + t / 2, yf + 1, ya - 1) for x in xf] + [bl(x - t / 2, x + t / 2, yb + 1, yt + 1) for x in xt]
    cortes = []

    def fenda(x, y, eixo):  # vão de um fio que cruza a nervura em (x, y) ao longo de `eixo`
        a, b = (3.0, FENDA_W / 2) if eixo == "x" else (FENDA_W / 2, 3.0)
        cortes.append(bl(x - a, x + a, y - b, y + b, zb - 1, zb + FENDA_H))

    yg = {gr: terminais(lay, gr)[0][1] for gr in GRAUS}
    for x in xf:
        fenda(x, yg[1], "x")
    for x in xt:
        fenda(x, yg[2], "x")
    for gr in GRAUS:
        fenda(terminais(lay, gr)[1][0], ya - 0.9 if gr % 2 else yb + 0.9, "y")
    for y in (ya - 0.9, yb + 0.9):  # o fio do GND entre as fileiras
        fenda(GND_X, y, "y")
    r = s[0]
    for x in s[1:]:
        r = r.fuse(x)
    for c in cortes:
        r = r.cut(c)
    for n, x in enumerate((7.0, 23.0, 38.0, 53.0, 67.0, 79.0)):  # ganchos alternados
        w, d = (ya, 1) if n % 2 else (yb, -1)  # chanfro de 45°: imprime sem suporte
        perfil = [(w - d * 0.5, zb), (w + d * GANCHO, zb), (w + d * GANCHO, zb + 0.6), (w - d * 0.5, zb + 0.6 + GANCHO + 0.5)]
        r = r.fuse(cq.Workplane("YZ", origin=(x - 2, 0, 0)).polyline(perfil).close().extrude(4).val())
    for _, x, y, d, l, _f in lay.bercos:
        w = d + 2 * BERCO_FOLGA
        for sx in (-1, 1):
            xc = x + sx * (l / 2 - 1.6)
            u = bl(xc - 1.2, xc + 1.2, y - w / 2 - BERCO_T, y + w / 2 + BERCO_T, zq - d - 0.2)
            r = r.fuse(u.cut(bl(xc - 2, xc + 2, y - w / 2, y + w / 2, zq - d - 1, zq)))
    return r


GND_X = 2.6  # x do fio de GND que desce da fileira da frente para a de trás, à esquerda


def quadro(zt, lay):
    """Placa das chaves: PETG preto numa peça só. 1,5 de placa com um recorte (MX_RECORTE) por chave, nervuras, canaleta e
    berços por baixo e os espaçadores dos 4 parafusos do bloco. Imprime com a face de cima na mesa."""
    g = geo(zt)
    zq = g.P - MX_PLACA_T
    q = contorno(lay.quadro, 0.0, MX_PLACA_T, zq).fuse(_nervuras(zt, lay))
    zf = g.zp - ESP_ABAIXO
    for x, y in lay.postes:
        q = q.fuse(cyl(ESP_D, zq - zf + 0.2, x, y, zf))
    for gr in GRAUS:
        k = lay.teclas[gr]
        q = q.cut(box(MX_RECORTE, MX_RECORTE, MX_PLACA_T + 2, k.sx - MX_RECORTE / 2, k.sy - MX_RECORTE / 2, zq - 1))
    p = Part("quadro_teclas", SMX)
    for i, (x, y) in enumerate(lay.postes):
        p.anchor(f"parafuso_baixo_{i}", (x, y, zf))
        q = q.cut(cyl(ESP_FURO, g.P - zf + 2, x, y, zf - 1))
    p.add("quadro", q.clean(), COR_PLACA)
    for x, y in lay.postes:
        p.add("cabeca_parafuso", m2.cabeca(x, y, zf - m2.CABECA_K), "metal")
    return p


def resistores(zt, lay):
    """Os 4 resistores do meio dos fios, encostados na placa das chaves, dentro dos berços."""
    zq = geo(zt).P - MX_PLACA_T
    p = Part("resistores_teclas", SRES)
    for rotulo, x, y, d, l, fio in lay.bercos:
        z = zq - d / 2
        ponta = 2.0 if rotulo == "r33_3w" else 2.6
        p.add(rotulo, cyl(d, l, x - l / 2, y, z, axis=(1, 0, 0)), "plastic_blue" if rotulo == "r33_3w" else "plastic_beige")
        p.add("terminal", cyl(fio, l + 2 * ponta, x - l / 2 - ponta, y, z, axis=(1, 0, 0)), "metal")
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
