"""Teclas de acorde: 7 chaves táteis 12 × 12 × 8 com capa impressa, guiadas por um quadro.

Decisão do operador (2026-12-16): as teclas Hall saem. Cada acorde é uma capa impressa sobre
uma chave tátil SK3350 soldada numa placa perfurada; o CD74HC4067 lê as 7 nos canais C0–C6
(graus 1–7), com um pull-up de 10 kΩ por tecla. O divisor da bateria continua no C9.

Layout (só o modelo de interação do original, sem cotas dele): fileira da frente com os graus
1, 3, 5 e 7 em teclas altas; fileira de trás com 2, 4 e 6 em teclas largas e baixas,
desencontradas entre as da frente como as pretas de um piano. As de trás sobem menos acima da
tampa, para achar a fileira pelo tato.

Guia contra o tombamento: saia num quadro impresso (escolha nossa, contra 2 pinos guia). A capa
é uma caixa oca; a saia corre numa janela do quadro, preso sob a tampa, e a janela da tampa
continua a guia. A saia apoia o perímetro inteiro, então resiste a inclinar nos dois eixos
mesmo com a tecla alta apertada na ponta ou no canto; a aba de baixo prende a capa sem peça a
mais; a placa não precisa de furos extras; e o quadro é uma impressão simples, que dá para
refazer só para acertar a folga. Regra da gaveta: com a força afastada ex e ey da chave e a
altura guiada L, a capa não trava enquanto ex + ey < L / (2 μ); `guia()` faz a conta para o
relatório. Nos cantos a conta passa do limite: a capa inclina na folga, apoia a aba sob o
quadro e empurra o êmbolo como alavanca (curso de 0,25); o toque precisa de teste impresso.

Por dentro de cada tecla alta sobram duas faixas livres entre a chave e a saia (frente e
trás): os resistores de 1/4 W vão deitados ali, por cima da placa; os outros vão na borda da
frente, sob o quadro. O CD74HC4067 fica colado sob a placa com um espaçador (as pontas dos
terminais das chaves descem 1,5), ligado por fios, sobre o MH-CD42. O 33 Ω 3 W fica sob a
aresta de trás da placa, sobre a frente da DEV-KIT.

Peças separadas para a checagem (itens da mesma peça não se conferem entre si):
`tecla(grau)` (uma por acorde), `quadro()`, `chaves()`, `placa()` e `mux()`. A montagem ignora
placa × chaves e placa × mux só onde terminais atravessam a placa.

Convenção (coordenadas do módulo): X = 0 na aresta esquerda da tecla do grau 1, Y = 0 na frente
das teclas altas, Z = chão interno da cavidade (os Z já são os da montagem). A montagem
posiciona todas as peças com o mesmo P(x0, y0, 0).
"""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq

from .common import Part, Spec, box, cyl
from .painel import P_PITCH, P_T, R3_D, R3_FIO, R3_L, RES_D, RES_FIO, RES_L, SPERF

