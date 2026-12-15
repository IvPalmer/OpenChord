"""Montagem paramétrica: posições das peças, gabinete e checagem de folgas.

Uma configuração (`CONFIGS`): `base`, a lista de peças definitiva de 2026-12-15 (DEV-KIT,
LiPo + MH-CD42 com OR de 1N5822 e 2× 2200 µF, PCM5102 + 2× LM386, módulos 12×12 com tecla
impressa, KY-040, KY-023, OLED, USB-C HW-189, dois PJ-324, chave gangorra).
`TECLAS = "mx"` (`build.py --mx`) troca os 7 acordes por chaves MX com tecla 2u impressa.

Coordenadas da montagem: X para a direita, Y para trás (o usuário fica em Y=0),
Z para cima; origem no canto interno frente-esquerda-chão da cavidade. O gabinete
(`gabinete.py`) cresce em volta da cavidade.

Cada peça é posicionada por `P(nome, construtor, x, y, z, rz)` em coordenadas da
cavidade. Peças presas na tampa usam a cota `ZT` (face de cima da tampa).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import math

import cadquery as cq

from parts import energia, gy_pcm5102, ky023, ky040, lm386, mx_2u, oled13, painel, placa_or, speaker_2030, tact12_module, tecla_impressa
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
STANDOFF = G.d("STANDOFF_DEVKIT", 4.0, "projeto", "altura dos pilares sob a DEV-KIT (rabichos da RJ45 descem 2,35)")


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


TECLAS = "12x12"  # "12x12" (padrão) ou "mx" (build.py --mx): os 7 acordes em chaves MX com tecla 2u impressa


def _tact(cor="plastic_beige"):
    return lambda: tact12_module.build("impressa", LID, cor)


def _botoes(c: Config, IX: float, ZT: float, fx0: float | None = None, fy: float = 12.0):
    """7 acordes (4 na frente + 3 atrás, meio passo deslocados) e 3 funções, em módulos 12×12
    com tecla impressa. A aba da tecla fica FOLGA_TAMPA abaixo da tampa; rz=-90 deixa o
    header para trás."""
    m = tact12_module.build("impressa", LID)
    zaba = m.anchors["aba_topo"][2]
    pz = ZT - LID - tecla_impressa.FOLGA_TAMPA - zaba
    sx, sy = tact12_module.SW_X0 + tact12_module.SW / 2, tact12_module.W - tact12_module.SW / 2

    def tact(nome, cx, cy, cor):  # rz=-90: global = (X + yl, Y − xl); centro da chave em (cx, cy)
        c.pecas.append(P(nome, _tact(cor), cx - sy, cy + sx, pz, rz=-90, tampa=True, grupo="controles"))

    passo, fila = 17.5, 28.0
    if TECLAS == "mx":
        _acordes_mx(c, ZT)
    else:
        for i in range(7):
            row, k = (0, i) if i < 4 else (1, i - 4)
            tact(f"acorde_{i + 1}", 40.0 + k * passo + (passo / 2 if row else 0), 12.0 + row * fila, "plastic_beige")
    for i in range(3):
        tact(f"funcao_{i + 1}", (IX - 48.0 if fx0 is None else fx0) + i * 16.0, fy, ("plastic_white", "plastic_yellow", "plastic_red")[i])


def _acordes_mx(c: Config, ZT: float):
    """Os 7 acordes em chaves MX presas na tampa, com a tecla 2u impressa de eixo longo de
    frente para trás (teclas de piano): 4 na frente + 3 atrás deslocadas meio passo, como os
    módulos 12×12, no passo de 1u = 19,05. A primeira começa logo à direita do joystick.
    A face de cima da placa (Z=0 da peça) é a face de cima da tampa."""
    u = mx_2u.U
    x0, y0 = 41.0, 2.5 + mx_2u.TK_L / 2
    for i in range(7):
        row, k = (0, i) if i < 4 else (1, i - 4)
        x = x0 + k * u + (u / 2 if row else 0)
        y = y0 + row * 2 * u
        c.pecas.append(P(f"acorde_{i + 1}", mx_2u.build, x, y, ZT, rz=90, tampa=True, grupo="controles"))


def base() -> Config:
    """Carrinho atual (SmartKits + Hu Infinito).

    DEV-KIT girada 90° à direita (USB-A/RJ45 na parede de trás; as USB-C dela ficam por
    dentro). Zona da esquerda: joystick, 7 acordes em 4+3, LiPo no fundo atrás com o
    alto-falante por cima; na frente, MH-CD42, 2× 2200 µF, 2× LM386 e a placa do OR;
    PCM5102 sob o joystick. Parede esquerda:
    USB-C única (HW-189, dados + carga) e dois PJ-324 (MIDI e linha). Sobre a zona baixa
    da DEV-KIT: 3 funções, OLED e encoder.
    """
    IX, IY = 156.0, 90.0
    ZT = 30.0  # face de cima da tampa, medida do chão interno
    IZ = ZT - LID
    titulo = "Carrinho atual (base)" + (" com acordes em MX 2u" if TECLAS == "mx" else "")
    c = Config("base", titulo, (IX, IY, IZ))
    zb = STANDOFF
    bx, by = IX - 0.78 - GAP, IY - 88.0 - GAP  # rz=90: global = (bx - yl, by + xl)
    c.pecas.append(P("devkit", dk.build, bx, by, zb, rz=90, grupo="placa"))
    # LiPo deitada no fundo, atrás (rz=180: fios saem para a esquerda); a folga de inchaço encosta na parede
    c.pecas.append(P("lipo", energia.lipo, 92.0, IY - energia.LP_SWELL, 0, rz=180, grupo="energia"))
    c.pecas.append(P("alto_falante", speaker_2030.build, 59.0, IY - 14.0, IZ - speaker_2030.H - 0.3, tampa=True, grupo="audio"))
    # faixa da frente, entre a PCM5102 e a DEV-KIT, sob os acordes (até z 20), tudo deitado
    # ao longo de Y: MH-CD42, os dois 2200 µF de hold-up, os dois LM386 (PCM5102 → jack) e,
    # atrás dos capacitores, a faixa de placa perfurada com o OR (2× 1N5822) e os resistores.
    # MH-CD42 girada 90° (rz=90: global = (X − yl, Y + xl)): fios para a frente e o botão
    # para −X, logo atrás da PCM5102 (com rz=−90 o botão cairia dentro do primeiro capacitor)
    c.pecas.append(P("mhcd42", energia.mhcd42, 19.6 + energia.CD_W, 21.0, 0, rz=90, grupo="energia"))
    # capacitores (rz=−90: global = (X + yl, Y − xl)): terminais para trás, corpo de y 1,0 a 32,5
    yt = 1.0 + energia.CE_L + energia.CE_PERNA
    for k, x in enumerate((36.1, 52.6)):
        c.pecas.append(P(f"capacitor_{k + 1}", energia.capacitor, x, yt, 0, rz=-90, grupo="energia"))
    # LM386 (rz=90): borne na frente, header atrás
    for k, x in enumerate((69.1, 83.6)):
        c.pecas.append(P(f"lm386_{k + 1}", lm386.build, x + lm386.W, 1.0, 0, rz=90, grupo="audio"))
    # placa perfurada atrás dos capacitores, em dois trilhos impressos; a LiPo começa em y 48
    px, py, pz = 37.0, 40.0, 2.0
    c.pecas.append(P("placa_or", placa_or.build, px, py, pz, grupo="energia"))
    c.bercos += placa_or.trilhos(px, py, pz, TOL)
    # PCM5102 sob o joystick; o jack dela fica por dentro (a saída vai para um PJ-324 de painel)
    c.pecas.append(P("pcm5102", gy_pcm5102.build, 2.1, 39.0, 0, rz=-90, grupo="audio"))
    c.sem_porta += [("pcm5102", "jack", "jack_plugue"),
                    ("devkit", "usbc_usb", "usbc_usb_plugue"),  # dados e carga entram pela USB-C de painel
                    ("devkit", "usbc_uart", "usbc_uart_plugue")]  # UART fica por dentro (recuperação)
    # joystick: tampa 2 mm acima da tampa; rz=-90 => stick em (X+13, Y-18.5)
    jz = ZT + 2.0 - ky023.CAP_Z0
    jx, jy = 17.0, 24.0
    c.pecas.append(P("ky023", ky023.build, jx - ky023.W / 2, jy + ky023.STICK_CX, jz, rz=-90, tampa=True, grupo="controles"))
    _botoes(c, IX, ZT)
    # sobre a DEV-KIT: OLED atrás das funções, encoder à direita do OLED
    oz = IZ - oled13.TOTAL_T - 0.2
    c.pecas.append(P("oled", oled13.build, IX - 57.0, 26.0, oz, tampa=True, grupo="controles"))
    ez = IZ - ky040.ENC_BODY_H - ky040.T
    ex, ey = IX - 11.0, 45.0  # eixo; rz=-90 => eixo em (X+9.5, Y-15.5)
    c.pecas.append(P("ky040", ky040.build, ex - ky040.W / 2, ey + ky040.ENC_CX, ez, rz=-90, tampa=True, grupo="controles"))
    # parede esquerda (rx=90, rz=-90: Z local para −X, X local para −Y, Y local para cima):
    # dois jacks PJ-324 (MIDI TRS e linha/fone vinda da PCM5102) e a USB-C única de dados + carga
    fundo = -(WALL - painel.PJ_PAINEL)  # face de dentro da parede afinada no jack
    for nome, y in (("jack_midi", 45.5), ("jack_audio", 58.0)):
        c.pecas.append(P(nome, painel.pj324, fundo, y, 8.0, rz=-90, rx=90, grupo="audio"))
    # HW-189 num berço impresso: bolso de 1 mm segura a placa; boca da USB-C 0,3 mm dentro da parede
    hb, hp = 3.0, 1.0
    ux, uy = 0.3 + painel.HW_UOUT, 82.5  # rz=-90: global = (X + yl, Y − xl)
    c.pecas.append(P("usbc_painel", painel.usbc_hw189, ux, uy, hb - hp, rz=-90, grupo="energia"))
    c.bercos.append((ux - 0.5, uy - painel.HW_W - 0.5, painel.HW_L + 1.0, painel.HW_W + 0.9, hb,
                     (ux - gb_TOL(), uy - painel.HW_W - gb_TOL(), painel.HW_L + 2 * gb_TOL(), painel.HW_W + 2 * gb_TOL(), hp)))
    # chave na parede da frente (rx=90 => Z local aponta para −Y), à esquerda, sob os acordes
    # gangorra na parede de trás, à esquerda, acima da HW-189 (a frente ficou com a energia)
    c.pecas.append(P("chave", painel.rocker, 15.8, IY + WALL + painel.R_FLANGE_T, 17.0, rz=180, rx=90, grupo="energia"))
    # fixação da tampa: torres nos cantos livres da esquerda + espaçadores M2,5 sobre dois furos da DEV-KIT
    c.torres = [(3.5, 3.5), (3.5, IY - 3.5)]
    h_esp = IZ - gb_LIP() - (zb + dk.PCB_T)
    for xl, yl in ((3.5, 3.5), (61.5, 52.5)):  # furos da DEV-KIT (coordenadas da placa)
        c.pecas.append(P(f"espacador_{len(c.pecas)}", espacador(h_esp), bx - yl, by + xl, zb + dk.PCB_T, grupo="placa"))
    c.notas.append("Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.")
    c.notas.append("Alto-falante preso sob a tampa, sobre a LiPo, tocando para cima por uma grade.")
    return c


def gb_TOL():
    return TOL


def gb_LIP():
    import gabinete
    return gabinete.LIP_H


ESP = Spec("espacador", "Espaçador M2,5 sextavado (fixação da tampa sobre a DEV-KIT)", {"projeto": "parâmetro de projeto; comprimento padrão de catálogo a escolher"})
ESP_D = ESP.d("SEXTAVADO", 5.0, "projeto", "5 mm entre faces (M2,5 comum)", ok=False)


def espacador(h):
    def f():
        p = Part("espacador", ESP)
        p.add("corpo", cq.Workplane("XY").polygon(6, ESP_D / math.cos(math.pi / 6)).extrude(h).faces(">Z").workplane().hole(2.5), "metal")
        p.anchor("topo", (0, 0, h))
        return p
    return f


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
