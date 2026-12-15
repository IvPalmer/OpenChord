"""Energia: célula 18650 + suporte, MH-CD42, LiPo 124065, Adafruit BQ24074 e TPS61023.

Convenções:
- 18650 + suporte: origem no centro da planta do suporte, Z=0 na base, eixo da célula em X.
- LiPo: origem no canto, Z=0 na face de baixo, fios saindo pela face X=L.
- Placas: canto inferior esquerdo, Z=0 na face de baixo da PCB.
"""

from . import cabos
from .common import Part, Spec, box, cyl, fbox, pcb, rbox

S18 = Spec(
    "bat18650",
    "Célula 18650 + suporte 1 slot (SmartKits SK3983)",
    {
        "lg": "https://cdn.shopify.com/s/files/1/0721/2761/1190/files/LG-MJ1.pdf (seção 3.2)",
        "pana": "https://shop.aceongroup.com/cdn/shop/files/panasonic_18650b_data_sheet.pdf",
        "sk3983": "http://www.smartkits.com.br/suporte-para-bateria-18650-1-slot",
        "foto": "fotos da listagem SK3983",
    },
)
CELL_D = S18.d("CELL_D", 18.5, "pana", "Ø máx. com capa 18,50 (LG: 18,65 máx.)")
CELL_L = S18.d("CELL_L", 65.3, "pana", "comprimento máx. com capa 65,30 (LG igual)")
HOLDER_L = S18.d("HOLDER_L", 76.0, "sk3983", "76 × 21 × 20")
HOLDER_W = S18.d("HOLDER_W", 21.0, "sk3983", "idem")
HOLDER_H = S18.d("HOLDER_H", 20.0, "sk3983", "idem")
HOLDER_WALL = S18.d("HOLDER_WALL", 1.2, "foto", "espessura das paredes", ok=False)
HOLDER_HOLE = S18.d("HOLDER_HOLE", 3.0, "foto", "um furo central no fundo, ≈3", ok=False)

SCD = Spec(
    "mhcd42",
    "MH-CD42 (carga + boost 5 V, SmartKits SK6100)",
    {
        "sk6100": "https://www.smartkits.com.br (Módulo carregador MH-CD42, SK6100): 25 × 16 × 4 mm",
        "doneland": "https://done.land/components/power/powersupplies/battery/chargers/charge-discharge/ip5306/mh-cd42/",
        "foto": "fotos da listagem SK6100 (escala pelo comprimento de 25)",
    },
)
CD_L = SCD.d("PCB_L", 25.0, "sk6100", "25 × 16 (três fontes)")
CD_W = SCD.d("PCB_W", 16.0, "sk6100", "idem")
CD_H = SCD.d("TOTAL_H", 4.0, "sk6100", "altura total com componentes")
CD_T = SCD.d("PCB_T", 1.2, "foto", "espessura não publicada", ok=False)
CD_PAD_X = SCD.d("PAD_X", 1.8, "foto", "6 pads na aresta curta, a ≈1,8 da borda", ok=False)
CD_BTN_X = SCD.d("BTN_X", 20.0, "foto", "botão lateral na aresta +Y, centro X≈20, sai ≈1", ok=False)

SLP = Spec(
    "lipo",
    "LiPo 4000 mAh 12×40×65 (Rontek; referência DNK LP124065)",
    {
        "dnk": "https://www.dnkpower.com/products/124065-3-7v-4000mah-lithium-polymer-battery/",
        "rontek": "listagem Rontek: não acessível em 2026-12-15",
    },
)
LP_T = SLP.d("T", 12.0, "dnk", "célula 12 × 40 × 65")
LP_W = SLP.d("W", 40.0, "dnk", "idem")
LP_L = SLP.d("L", 65.0, "dnk", "idem (célula)")
LP_L_PCM = SLP.d("L_COM_PCM", 67.0, "dnk", "12 × 40 × 67 com a placa de proteção")
LP_RONTEK = SLP.d("RONTEK_IGUAL_DNK", 1, "rontek", "dimensões da Rontek não conferidas", ok=False, unit="—")
LP_SWELL = SLP.d("FOLGA_INCHACO", 1.0, "dnk", "folga reservada para inchaço/tolerância (parâmetro de projeto)", ok=False)