S = Spec(
    "teclas",
    "Teclas de acorde: capas, quadro-guia e placa (projeto nosso)",
    {
        "decisao": "decisão do operador de 2026-12-16, passada pelo coordenador: chaves táteis 12 × 12 × 8, graus 1-3-5-7 em teclas altas na frente, 2-4-6 largas e baixas atrás, desencontradas",
        "projeto": "parâmetro de projeto (escolha nossa)",
        "atrito": "atrito de plástico impresso sobre plástico impresso (PLA/PETG): estimativa nossa, sem bancada",
    },
    note="A folga da saia no quadro e o atrito decidem se a tecla alta trava quando apertada na ponta: imprimir uma capa e um pedaço do quadro antes das 7.",
)
PASSO = S.d("PASSO", 20.32, "projeto", "8 furos da placa (8 × 2,54): as teclas de trás, a meio passo, também caem na grade")
LARG = S.d("LARGURA", 18.3, "projeto", "passo menos 2 de vão")
ALTA_D = S.d("ALTA_D", 24.0, "decisao", "profundidade das teclas altas (graus 1, 3, 5, 7)")
BAIXA_D = S.d("BAIXA_D", 15.0, "projeto", "teclas largas (2, 4, 6): o mínimo para a saia (2 × 1,2) envolver a chave de 12 com 0,3 de folga")
VAO = S.d("VAO_FILEIRAS", 2.5, "projeto", "entre as fileiras")
ACIMA_ALTA = S.d("ACIMA_ALTA", 2.5, "projeto", "topo das teclas altas acima da tampa")
ACIMA_BAIXA = S.d("ACIMA_BAIXA", 1.5, "projeto", "as largas sobem menos: a fileira de trás se acha pelo tato")
RAIO = S.d("RAIO", 2.0, "projeto", "raio dos cantos da capa")
CHANFRO = S.d("CHANFRO", 0.6, "projeto", "arredondamento da borda de cima")
PAREDE = S.d("SAIA_T", 1.2, "projeto", "espessura da saia (3 perímetros de 0,4)")
ABA = S.d("ABA", 0.7, "projeto", "aba de retenção: quanto passa da saia (2,02 de vão entre vizinhas)")
ABA_T = S.d("ABA_T", 1.0, "projeto", "espessura da aba")
FOLGA_ABA = S.d("FOLGA_ABA", 0.3, "projeto", "aba abaixo do quadro em repouso (a capa assenta no êmbolo)")
FOLGA_GUIA = S.d("FOLGA_GUIA", 0.2, "projeto", "folga por lado da saia na janela do quadro e da tampa: testar na impressora", ok=False)
FOLGA_PLACA = S.d("FOLGA_PLACA", 1.5, "projeto", "saia acima da placa com a tecla no fundo: passa por cima das soldas (≤1)")
PLACA_TOPO = S.d("PLACA_ABAIXO_TAMPA", 10.5, "projeto", "face de cima da placa 10,5 abaixo do topo da tampa: altura guiada 7,45")
BORDA = S.d("QUADRO_BORDA", 2.2, "projeto", "borda do quadro em volta das janelas")
BORDA_FRENTE = S.d("QUADRO_BORDA_FRENTE", 6.0, "projeto", "borda da frente mais larga: leva 2 parafusos e resistores por baixo")
FIXA_D = S.d("FIXA_D", 4.6, "projeto", "postes do quadro até a placa, com parafuso M2 da tampa à porca sob a placa")
FIXA_FURO = S.d("FIXA_FURO", 2.2, "projeto", "furo passante M2")
MU = S.d("ATRITO", 0.3, "atrito", "≈0,2–0,35; usamos o pior", ok=False, unit="—")

SW = Spec(
    "sk3350",
    "Chave tátil 12 × 12 × 8 (SmartKits SK3350)",
    {
        "smartkits": "https://www.smartkits.com.br/push-button-12x12x8mm (REF SK3350, R$ 0,50: 'Dimensões: 12 x 12 x 8 mm', NA, 250 V / 0,5 A, 0,8 g; sem desenho; a foto mostra êmbolo redondo)",
        "omron": "https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3f.pdf (B3F-4000, 12 × 12 tipo plano, p. 6): o padrão 12 × 12 comum",
    },
    note="A listagem só dá 12 × 12 × 8. O resto vem do Omron B3F, que segue o mesmo padrão: medir uma chave entregue.",
)
SW_L = SW.d("L", 12.0, "smartkits", "12 x 12")
SW_H = SW.d("H", 8.0, "smartkits", "x 8 mm: topo do êmbolo acima da placa")
SW_CORPO_H = SW.d("CORPO_H", 4.3, "omron", "B3F tipo plano: 4,3 ± 0,2 até o topo; o SK3350 não publica", ok=False)
SW_EMBOLO_D = SW.d("EMBOLO_D", 7.1, "omron", "êmbolo Ø7,1 do B3F; o do SK3350 não tem cota", ok=False)
SW_PX = SW.d("TERMINAL_PX", 12.5, "omron", "12,5 ± 0,1 entre as fileiras de terminais (na placa de 2,54 entortam 0,1)", ok=False)
SW_PY = SW.d("TERMINAL_PY", 5.0, "omron", "5 ± 0,1 entre os terminais de uma fileira", ok=False)
SW_CURSO = SW.d("CURSO", 0.25, "omron", "pré-curso 0,25 (+0,2/−0,1) do B3F-4000", ok=False)
PONTA = 1.5  # pontas de terminais abaixo da placa depois de cortadas (mesma convenção do resto)

