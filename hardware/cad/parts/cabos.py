"""Plugues e cabos: volumes de exclusão para conferir acesso e curva de cabo.

Não são peças a imprimir; viram `keepout` das peças que recebem o plugue.
"""

from .common import Spec, box, cbox, cyl

S = Spec(
    "cabos",
    "Plugues e cabos (envelopes de exclusão)",
    {
        "pololu": "https://www.pololu.com/product/1900 (desenho 'Dimensions (in mm) for single-row 0.1\" crimp connector housings')",
        "projeto": "parâmetro de projeto (escolha nossa, não é medida de peça)",
        "usbif": "https://www.usb.org/sites/default/files/USB%20Type-C_Compliance%20Document_rev_2_0_April_29_2020.pdf (USB-IF, tabela das dimensões do plugue: overmold/insulator width 12.35 max, height 6.5 max; conferido em 2026-12-16)",
        "jst_sh": "https://www.jst-mfg.com/product/pdf/eng/eSH.pdf (housing SHR): não conferido",
    },
)

DUPONT_H = S.d("DUPONT_H", 14.0, "pololu", "altura do housing 14,00 ± 0,25")
DUPONT_PITCH = S.d("DUPONT_PITCH", 2.54, "pololu", "largura por via 2,54")
CABO_CURVA = S.d("CABO_CURVA", 6.0, "projeto", "folga acima do housing para o fio dobrar (jumper 26–28 AWG)")
USBC_PLUG_W = S.d("USBC_PLUG_W", 12.35, "usbif", "largura máx. da sobremoldagem do plugue")
USBC_PLUG_H = S.d("USBC_PLUG_H", 6.5, "usbif", "espessura máx. da sobremoldagem do plugue")
USBC_PLUG_L = S.d("USBC_PLUG_L", 30.0, "projeto", "plugue + alívio de tensão fora da parede (só para checar vizinhos externos)")
SOLDA_FOLGA = S.d("SOLDA_FOLGA", 4.0, "projeto", "fio soldado direto no pino: folga além da ponta")
FIACAO = "solda"  # "solda" (fio soldado nos pinos) ou "dupont" (jumpers crimpados); mude antes de construir as peças
P2_OMBRO_D = S.d("P2_OMBRO_D", 6.0, "projeto", "plugue P2: Ø máx. logo atrás do ombro (plugue fino) para passar pela parede; conferir com o cabo usado", ok=False)
P2_OMBRO_L = S.d("P2_OMBRO_L", 4.0, "projeto", "comprimento dessa parte fina (parede + recuo do jack)")
SH_PLUG_H = S.d("SH_PLUG_H", 6.0, "jst_sh", "housing SHR + fios saindo para cima, envelope", ok=False)


def usbc_plug_keepout(xc: float, y_face: float, zc: float, direction: int = -1):
    """Envelope do plugue USB-C entrando por −Y (direction=−1) ou +Y a partir da face do receptáculo."""
    L = USBC_PLUG_L
    y0 = y_face - L if direction < 0 else y_face
    return box(USBC_PLUG_W, L, USBC_PLUG_H, xc - USBC_PLUG_W / 2, y0, zc - USBC_PLUG_H / 2)


def dupont_keepout(nx: int, ny: int, x0: float, y0: float, z_body_top: float, pitch: float = 2.54, pin_above_body: float = 6.0):
    """Fiação sobre uma barra de pinos vertical (pino 1 em x0, y0).

    Dupont: housings de 14 mm apoiados no plástico + curva do cabo. Solda: ponta do
    pino + `SOLDA_FOLGA`.
    """
    lx, ly = nx * pitch, ny * pitch
    h = DUPONT_H + CABO_CURVA if FIACAO == "dupont" else pin_above_body + SOLDA_FOLGA
    return box(lx, ly, h, x0 - pitch / 2, y0 - pitch / 2, z_body_top)


def dupont_side_keepout(n: int, tip: float, yc: float, zc: float, along: str, out: int):
    """Fiação em pinos horizontais (barra em ângulo reto saindo da borda).

    `tip` = coordenada da ponta dos pinos no eixo de saída; `along` = eixo da fileira
    ('x' ou 'y'); `out` = sentido da saída (+1/−1).
    """
    if FIACAO == "dupont":
        L = DUPONT_H + CABO_CURVA
        xc = tip - out * 6.0  # o housing cobre 6 mm de pino
    else:
        L = SOLDA_FOLGA
        xc = tip
    w = n * DUPONT_PITCH
    if along == "y":
        x0 = xc if out > 0 else xc - L
        return box(L, w, DUPONT_PITCH, x0, yc - w / 2, zc - DUPONT_PITCH / 2)
    y0 = yc if out > 0 else yc - L
    return box(w, L, DUPONT_PITCH, xc - w / 2, y0, zc - DUPONT_PITCH / 2)


def p2_keepout(c, axis, capa_d: float, L: float):
    """Plugue P2 saindo do jack em `c` no sentido `axis`: parte fina (ombro) e depois a capa."""
    x, y, z = c
    ax, ay, az = axis
    n = P2_OMBRO_L
    return cyl(P2_OMBRO_D, n, x, y, z, axis).fuse(cyl(capa_d, L - n, x + ax * n, y + ay * n, z + az * n, axis))
