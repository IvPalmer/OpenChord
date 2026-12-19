"""Montagem paramétrica: posições das peças, gabinete e checagem de folgas.

Uma configuração (`CONFIGS`): `base`, o arranjo v2l escolhido pelo operador em 2026-12-16: a
lista de peças definitiva (DEV-KIT, LiPo + MH-CD42 sem OR, PCM5102 + TDA1308, KY-040, KY-023,
OLED, USB-C HW-189, dois PJ-324, chave gangorra, 3 módulos 12×12 com tecla impressa nas funções)
com os 7 acordes em chaves MX Redragon Tiger A118L-PC num bloco (`parts/teclas.py`), folga
mínima de 1,5 entre corpos (alvo 2,0) e fixação só com M2 do kit (`fixacao.py`).

Coordenadas da montagem: X para a direita, Y para trás (o usuário fica em Y=0),
Z para cima; origem no canto interno frente-esquerda-chão da cavidade. O gabinete
(`gabinete.py`) cresce em volta da cavidade.

Cada peça é posicionada por `P(nome, construtor, x, y, z, rz)` em coordenadas da
cavidade. Peças presas na tampa usam a cota `ZT` (face de cima da tampa).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from parts import energia, gy_pcm5102, knob_encoder, ky023, ky040, m2, oled13, painel, speaker_2030, tact12_module, tda1308, tecla_impressa
from parts import teclas as tc
from parts import waveshare_p4_devkit as dk
from parts.common import Part, Spec, box, loc
from parts.painel import P_T

G = Spec(
    "gabinete",
    "Gabinete e montagem (parâmetros de projeto)",
    {
        "projeto": "parâmetro de projeto (escolha nossa)",
        "a1": "Bambu Lab A1: volume 256 × 256 × 256 mm (~/Dev/lab/3d-printing/workspace/AGENTS.md)",
        "fio": "fio 26 AWG de silicone: Ø externo típico 1,4 (valor de catálogo, sem listagem escolhida)",
        "empacotamento": "estimativa nossa da fração de um canal que um feixe solto ocupa",
    },
)
WALL = G.d("PAREDE", 2.0, "projeto", "espessura de parede lateral")
FLOOR = G.d("FUNDO", 2.0, "projeto", "espessura do fundo")
LID = G.d("TAMPA", 2.0, "projeto", "espessura da tampa (placa de cima)")
GAP = G.d("FOLGA", 0.5, "projeto", "da DEV-KIT (portas) à parede da direita; as portas passam pelas aberturas")
TOL = G.d("TOLERANCIA", 0.25, "projeto", "folga de encaixe em recortes impressos (por lado)")
R_OUT = G.d("RAIO_EXT", 5.0, "projeto", "raio dos cantos verticais externos")
STANDOFF = G.d("STANDOFF_DEVKIT", 3.0, "projeto", "altura dos pilares sob a DEV-KIT (rabichos da RJ45 descem 2,35: sobra 0,65)")
ZT_BASE = G.d("TOPO_TAMPA", 30.4, "projeto", "face de cima da tampa a 30,4 do chão interno (caixa de 32,4): placa perfurada a 18,2 + chave MX + capa")
FOLGA_MIN = G.d("FOLGA_MIN", 1.5, "projeto", "folga mínima entre corpos (alvo 2,0); a checagem falha abaixo disso")
FOLGA_ALVO = G.d("FOLGA_ALVO", 2.0, "projeto", "folga usada para posicionar as peças")
TORRE_C = G.d("TORRE_CENTRO", 4.5, "projeto", "centro das torres dos cantos a 4,5 das paredes de dentro")
VAO_FUNCOES = G.d("VAO_FUNCOES", 2.0, "projeto", "entre os módulos das funções e o OLED")
FIOS_FUNCOES = G.d("FIOS_FUNCOES", 4.0, "projeto", "fiação atrás dos módulos das funções, até a parede de trás")
CERCA_MH = G.d("CERCA_MHCD42", 2.0, "projeto", "ressalto que segura o MH-CD42 por trás, antes da gangorra")
PCM_Y = G.d("TDA_PCM", 10.0, "projeto", "entre o TDA1308 e o PCM5102: o poste da trava do TDA1308, que corre ±2, e o ressalto do PCM5102")
ENCODER_Y = G.d("ENCODER_EIXO_Y", 58.05, "projeto", "eixo do encoder em y, no x do stick: o da base de 2026-12-16, atrás do joystick")
FIO_D = G.d("FIO_D", 1.4, "fio", "diâmetro externo do fio 26 AWG de silicone", ok=False)
OCUPACAO = G.d("OCUPACAO", 0.5, "empacotamento", "fração da seção do canal ocupada pelos fios", ok=False, unit="—")
FIOS_TAMPA = G.d("FIOS_TAMPA", 16, "projeto", "OLED 4 + funções 5 + encoder 5 + alto-falante 2, da tampa ao header", unit="fios")
FIOS_BLOCO = G.d("FIOS_BLOCO", 12, "projeto", "da placa perfurada para baixo: 7 teclas e o clique do joystick (C0–C6, C15), 3V3, GND "
                 "e os 2 eixos do joystick, que seguem do multiplexador ao header", unit="fios")
FIOS_JOYSTICK = G.d("FIOS_JOYSTICK", 5, "projeto", "VRx, VRy, SW, 3V3 e GND do KY-023 até a placa perfurada, ao lado", unit="fios")
FIOS_MUX = G.d("FIOS_MUX", 9, "projeto", "S0–S3, SIG, 3V3, GND e os 2 eixos do joystick, do multiplexador ao header", unit="fios")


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
    recortes: list = field(default_factory=list)  # gabinete.Recorte que não vêm das âncoras (poço, portas)
    torres: list[tuple[float, float]] = field(default_factory=list)  # torres dos cantos até a tampa (parafusos)
    suspensas: dict[int, float] = field(default_factory=dict)  # índice da torre → z da face de baixo (torre suspensa)
    ignorar: list[tuple[str, str]] = field(default_factory=list)
    # portas que ficam por dentro (sem recorte): (peça, âncora, exclusão do plugue a descartar)
    sem_porta: list[tuple[str, str, str]] = field(default_factory=list)
    # berços impressos no fundo: (x0, y0, lx, ly, altura, (bolso x0, y0, lx, ly, profundidade) ou None)
    bercos: list[tuple] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)
    suportes: list = field(default_factory=list)  # suportes.Suporte: o que o casco e a tampa ganham para prender as peças
    corte_y: float | None = None  # Y do corte de corte.png (None = meio da cavidade)
    fixacoes: list = field(default_factory=list)  # parafusos M2 (fixacao.lista)
    bloco_zt: float = 0.0  # bloco das teclas: topo da tampa, origem e arranjo
    bloco_xy: tuple[float, float] = (0.0, 0.0)
    bloco_lay: object = None
    fios: dict = field(default_factory=dict)  # canais de fios (caixas x0, x1, y0, y1, z0, z1), para o relatório
    rj_gx: float = 0.0  # RJ45 ao lado da carcaça da tecla 6 (para o relatório)


CORES_FUNCOES = ("fn_hold", "fn_som", "fn_modo")  # HOLD, SOM e MODO, da esquerda para a direita


def knob_medidas(zt: float) -> dict:
    """Knob do encoder: a altura vem do eixo inteiro do KY-040, sem corte, com o corpo no assento da tampa."""
    from suportes import ENC_ASSENTO

    return knob_encoder.medidas(zt, LID, ENC_ASSENTO)


JOY_Z = G.d("JOYSTICK_PCB_Z", 12.4, "projeto", "face de baixo da PCB do joystick: topo da capa 14 acima da tampa, corpo 2,4 abaixo dela")
JOY_X = G.d("JOYSTICK_EIXO_X", 18.0, "projeto", "eixo do stick a 18 da parede: o furo da tampa (a capa passa pela altura dela) fica dentro da cavidade")
FUNCOES_X = G.d("FUNCOES_X", 40.0, "projeto", "início da fileira das funções: deixa a torre da travessa do alto-falante à esquerda")
VAO_OLED = G.d("VAO_OLED", 8.8, "projeto", "entre a função MODO e o OLED: a torre da moldura do OLED")


def _tact(cor="plastic_beige"):
    return lambda: tact12_module.build("impressa", LID, cor)


def caixa(p: P):
    """Caixa envolvente da peça na posição atual."""
    return p.build().moved(loc(p.x, p.y, p.z, rz=p.rz, rx=p.rx, ry=p.ry), p.nome).bbox()


def encostar(p: P, x=None, y=None, xmax=None, ymax=None) -> P:
    """Move a peça para a caixa envolvente começar em (x, y) ou terminar em (xmax, ymax)."""
    b = caixa(p)
    if x is not None:
        p.x += x - b.xmin
    if xmax is not None:
        p.x += xmax - b.xmax
    if y is not None:
        p.y += y - b.ymin
    if ymax is not None:
        p.y += ymax - b.ymax
    return p


def base() -> Config:
    """v2l: o arranjo escolhido em 2026-12-16.

    Tampa: coluna da esquerda com o joystick na frente (polegar esquerdo), o encoder atrás dele no
    mesmo eixo e o alto-falante atrás do encoder; à direita, o bloco das 7 teclas MX (1-3-5-7 na
    frente, 2-4-6 atrás) e, atrás dele, uma fileira com as 3 funções (HOLD, SOM e MODO) e o OLED.
    Fundo: DEV-KIT atrás à direita, deitada, com USB-A e RJ45 nas aberturas da parede da direita (a
    RJ45 à direita da tecla 6, não embaixo dela); LiPo na frente à direita, sob as teclas; à
    esquerda, a HW-189 num berço na parede, o MH-CD42 e a gangorra; no meio, TDA1308, PCM5102 e o
    multiplexador; os dois PJ-324 na parede de trás. Tudo a 2,0 do vizinho, salvo o que o relatório lista.
    """
    import fixacao
    import gabinete as gb
    import suportes as sp

    ZT = ZT_BASE
    IZ = ZT - LID
    F = FOLGA_ALVO
    lay = tc.layout(folga=F)
    g = tc.geo(ZT)
    c = Config("base", "Base: v2l (7 teclas MX Redragon, folga de 1,5 a 2,0, fixação M2)", (0.0, 0.0, IZ))
    rt, r = gb.BOSS_D / 2, m2.TORRE_D / 2
    pc = {}

    def add(nome, build, x=0.0, y=0.0, z=0.0, **kw):
        pc[nome] = P(nome, build, x, y, z, **kw)
        c.pecas.append(pc[nome])
        return pc[nome]

    # joystick na frente à esquerda (rz=90: global = (X − yl, Y + xl); stick em (X − 13, Y + 18,5) = (18, 31))
    add("ky023", ky023.build, JOY_X + 13.0, 12.5, JOY_Z, rz=90, grupo="controles")
    # bloco: a placa perfurada a 2,0 do joystick; as torres da frente do bloco a 2,0 da parede
    x0 = caixa(pc["ky023"]).xmax + F - lay.placa_x[0]
    y0 = 2 * (F + r)
    # DEV-KIT (rz=0, portas na parede da direita): a RJ45 à direita da carcaça de baixo da tecla 6, 2,0 na diagonal
    # (ela fica 0,35 abaixo da placa perfurada); as USB-A atrás da placa das chaves, 2,0 na diagonal
    zpcb = STANDOFF + dk.PCB_T
    dz = g.zp - (zpcb + dk.RJ45_TOP)
    gx = math.sqrt(max(F ** 2 - dz ** 2, 0.0))
    X = x0 + lay.teclas[6].sx + tc.MX_CORPO / 2 + gx - dk.RJ45_X0
    dzq = (g.P - tc.MX_PLACA_T) - (zpcb + dk.USBA_TOP)
    yq = y0 + lay.ymax + tc.QUADRO_BORDA  # aresta de trás da placa das chaves
    Y = yq + math.sqrt(max(F ** 2 - dzq ** 2, 0.0)) - (dk.USBA_Y1 - dk.USBA_W / 2)
    W = round(X + dk.LEN_OVER_PORTS + GAP, 2)
    # fileira da tampa: 3 funções e OLED, capas no eixo da área visível do OLED; o OLED 2,0 atrás da placa das
    # chaves e as funções 2,0 atrás das torres de trás do bloco
    for i, cor in enumerate(CORES_FUNCOES):
        zaba = tact12_module.build("impressa", LID).anchors["aba_topo"][2]
        add(f"funcao_{i + 1}", _tact(cor), 0.0, 0.0, ZT - LID - tecla_impressa.FOLGA_TAMPA - zaba, rz=-90, tampa=True, grupo="controles")
    add("oled", oled13.build, 0.0, 0.0, IZ - oled13.TOTAL_T - 0.2, rz=180, tampa=True, grupo="controles")
    fb, ob = caixa(pc["funcao_1"]), caixa(pc["oled"])
    ff = pc["funcao_1"].build().moved(loc(0, 0, 0, rz=-90), "f")
    oo = oled13.build().moved(loc(0, 0, 0, rz=180), "o")
    dyf = (oo.anchors["va_centro"][1] - oo.bbox().ymin) - (ff.anchors["topo_capa"][1] - ff.bbox().ymin)
    yo = max(yq + F, y0 + lay.ymax + F + m2.TORRE_D + F - dyf)
    # fundo: a DEV-KIT a 2,0 da parede de trás, ou a fiação atrás das funções
    D = round(max(Y + dk.PCB_W + F, yo + dyf + (fb.ymax - fb.ymin) + FIOS_FUNCOES), 2)
    c.inner = (W, D, IZ)
    # 4 torres nos cantos; a de trás à direita fica sobre a USB-A e o canto da DEV-KIT: suspensa, 2,0 acima das USB-A
    t = TORRE_C
    c.torres = [(t, t), (W - t, t), (t, D - t), (W - t, D - t)]
    c.suspensas = {3: round(zpcb + dk.USBA_TOP + F, 2)}
    dkp = add("devkit", None, X, Y, STANDOFF, grupo="placa")
    c.sem_porta += [("devkit", "usbc_usb", "usbc_usb_plugue"),  # dados e carga entram pela USB-C de painel
                    ("devkit", "usbc_uart", "usbc_uart_plugue"),  # UART fica por dentro (recuperação)
                    ("devkit", "pwr5v", "pwr5v_plugue"),  # 5 V entra pelo pino de 5 V do header, não pelo SH1.0
                    ("devkit", "microsd", "microsd_acesso"),  # cartão por dentro: troca com a tampa aberta
                    ("pcm5102", "jack", "jack_plugue")]
    # bloco das teclas (presas na tampa); recorte da placa perfurada sobre a RJ45 e as USB-A a 2,0
    rj = (X + dk.RJ45_X0 - F - x0, Y + dk.RJ45_Y - dk.RJ45_W / 2 - F - y0)
    for gr in tc.GRAUS:
        add(f"tecla_{gr}", (lambda gr=gr: tc.tecla(gr, ZT, lay)), x0, y0, tampa=True, grupo="controles")
    add("quadro_teclas", lambda: tc.quadro(ZT, lay), x0, y0, tampa=True, grupo="controles")
    add("chaves_teclas", lambda: tc.chaves(ZT, lay), x0, y0, tampa=True, grupo="controles")
    add("placa_teclas", lambda: tc.placa(ZT, rj, lay), x0, y0, tampa=True, grupo="controles")
    c.ignorar += [("placa_teclas", "chaves_teclas")]  # terminais atravessam a placa
    c.recortes.append(gb.Recorte("tampa", tc.poco(lay, IZ - gb.LIP_H - 1, LID + gb.LIP_H + 2).moved(loc(x0, y0, 0)), "poco_teclas"))
    c.bloco_zt, c.bloco_xy, c.bloco_lay, c.rj_gx = ZT, (x0, y0), lay, gx
    c.corte_y = y0 + lay.teclas[1].sy  # corte.png pelas hastes da fileira da frente
    # coluna da esquerda, no fundo: HW-189 num berço na parede (a placa a 2,0 da torre do canto), MH-CD42 atrás
    # dela, a gangorra depois dos fios do MH-CD42
    ux, uy = 0.3 + painel.HW_UOUT, 20.5 + painel.HW_W  # entre os dois pares de postes do joystick
    add("usbc_painel", painel.usbc_hw189, ux, uy, sp.ZP, rz=-90, grupo="energia")
    encostar(add("mhcd42", energia.mhcd42, 0.0, 0.0, sp.Z_TRAVA - energia.CD_T, rz=180, grupo="energia"), x=1.2, y=52.5)
    encostar(add("chave", painel.rocker, -(WALL + painel.R_FLANGE_T), 0.0, 10.5, rz=-90, rx=90, grupo="energia"),
             y=caixa(pc["mhcd42"]).ymax + CERCA_MH + F)
    # jacks na parede de trás (parede afinada em volta de cada um), da torre do canto para a direita
    xj = t + rt + F
    for nome in ("jack_audio", "jack_midi"):
        encostar(add(nome, painel.pj324, 0.0, D + (WALL - painel.PJ_PAINEL), 8.0, rz=180, rx=90, grupo="audio"), x=xj)
        xj = caixa(pc[nome]).xmax + F
    # sob o bloco: TDA1308 e PCM5102 à direita do berço; LiPo à esquerda da torre da frente à direita (a célula a
    # 2,5 da parede, a reserva de inchaço a 1,5); multiplexador 2,0 à esquerda do pilar da DEV-KIT
    xh = caixa(pc["ky023"]).xmax + F  # à direita dos postes do joystick
    encostar(add("tda1308", tda1308.build, 0.0, 0.0, sp.ZP, rz=180, grupo="audio"), x=xh, y=F)
    encostar(add("pcm5102", gy_pcm5102.build, 0.0, 0.0, sp.ZP, grupo="audio"), x=xh - 1.1, y=caixa(pc["tda1308"]).ymax + PCM_Y - gy_pcm5102.JACK_OUT)
    encostar(add("lipo", energia.lipo, rz=180, grupo="energia"), xmax=W - t - rt - F, y=2.5)
    encostar(add("mux", tc.mux, 0.0, 0.0, sp.ZP, grupo="controles"), xmax=X + dk.HOLE_INSET - r - F, y=caixa(pc["pcm5102"]).ymax + 8.0)
    # tampa, coluna da esquerda: encoder no x do stick (fios soldados por baixo da PCB), alto-falante 2,0 atrás dele
    kn = knob_medidas(ZT)
    add("ky040", ky040.build_fios_baixo, JOY_X - ky040.ENC_CX, ENCODER_Y - ky040.W / 2,
        IZ - sp.ENC_ASSENTO - ky040.ENC_BODY_H - ky040.T, tampa=True, grupo="controles")
    add("knob_encoder", lambda: knob_encoder.build(kn["altura"], kn["rebaixo"]), JOY_X, ENCODER_Y, kn["z0"],
        tampa=True, grupo="controles")
    encostar(add("alto_falante", speaker_2030.build, 0.0, 0.0, IZ - speaker_2030.H - 0.3, rz=90, tampa=True, grupo="audio"),
             x=8.4, y=caixa(pc["ky040"]).ymax + F + 1.0)
    # a fileira: o OLED passa por cima das USB-A (4,9 de vão); só os pinos do header, no meio dele, descem
    x = FUNCOES_X
    for nome in ("funcao_1", "funcao_2", "funcao_3", "oled"):
        encostar(pc[nome], x=x, y=yo + (0.0 if nome == "oled" else dyf))
        x = caixa(pc[nome]).xmax + (VAO_OLED if nome == "funcao_3" else VAO_FUNCOES)
    # aberturas das portas na parede da direita
    for nome, yl, w, h in (("rj45", dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), ("usb_a_0", dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                           ("usb_a_1", dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)):
        c.recortes.append(gb.porta_parede(c, "+x", (W, Y + yl, zpcb + h / 2), w + 2 * TOL, h + 2 * TOL, f"porta_{nome}"))
    # canais de fios (exclusões na DEV-KIT): a descida da placa perfurada ao multiplexador, atrás dela, e a
    # faixa dos fios da tampa até o header, sob a fileira das funções
    mb, ky = caixa(pc["mux"]), caixa(pc["ky040"])
    yb = y0 + lay.placa_y[1]  # aresta de trás da placa perfurada
    jz = max(caixa(pc[n]).zmax for n in ("jack_audio", "jack_midi"))
    fz = min(caixa(pc[f"funcao_{i}"]).zmin for i in (1, 2, 3))
    # e os 5 fios do joystick (pinos para a frente) até a placa perfurada, junto da parede da frente: acima do TDA1308
    # e abaixo das pontas dos terminais da placa
    j = pc["ky023"]
    hb = j.build().moved(loc(j.x, j.y, j.z, rz=j.rz), "j").keepouts["hdr_dupont"].BoundingBox()
    c.fios = {"descida": (mb.xmin, mb.xmax, yb - 1.0, yb + 3.0, mb.zmax + 4.0, g.zp - P_T - tc.PONTA - 0.1),
              "faixa": (ky.xmax, X + dk.HDR_X0, max(yb + 5.0, y0 + lay.ymax + F + m2.TORRE_D), D - 0.5, jz + F, fz - sp.MOLDURA_T - m2.CABECA_K - 0.2),
              "joystick": (hb.xmax, x0 + lay.placa_x[0] + 6.0, max(hb.ymin, 0.5), y0 + lay.placa_y[0],
                           caixa(pc["tda1308"]).zmax + F, g.zp - P_T - tc.PONTA - 0.1)}

    def devkit():
        p = dk.build()

        def caixa_local(x0_, x1_, y0_, y1_, z0_, z1_):  # caixa global → coordenadas da DEV-KIT (rz=0)
            return box(x1_ - x0_, y1_ - y0_, z1_ - z0_, x0_ - X, y0_ - Y, z0_ - STANDOFF)

        p.keepout("fios_bloco_descida", caixa_local(*c.fios["descida"]))
        p.keepout("fios_tampa_faixa", caixa_local(*c.fios["faixa"]))
        p.keepout("fios_joystick", caixa_local(*c.fios["joystick"]))
        for k, (yc, w, h) in {"rj45": (dk.RJ45_Y, dk.RJ45_W, dk.RJ45_TOP), "usb_a_0": (dk.USBA_Y1, dk.USBA_W, dk.USBA_TOP),
                              "usb_a_1": (dk.USBA_Y1 + dk.USBA_PITCH, dk.USBA_W, dk.USBA_TOP)}.items():
            p.keepout(f"{k}_plugue", box(30.0, w - 2.0, h - 2.0, dk.LEN_OVER_PORTS + GAP + WALL + 0.5, yc - w / 2 + 1.0, dk.PCB_T + 1.0))
        return p

    dkp.build = devkit
    # suportes impressos (suportes.py): o que segura cada módulo, no casco e na tampa
    su, fx = sp.joystick(pc["ky023"])
    c.suportes.append(su)
    travas = []
    su, tv, f = sp.usb_e_carga(pc["usbc_painel"], pc["mhcd42"])
    c.suportes += su
    travas.append((tv, False)); fx += f
    for fn, nome in ((sp.pcm, "pcm5102"), (sp.tda, "tda1308")):
        su, tv, f = fn(pc[nome])
        c.suportes.append(su); travas.append((tv, False)); fx += f
    su, f = sp.mux(pc["mux"])
    c.suportes.append(su); fx += f
    su, tv, f = sp.bateria(pc["lipo"], W)
    c.suportes.append(su); travas += [(t_, False) for t_ in tv]; fx += f
    c.suportes.append(sp.encoder(pc["ky040"], IZ))
    for su, tv, f in (sp.funcoes([pc[f"funcao_{i}"] for i in (1, 2, 3)], IZ), sp.tela(pc["oled"], IZ), sp.som(pc["alto_falante"], IZ)):
        c.suportes.append(su); travas.append((tv, True)); fx += f
    for tv, na_tampa in travas:
        add(tv.name, (lambda tv=tv: tv), tampa=na_tampa, grupo="suportes")
    c.fixacoes = fixacao.lista(c) + fx
    add("porcas_tampa", lambda: m2.porcas(c.fixacoes, True), tampa=True, grupo="controles")
    add("porcas_fundo", lambda: m2.porcas(c.fixacoes, False), grupo="placa")
    c.notas += [
        "Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.",
        "Teclas MX em bloco: capas com 0,6 entre vizinhas num poço só da tampa, cada uma só na haste da chave; a placa das "
        "chaves (PETG preto) segura as chaves, que soldam na placa perfurada 5,0 abaixo; 4 M2 × 10 de baixo até porcas "
        "nas torres da tampa.",
        "Resistores de 1/4 W deitados sobre a placa perfurada (9 × 10 kΩ entre as fileiras; 2× 100 kΩ, 10 Ω e 5,1 kΩ na "
        "borda da frente); o 33 Ω 3 W por baixo, sobre o multiplexador.",
        "Encoder atrás do joystick e alto-falante atrás do encoder, na coluna da esquerda; 3 funções e OLED numa fileira "
        "atrás do bloco.",
        "DEV-KIT deitada, portas nas aberturas da parede da direita; a RJ45 fica à direita da tecla 6, não embaixo dela.",
        "Tampa presa por 4 M2 nos cantos; a torre do canto de trás à direita é suspensa (as USB-A passam embaixo).",
    ]
    return c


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