SX = Spec(
    "cd74hc4067",
    "Módulo multiplexador CD74HC4067 16 canais (SmartKits SK3048)",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-multiplexador-cd74hc4067-16-canais (SK3048, R$ 8,90: 'Aproximadamente 17,6mm x 40,5mm', ≈2,3 g, 2–6 V)",
        "projeto": "a listagem não dá furos nem alturas: suposição nossa",
    },
    note="C0–C6: graus 1–7; C9: divisor da bateria. SIG vai a um ADC do ESP32-P4 (GPIO20 ou GPIO22, ver o plano). Colado sob a placa das teclas com espaçador, sem barra de pinos, ligado por fios.",
)
MX_L = SX.d("PCB_L", 40.5, "smartkits", "≈40,5 ('aproximadamente')", ok=False)
MX_W = SX.d("PCB_W", 17.6, "smartkits", "≈17,6 ('aproximadamente')", ok=False)
MX_T = SX.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
MX_CI = SX.d("CI_H", 2.0, "projeto", "CI SSOP-24 ≈8,2 × 5,3 × 2, virado para baixo", ok=False)
MX_ESP = SX.d("ESPACADOR", 2.0, "projeto", "fita ou espaçador entre a placa e o módulo: as pontas dos terminais descem 1,5")
MUX_X = S.d("MUX_X", 5.6, "projeto", "centro do multiplexador em X (à esquerda, fora da LiPo, sobre o MH-CD42)")
MUX_Y = S.d("MUX_Y", 14.5, "projeto", "centro do multiplexador em Y (comprido em Y)")

SC = Spec(
    "cap100n",
    "Capacitor cerâmico 100 nF radial (8 na lista; com as chaves táteis só o do multiplexador está modelado)",
    {"generico": "capacitor cerâmico radial genérico; nenhuma listagem escolhida ainda"},
)
C_W = SC.d("W", 5.0, "generico", "envelope 5 × 2,5 × 5", ok=False)
C_T = SC.d("T", 2.5, "generico", "idem", ok=False)
C_H = SC.d("H", 5.0, "generico", "idem", ok=False)

GRAUS = (1, 2, 3, 4, 5, 6, 7)
X_MAX = 3 * PASSO + LARG  # 79,26
Y_MAX = ALTA_D + VAO + BAIXA_D  # 41,5
Y_TRAS = ALTA_D + VAO + BAIXA_D / 2  # centro da fileira de trás
_FX = LARG + (PASSO - LARG) / 2  # entre as teclas 1 e 3
FIXAS = ((_FX, -3.5), (_FX + 2 * PASSO, -3.5), (4.0, Y_TRAS), (X_MAX - 4.0, Y_TRAS))
PLACA_X = (-3.5, 82.0)  # placa cortada da 8 × 12 (ver a montagem: a torre da frente direita limita)
PLACA_Y = (-BORDA_FRENTE, Y_MAX + 2.0)


def posicao(grau: int) -> tuple[float, float, float, float, float]:
    """Centro (x, y), largura, profundidade e quanto sobe acima da tampa da tecla do grau."""
    if grau % 2:  # 1, 3, 5, 7: altas, na frente
        i = (grau - 1) // 2
        return LARG / 2 + i * PASSO, ALTA_D / 2, LARG, ALTA_D, ACIMA_ALTA
    j = grau // 2 - 1  # 2, 4, 6: largas, atrás, entre as da frente
    return LARG / 2 + (j + 0.5) * PASSO, Y_TRAS, LARG, BAIXA_D, ACIMA_BAIXA


@dataclass
class Geo:
    zt: float  # topo da tampa
    iz: float  # face de baixo da tampa
    zp: float  # face de cima da placa
    z_saia: float  # fundo da saia (e da aba) em repouso
    z_fb: float  # face de baixo do quadro


def geo(zt: float, lid: float) -> Geo:
    zp = zt - PLACA_TOPO
    z_saia = zp + FOLGA_PLACA + SW_CURSO
    return Geo(zt, zt - lid, zp, z_saia, z_saia + ABA_T + FOLGA_ABA)


def guia(zt: float, lid: float) -> dict[str, float]:
    """Regra da gaveta: altura guiada L (tampa + quadro), o limite de ex + ey e os afastamentos
    (ex + ey) do meio da ponta da tecla alta e dos cantos das duas teclas."""
    g = geo(zt, lid)
    L = zt - g.z_fb
    return {"L": L, "e_max": L / (2 * MU), "alta_ponta": ALTA_D / 2,
            "alta_canto": LARG / 2 + ALTA_D / 2, "larga_canto": LARG / 2 + BAIXA_D / 2}


def _rr(lx: float, ly: float, h: float, r: float, z: float = 0.0) -> cq.Shape:
    """Retângulo de cantos arredondados centrado em XY, extrudado de z a z + h."""
    return cq.Workplane("XY").workplane(offset=z).rect(lx, ly).extrude(h).edges("|Z").fillet(r).val()


