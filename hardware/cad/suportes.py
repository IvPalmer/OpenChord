"""Suportes impressos de todas as peças: nada fica solto nem colado.

Três jeitos de prender, todos com M2 e porca presa (`parts/m2.py`):
- placa com furo (KY-023 e multiplexador): parafuso direto no poste do fundo;
- placa sem furo (HW-189, MH-CD42, PCM5102, TDA1308): apoio sob a borda, cercas nas laterais, um ressalto
  fixo de um lado e uma trava impressa aparafusada do outro;
- peça da tampa (funções, OLED e alto-falante): moldura impressa por baixo, aparafusada em torres da tampa.
O encoder fica preso pela porca da bucha, com um encaixe na tampa que não deixa o corpo girar; a LiPo, numa baia
com duas travas em degrau.

Coordenadas da cavidade, como em `montagem.py`. As peças impressas à parte são `Part`s na posição de montagem.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cadquery as cq

from montagem import G, TOL
from parts import energia, ky023, ky040, m2
from parts import teclas as tc
from parts.common import Part, Spec, box, cyl, rbox

S = Spec("suportes", "Suportes impressos (projeto nosso)", {"projeto": "parâmetro de projeto (escolha nossa)"})
ZP = S.d("PLACA_Z", 2.6, "projeto", "face de baixo das placas do fundo: espaço para as soldas")
Z_TRAVA = S.d("TRAVA_Z", 4.2, "projeto", "face de baixo das travas: a de cima de uma placa de 1,6")
TRAVA_T = S.d("TRAVA_T", 2.4, "projeto", "espessura das travas do fundo")
TRAVA_SOBRE = S.d("TRAVA_SOBRE", 1.6, "projeto", "quanto a trava avança sobre a placa")
POSTE = S.d("POSTE", 7.0, "projeto", "lado dos postes das travas")
CERCA = S.d("CERCA", 1.2, "projeto", "espessura das cercas e dos apoios laterais")
TOPO_POSTE = S.d("TOPO_POSTE", 4.0, "projeto", "topo dos postes das travas: 0,2 abaixo da placa, para a trava apertar a placa e não o poste")
MOLDURA_T = S.d("MOLDURA_T", 3.0, "projeto", "espessura da bandeja das funções, da moldura do OLED e da travessa do alto-falante")
TRILHO = S.d("TRILHO", 1.8, "projeto", "apoio sob as bordas compridas dos módulos 12 × 12 (as soldas começam a ≈3 da borda)")
LIPO_FOLGA = S.d("LIPO_FOLGA", 1.0, "projeto", "entre a célula e a trava: espaço para inchar sem apertar")
ENC_ASSENTO = S.d("ENC_ASSENTO", 1.5, "projeto", "assento do corpo do encoder sob a tampa")
ENC_GUIA = S.d("ENC_GUIA", 3.0, "projeto", "altura do encaixe que impede o corpo do encoder de girar")


@dataclass
class Suporte:
    nome: str
    alvo: str  # 'casco' ou 'tampa'
    solidos: list
    de: tuple  # peças que este suporte segura (encostam nele)
    cortes: list = field(default_factory=list)


def cx_item(p, rotulo):
    """Caixa envolvente de um item (a PCB, por exemplo) da peça posicionada `p` (montagem.P)."""
    from parts.common import loc

    q = p.build().moved(loc(p.x, p.y, p.z, rz=p.rz, rx=p.rx, ry=p.ry), p.nome)
    return next(s for lb, s, _ in q.items if lb == rotulo).BoundingBox()


def prisma(pts, eixo, a, b):
    """Extruda o polígono (n, z) ao longo do eixo 'x' ou 'y', de a até b; n é a outra coordenada."""
    if eixo == "x":
        w = cq.Workplane("YZ", origin=(a, 0, 0)).polyline(pts).close().extrude(b - a)
    else:
        w = cq.Workplane("XZ", origin=(0, b, 0)).polyline(pts).close().extrude(b - a)
    return w.val()


def ressalto(b, lado, u0, u1, esp=CERCA + 0.4, ate=None, d=1.7):
    """Parede com um dente a 45° por cima da borda `lado` da placa `b`, de u0 a u1 ao longo dela. O dente sobe para
    dentro: imprime sem suporte e prende pela aresta. `ate`: encosta numa parede da caixa."""
    zt = b.zmax + 0.15
    n, s = {"-x": (b.xmin, 1), "+x": (b.xmax, -1), "-y": (b.ymin, 1), "+y": (b.ymax, -1)}[lado]
    f = n - s * TOL  # face de dentro da parede
    e = ate if ate is not None else f - s * esp
    pts = [(e, 0.0), (f, 0.0), (f, zt), (f + s * d, zt + d), (f + s * d, zt + d + 0.6), (e, zt + d + 0.6)]
    return prisma(pts, "y" if lado[1] == "x" else "x", u0, u1)


def apoio(b, lado, u0, u1, prof):
    """Bloco do chão até a face de baixo da placa, sob a borda `lado`."""
    x0, x1, y0, y1 = {"-x": (b.xmin, b.xmin + prof, u0, u1), "+x": (b.xmax - prof, b.xmax, u0, u1),
                      "-y": (u0, u1, b.ymin, b.ymin + prof), "+y": (u0, u1, b.ymax - prof, b.ymax)}[lado]
    return box(x1 - x0, y1 - y0, b.zmin, x0, y0, 0)


def cerca(b, lado, u0, u1, h=None, esp=CERCA):
    """Cerca por fora da borda `lado`, do chão ao topo da placa (ou até h)."""
    h = b.zmax if h is None else h
    t = TOL
    x0, x1, y0, y1 = {"-x": (b.xmin - t - esp, b.xmin - t, u0, u1), "+x": (b.xmax + t, b.xmax + t + esp, u0, u1),
                      "-y": (u0, u1, b.ymin - t - esp, b.ymin - t), "+y": (u0, u1, b.ymax + t, b.ymax + t + esp)}[lado]
    return box(x1 - x0, y1 - y0, h, x0, y0, 0)


def poste(x, y, h=TOPO_POSTE, l=POSTE):
    return box(l, l, h, x - l / 2, y - l / 2, 0)


def fix(nome, x, y, sentido, zh, L, zn, rasgo, onde, pilha):
    return m2.Fixacao(nome, x, y, sentido, zh, L, zn, rasgo, onde, pilha)


def zn_poste(h):
    return h - m2.APOIO - m2.PORCA_M


def peca(nome, sol, cor="case_top"):
    p = Part(nome, S)
    return p.add("corpo", sol.clean(), cor)


def furo(x, y, z0, z1, d=m2.FURO):
    return cyl(d, z1 - z0, x, y, z0)


def oblongo(x, y, dy, z0, z1, d=m2.FURO):
    """Furo alongado em y (±dy)."""
    return box(d, 2 * dy, z1 - z0, x - d / 2, y - dy, z0).fuse(furo(x, y - dy, z0, z1, d)).fuse(furo(x, y + dy, z0, z1, d))


# ------------------------------------------------------------------ fundo


def joystick(p):
    """Quatro postes do chão até a PCB do KY-023: o dedo empurra o fundo da caixa, não a tampa."""
    b = cx_item(p, "pcb")
    fx, pts = [], []
    dx, dy = ky023.HOLE_DY / 2, ky023.HOLE_DX / 2  # girado 90°
    xc, yc = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, y = xc + sx * dx, yc + sy * dy
        pts.append(cyl(m2.TORRE_D, b.zmin, x, y, 0))
        fx.append(fix(f"joystick_{i + 1}", x, y, -1, b.zmax, 12, zn_poste(b.zmin), (0, -sy), "KY-023 no poste do fundo",
                      f"PCB {ky023.T:g} + topo do poste {m2.APOIO:g}".replace(".", ",")))
    return Suporte("sup_joystick", "casco", pts, ("ky023", "usbc_painel")), fx


def usb_e_carga(hw, mh):
    """HW-189 e MH-CD42: um de frente para o outro, presos pela mesma trava."""
    a, b = cx_item(hw, "pcb"), cx_item(mh, "pcb")
    s1 = [apoio(a, "-y", a.xmin, a.xmax, 1.2), apoio(a, "+y", a.xmin, a.xmax, 1.2),
          cerca(a, "+x", a.ymin, a.ymax, esp=2.0),  # segura o empurrão do plugue
          cerca(a, "+y", a.xmin + 10.5, a.xmax), ressalto(a, "-y", a.xmin + 11.5, a.xmax - 2.0),
          box(a.xmin - 0.1, 3.0, a.zmax, 0, a.ymin, 0), box(a.xmin - 0.1, 3.0, a.zmax, 0, a.ymax - 3.0, 0)]
    s2 = [apoio(b, "-y", b.xmin + 10.0, b.xmax - 5.0, 1.2), apoio(b, "+y", b.xmin, b.xmax - 5.0, 1.2),
          cerca(b, "-y", b.xmin + 10.0, b.xmax - 4.0), ressalto(b, "+y", b.xmin + 4.0, b.xmax - 6.0),
          box(b.xmin - 0.2, b.ylen, b.zmax, 0, b.ymin, 0), cerca(b, "+x", b.ymin, b.ymin + 0.9, h=b.zmin + 0.8),
          cerca(b, "+x", b.ymax - 0.9, b.ymax, h=b.zmin + 0.8)]
    x, y = 18.0, b.ymin - 4.4  # perto do MH-CD42: a porca entra pela direita, por trás do poste do joystick
    s1.append(poste(x, y))
    y0, y1 = a.ymax - TRAVA_SOBRE, b.ymin + TRAVA_SOBRE
    t = rbox(8.0, y1 - y0, TRAVA_T, 1.0, x - 4.0, y0, Z_TRAVA).cut(furo(x, y, 0, 10))
    f = fix("trava_usb_carga", x, y, -1, Z_TRAVA + TRAVA_T, 8, zn_poste(TOPO_POSTE), (1, 0), "trava do USB-C e do MH-CD42", "trava 2,4 + topo do poste 1,2")
    return [Suporte("sup_usb", "casco", s1, ("usbc_painel", "ky023")), Suporte("sup_carga", "casco", s2, ("mhcd42",))], peca("trava_usb_carga", t), [f]


def pcm(p):
    b = cx_item(p, "pcb")
    s = [apoio(b, "-y", b.xmin + 3.5, b.xmin + 22.5, 2.5), apoio(b, "+y", b.xmin + 4.5, b.xmin + 11.0, 2.5),
         apoio(b, "+y", b.xmax - 1.8, b.xmax, 1.4), ressalto(b, "-y", b.xmin + 10.5, b.xmin + 22.0),
         cerca(b, "-x", b.ymin, b.ymin + 1.2, h=b.zmin + 1.0), cerca(b, "-x", b.ymax - 1.0, b.ymax, h=b.zmin + 1.0),
         box(1.4, 1.8, b.zmax + 2.0, b.xmin + 30.3, b.ymin - 2.05, 0),  # ao lado da boca do jack: a placa não corre
         cerca(b, "+y", b.xmin + 1.5, b.xmin + 11.0)]
    l = POSTE - 0.6
    x, y = b.xmin + 7.5, b.ymax + TOL + l / 2
    s.append(poste(x, y, l=l))
    y0 = b.ymax - TRAVA_SOBRE
    t = rbox(8.0, y + l / 2 - y0, TRAVA_T, 1.0, x - 4.0, y0, Z_TRAVA).cut(furo(x, y, 0, 10))
    f = fix("trava_pcm", x, y, -1, Z_TRAVA + TRAVA_T, 8, zn_poste(TOPO_POSTE), (1, 0), "trava do PCM5102", "trava 2,4 + topo do poste 1,2")
    return Suporte("sup_pcm", "casco", s, ("pcm5102",)), peca("trava_pcm", t), [f]


def tda(p, curso=1.5):
    """TDA1308: 20 × 20 na foto do anúncio. O ressalto da frente é fixo; a trava de trás corre ±1,5 e tem um dente que encosta
    na borda, para servir em placas de 18,5 a 21,5. Ela cobre só 1,2 da borda porque os terminais de VCC ficam a 2,6 dela."""
    b = cx_item(p, "pcb")
    c = 2.2
    s = [box(c, c + (b.ymin if yy == b.ymin else 0), b.zmin, xx, 0 if yy == b.ymin else yy - c, 0) for xx in (b.xmin, b.xmax - c) for yy in (b.ymin, b.ymax)]
    s += [ressalto(b, "-y", b.xmin + 5.0, b.xmax - 5.0, ate=0.0, d=1.3)]
    s += [cerca(b, "-x", b.ymin, b.ymin + 3.0), cerca(b, "+x", b.ymin, b.ymin + 3.0)]
    x, y = b.xmin + 3.0, b.ymax + curso + 0.3 + POSTE / 2
    s.append(poste(x, y))
    y0 = b.ymax - 1.2
    t = rbox(8.0, y + POSTE / 2 - y0, TRAVA_T, 1.0, x - 4.0, y0, Z_TRAVA).fuse(box(8.0, 1.2, 1.2, x - 4.0, b.ymax + 0.1, Z_TRAVA - 1.2))
    t = t.cut(oblongo(x, y, curso, 0, 10))
    f = fix("trava_tda", x, y, -1, Z_TRAVA + TRAVA_T, 8, zn_poste(TOPO_POSTE), (1, 0), "trava do TDA1308 (furo alongado)", "trava 2,4 + topo do poste 1,2")
    return Suporte("sup_tda", "casco", s, ("tda1308",)), peca("trava_tda", t), [f]


def mux(p):
    """Multiplexador: dois M2 nos furos da placa (do lado das 8 vias) e uma nervura no meio. Os furos foram medidos na
    foto: o do poste é alongado ±1 no comprimento."""
    b = cx_item(p, "mux_pcb")
    s, cortes, fx = [box(3.0, 24.0, b.zmin, (b.xmin + b.xmax) / 2 - 1.5, (b.ymin + b.ymax) / 2 - 12.0, 0)], [], []
    x = b.xmax - tc.MUX_FURO_X
    for i, y in enumerate((b.ymin + tc.MUX_FURO_Y, b.ymax - tc.MUX_FURO_Y)):
        s.append(box(POSTE, POSTE + 1.0, b.zmin, x - POSTE / 2 - 0.4, y - POSTE / 2 - 0.5, 0))
        zn = b.zmin - 1.0 - m2.PORCA_M
        cortes += [oblongo(x, y, 1.0, -2.5, b.zmin + 0.5), box(m2.BOLSO_S, POSTE + 4.0, m2.PORCA_M + 0.2, x - m2.BOLSO_S / 2, y - POSTE / 2 - 2.0, zn - 0.1)]
        fx.append(fix(f"mux_{i + 1}", x, y, -1, b.zmax, 6, zn, (0, 0), "multiplexador no poste (furo alongado)", "PCB 1,6 + topo do poste 1,0"))
    return Suporte("sup_mux", "casco", s, ("mux",), cortes), fx


def bateria(p, W):
    """Baia da LiPo: cercas em volta, com folga, e uma trava em degrau em cada ponta. Nada aperta a célula."""
    b = cx_item(p, "celula")
    q = p.build()
    xe = b.xmin - (energia.LP_L_PCM - energia.LP_L)  # ponta da placa de proteção
    h, s = 8.0, []
    for x in (b.xmin + 8.0, b.xmax - 20.0):
        s += [box(12.0, 1.6, h, x, b.ymax + 1.0, 0), box(12.0, b.ymin - 1.0, h, x, 0, 0)]
    s += [box(1.2, 4.5, h, xe - 0.5 - 1.2, b.ymin + 22.4, 0)]
    ztop = 9.0
    za = b.zmax + LIPO_FOLGA
    travas, fx = [], []
    for nome, x, y, s_, borda in (("trava_lipo_1", xe - 4.9, 9.0, 1, xe), ("trava_lipo_2", W - 3.25, 30.0, -1, b.xmax)):
        l = 6.5
        s.append(poste(x, y, ztop, l))
        x_in = x - s_ * l / 2  # borda de fora da trava
        rs = borda - s_ * 0.3  # face do degrau virada para a célula
        ri = x + s_ * 2.3      # face virada para a cabeça do parafuso
        fim = (b.xmin if s_ > 0 else b.xmax) + s_ * 4.5
        pts = [(x_in, ztop), (rs, ztop), (rs, za), (fim, za), (fim, za + 1.6), (ri, za + 1.6), (ri, ztop + TRAVA_T), (x_in, ztop + TRAVA_T)]
        t = prisma(pts, "y", y - 4.0, y + 4.0)
        travas.append(peca(nome, t.cut(furo(x, y, ztop - 1, ztop + 10))))
        fx.append(fix(nome, x, y, -1, ztop + TRAVA_T, 12, zn_poste(ztop), (0, 1), "trava da LiPo", "trava 2,4 + topo do poste 1,2"))
    return Suporte("sup_lipo", "casco", s, ("lipo", "lipo_reserva")), travas, fx


# ------------------------------------------------------------------ tampa


def encoder(p, IZ):
    b = cx_item(p, "corpo")
    e, z0 = 2.0, IZ - ENC_ASSENTO
    o = box(b.xlen + 2 * e, b.ylen + 2 * e, IZ - z0 + ENC_GUIA + 0.1, b.xmin - e, b.ymin - e, z0 - ENC_GUIA)
    o = o.cut(box(b.xlen + 2 * TOL, b.ylen + 2 * TOL, ENC_GUIA, b.xmin - TOL, b.ymin - TOL, z0 - ENC_GUIA))
    xc, yc = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2
    o = o.cut(cyl(ky040.BUSH_D + 2 * TOL, 10.0, xc, yc, z0 - 5.0))
    return Suporte("sup_encoder", "tampa", [o], ("ky040", "knob_encoder"))


def funcoes(ps, IZ):
    """Bandeja única sob os três módulos 12 × 12: trilhos sob as bordas compridas, duas travessas e 4 parafusos."""
    bs = [cx_item(p, "pcb") for p in ps]
    z1 = bs[0].zmin
    z0 = z1 - MOLDURA_T
    y0, y1 = bs[0].ymin, bs[0].ymax
    xa, xb = bs[0].xmin - TOL - CERCA, bs[-1].xmax + TOL + CERCA
    # a da frente é estreita: cabe entre o bloco das teclas e as soldas das chaves
    b = box(xb - xa, 2.6, MOLDURA_T, xa, y0 - 1.8, z0).fuse(box(xb - xa, 8.4, MOLDURA_T, xa, y1 - 1.0, z0))
    trilhos = [(xa, bs[0].xmin + TRILHO)] + [(i.xmax - TRILHO, j.xmin + TRILHO) for i, j in zip(bs, bs[1:])] + [(bs[-1].xmax - TRILHO, xb)]
    for u, v in trilhos:
        b = b.fuse(box(v - u, y1 - y0 + 2.0, MOLDURA_T, u, y0 - 1.0, z0))
    vaos = [(xa, bs[0].xmin - TOL)] + [(i.xmax + TOL, j.xmin - TOL) for i, j in zip(bs, bs[1:])] + [(bs[-1].xmax + TOL, xb)]
    for u, v in vaos:  # cercas entre as placas
        b = b.fuse(box(v - u, y1 - y0, 1.4, u, y0, z1))
    fx, tp = [], []
    yt = y1 + TOL + 3.6
    # dois parafusos atrás, entre os módulos, e dois na frente, por fora da fileira
    pts = [((i.xmax + j.xmin) / 2, yt, (0, 1)) for i, j in zip(bs, bs[1:])] + [(xa - 4.0, y0 + 2.0, (0, -1)), (xb + 4.0, y0 + 2.0, (0, -1))]
    for x in (xa - 7.7, xb - 1.0):
        b = b.fuse(rbox(8.7, 7.6, MOLDURA_T, 1.0, x, y0 - 1.8, z0))
    for k, (x, y, d) in enumerate(pts):
        b = b.cut(furo(x, y, z0 - 1, z1 + 1))
        fx.append(fix(f"bandeja_{k + 1}", x, y, 1, z0, 10, z1 + m2.APOIO, d, "bandeja das funções na torre da tampa", "bandeja 3 + base da torre 1,2"))
    for i, j in zip(bs, bs[1:]):  # batentes da tampa sobre os cantos de trás das placas, ao lado do header
        w, x = j.xmin - i.xmax + 2 * 1.2, (i.xmax + j.xmin) / 2
        tp.append(box(w, 2.6, IZ - bs[0].zmax - 0.15 + 0.1, x - w / 2, y1 - 2.4, bs[0].zmax + 0.15))
    for x in (bs[0].xmin - 1.4, bs[-1].xmax - 1.2):
        tp.append(box(2.6, 2.6, IZ - bs[0].zmax - 0.15 + 0.1, x, y1 - 2.4, bs[0].zmax + 0.15))
    nomes = ("funcao_1", "funcao_2", "funcao_3")
    return Suporte("sup_funcoes", "tampa", tp, nomes), peca("bandeja_funcoes", b), fx


def tela(p, IZ):
    """Moldura sob a borda da placa do OLED, aberta no header, com uma aba em cada lado para os dois parafusos."""
    b = cx_item(p, "pcb")
    g = cx_item(p, "vidro")
    z1 = b.zmin - 0.1
    z0 = z1 - MOLDURA_T
    o = box(b.xlen, b.ylen, MOLDURA_T, b.xmin, b.ymin, z0).cut(box(b.xlen - 5.0, b.ylen - 5.0, MOLDURA_T + 2, b.xmin + 2.5, b.ymin + 2.5, z0 - 1))
    xc, yc = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2
    o = o.cut(box(14.0, 6.0, MOLDURA_T + 2, xc - 7.0, b.ymin - 1.0, z0 - 1))
    fx = []
    # parafusos em diagonal: à esquerda depois da torre da bandeja; à direita na frente das USB-A, que ficam embaixo
    xe, xd, ye, yd = b.xmin - TOL - 3.8, b.xmax + TOL + 3.8, yc + 5.5, b.ymin - 5.5
    abas = [rbox(9.5, 8.0, MOLDURA_T, 1.5, xe - 3.7, ye - 4.0, z0),
            rbox(10.7, 9.0, MOLDURA_T, 1.0, b.xmax - 3.0, yd - 3.7, z0).fuse(box(3.0 + 3.5, 8.0, MOLDURA_T, b.xmax - 3.0, yd + 2.0, z0))]
    for i, (x, y, a) in enumerate(((xe, ye, abas[0]), (xd, yd, abas[1]))):
        o = o.fuse(a).cut(furo(x, y, z0 - 1, z1 + 1))
        fx.append(fix(f"moldura_{i + 1}", x, y, 1, z0, 6, z1 + m2.APOIO, (0, 1 if i == 0 else -1), "moldura do OLED na torre da tampa", "moldura 3 + base da torre 1,2"))
    tp, e = [], 1.2
    zf = b.zmax + 0.15
    for sx in (0, 1):  # batentes da tampa nos quatro cantos, fora do vidro, e cantoneiras por fora da placa
        for sy in (0, 1):
            prof = (g.ymin - b.ymin if sy == 0 else b.ymax - g.ymax) - 0.4
            x = b.xmin if sx == 0 else b.xmax - 4.0
            y = b.ymin if sy == 0 else b.ymax - prof
            tp.append(box(4.0, prof, IZ - zf + 0.1, x, y, zf))
            xx = b.xmin - TOL - e if sx == 0 else b.xmax + TOL
            yy = b.ymin - TOL - e if sy == 0 else b.ymax + TOL
            tp.append(box(e, 6.0 + TOL + e, IZ - b.zmin + 0.1, xx, b.ymin - TOL - e if sy == 0 else b.ymax - 6.0, b.zmin))
            tp.append(box(5.0 + TOL + e, e, IZ - b.zmin + 0.1, b.xmin - TOL - e if sx == 0 else b.xmax - 5.0, yy, b.zmin))
    return Suporte("sup_oled", "tampa", tp, ("oled",)), peca("moldura_oled", o), fx


def som(p, IZ):
    """Alto-falante: cantoneiras na tampa e uma travessa por trás, com dois parafusos."""
    b = cx_item(p, "corpo")
    e, tp, zf = 1.2, [], b.zmin + 1.0
    for sx in (0, 1):
        for sy in (0, 1):
            xx = b.xmin - TOL - e if sx == 0 else b.xmax + TOL
            yy = b.ymin - TOL - e if sy == 0 else b.ymax + TOL
            tp.append(box(e, 7.0, IZ - zf + 0.1, xx, yy if sy == 0 else yy - 7.0 + e, zf))
            tp.append(box(5.0, e, IZ - zf + 0.1, xx if sx == 0 else xx - 5.0 + e, yy, zf))
    z1 = b.zmin - 0.1
    z0 = z1 - MOLDURA_T
    y = b.ymax - 5.0
    xs = (b.xmin - TOL - 0.3 - m2.TORRE_D / 2, b.xmax + TOL + 0.3 + m2.TORRE_D / 2)
    t = rbox(xs[1] - xs[0] + 7.4, 8.0, MOLDURA_T, 2.0, xs[0] - 3.7, y - 4.0, z0)
    fx = []
    for i, x in enumerate(xs):
        t = t.cut(furo(x, y, z0 - 1, z1 + 1))
        fx.append(fix(f"travessa_{i + 1}", x, y, 1, z0, 8, z1 + m2.APOIO, (0, 1), "travessa do alto-falante na torre da tampa", "travessa 3 + base da torre 1,2"))
    return Suporte("sup_som", "tampa", tp, ("alto_falante",)), peca("travessa_som", t), fx
