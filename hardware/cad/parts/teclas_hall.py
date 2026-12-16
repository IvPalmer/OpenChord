"""Teclas Hall: os 7 acordes em teclas impressas com ímã, sensor Hall linear, mola e batente.

Decisão do operador (2026-12-15): os 7 acordes viram teclas com velocity e aftertouch. Cada
tecla de PETG gira num eixo comum atrás (Ø3, folga diametral 0,3, guias laterais no pente),
leva um ímã N35 Ø8×2 num bolso perto da frente (altura regulada por um calço) e é lida por
um SS49E deitado sob uma faixa de placa perfurada, logo abaixo do ímã. Uma mola de
compressão Ø7×12,5 devolve a tecla; o fim de curso é um pedaço de mangueira de silicone 4×2
deitado num poste rígido (o aftertouch é o esmagamento dela), e um limitador rígido ao lado
do poste impede passar disso. Um CD74HC4067 na mesma faixa leva os 7 sensores (e o divisor da
bateria, no canal C9) a um pino de ADC. Os resistores do resto do circuito (MIDI, CC da USB-C,
divisor e o de 10 kΩ) vão deitados sob a mesma faixa.

Curso, aftertouch e folgas ímã–sensor são estimativas da revisão de projeto do Codex, sem
bancada: todas levam `ok=False`. `folgas()` calcula a folga real do modelo (repouso, fundo
e aftertouch completo) girando o ímã em torno do eixo.

Peças separadas para a checagem (itens da mesma peça não se conferem entre si):
`tecla(i)` (tecla + ímã + calço + mola + mangueira, com a exclusão `curso` = tecla, ímã e
calço varridos do repouso ao aftertouch completo), `chassi()`, `eixo()` e `placa()`.

Convenção (coordenadas do módulo): X = 0 na aresta esquerda da tecla 1, Y = 0 na frente das
teclas em repouso, Z = chão interno da cavidade (os Z já são os da montagem). A montagem
posiciona as quatro peças com o mesmo P(x0, y0, 0).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq

from .common import Part, Spec, box, cyl
from .painel import P_COLS, P_L, P_PITCH, P_T, R3_D, R3_FIO, R3_L, RES_D, RES_FIO, RES_L, SPERF

S = Spec(
    "tecla_hall",
    "Teclas Hall: tecla impressa, calço, mola, mangueira, eixo e chassi (projeto nosso)",
    {
        "decisao": "decisão do operador de 2026-12-15, passada pelo coordenador: 7 teclas Hall com velocity e aftertouch, ≈42 de comprimento, passo 19, eixo Ø3 com folga diametral 0,3",
        "codex": "revisão de projeto do Codex (2026-12-15): estimativa, sem bancada",
        "projeto": "parâmetro de projeto (escolha nossa)",
    },
    note="Curso, aftertouch e folgas são estimativas: conferir em bancada com um ímã, um SS49E e o ADC antes de imprimir as 7.",
)
N = int(S.d("N", 7, "decisao", "7 acordes", unit="—"))
PASSO = S.d("PASSO", 19.0, "decisao", "lado a lado como teclas brancas: faixa de 6 × 19 + 18 = 132")
LARG = S.d("LARGURA", 18.0, "projeto", "passo 19 menos 1 de vão entre teclas")
COMPR = S.d("COMPRIMENTO", 42.0, "decisao", "≈42 da frente ao fim da cauda")
EXPOSTA = S.d("EXPOSTA", 32.0, "projeto", "parte que aparece pela janela da tampa; atrás dela a tecla desce e passa sob a tampa até o eixo")
TOPO_T = S.d("TOPO_T", 2.5, "projeto", "espessura do tampo")
ACIMA = S.d("ACIMA_TAMPA", 2.0, "projeto", "topo da tecla em repouso 2 acima da tampa")
SOB_TAMPA = S.d("FOLGA_SOB_TAMPA", 0.5, "projeto", "braço e articulação 0,5 abaixo da face de baixo da tampa")
BRACO_T = S.d("BRACO_T", 2.5, "projeto", "espessura do braço que passa sob a tampa")
EIXO_D = S.d("EIXO_D", 3.0, "decisao", "eixo comum Ø3 (aço ou impresso: em aberto)")
EIXO_FOLGA = S.d("EIXO_FOLGA", 0.3, "decisao", "folga diametral 0,3: furo da tecla Ø3,3")
EIXO_FURO_PENTE = S.d("EIXO_FURO_PENTE", 0.1, "projeto", "furo do pente Ø3,1 (eixo justo nas guias)", ok=False)
EIXO_Y = S.d("EIXO_Y", 37.0, "projeto", "eixo a 37 da frente da tecla")
ART_W = S.d("ARTICULACAO_W", 12.0, "projeto", "articulação mais estreita que a tecla: sobra 6,4 entre duas para a guia do pente (0,3 de folga por lado)")
ART_R = S.d("ARTICULACAO_R", 3.2, "projeto", "raio da articulação em volta do eixo")
CAUDA = S.d("CAUDA", 5.0, "projeto", "cauda atrás do eixo; apoia no batente de cima (repouso)")
CAUDA_BAIXO = S.d("CAUDA_BAIXO", 2.5, "projeto", "face de baixo da cauda 2,5 abaixo do eixo")
IMA_Y = S.d("IMA_Y", 11.0, "projeto", "centro do ímã a 11 da frente (perto da frente: mais curso no ímã)")
BOSS_D = S.d("BOSS_D", 11.0, "projeto", "ressalto do bolso do ímã sob o tampo")
TETO = S.d("TETO_BOLSO", 1.0, "projeto", "plástico acima do bolso do ímã")
CALCO = S.d("CALCO", 0.5, "projeto", "calço (arruela impressa ou lâmina) acima do ímã; 0 a CALCO_MAX regula a folga de repouso em ±0,5")
CALCO_MAX = S.d("CALCO_MAX", 1.0, "projeto", "profundidade do bolso = ímã + CALCO_MAX")
BOLSO_FOLGA = S.d("BOLSO_FOLGA", 0.1, "projeto", "folga radial do bolso do ímã: conferir na impressão (ímã colado)", ok=False)
CURSO = S.d("CURSO", 3.0, "codex", "curso no ímã até encostar na mangueira", ok=False)
AFTER = S.d("AFTERTOUCH", 0.7, "codex", "esmagamento extra no ímã até o limitador", ok=False)
FOLGA_REP = S.d("FOLGA_REPOUSO", 8.7, "codex", "face de baixo do ímã ao elemento Hall em repouso (≈5,7 no fundo, ≈5,0 no aftertouch)", ok=False)
FOLGA_MIN = S.d("FOLGA_MIN", 4.0, "codex", "nunca abaixo de 4: o relatório falha se a folga calculada passar disso", ok=False)
MOLA_Y = S.d("MOLA_Y", 26.0, "projeto", "mola a 26 da frente: 15 entre centros e 7,5 entre bordas do ímã")
MOLA_BOLSO = S.d("MOLA_BOLSO", 1.5, "projeto", "rebaixo Ø7,6 sob o tampo que centra a mola")
TUBO_Y = S.d("MANGUEIRA_Y", 3.0, "projeto", "mangueira sob a frente da tecla")
TUBO_L = S.d("MANGUEIRA_L", 8.0, "projeto", "pedaço de 8 deitado de lado (eixo em X)")
SULCO = S.d("SULCO", 0.6, "projeto", "canal no poste que segura a mangueira")
POSTE_T = S.d("POSTE_T", 2.8, "projeto", "espessura do poste em balanço sob a frente da tecla")
LIM_W = S.d("LIMITADOR_W", 4.0, "projeto", "dois blocos rígidos ao lado da mangueira, dentro da largura da tecla")
VIGA_T = S.d("VIGA_T", 2.0, "projeto", "viga da frente, pendurada sob a faixa da tampa à frente da janela")
JAN_FRENTE = S.d("JANELA_FRENTE", 1.3, "projeto", "janela 1,3 à frente da tecla: a quina de cima avança ≈0,7 no aftertouch")
JAN_LADO = S.d("JANELA_LADO", 0.6, "projeto", "janela 0,6 além das teclas das pontas")
JAN_TRAS = S.d("JANELA_TRAS", 1.0, "projeto", "janela 1 atrás do degrau da tecla")
PENTE_T = S.d("PENTE_PAREDE_T", 3.0, "projeto", "parede de trás do pente: recebe 3 parafusos M2 pela tampa")
PENTE_FOLGA = S.d("PENTE_FOLGA", 0.3, "projeto", "folga lateral articulação × guia")
TRILHO_T = S.d("TRILHO_T", 2.0, "projeto", "trilhos laterais do chassi; a faixa de placa parafusa neles")
PLACA_W = S.d("PLACA_W", 27.3, "projeto", "faixa cortada da placa 8×12: 120 × 27,3, entre o poste e o pente")
MUX_X = S.d("MUX_X", 37.5, "projeto", "centro do CD74HC4067 em X (sob as teclas 2 e 3, sobre a LiPo)")
MUX_Y = S.d("MUX_Y", 24.8, "projeto", "centro do CD74HC4067 em Y: a mola fica entre as duas fileiras de pinos")

SH = Spec(
    "ss49e",
    "Sensor Hall linear SS49E (TO-92S, Honeywell)",
    {
        "honeywell": "https://prod-edam.honeywell.com/content/dam/honeywell-edam/sps/siot/en-us/products/sensors/magnetic-sensors/linear-and-angle-sensor-ics/common/documents/sps-siot-ss39et-ss49e-ss59et-product-sheet-005850-3-en-ciid-50359.pdf (Honeywell 005850-4-EN, fev/2015, p. 6, fig. 4)",
    },
    note="Sensibilidade típica 1,4 mV/G (1,0–1,75), faixa ±650 G mín. / ±1000 G típ., 2,7–6,5 V, 6 mA (mesma folha). Montado deitado sob a placa, face marcada para cima (contra a placa), terminais dobrados para cima até um furo.",
)
SS_W = SH.d("CORPO_W", 4.1, "honeywell", "largura 4,1")
SS_H = SH.d("CORPO_H", 3.0, "honeywell", "altura 3,0 (no sentido dos terminais)")
SS_T = SH.d("CORPO_T", 1.6, "honeywell", "espessura 1,6")
SS_EL = SH.d("ELEMENTO_TOPO", 1.7, "honeywell", "centro do elemento a 1,7 da aresta de cima, centrado na largura")
SS_PROF = SH.d("ELEMENTO_PROF", 0.5, "honeywell", "profundidade sob a face marcada: a folha não dá para o SS49E (SS39ET 0,77; SS59ET 0,96); estimativa", ok=False)
SS_TW = SH.d("TERMINAL_W", 0.38, "honeywell", "terminal 0,38 × 0,3")
SS_TP = SH.d("TERMINAL_PASSO", 1.3, "honeywell", "passo 1,3 (SS49E reto; o SS49E-F tem 2,54)")
SS_TL = SH.d("TERMINAL_L", 14.99, "honeywell", "14,99")
SS_TZ = SH.d("TERMINAL_Z", 0.76, "honeywell", "terminais a 0,76 da face marcada (leitura da vista de lado)", ok=False)

SI = Spec(
    "ima_n35",
    "Ímã de neodímio N35 Ø8 × 2 (disco, magnetização axial)",
    {"imagnet": "https://imagnetshop.com/en/neodymium-magnets/neodymium-discs/d-8x2-n.html (Ø8 × 2 ± 0,1, N35, NiCuNi, até 80 °C; força não publicada)"},
)
IMA_D = SI.d("D", 8.0, "imagnet", "Ø8 ± 0,1")
IMA_H = SI.d("H", 2.0, "imagnet", "2 ± 0,1")

SM = Spec(
    "mola",
    "Mola de compressão Ø7 × 12,5 (Kit 200 Molas SmartKits SK4684)",
    {"smartkits": "https://www.smartkits.com.br/kit-200-molas-de-compressao-e-extensao (SK4684, R$ 69,90: '10 - Molas Ø7x12,5mm'; fio '0,5 a 0,7mm' para o kit todo, aço galvanizado; constante não publicada)"},
)
MOLA_D = SM.d("D", 7.0, "smartkits", "Ø7")
MOLA_L = SM.d("L_LIVRE", 12.5, "smartkits", "12,5 livre")
MOLA_FIO = SM.d("FIO", 0.6, "smartkits", "o kit diz 0,5 a 0,7 sem separar por mola", ok=False)
MOLA_QTD = SM.d("QTD_NO_KIT", 10, "smartkits", "10 dessas no kit; usamos 7", unit="—")

SG = Spec(
    "mangueira",
    "Mangueira de silicone 4 × 2 (batente e aftertouch)",
    {"ml": "anúncios do Mercado Livre de 'mangueira de silicone 4x2 mm' atóxica (Celpan 10 m, Angare 5 m), dezembro de 2026"},
)
TUBO_D = SG.d("D_EXT", 4.0, "ml", "'4x2 mm': tomado como Ø4 externo", ok=False)
TUBO_DI = SG.d("D_INT", 2.0, "ml", "e Ø2 interno; os anúncios não dizem se 4×2 é externo × interno", ok=False)

SX = Spec(
    "cd74hc4067",
    "Módulo multiplexador CD74HC4067 16 canais (SmartKits SK3048)",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-multiplexador-cd74hc4067-16-canais (SK3048, R$ 8,90: 'Aproximadamente 17,6mm x 40,5mm', ≈2,3 g, 2–6 V)",
        "projeto": "a listagem não dá furos nem alturas: suposição nossa",
    },
    note="Pinos supostos: C0–C15 numa aresta longa e SIG, S3–S0, EN, VCC, GND na outra. SIG vai a um ADC do ESP32-P4 (GPIO20 ou GPIO22, ver o plano). Pendurado sob a faixa com a barra de pinos entre as duas placas.",
)
MX_L = SX.d("PCB_L", 40.5, "smartkits", "≈40,5 ('aproximadamente')", ok=False)
MX_W = SX.d("PCB_W", 17.6, "smartkits", "≈17,6 ('aproximadamente')", ok=False)
MX_T = SX.d("PCB_T", 1.6, "projeto", "espessura não publicada", ok=False)
MX_FIL = SX.d("FILEIRAS", 15.24, "projeto", "fileiras de pinos nas arestas longas, 6 passos entre elas", ok=False)
MX_HDR = SX.d("HDR_H", 2.5, "projeto", "plástico da barra de pinos entre o módulo e a faixa", ok=False)
MX_CI = SX.d("CI_H", 2.0, "projeto", "CI SSOP-24 ≈8,2 × 5,3 × 2", ok=False)

SC = Spec(
    "cap100n",
    "Capacitor cerâmico 100 nF radial (desacoplamento: 7 sensores + o multiplexador)",
    {"generico": "capacitor cerâmico radial genérico; nenhuma listagem escolhida ainda"},
)
C_W = SC.d("W", 5.0, "generico", "envelope 5 × 2,5 × 5", ok=False)
C_T = SC.d("T", 2.5, "generico", "idem", ok=False)
C_H = SC.d("H", 5.0, "generico", "idem", ok=False)
C_P = SC.d("PASSO", 2.54, "generico", "terminais em 2,54", ok=False)

FURO_PENTE = EIXO_D + EIXO_FURO_PENTE
X_LADO = LARG / 2 - ART_W / 2  # articulação começa 3 para dentro da aresta da tecla


def xc(i: int) -> float:
    """Centro da tecla i (0..6) em X do módulo."""
    return i * PASSO + LARG / 2


X_FIM = (N - 1) * PASSO + LARG  # 132
PENTE_Y0 = EIXO_Y - FURO_PENTE / 2 - 1.5  # frente das guias
ESTREITA_Y = PENTE_Y0 - 0.5  # a tecla estreita para a largura da articulação aqui
BATENTE_Y0 = EIXO_Y + ART_R + 0.2
PAREDE_Y0 = EIXO_Y + CAUDA + 0.7
FUNDO_Y = PAREDE_Y0 + PENTE_T  # traseira do módulo
PENTE_X0 = xc(0) - ART_W / 2 - PENTE_FOLGA - 3.2
PENTE_X1 = xc(N - 1) + ART_W / 2 + PENTE_FOLGA + 3.2


@dataclass
class Geo:
    z_topo: float  # topo da tecla em repouso
    z_tampa: float  # face de baixo da tampa
    z_braco: float  # face de cima do braço / da articulação
    z_eixo: float
    z_teto: float  # teto do bolso do ímã
    z_ima: float  # face de baixo do ímã em repouso
    z_elem: float  # elemento Hall
    z_placa: float  # face de baixo da faixa de placa
    phi_bo: float  # rad, fundo (encosta na mangueira)
    phi_at: float  # rad, aftertouch completo (encosta no limitador)
    z_tubo: float  # centro da mangueira
    z_poste: float  # topo do poste (fora do canal)
    z_lim: float  # topo do limitador
    z_base: float  # face de baixo do pente e do batente


def _gira(y: float, z: float, phi: float, g_eixo: tuple[float, float]) -> tuple[float, float]:
    """Gira (y, z) em torno do eixo; phi > 0 abaixa a frente."""
    ye, ze = g_eixo
    dy, dz = y - ye, z - ze
    return ye + dy * math.cos(phi) - dz * math.sin(phi), ze + dy * math.sin(phi) + dz * math.cos(phi)


def _resolve(f, alvo: float) -> float:
    a, b = 0.0, 0.5
    for _ in range(80):
        m = (a + b) / 2
        if f(m) < alvo:
            a = m
        else:
            b = m
    return (a + b) / 2


def _sob(z_face: float, y_alvo: float, phi: float, eixo) -> float:
    """Z da face de baixo do tampo (plana em z_face em repouso) no ponto que, girado de phi, cai em y_alvo."""
    ye, ze = eixo
    y = ye + (y_alvo - ye + (z_face - ze) * math.sin(phi)) / math.cos(phi)
    return _gira(y, z_face, phi, eixo)[1]


def geo(zt: float, lid: float) -> Geo:
    z_topo = zt + ACIMA
    z_tampa = zt - lid
    z_braco = z_tampa - SOB_TAMPA
    z_eixo = z_braco - ART_R
    z_teto = z_topo - TETO
    z_ima = z_teto - CALCO - IMA_H
    z_elem = z_ima - FOLGA_REP
    z_placa = z_elem + SS_PROF
    eixo = (EIXO_Y, z_eixo)
    queda = lambda phi: z_ima - _gira(IMA_Y, z_ima, phi, eixo)[1]  # noqa: E731
    phi_bo = _resolve(queda, CURSO)
    phi_at = _resolve(queda, CURSO + AFTER)
    zf = z_topo - TOPO_T
    topo_tubo = _sob(zf, TUBO_Y, phi_bo, eixo)
    z_tubo = topo_tubo - TUBO_D / 2
    z_poste = topo_tubo - TUBO_D + SULCO
    z_lim = _sob(zf, 0.3, phi_at, eixo) - 0.02  # encosta pela aresta da frente do bloco
    z_base = z_eixo - CAUDA_BAIXO - 2.0
    return Geo(z_topo, z_tampa, z_braco, z_eixo, z_teto, z_ima, z_elem, z_placa, phi_bo, phi_at, z_tubo, z_poste, z_lim, z_base)


def folgas(g: Geo) -> dict[str, dict[str, float]]:
    """Folga ímã–elemento Hall em repouso, no fundo e no aftertouch completo.

    'vertical': centro da face de baixo do ímã ao elemento, em Z; 'centro': distância desse
    centro ao elemento; 'minima': menor distância da face de baixo (borda e centro) ao elemento."""
    eixo = (EIXO_Y, g.z_eixo)
    out = {}
    for nome, phi in (("repouso", 0.0), ("fundo", g.phi_bo), ("aftertouch", g.phi_at)):
        yc, zc = _gira(IMA_Y, g.z_ima, phi, eixo)
        dmin = math.hypot(yc - IMA_Y, zc - g.z_elem)
        for k in range(72):
            a = 2 * math.pi * k / 72
            dx, dy = IMA_D / 2 * math.cos(a), IMA_D / 2 * math.sin(a)
            y, z = _gira(IMA_Y + dy, g.z_ima, phi, eixo)
            dmin = min(dmin, math.sqrt(dx * dx + (y - IMA_Y) ** 2 + (z - g.z_elem) ** 2))
        out[nome] = {"angulo": math.degrees(phi), "vertical": zc - g.z_elem, "centro": math.hypot(yc - IMA_Y, zc - g.z_elem), "minima": dmin}
    return out


# ------------------------------------------------------------------ tecla


def _tecla_solido(g: Geo, x0: float = 0.0) -> cq.Shape:
    zf = g.z_topo - TOPO_T
    zb = g.z_braco - BRACO_T
    s = box(LARG, EXPOSTA, TOPO_T, x0, 0, zf)
    s = s.fuse(box(LARG, 3.0, g.z_topo - zb, x0, EXPOSTA - 3.0, zb))  # degrau: desce para passar sob a tampa
    s = s.fuse(box(LARG, ESTREITA_Y - (EXPOSTA - 3.0), BRACO_T, x0, EXPOSTA - 3.0, zb))
    xa = x0 + X_LADO
    s = s.fuse(box(ART_W, EIXO_Y - ESTREITA_Y + 0.5, BRACO_T, xa, ESTREITA_Y - 0.5, zb))
    s = s.fuse(cyl(2 * ART_R, ART_W, xa, EIXO_Y, g.z_eixo, axis=(1, 0, 0)))
    zc0 = g.z_eixo - CAUDA_BAIXO
    s = s.fuse(box(ART_W, CAUDA, g.z_eixo + 1.5 - zc0, xa, EIXO_Y, zc0))
    zbb = g.z_teto - IMA_H - CALCO_MAX
    s = s.fuse(cyl(BOSS_D, zf - zbb + 0.01, x0 + LARG / 2, IMA_Y, zbb))
    s = s.cut(cyl(IMA_D + 2 * BOLSO_FOLGA, g.z_teto - zbb + 0.01, x0 + LARG / 2, IMA_Y, zbb - 0.01))
    s = s.cut(cyl(MOLA_D + 0.6, MOLA_BOLSO + 0.01, x0 + LARG / 2, MOLA_Y, zf - 0.01))
    s = s.cut(cyl(EIXO_D + EIXO_FOLGA, LARG + 2, x0 - 1, EIXO_Y, g.z_eixo, axis=(1, 0, 0)))
    return s.clean()


def _tubo(d: float, di: float, l: float, x: float, y: float, z: float, axis=(0, 0, 1)) -> cq.Shape:
    return cyl(d, l, x, y, z, axis).cut(cyl(di, l + 0.2, x - 0.1 * axis[0], y - 0.1 * axis[1], z - 0.1 * axis[2], axis))


def tecla_peca(g: Geo) -> cq.Shape:
    """Só a tecla impressa (sem ímã), em coordenadas da tecla 1."""
    return _tecla_solido(g)


def tecla(i: int, zt: float, lid: float) -> Part:
    g = geo(zt, lid)
    x0 = i * PASSO
    cx = xc(i)
    p = Part("tecla_hall", S)
    t = _tecla_solido(g, x0)
    ima = cyl(IMA_D, IMA_H, cx, IMA_Y, g.z_ima)
    calco = cyl(IMA_D, CALCO, cx, IMA_Y, g.z_ima + IMA_H) if CALCO > 0 else None
    p.add("tecla", t, "plastic_white")
    p.add("ima", ima, "metal")
    if calco is not None:
        p.add("calco", calco, "plastic_beige")
    z_mola0 = g.z_placa + P_T
    p.add("mola", _tubo(MOLA_D, MOLA_D - 2 * MOLA_FIO, g.z_topo - TOPO_T + MOLA_BOLSO - z_mola0, cx, MOLA_Y, z_mola0), "metal")
    p.add("mangueira", _tubo(TUBO_D, TUBO_DI, TUBO_L, cx - TUBO_L / 2, TUBO_Y, g.z_tubo, axis=(1, 0, 0)), "plastic_red")
    # exclusão: tecla, ímã e calço varridos do repouso ao aftertouch completo
    base = t.fuse(ima)
    if calco is not None:
        base = base.fuse(calco)
    a, b = cq.Vector(0, EIXO_Y, g.z_eixo), cq.Vector(1, EIXO_Y, g.z_eixo)
    var = base
    n = 8
    for k in range(1, n + 1):
        var = var.fuse(base.rotate(a, b, math.degrees(g.phi_at) * k / n))
    p.keepout("curso", var.clean())
    p.anchor("ima", (cx, IMA_Y, g.z_ima))
    p.anchor("centro_topo", (cx, EXPOSTA / 2, g.z_topo))
    return p


# ------------------------------------------------------------------ chassi, eixo


def chassi(zt: float, lid: float) -> Part:
    """Uma peça impressa: viga da frente com os postes e limitadores, dois trilhos laterais
    (onde a faixa de placa parafusa) e o pente atrás (guias do eixo, batente de repouso sob
    as caudas e a parede que parafusa na tampa)."""
    g = geo(zt, lid)
    p = Part("chassi_teclas", S)
    zp0 = g.z_poste - POSTE_T
    yv = -JAN_FRENTE
    p.add("viga", box(X_FIM + 1.6, VIGA_T, g.z_tampa - zp0, -0.8, yv - VIGA_T, zp0), "plastic_beige")
    y_poste1 = TUBO_Y + TUBO_D / 2 + 0.2 + 0.4  # canal + parede de trás de 0,4
    for i in range(N):
        cx = xc(i)
        post = box(LARG - 1.0, y_poste1 - yv, POSTE_T, cx - (LARG - 1.0) / 2, yv, zp0)
        post = post.cut(box(TUBO_L + 0.4, TUBO_D + 0.4, SULCO + 0.01, cx - TUBO_L / 2 - 0.2, TUBO_Y - TUBO_D / 2 - 0.2, g.z_poste - SULCO))
        p.add("poste", post, "plastic_beige")
        for sx in (-1, 1):
            xa = cx + sx * (TUBO_L / 2 + 0.5) if sx > 0 else cx - TUBO_L / 2 - 0.5 - LIM_W
            p.add("limitador", box(LIM_W, TUBO_Y + 1.6 - 0.3, g.z_lim - g.z_poste, xa, 0.3, g.z_poste), "plastic_beige")
    # trilhos laterais: da viga ao pente, sob a faixa; alargam atrás do sensor da ponta para o parafuso
    zt0 = g.z_placa - TRILHO_T
    y_tr0, y_tr1 = yv, PENTE_Y0 + 0.5
    p.add("trilho", box(6.0, y_tr1 - y_tr0, TRILHO_T, PENTE_X0, y_tr0, zt0), "plastic_beige")
    p.add("trilho", box(12.0, 16.0, TRILHO_T, PENTE_X0, MUX_Y - 8.0, zt0), "plastic_beige")
    p.add("trilho", box(4.0, y_tr1 - y_tr0, TRILHO_T, PENTE_X1 - 4.0, y_tr0, zt0), "plastic_beige")
    p.add("trilho", box(13.0, 16.0, TRILHO_T, PENTE_X1 - 13.0, MUX_Y - 8.0, zt0), "plastic_beige")
    # pente: guias entre as articulações, batente sob as caudas, parede de trás
    zb = g.z_base
    h = g.z_tampa - zb
    furo = lambda x0, w: cyl(FURO_PENTE, w + 2, x0 - 1, EIXO_Y, g.z_eixo, axis=(1, 0, 0))  # noqa: E731
    guias = [(PENTE_X0, 3.2)]
    for i in range(N - 1):
        a = xc(i) + ART_W / 2 + PENTE_FOLGA
        guias.append((a, xc(i + 1) - ART_W / 2 - PENTE_FOLGA - a))
    guias.append((xc(N - 1) + ART_W / 2 + PENTE_FOLGA, 3.2))
    for x0, w in guias:
        p.add("guia", box(w, PAREDE_Y0 - PENTE_Y0, h, x0, PENTE_Y0, zb).cut(furo(x0, w)), "plastic_beige")
    p.add("batente", box(PENTE_X1 - PENTE_X0, PAREDE_Y0 - BATENTE_Y0, g.z_eixo - CAUDA_BAIXO - zb, PENTE_X0, BATENTE_Y0, zb), "plastic_beige")
    parede = box(PENTE_X1 - PENTE_X0, PENTE_T, h, PENTE_X0, PAREDE_Y0, zb)
    fixas = [PENTE_X0 + 18.0, (PENTE_X0 + PENTE_X1) / 2, PENTE_X1 - 18.0]
    for k, x in enumerate(fixas):
        parede = parede.cut(cyl(1.6, 8.0, x, PAREDE_Y0 + PENTE_T / 2, g.z_tampa - 8.0))
        p.anchor(f"fixa_{k + 1}", (x, PAREDE_Y0 + PENTE_T / 2, g.z_tampa))
    p.add("parede", parede, "plastic_beige")
    p.anchor("janela_a", (-JAN_LADO, -JAN_FRENTE, g.z_tampa))
    p.anchor("janela_b", (X_FIM + JAN_LADO, EXPOSTA + JAN_TRAS, g.z_tampa))
    return p


def eixo(zt: float, lid: float) -> Part:
    g = geo(zt, lid)
    p = Part("eixo_hall", S)
    p.add("eixo", cyl(EIXO_D, PENTE_X1 - PENTE_X0, PENTE_X0, EIXO_Y, g.z_eixo, axis=(1, 0, 0)), "metal")
    return p


# ------------------------------------------------------------------ faixa de placa com sensores


DIR_TERMINAIS = (1, 1, 1, 1, -1, 1, -1)  # sentido dos terminais de cada SS49E: para o campo de furos e longe do header da DEV-KIT


def placa(zt: float, lid: float) -> Part:
    """Faixa de placa perfurada com os 7 SS49E deitados por baixo (face marcada contra a
    placa, elemento sob o ímã), os 8 capacitores de 100 nF e o CD74HC4067 pendurados por
    baixo, e os resistores deitados por baixo entre o multiplexador e o header da DEV-KIT.
    Os furos não são modelados; os terminais se abrem do passo 1,3 para 2,54."""
    g = geo(zt, lid)
    p = Part("placa_hall", SPERF)
    zb, zt_ = g.z_placa, g.z_placa + P_T
    xb0 = xc(3) - P_L / 2
    yb0 = PENTE_Y0 - 0.3 - PLACA_W
    p.add("placa", box(P_L, PLACA_W, P_T, xb0, yb0, zb), "perfboard")
    margem = (P_L - (P_COLS - 1) * P_PITCH) / 2
    colunas = [xb0 + margem + k * P_PITCH for k in range(int(P_COLS))]
    for i in range(N):
        xe, s = xc(i), DIR_TERMINAIS[i]
        topo = xe - s * SS_EL  # aresta sem terminais
        borda = topo + s * SS_H  # aresta dos terminais
        x0 = min(topo, borda)
        p.add("ss49e", box(SS_H, SS_W, SS_T, x0, IMA_Y - SS_W / 2, zb - SS_T), "plastic_black")
        xf = min((c for c in colunas if s * (c - borda) >= 2.0), key=lambda c: abs(c - borda))
        zt_term = zb - SS_TZ
        for dy in (-1, 0, 1):
            xa, xb_ = sorted((borda, xf))
            p.add("terminal", box(xb_ - xa, SS_TW, 0.3, xa, IMA_Y + dy * SS_TP - SS_TW / 2, zt_term - 0.15), "metal")
            p.add("terminal", box(SS_TW, SS_TW, zt_ + 1.5 - zt_term, xf - SS_TW / 2, IMA_Y + dy * SS_TP - SS_TW / 2, zt_term), "metal")
        # 100 nF em pé por baixo, depois dos furos dos terminais
        cxp = xf + s * (1.3 + C_T / 2)
        p.add("cap100n", box(C_T, C_W, C_H, cxp - C_T / 2, IMA_Y - C_W / 2, zb - 0.5 - C_H), "chip_ceramic")
        p.anchor(f"elemento_{i + 1}", (xe, IMA_Y, g.z_elem))
    # CD74HC4067 pendurado: barra de pinos entre as placas, CI virado para cima
    mx0, my0 = MUX_X - MX_L / 2, MUX_Y - MX_W / 2
    zm1 = zb - MX_HDR
    p.add("mux_pcb", box(MX_L, MX_W, MX_T, mx0, my0, zm1 - MX_T), "pcb_purple")
    p.add("mux_ci", box(8.2, 5.3, MX_CI, MUX_X - 4.1, MUX_Y - 2.65, zm1), "ic")
    for fy, n in ((MUX_Y - MX_FIL / 2, 16), (MUX_Y + MX_FIL / 2, 8)):
        x1 = MUX_X - (n - 1) * P_PITCH / 2
        p.add("mux_hdr", box(n * P_PITCH, P_PITCH, MX_HDR, x1 - P_PITCH / 2, fy - P_PITCH / 2, zm1), "plastic_black")
        for k in range(n):
            p.add("mux_pino", box(0.64, 0.64, zt_ + 1.5 - (zm1 - MX_T - 1.0), x1 + k * P_PITCH - 0.32, fy - 0.32, zm1 - MX_T - 1.0), "gold")
    # 8º capacitor: desacoplamento do multiplexador, ao lado da fileira de controle
    p.add("cap100n", box(C_W, C_T, C_H, mx0 + MX_L + 1.0, MUX_Y + MX_FIL / 2 - C_T / 2, zb - 0.5 - C_H), "chip_ceramic")
    p.anchor("mux_sig", (MUX_X, MUX_Y + MX_FIL / 2, zb))

    # resistores deitados sob a faixa, terminais dobrados para cima até os furos (colunas ka, kb).
    # Ficam entre o multiplexador e o header da DEV-KIT (x < 97,2 no módulo) e fora das molas.
    def deitado(rotulo, ka, kb, y, d, l, fio, cor):
        xa, xb_ = colunas[ka], colunas[kb]
        zc = zb - d / 2
        p.add(rotulo, cyl(d, l, (xa + xb_) / 2 - l / 2, y, zc, axis=(1, 0, 0)), cor)
        p.add("terminal", cyl(fio, xb_ - xa, xa, y, zc, axis=(1, 0, 0)), "metal")
        for x in (xa, xb_):
            p.add("terminal", cyl(fio, zt_ + 1.5 - zc, x, y, zc), "metal")

    deitado("r33_3w", 22, 30, IMA_Y + 5.5, R3_D, R3_L, R3_FIO, "plastic_blue")  # 33 Ω 3 W do MIDI
    for rotulo, ka, y in (("r100k", 18, IMA_Y + 10.5), ("r100k", 23, IMA_Y + 10.5), ("r10k", 28, IMA_Y + 10.5),
                          ("r10", 24, IMA_Y + 21.0), ("r5k1", 29, IMA_Y + 21.0)):
        deitado(rotulo, ka, ka + 4, y, RES_D, RES_L, RES_FIO, "plastic_beige")
    return p
