"""Montagem paramétrica: posições das peças, gabinete e checagem de folgas.

Uma configuração (`CONFIGS`): `base`, a lista de peças definitiva de 2026-12-15 (DEV-KIT,
LiPo + MH-CD42 com OR de 1N5822 e 2× 2200 µF, PCM5102 + 2× LM386, 7 teclas Hall nos acordes,
3 módulos 12×12 com tecla impressa nas funções, KY-040, KY-023, OLED, USB-C HW-189, dois
PJ-324, chave gangorra).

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

from parts import energia, gy_pcm5102, ky023, ky040, lm386, oled13, painel, placa_or, speaker_2030, tact12_module, tecla_impressa
from parts import teclas_hall as th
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
    for i, (cx, cor) in enumerate(zip(cxs, ("plastic_white", "plastic_yellow", "plastic_red"))):
        # rz=−90: global = (X + yl, Y − xl); centro da chave em (cx, cy)
        c.pecas.append(P(f"funcao_{i + 1}", _tact(cor), cx - sy, cy + sx, pz, rz=-90, tampa=True, grupo="controles"))


def _teclas_hall(c: Config, x0: float, y0: float, ZT: float):
    """Os 7 acordes: teclas Hall (`parts/teclas_hall.py`), presas na tampa. Quatro peças para a
    checagem: as 7 teclas (com a exclusão do curso), o chassi, o eixo e a faixa de placa."""
    for i in range(th.N):
        c.pecas.append(P(f"tecla_hall_{i + 1}", (lambda i=i: th.tecla(i, ZT, LID)), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("chassi_teclas", lambda: th.chassi(ZT, LID), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("eixo_hall", lambda: th.eixo(ZT, LID), x0, y0, 0, tampa=True, grupo="controles"))
    c.pecas.append(P("placa_hall", lambda: th.placa(ZT, LID), x0, y0, 0, tampa=True, grupo="controles"))


def base() -> Config:
    """Carrinho atual (SmartKits + Hu Infinito) com os acordes em teclas Hall.

    DEV-KIT girada 90° à direita (USB-A/RJ45 na parede de trás; as USB-C dela ficam por
    dentro). Frente: a faixa das 7 teclas Hall (x 2–135), com a LiPo e os dois LM386 por
    baixo e a placa do OR sob o pente; encoder na coluna da frente à direita, sobre a DEV-KIT.
    Atrás, à esquerda da DEV-KIT: joystick sobre a PCM5102, o MH-CD42 e a HW-189; as 3 funções
    sobre os dois 2200 µF; gangorra na parede esquerda e os PJ-324 na parede de trás. Sobre a
    DEV-KIT, atrás: OLED por cima das USB-A e o alto-falante por cima da RJ45.
    A cavidade cresceu 6 mm em Y (90 → 96) para caber tudo atrás das teclas (ver o plano).
    """
    IX, IY = 156.0, 96.0
    ZT = 30.0  # face de cima da tampa, medida do chão interno
    IZ = ZT - LID
    c = Config("base", "Carrinho atual (base)", (IX, IY, IZ))
    zb = STANDOFF
    bx, by = IX - 0.78 - GAP, IY - 88.0 - GAP  # rz=90: global = (bx - yl, by + xl)
    c.pecas.append(P("devkit", dk.build, bx, by, zb, rz=90, grupo="placa"))
    # teclas Hall na frente: a viga da frente fica logo atrás do ressalto da tampa
    tx = 2.5
    ty = gb_TOL() + gb_LIP_W() + 0.25 + th.VIGA_T + th.JAN_FRENTE
    _teclas_hall(c, tx, ty, ZT)
    c.corte_y = ty + th.IMA_Y  # corte da vista de frente na linha dos ímãs
    # sob as teclas: LiPo deitada (fios para +X) e os dois LM386 (borne na frente, header atrás)
    c.pecas.append(P("lipo", energia.lipo, 1.0, 1.0 + energia.LP_SWELL, 0, grupo="energia"))
    for k, x in enumerate((68.5, 83.0)):
        c.pecas.append(P(f"lm386_{k + 1}", lm386.build, x + lm386.W, 1.0, 0, rz=90, grupo="audio"))
    # sob o pente (que começa em z 19,8): a faixa do OR, em dois trilhos impressos
    px, py, pz = 8.5, 43.4, 2.0
    c.pecas.append(P("placa_or", placa_or.build, px, py, pz, grupo="energia"))
    c.bercos += placa_or.trilhos(px, py, pz, TOL)
    # capacitores de 2200 µF deitados ao longo de Y (rz=90: global = (X − yl, Y + xl)):
    # terminais para a frente, sob o pente; as 3 funções ficam por cima
    for k, x in enumerate((72.0, 88.5)):
        c.pecas.append(P(f"capacitor_{k + 1}", energia.capacitor, x, 47.0, 0, rz=90, grupo="energia"))
    # joystick atrás das teclas, à esquerda; por baixo dele só peças baixas (até 11,5)
    jz = ZT + 2.0 - ky023.CAP_Z0
    c.pecas.append(P("ky023", ky023.build, 13.0, 51.8, jz, grupo="controles"))
    c.pecas.append(P("pcm5102", gy_pcm5102.build, 23.3, 52.3, 0, grupo="audio"))
    c.pecas.append(P("mhcd42", energia.mhcd42, 30.5, 71.5, 0, grupo="energia"))
    c.sem_porta += [("pcm5102", "jack", "jack_plugue"),
                    ("devkit", "usbc_usb", "usbc_usb_plugue"),  # dados e carga entram pela USB-C de painel
                    ("devkit", "usbc_uart", "usbc_uart_plugue")]  # UART fica por dentro (recuperação)
    _funcoes(c, ZT, (57.4, 73.4, 89.4), 59.5)
    # sobre a DEV-KIT: OLED virado (header para a frente, longe das USB-A) e o alto-falante sobre a RJ45
    oz = IZ - oled13.TOTAL_T - 0.2
    c.pecas.append(P("oled", oled13.build, 133.4, IY - 1.7, oz, rz=180, tampa=True, grupo="controles"))
    c.pecas.append(P("alto_falante", speaker_2030.build, IX - 12.1, 70.0, IZ - speaker_2030.H - 0.3, rz=90, tampa=True, grupo="audio"))
    # encoder na coluna da frente à direita (rz=90: global = (X − yl, Y + xl); eixo em (X − 9,5, Y + 15,5))
    ez = IZ - ky040.ENC_BODY_H - ky040.T
    c.pecas.append(P("ky040", ky040.build, IX - 1.7, 25.0, ez, rz=90, tampa=True, grupo="controles"))
    # parede esquerda (rx=90, rz=−90: Z local para −X, X local para −Y, Y local para cima):
    # USB-C única de dados + carga (HW-189 num berço) e a gangorra
    hb, hp = 3.0, 1.0
    ux, uy = 0.3 + painel.HW_UOUT, 70.0  # rz=-90: global = (X + yl, Y − xl)
    c.pecas.append(P("usbc_painel", painel.usbc_hw189, ux, uy, hb - hp, rz=-90, grupo="energia"))
    c.bercos.append((ux - 0.5, uy - painel.HW_W - 0.5, painel.HW_L + 1.0, painel.HW_W + 0.9, hb,
                     (ux - gb_TOL(), uy - painel.HW_W - gb_TOL(), painel.HW_L + 2 * gb_TOL(), painel.HW_W + 2 * gb_TOL(), hp)))
    c.pecas.append(P("chave", painel.rocker, -WALL - painel.R_FLANGE_T, 86.5, 17.0, rz=-90, rx=90, grupo="energia"))
    # parede de trás (rx=90, rz=180: Z local para +Y, Y local para cima): os dois PJ-324
    fundo = IY + (WALL - painel.PJ_PAINEL)  # face de dentro da parede afinada no jack
    for nome, x in (("jack_midi", 64.0), ("jack_audio", 77.0)):
        c.pecas.append(P(nome, painel.pj324, x, fundo, 8.0, rz=180, rx=90, grupo="audio"))
    # fixação da tampa: duas torres atrás + espaçador M2,5 num furo da DEV-KIT (frente direita);
    # o chassi das teclas parafusa na tampa (3 × M2) e fica preso a ela
    c.torres = [(40.0, IY - 3.5), (94.0, IY - 3.5)]
    h_esp = IZ - gb_LIP() - (zb + dk.PCB_T)
    for xl, yl in ((3.5, 3.5),):  # furo da DEV-KIT (coordenadas da placa)
        c.pecas.append(P(f"espacador_{len(c.pecas)}", espacador(h_esp), bx - yl, by + xl, zb + dk.PCB_T, grupo="placa"))
    c.notas.append("Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.")
    c.notas.append("Alto-falante preso sob a tampa, sobre a RJ45 da DEV-KIT, tocando para cima por uma grade.")
    c.notas.append("Teclas Hall: exclusão `curso` = tecla, ímã e calço varridos do repouso ao aftertouch completo.")
    return c


def gb_TOL():
    return TOL


def gb_LIP():
    import gabinete
    return gabinete.LIP_H


def gb_LIP_W():
    import gabinete
    return gabinete.LIP_W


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