SBQ = Spec(
    "bq24074",
    "Adafruit #4755 BQ24074",
    {
        "brd": "https://github.com/adafruit/Adafruit-BQ24074-PCB (Adafruit_BQ24074.brd)",
        "cad": "https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/4755%20USB%20Solar%20Charger (MIT)",
        "fab": "https://cdn-learn.adafruit.com/assets/assets/000/094/728/original/adafruit_products_image.png",
    },
)
BQ_L = SBQ.d("PCB_L", 38.10, "brd", "1,50\" (fab print)")
BQ_W = SBQ.d("PCB_W", 33.02, "brd", "1,30\"")
BQ_T = SBQ.d("PCB_T", 1.57, "cad", "STL")
BQ_R = SBQ.d("PCB_R", 2.54, "brd", "cantos")
BQ_HOLE = SBQ.d("HOLE_D", 2.5, "brd", "MOUNTINGHOLE_2.5")
BQ_USB_Y = SBQ.d("USBC_Y", 10.16, "brd", "USB-C na aresta X=0, centro Y=10,16")
BQ_USB_OUT = SBQ.d("USBC_OUT", 0.98, "cad", "sai 0,98 além da borda")
BQ_USB_H = SBQ.d("USBC_H", 3.21, "cad", "3,21 acima da PCB")
BQ_DC_Y = SBQ.d("DC_Y", 21.717, "brd", "jack DC na aresta X=0")
BQ_DC_H = SBQ.d("DC_H", 11.0, "cad", "11,0 acima da PCB (mais alto)")
BQ_DC_W = SBQ.d("DC_W", 10.5, "cad", "largura do corpo do jack DC", ok=False)
BQ_DC_OUT = SBQ.d("DC_OUT", 3.23, "cad", "sai 3,23 além da borda")
BQ_JST_X0 = SBQ.d("JST_X0", 29.24, "cad", "JST PH BATT/SYSOUT x 29,24–37,84, altura 4,8")

STPS = Spec(
    "tps61023",
    "Adafruit #4654 MiniBoost 5 V TPS61023",
    {
        "brd": "https://github.com/adafruit/Adafruit-TPS61023-PCB",
        "cad": "https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/4654%20MiniBoost%205V (MIT)",
        "page": "https://www.adafruit.com/product/4654 (17,8 × 11,3 × 5,6 mm)",
    },
)
TP_L = STPS.d("PCB_L", 11.43, "brd", "0,45\"")
TP_W = STPS.d("PCB_W", 17.78, "brd", "0,70\"")
TP_T = STPS.d("PCB_T", 1.57, "cad", "STL")
TP_H = STPS.d("TOTAL_H", 5.6, "page", "página 5,6; CAD 5,07 (indutor) — usamos o maior", ok=False)


def bat18650() -> Part:
    p = Part("bat18650", S18)
    hl, hw, hh, w = HOLDER_L, HOLDER_W, HOLDER_H, HOLDER_WALL
    zc = hh - CELL_D / 2  # topo da célula = topo do suporte
    holder = box(hl, hw, hh * 0.72, -hl / 2, -hw / 2, 0)
    holder = holder.cut(cyl(CELL_D + 0.4, hl - 2 * w, -hl / 2 + w, 0, zc, axis=(1, 0, 0)))
    holder = holder.cut(box(hl - 2 * w, hw - 2 * w, hh, -hl / 2 + w, -hw / 2 + w, zc))
    for sx in (-1, 1):
        holder = holder.fuse(box(w, hw, hh, sx * (hl / 2 - w / 2) - w / 2, -hw / 2, 0))
    holder = holder.cut(cyl(HOLDER_HOLE, 3.0, 0, 0, -1.0))
    p.add("suporte", holder, "plastic_black")
    cell = cyl(CELL_D, CELL_L - 1.0, -CELL_L / 2, 0, zc, axis=(1, 0, 0))
    p.add("celula", cell, "battery_blue")
    p.add("polo_pos", cyl(7.9, 1.0, CELL_L / 2 - 1.0, 0, zc, axis=(1, 0, 0)), "battery_silver")
    p.anchor("fio", (hl / 2, 0, zc))
    p.anchor("furo", (0, 0, 0))
    return p