def capa(grau: int, zt: float, lid: float) -> cq.Shape:
    """Capa em coordenadas locais: centro em XY, Z = 0 no fundo da saia. Imprime nessa posição
    (aba na mesa); o forro de cima é uma ponte sobre o oco."""
    g = geo(zt, lid)
    _, _, w, d, acima = posicao(grau)
    h = zt + acima - g.z_saia
    teto = g.zp + SW_H - g.z_saia  # o forro encosta no êmbolo em repouso
    corpo = cq.Workplane("XY").rect(w, d).extrude(h).edges("|Z").fillet(RAIO).faces(">Z").edges().fillet(CHANFRO).val()
    corpo = corpo.fuse(_rr(w + 2 * ABA, d + 2 * ABA, ABA_T, RAIO + ABA))
    oco = _rr(w - 2 * PAREDE, d - 2 * PAREDE, teto + 0.01, RAIO - PAREDE, -0.01)
    return corpo.cut(oco).clean()


def tecla(grau: int, zt: float, lid: float) -> Part:
    g = geo(zt, lid)
    xc, yc, w, d, _ = posicao(grau)
    p = Part(f"tecla_{grau}", S)
    p.add("capa", capa(grau, zt, lid).moved(cq.Location(cq.Vector(xc, yc, g.z_saia))), "plastic_white" if grau % 2 else "plastic_black")
    p.anchor("janela_a", (xc - w / 2, yc - d / 2, zt))
    p.anchor("janela_b", (xc + w / 2, yc + d / 2, zt))
    p.anchor("chave", (xc, yc, g.zp))
    return p


def quadro(zt: float, lid: float) -> Part:
    """Quadro-guia: placa com uma janela por tecla, encostada sob a tampa, e 4 postes até a
    placa perfurada. Imprime de cabeça para baixo (face da tampa na mesa)."""
    g = geo(zt, lid)
    h = g.iz - g.z_fb
    x0, x1 = -BORDA, X_MAX + BORDA
    y0, y1 = PLACA_Y[0], Y_MAX + BORDA
    q = _rr(x1 - x0, y1 - y0, h, 2.0, g.z_fb).moved(cq.Location(cq.Vector((x0 + x1) / 2, (y0 + y1) / 2, 0)))
    f = FOLGA_GUIA
    for gr in GRAUS:
        xc, yc, w, d, _ = posicao(gr)
        q = q.cut(_rr(w + 2 * f, d + 2 * f, h + 2, RAIO + f, g.z_fb - 1).moved(cq.Location(cq.Vector(xc, yc, 0))))
    p = Part("quadro_teclas", S)
    for k, (x, y) in enumerate(FIXAS):
        q = q.fuse(cyl(FIXA_D, g.iz - g.zp, x, y, g.zp))
        p.anchor(f"fixa_{k}", (x, y, g.iz))
    for x, y in FIXAS:
        q = q.cut(cyl(FIXA_FURO, g.iz - g.zp + 2, x, y, g.zp - 1))
    p.add("quadro", q.clean(), "plastic_blue")
    return p


def chaves(zt: float, lid: float) -> Part:
    """As 7 SK3350 sobre a placa, terminais atravessando até 1,5 abaixo dela."""
    g = geo(zt, lid)
    p = Part("chaves_teclas", SW)
    zb = g.zp - P_T
    for gr in GRAUS:
        xc, yc, *_ = posicao(gr)
        p.add("corpo", box(SW_L, SW_L, SW_CORPO_H, xc - SW_L / 2, yc - SW_L / 2, g.zp), "metal_dark")
        p.add("embolo", cyl(SW_EMBOLO_D, SW_H - SW_CORPO_H, xc, yc, g.zp + SW_CORPO_H), "plastic_black")
        for sx in (-1, 1):
            for sy in (-1, 1):
                p.add("terminal", box(0.7, 0.4, P_T + PONTA + 1.0, xc + sx * SW_PX / 2 - 0.35, yc + sy * SW_PY / 2 - 0.2, zb - PONTA), "metal")
        p.anchor(f"grau_{gr}", (xc, yc, g.zp + SW_H))
    return p


