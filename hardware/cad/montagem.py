"""Montagem paramétrica: posições das peças, gabinete e checagem de folgas.

Uma configuração (`CONFIGS`): `base`, a lista de peças definitiva de 2026-12-15 com as
mudanças de 2026-12-16 (DEV-KIT, LiPo + MH-CD42 sem OR, PCM5102 + TDA1308, 7 chaves táteis
SK3350 com capa impressa nos acordes, 3 módulos 12×12 com tecla impressa nas funções, KY-040,
KY-023, OLED, USB-C HW-189, dois PJ-324, chave gangorra; os resistores vão na placa das teclas).

Coordenadas da montagem: X para a direita, Y para trás (o usuário fica em Y=0),
Z para cima; origem no canto interno frente-esquerda-chão da cavidade. O gabinete
(`gabinete.py`) cresce em volta da cavidade.

Cada peça é posicionada por `P(nome, construtor, x, y, z, rz)` em coordenadas da
cavidade. Peças presas na tampa usam a cota `ZT` (face de cima da tampa).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from parts import energia, gy_pcm5102, ky023, ky040, oled13, painel, speaker_2030, tact12_module, tda1308, tecla_impressa
from parts import teclas as tc
from parts import waveshare_p4_devkit as dk
from parts.common import Part, Spec, loc

G = Spec(
    "gabinete",
    "Gabinete e montagem (parâmetros de projeto)",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "a1": "Bambu Lab A1: volume 256 × 256 × 256 mm (~/Dev/lab/3d-printing/workspace/AGENTS.md)",
    },
)
WALL = G.d("PAREDE", 2.0, "projeto", "espessura de parede lateral")
FLOOR = G.d("FUNDO", 2.0, "projeto", "espessura do fundo")
LID = G.d("TAMPA", 2.0, "projeto", "espessura da tampa (placa de cima)")
GAP = G.d("FOLGA", 0.5, "projeto", "folga mínima peça × peça e peça × parede")
TOL = G.d("TOLERANCIA", 0.25, "projeto", "folga de encaixe em recortes impressos (por lado)")
R_OUT = G.d("RAIO_EXT", 5.0, "projeto", "raio dos cantos verticais externos")
STANDOFF = G.d("STANDOFF_DEVKIT", 3.0, "projeto", "altura dos pilares sob a DEV-KIT (rabichos da RJ45 descem 2,35: sobra 0,65)")


@dataclass
class P:
    nome: str
    build: callable
    x: float
    y: float
    z: float
    rz: float = 0.0
    rx: float = 0.0
    ry: float = 0.0
    tampa: bool = False  # presa na tampa (sai junto no explodido)
    grupo: str = ""


@dataclass
class Config:
    nome: str
    titulo: str
    inner: tuple[float, float, float]  # cavidade X, Y, Z (Z = chão interno até a face de baixo da tampa)
    pecas: list[P] = field(default_factory=list)
    recortes: list[dict] = field(default_factory=list)  # furos na tampa/paredes
    torres: list[tuple[float, float]] = field(default_factory=list)  # torres do fundo até a tampa (parafusos)
    ignorar: list[tuple[str, str]] = field(default_factory=list)
    # portas que ficam por dentro (sem recorte): (peça, âncora, exclusão do plugue a descartar)
    sem_porta: list[tuple[str, str, str]] = field(default_factory=list)
    # berços impressos no fundo: (x0, y0, lx, ly, altura, (bolso x0, y0, lx, ly, profundidade) ou None)
    bercos: list[tuple] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)
    corte_y: float | None = None  # Y do corte de corte.png (None = meio da cavidade)


def _tact(cor="plastic_beige"):
    return lambda: tact12_module.build("impressa", LID, cor)


def _funcoes(c: Config, ZT: float, cxs, cy: float):
    """3 funções em módulos 12×12 com tecla impressa. A aba da tecla fica FOLGA_TAMPA abaixo
    da tampa; rz=−90 deixa o header para trás (+Y)."""
    m = tact12_module.build("impressa", LID)
    zaba = m.anchors["aba_topo"][2]
    pz = ZT - LID - tecla_impressa.FOLGA_TAMPA - zaba
    sx, sy = tact12_module.SW_X0 + tact12_module.SW / 2, tact12_module.W - tact12_module.SW / 2
    for i, (cx, cor) in enumerate(zip(cxs, ("cap_grey", "plastic_yellow", "plastic_red"))):
        # rz=−90: global = (X + yl, Y − xl); centro da chave em (cx, cy)
        c.pecas.append(P(f"funcao_{i + 1}", _tact(cor), cx - sy, cy + sx, pz, rz=-90, tampa=True, grupo="controles"))


def _teclas(c: Config, x0: float, y0: float, ZT: float, recorte=None):
    """Os 7 acordes (`parts/teclas.py`), presos na tampa: uma peça por capa, o quadro-guia, as
    chaves, a placa e o multiplexador, todos no mesmo P(x0, y0, 0). Terminais atravessam a
    placa: placa × chaves e placa × mux não se conferem."""
    for g in tc.GRAUS:
        c.pecas.append(P(f"tecla_{g}", (lambda g=g: tc.tecla(g, ZT, LID)), x0, y0, 0, tampa=True, grupo="controles"))
    for nome, f in (("quadro_teclas", tc.quadro), ("chaves_teclas", tc.chaves), ("mux", tc.mux)):
        c.pecas.append(P(nome, (lambda f=f: f(ZT, LID)), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("placa_teclas", lambda: tc.placa(ZT, LID, recorte), x0, y0, 0, tampa=True, grupo="controles"))
    c.ignorar += [("placa_teclas", "chaves_teclas"), ("placa_teclas", "mux")]


def base() -> Config:
    """Carrinho atual (SmartKits + Hu Infinito) com os acordes em chaves táteis.

    Tampa: coluna da esquerda com o joystick na frente (polegar esquerdo), o encoder no mesmo
    eixo do stick e o alto-falante atrás; à direita, as teclas em 2 fileiras (1-3-5-7 altas na
    frente, 2-4-6 largas atrás) e, atrás delas, uma fileira só com as 3 funções (cinza, amarela,
    vermelha) e o OLED, da largura do bloco das teclas.
    Fundo: DEV-KIT atrás, deitada em X, com USB-A/RJ45 na parede da direita (USB-C, microSD e
    UART por dentro); LiPo na frente, sob as teclas; à esquerda, sob o joystick, a HW-189 na
    parede, o TDA1308 e o MH-CD42 (sob o multiplexador); atrás, sob o alto-falante, a PCM5102,
    a gangorra na parede da esquerda e os dois PJ-324 na parede de trás.
    """
    IX, IY = 123.0, 106.5
    ZT = 28.5  # face de cima da tampa, medida do chão interno (a gangorra sob o alto-falante pede 28,25)
    IZ = ZT - LID
    c = Config("base", "Carrinho atual (base)", (IX, IY, IZ))
    zb = STANDOFF
    # rz=0: USB-C para a frente, portas na parede da direita; 6 mm à frente da parede de trás,
    # para a torre do canto de trás à direita passar atrás das USB-A
    recuo = 6.0
    bx, by = IX - dk.LEN_OVER_PORTS - GAP, IY - dk.PCB_W - GAP - recuo
    c.pecas.append(P("devkit", dk.build, bx, by, zb, grupo="placa"))
    c.sem_porta += [("devkit", "usbc_usb", "usbc_usb_plugue"),  # dados e carga entram pela USB-C de painel
                    ("devkit", "usbc_uart", "usbc_uart_plugue"),  # UART fica por dentro (recuperação)
                    ("devkit", "pwr5v", "pwr5v_plugue"),  # 5 V entra pelo pino de 5 V do header, não pelo SH1.0
                    ("devkit", "microsd", "microsd_acesso"),  # cartão a 34 da parede: troca com a tampa aberta
                    ("pcm5102", "jack", "jack_plugue")]
    # LiPo na frente, sob as teclas, fios para a esquerda (rz=180: global = (X − xl, Y − yl));
    # a ponta direita para antes da torre da frente direita
    lx1 = IX - 4.5 - gabinete_torre() / 2 - GAP
    c.pecas.append(P("lipo", energia.lipo, lx1, 0.5 + energia.LP_SWELL + energia.LP_W, 0, rz=180, grupo="energia"))
    # teclas: quadro 2 da parede da frente; a placa vai de x 29 a 114,5
    tx, ty = 32.5, 8.0
    rj = (bx + dk.RJ45_X0 - GAP - tx, by + dk.RJ45_Y - dk.RJ45_W / 2 - GAP - ty)  # a placa não passa sobre a RJ45
    _teclas(c, tx, ty, ZT, rj)
    c.corte_y = ty + tc.ALTA_D / 2  # corte da vista de frente na fileira das teclas altas
    # coluna da esquerda: joystick (rz=90: global = (X − yl, Y + xl); stick em (X − 13, Y + 18,5))
    jz = ZT + 2.0 - ky023.CAP_Z0
    c.pecas.append(P("ky023", ky023.build, 28.0, 12.5, jz, rz=90, grupo="controles"))
    # sob o joystick: USB-C de painel na parede (HW-189 num berço), TDA1308 e MH-CD42
    hb, hp = 3.0, 1.0
    ux, uy = 0.3 + painel.HW_UOUT, 27.0
    c.pecas.append(P("usbc_painel", painel.usbc_hw189, ux, uy, hb - hp, rz=-90, grupo="energia"))
    c.bercos.append((ux - 0.5, uy - painel.HW_W - 0.5, painel.HW_L + 1.0, painel.HW_W + 0.9, hb,
                     (ux - gb_TOL(), uy - painel.HW_W - gb_TOL(), painel.HW_L + 2 * gb_TOL(), painel.HW_W + 2 * gb_TOL(), hp)))
    c.pecas.append(P("tda1308", tda1308.build, 3.0, 28.0, 0, grupo="audio"))
    c.pecas.append(P("mhcd42", energia.mhcd42, 46.5, 9.5, 0, rz=90, grupo="energia"))  # rz=90: fios para a frente
    # atrás, à esquerda da DEV-KIT: PCM5102, gangorra (parede da esquerda) e os dois PJ-324 (parede de trás)
    c.pecas.append(P("pcm5102", gy_pcm5102.build, 1.5, 50.0, 0, grupo="audio"))
    c.pecas.append(P("chave", painel.rocker, -(WALL + painel.R_FLANGE_T), 76.0, 10.5, rz=-90, rx=90, grupo="energia"))
    fundo = IY + (WALL - painel.PJ_PAINEL)  # face de dentro da parede afinada no jack
    for nome, x in (("jack_audio", 15.0), ("jack_midi", 27.5)):
        c.pecas.append(P(nome, painel.pj324, x, fundo, 8.0, rz=180, rx=90, grupo="audio"))
    # coluna da esquerda, atrás do joystick: encoder com o eixo no eixo do stick (x 15), deitado
    # em X com o header para a direita (rz=180: global = (X − xl, Y − yl); eixo em (X − 15,5,
    # Y − 9,5)); a fiação do header fica atrás do quadro das teclas (y 51,7)
    ez = IZ - ky040.ENC_BODY_H - ky040.T
    ey = ty + tc.Y_MAX + tc.BORDA + ky040.W / 2 + 6.35  # fiação do header (5 pinos) atrás do quadro
    c.pecas.append(P("ky040", ky040.build, 28.0 - 13.0 + ky040.ENC_CX, ey, ez, rz=180, tampa=True, grupo="controles"))
    # alto-falante atrás do encoder (rz=−90: cabo para a frente, por cima da borda de trás da PCB
    # do encoder, atrás do corpo dele); x 17 para o canto arredondado passar da torre de trás
    c.pecas.append(P("alto_falante", speaker_2030.build, 17.0, 87.0, IZ - speaker_2030.H - 0.3, rz=-90, tampa=True, grupo="audio"))
    # fileira de trás da tampa: 3 funções + OLED, da aresta esquerda da tecla 1 à direita da
    # tecla 7 (borda da área visível), com o mesmo vão entre os quatro; o OLED fica onde estava,
    # sobre as USB-A, com o header na frente, à esquerda do jumper HOST/DEVICE
    xa, xb = tx, tx + tc.X_MAX
    oy = by + dk.PCB_W - 1.2
    ox = xb + oled13.L / 2 - oled13.VA_L / 2  # rz=180: borda direita da área visível em xb
    vy = oy - oled13.build().anchors["va_centro"][1]  # centro da área visível em Y
    vao = (xb - xa - 3 * tecla_impressa.L - oled13.VA_L) / 3
    _funcoes(c, ZT, tuple(xa + tecla_impressa.L / 2 + i * (tecla_impressa.L + vao) for i in range(3)), vy)
    oz = IZ - oled13.TOTAL_T - 0.2
    c.pecas.append(P("oled", oled13.build, ox, oy, oz, rz=180, tampa=True, grupo="controles"))
    # fixação da tampa: torres nos 4 cantos (a do canto de trás à direita passa atrás das USB-A)
    c.torres = [(4.5, 4.5), (IX - 4.5, 4.5), (4.5, IY - 3.5), (IX - 4.5, IY - 3.5)]
    c.notas.append("Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.")
    c.notas.append("Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.")
    c.notas.append("Teclas: chave tátil SK3350 sob capa impressa; a saia corre no quadro-guia preso sob a tampa por 4 parafusos M2 que vão até porcas sob a placa.")
    c.notas.append("Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.")
    c.notas.append("Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.")
    return c


def gabinete_torre():
    import gabinete
    return gabinete.BOSS_D


def gb_TOL():
    return TOL


def gb_LIP_W():
    import gabinete
    return gabinete.LIP_W


CONFIGS = {"base": base}


def instanciar(cfg: Config) -> list[tuple[P, Part]]:
    out = []
    for p in cfg.pecas:
        part = p.build()
        for peca, _, exc in cfg.sem_porta:
            if peca == p.nome:
                part.keepouts.pop(exc, None)
        L = loc(p.x, p.y, p.z, rz=p.rz, rx=p.rx, ry=p.ry)
        out.append((p, part.moved(L, p.nome)))
    return out