def mhcd42() -> Part:
    p = Part("mhcd42", SCD)
    p.add("pcb", box(CD_L, CD_W, CD_T), "pcb_blue")
    p.add("indutor", box(6.0, 6.0, CD_H - CD_T, 6.5, 5.0, CD_T), "ic")
    p.add("chip", box(3.0, 3.0, 1.0, 14.0, 6.0, CD_T), "ic")
    p.add("botao", box(4.0, 3.5, 2.0, CD_BTN_X - 2.0, CD_W - 2.5, CD_T), "plastic_white")
    for k in range(6):
        p.add("pad", box(1.6, 1.6, 0.05, CD_PAD_X - 0.8, 1.7 + k * 2.54 - 0.8, CD_T), "gold")
    # fios soldados nos pads saindo por −X: folga para dobrar
    p.keepout("fios", box(8.0, CD_W - 2.0, 4.0, -8.0, 1.0, 0))
    p.keepout("botao_acesso", box(4.0, 6.0, 3.0, CD_BTN_X - 2.0, CD_W, CD_T))
    return p


def lipo() -> Part:
    p = Part("lipo", SLP)
    cell = fbox(LP_L, LP_W, LP_T, 3.0, "|X", 0, 0, 0)
    p.add("celula", cell, "battery_silver")
    p.add("pcm", box(LP_L_PCM - LP_L, LP_W - 6.0, 3.0, LP_L, 3.0, LP_T / 2 - 1.5), "plastic_black")
    p.anchor("fios", (LP_L_PCM, LP_W / 2, LP_T / 2))  # cabo JST flexível: não modelado
    p.keepout("inchaco", box(LP_L_PCM, LP_W + 2 * LP_SWELL, LP_T + LP_SWELL, 0, -LP_SWELL, 0))
    return p


def bq24074() -> Part:
    p = Part("bq24074", SBQ)
    holes = [(2.54, 2.54, BQ_HOLE), (2.54, 30.48, BQ_HOLE), (35.56, 30.48, BQ_HOLE), (35.56, 2.54, BQ_HOLE)]
    t = BQ_T
    p.add("pcb", pcb(BQ_L, BQ_W, t, BQ_R, holes), "pcb_black")
    usb = fbox(7.90, 8.94, BQ_USB_H, 1.2, "|X", -BQ_USB_OUT, BQ_USB_Y - 4.47, t)
    p.add("usbc", usb, "metal")
    p.add("dc_jack", box(14.70, BQ_DC_W, BQ_DC_H, -BQ_DC_OUT, BQ_DC_Y - BQ_DC_W / 2, t), "plastic_black")
    for yc in (10.795, 22.225):
        p.add("jst_ph", box(8.6, 7.9, 4.8, BQ_JST_X0, yc - 3.95, t), "plastic_white")
    p.add("chip", box(3.5, 3.5, 0.9, 16.0, 14.0, t), "ic")
    p.anchor("usbc", (-BQ_USB_OUT, BQ_USB_Y, t + BQ_USB_H / 2))
    p.anchor("jst_bat", (BQ_L, 10.795, t + 2.4))
    p.anchor("dc", (-BQ_DC_OUT, BQ_DC_Y, t + BQ_DC_H / 2))
    for i, (x, y, _) in enumerate(holes):
        p.anchor(f"furo_{i}", (x, y, 0))
    p.keepout("jst_plugues", box(12.0, 22.0, 5.0, BQ_L - 0.3, 6.0, t))
    return p


