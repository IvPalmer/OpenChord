"""Energia: MH-CD42, LiPo 124065, diodo 1N5822 e capacitor de 2200 µF.

Convenções:
- LiPo: origem no canto, Z=0 na face de baixo, fios saindo pela face X=L.
- Placas: canto inferior esquerdo, Z=0 na face de baixo da PCB.
- Diodo 1N5822: só as cotas; ele vai em pé na placa perfurada (`placa_or.py`).
"""

from . import cabos
from .common import Part, Spec, box, cyl, fbox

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


# ---------------------------------------------------------------- diodo 1N5822 e capacitor 2200 µF

SDI = Spec(
    "d1n5822",
    "Diodo Schottky 1N5822, DO-201AD (OR de alimentação)",
    {"onsemi": "https://www.onsemi.com/pdf/datasheet/1n5820-d.pdf (caso 267-05, p. 7)"},
)
DI_D = SDI.d("CORPO_D", 5.3, "onsemi", "Ø 4,80–5,30 (máx.)")
DI_L = SDI.d("CORPO_L", 9.5, "onsemi", "7,30–9,50 (máx.)")
DI_FIO = SDI.d("TERMINAL_D", 1.3, "onsemi", "1,20–1,30")


SCE = Spec(
    "cap2200",
    "Capacitor eletrolítico 2200 µF / 35 V radial (hold-up), caso pior: Panasonic FC EEUFC1V222",
    {
        "panasonic": "https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1209.pdf (série FC-A, 01-Sep-25: EEUFC1V222 = 35 V 2200 µF, Ø16 × 31,5, d 0,80, F 7,5)",
        "projeto": "parâmetro de projeto",
    },
    note="Modelado no tamanho nominal do maior 2200 µF/35 V comum (Ø16 × 31,5). O datasheet dá ØD ±0,5 e L ±2,0 (L ≥ 20): "
    "no limite o corpo tem 16,5 × 33,5. Conferir o capacitor entregue antes de imprimir.",
)
CE_D = SCE.d("D", 16.0, "panasonic", "Ø16,0 (EEUFC1V222); tolerância ±0,5")
CE_L = SCE.d("L", 31.5, "panasonic", "31,5 (EEUFC1V222); tolerância ±2,0")
CE_FIO = SCE.d("TERMINAL_D", 0.8, "panasonic", "d 0,80 em Ø16")
CE_P = SCE.d("PASSO", 7.5, "panasonic", "F 7,5 em Ø16 e Ø18")
CE_PERNA = SCE.d("PERNA", 3.0, "projeto", "terminais retos saindo do topo antes de receber o fio")


def capacitor() -> Part:
    """Deitado ao longo de X: terminais em X=0..PERNA, corpo depois; origem no chão."""
    p = Part("cap2200", SCE)
    r = CE_D / 2
    p.add("corpo", cyl(CE_D, CE_L, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((CE_PERNA, r, r)), "cap_blue")
    for dy in (-CE_P / 2, CE_P / 2):
        p.add("terminal", cyl(CE_FIO, CE_PERNA, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((0, r + dy, r)), "metal")
    p.keepout("fios", box(cabos.SOLDA_FOLGA, CE_D, CE_D, -cabos.SOLDA_FOLGA, 0, 0))
    return p