def placa(zt: float, lid: float, recorte: tuple[float, float] | None = None) -> Part:
    """Placa perfurada das teclas, com os resistores e as porcas dos parafusos do quadro.
    `recorte` = (x, y) do módulo: tira o canto de trás à direita a partir daí (vizinho alto
    embaixo, a RJ45 da DEV-KIT na montagem).

    Resistores de 1/4 W deitados por cima, nas faixas livres dentro das teclas altas (entre a
    chave e a saia) e na borda da frente, sob o quadro; terminais atravessam e as pontas descem
    1,5. O 33 Ω 3 W vai deitado por baixo, na aresta de trás, sobre a frente da DEV-KIT."""
    g = geo(zt, lid)
    zb = g.zp - P_T
    p = Part("placa_teclas", SPERF)
    (xa, xb), (ya, yb) = PLACA_X, PLACA_Y
    pl = box(xb - xa, yb - ya, P_T, xa, ya, zb)
    if recorte:
        rx, ry = recorte
        pl = pl.cut(box(xb - rx + 1, yb - ry + 1, P_T + 2, rx, ry, zb - 1))
    p.add("placa", pl, "perfboard")

    def deitado(rotulo, xc, y, d, l, fio, furos, cor, em_cima=True):
        """Resistor deitado em X, terminais em xc ± furos/2 passos."""
        dx = furos * P_PITCH / 2
        zc = g.zp + d / 2 if em_cima else zb - d / 2
        p.add(rotulo, cyl(d, l, xc - l / 2, y, zc, axis=(1, 0, 0)), cor)
        p.add("terminal", cyl(fio, 2 * dx, xc - dx, y, zc, axis=(1, 0, 0)), "metal")
        z0, z1 = (zb - PONTA, zc) if em_cima else (zc, g.zp + 1.0)
        for x in (xc - dx, xc + dx):
            p.add("terminal", cyl(fio, z1 - z0, x, y, z0), "metal")

    # pull-ups das 7 teclas e o 10 kΩ do jack dentro das teclas altas (faixas de trás e da frente)
    for gr in (1, 3, 5, 7):
        xc, yc, *_ = posicao(gr)
        faixa = (SW_L / 2 + ALTA_D / 2 - PAREDE - FOLGA_GUIA) / 2  # meio da faixa livre entre a chave e a saia
        deitado("r10k", xc, yc + faixa, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
        deitado("r10k", xc, yc - faixa, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    # borda da frente, sob o quadro, entre os postes: 2× 100 kΩ, 10 Ω, 5,1 kΩ
    yf = (PLACA_Y[0] + 0.5 + (-ABA - FOLGA_GUIA)) / 2
    for rotulo, xc in (("r100k", 6.75), ("r100k", 28.0), ("r10", 39.65), ("r5k1", 51.3)):
        deitado(rotulo, xc, yf, RES_D, RES_L, RES_FIO, 4, "plastic_beige")
    # 33 Ω 3 W por baixo, na aresta de trás
    deitado("r33_3w", 37.5, PLACA_Y[1] - 2.0, R3_D, R3_L, R3_FIO, 8, "plastic_blue", em_cima=False)
    # porcas M2 dos parafusos do quadro (parafuso rente à porca)
    for x, y in FIXAS:
        p.add("porca", cq.Workplane("XY").polygon(6, 4.6).extrude(1.6).val().moved(cq.Location(cq.Vector(x, y, zb - 1.6))), "metal")
    return p


def mux(zt: float, lid: float) -> Part:
    """CD74HC4067 colado sob a placa com espaçador, CI para baixo, ligado por fios; o 100 nF
    de desacoplamento soldado direto nos furos de VCC e GND."""
    g = geo(zt, lid)
    zb = g.zp - P_T
    z1 = zb - MX_ESP  # face de cima do módulo
    p = Part("mux", SX)
    x0, y0 = MUX_X - MX_W / 2, MUX_Y - MX_L / 2
    p.add("mux_pcb", box(MX_W, MX_L, MX_T, x0, y0, z1 - MX_T), "pcb_purple")
    p.add("mux_ci", box(5.3, 8.2, MX_CI, MUX_X - 2.65, MUX_Y - 4.1, z1 - MX_T - MX_CI), "ic")
    for y in (y0 + 1.0, y0 + 30.0):  # espaçadores longe das pontas de terminais e da porca
        p.add("espacador", box(5.0, 5.0, MX_ESP, MUX_X - 2.5, y, z1), "plastic_white")
    p.add("cap100n", box(C_W, C_T, C_H, MUX_X - C_W / 2, y0 + MX_L - C_T - 0.5, z1 - MX_T - C_H), "chip_ceramic")
    p.anchor("mux_sig", (MUX_X + MX_W / 2, MUX_Y, z1 - MX_T))
    return p