def tps61023() -> Part:
    p = Part("tps61023", STPS)
    t = TP_T
    p.add("pcb", pcb(TP_L, TP_W, t, 0, [(2.54, 15.24, 2.5)]), "pcb_black")
    p.anchor("furo_0", (2.54, 15.24, 0))
    p.add("indutor", box(5.0, 5.0, TP_H - t, 1.18, 6.26, t), "ic")
    for k in range(4):
        p.add("pad", box(1.6, 1.6, 0.05, 1.905 + 2.54 * k - 0.8, 2.54 - 0.8, t), "gold")
    p.keepout("fios", box(TP_L, 8.0, 5.0, 0, -6.0, t))
    return p


# ---------------------------------------------------------------- diodo 1N5822 e capacitor 2200 µF

SDI = Spec(
    "d1n5822",
    "Diodo Schottky 1N5822, DO-201AD (OR de alimentação)",
    {"onsemi": "https://www.onsemi.com/pdf/datasheet/1n5820-d.pdf (caso 267-05, p. 7)"},
)
DI_D = SDI.d("CORPO_D", 5.3, "onsemi", "Ø 4,80–5,30 (máx.)")
DI_L = SDI.d("CORPO_L", 9.5, "onsemi", "7,30–9,50 (máx.)")
DI_FIO = SDI.d("TERMINAL_D", 1.3, "onsemi", "1,20–1,30")
DI_PERNA = SDI.d("PERNA", 4.0, "onsemi", "terminal cortado a 4 de cada lado (no datasheet: ≥ 25,4)", ok=False)


def diodo() -> Part:
    """Deitado ao longo de X, origem na ponta do terminal esquerdo, no chão."""
    p = Part("d1n5822", SDI)
    r = DI_D / 2
    p.add("corpo", cyl(DI_D, DI_L, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((DI_PERNA, r, r)), "plastic_black")
    for x0 in (0.0, DI_PERNA + DI_L):
        p.add("terminal", cyl(DI_FIO, DI_PERNA, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, r, r)), "metal")
    return p


SCE = Spec(
    "cap2200",
    "Capacitor eletrolítico 2200 µF / 35 V radial (hold-up)",
    {
        "rubycon": "https://www.digikey.com/en/products/detail/rubycon/35PX2200MEFC16X25/3134232 (PX, 16 × 25)",
        "panasonic": "https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1209.pdf (FC: 16 × 31,5 ou 18 × 25)",
        "projeto": "parâmetro de projeto",
    },
)
CE_D = SCE.d("D", 16.0, "rubycon", "Ø16 (série comum; a série 105 °C longa vai a 16 × 31,5)", ok=False)
CE_L = SCE.d("L", 26.5, "rubycon", "25 nominal, 26,5 máx. assentado; marca e série a confirmar", ok=False)
CE_P = SCE.d("PASSO", 7.5, "panasonic", "passo dos terminais 7,5 em Ø16 e Ø18")
CE_PERNA = SCE.d("PERNA", 3.0, "projeto", "terminais dobrados a 90° para o capacitor deitar")


def capacitor() -> Part:
    """Deitado ao longo de X: terminais em X=0..PERNA, corpo depois; origem no chão."""
    p = Part("cap2200", SCE)
    r = CE_D / 2
    p.add("corpo", cyl(CE_D, CE_L, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((CE_PERNA, r, r)), "cap_blue")
    for dy in (-CE_P / 2, CE_P / 2):
        p.add("terminal", cyl(0.8, CE_PERNA, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((0, r + dy, r)), "metal")
    p.keepout("fios", box(cabos.SOLDA_FOLGA, CE_D, CE_D, -cabos.SOLDA_FOLGA, 0, 0))
    return p
