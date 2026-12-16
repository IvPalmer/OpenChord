"""Waveshare ESP32-P4-Module-DEV-KIT (SKU 30560).

Fontes: desenho mecânico oficial e STEP da Waveshare (ZIP de 2025-04-27). O STEP
não tem licença de redistribuição declarada: fica em `build/` (fora do git) e este
modelo é nosso, refeito com as caixas envolventes medidas no STEP por
`hardware/cad/tools/medir_step.py`.

Convenção local: origem no canto inferior esquerdo da PCB vista de cima, com a
borda das USB-C em Y=0, a barra de 40 pinos em cima (Y≈52,5) e USB-A/RJ45 na borda
X=85. Z=0 na face de baixo da PCB (no STEP a face de cima está em Z=0; aqui somamos
a espessura).
"""

from .cabos import SH_PLUG_H, dupont_keepout, usbc_plug_keepout
from .common import Part, Spec, box, cbox, fbox, pcb, pin_header

DRAW = "https://files.waveshare.com/wiki/ESP32-P4-Module-DEV-KIT/ESP32-P4-Module-DEV-KIT-20250427.zip"
S = Spec(
    "devkit",
    "Waveshare ESP32-P4-Module-DEV-KIT",
    {
        "desenho": DRAW + " (PDF do desenho mecânico, dentro do ZIP)",
        "step": DRAW + " (STEP do ZIP; caixas medidas com hardware/cad/tools/medir_step.py)",
        "wiki": "https://docs.waveshare.com/ESP32-P4-Module-DEV-KIT",
    },
    note="STEP sem licença de redistribuição declarada: baixar para build/ e não versionar.",
)

PCB_L = S.d("PCB_L", 85.0, "desenho", "cota 85")
PCB_W = S.d("PCB_W", 56.0, "desenho", "cota 56")
PCB_T = S.d("PCB_T", 1.55, "step", "espessura do sólido BOARD (1,553); o desenho cota 1,6")
PCB_R = S.d("PCB_R", 3.0, "desenho", "R3")
HOLE_D = S.d("HOLE_D", 3.0, "desenho", "4×Ø3")
HOLE_INSET = S.d("HOLE_INSET", 3.5, "desenho", "cota 3,5")
HOLE_DX = S.d("HOLE_DX", 58.0, "desenho", "cota 58")
HOLE_DY = S.d("HOLE_DY", 49.0, "desenho", "cota 49")
LEN_OVER_PORTS = S.d("LEN_OVER_PORTS", 88.0, "desenho", "cota 88 (USB-A/RJ45 saem 3 mm da borda)")
USBA_Y1 = S.d("USBA_Y1", 29.1, "desenho", "centro da USB-A de baixo, cota 29,1 da borda Y=0")
USBA_PITCH = S.d("USBA_PITCH", 18.0, "desenho", "cota 18 entre as USB-A")
USBA_W = S.d("USBA_W", 15.84, "step", "largura Y da USB-A dupla (14,5 no desenho = corpo sem abas)")
USBA_TOP = S.d("USBA_TOP", 16.21, "step", "topo da USB-A dupla acima da PCB (desenho: 16,2)")
USBA_X0 = S.d("USBA_X0", 70.53, "step", "início da USB-A em X")
RJ45_Y = S.d("RJ45_Y", 10.2, "desenho", "centro da RJ45, cota 10,2")
RJ45_W = S.d("RJ45_W", 16.2, "step", "largura Y (desenho: 15,9 do corpo)")
RJ45_TOP = S.d("RJ45_TOP", 13.3, "desenho", "altura 13,3 acima da PCB")
RJ45_X0 = S.d("RJ45_X0", 66.32, "step", "início da RJ45 em X")
TAIL_BELOW = S.d("TAIL_BELOW", 2.35, "step", "rabichos da RJ45: 3,90 abaixo da face de cima = 2,35 abaixo da de baixo")
USBC1_X = S.d("USBC1_X", 11.2, "desenho", "centro da USB-C 'USB TO UART', cota 11,2")
USBC_PITCH = S.d("USBC_PITCH", 15.8, "desenho", "cota 15,8 entre as USB-C (2ª = porta 'USB')")
USBC_W = S.d("USBC_W", 8.35, "step", "casco da USB-C em X (com abas: 9,59)")
USBC_H = S.d("USBC_H", 3.56, "step", "casco da USB-C em Z (−0,61 a 2,95 no STEP)")
USBC_Z0 = S.d("USBC_Z0", 0.94, "step", "base do casco acima da face de baixo (montagem afundada)")
USBC_OUT = S.d("USBC_OUT", 0.78, "step", "casco sai 0,78 além da borda Y=0 (aba 1,08)")
USBC_DEPTH = S.d("USBC_DEPTH", 7.05, "step", "comprimento Y do casco (−0,78 a 6,27)")
HDR_X0 = S.d("HDR_X0", 7.1, "desenho", "cota 7,1 até o corpo da barra de 40 pinos")
HDR_LEN = S.d("HDR_LEN", 50.8, "desenho", "cota 50,8")
HDR_Y0 = S.d("HDR_Y0", 49.96, "step", "corpo da barra de 40 pinos em Y 49,96–55,04 (desenho: 1 e 5,1 da borda)")
HDR_BODY_H = S.d("HDR_BODY_H", 2.5, "step", "seção do sólido: plástico até 2,5 acima da PCB")
HDR_TIP = S.d("HDR_TIP", 8.5, "desenho", "cota 8,5 (ponta dos pinos acima da PCB)")
HDR_TAIL = S.d("HDR_TAIL", 1.45, "step", "rabicho 3,0 abaixo da face de cima")
MOD_X0 = S.d("MOD_X0", 16.4, "step", "placa do ESP32-P4-Module, seção do BOARD a z=0,3")
MOD_Y0 = S.d("MOD_Y0", 18.6, "step", "idem")
MOD_L = S.d("MOD_L", 25.0, "step", "idem, 25×25")
MOD_SHIELD_X0 = S.d("MOD_SHIELD_X0", 17.9, "step", "blindagem 22×22, seção a z=1..3,2")
MOD_SHIELD_Y0 = S.d("MOD_SHIELD_Y0", 20.1, "step", "idem")
MOD_SHIELD_L = S.d("MOD_SHIELD_L", 22.0, "step", "idem")
MOD_TOP = S.d("MOD_TOP", 3.30, "step", "topo da blindagem acima da PCB")
MOD_PCB_T = S.d("MOD_PCB_T", 0.8, "step", "placa do módulo: presente a z=0,3 e ausente a z=1,0; valor exato entre os dois", ok=False)
FPC_X = (S.d("FPC_DSI_X0", 44.53, "step", "J3 DISPLAY"), S.d("FPC_CSI_X0", 52.23, "step", "J4 CAMERA"))
FPC_W = S.d("FPC_W", 5.08, "step", "largura X dos conectores FPC")
FPC_L = S.d("FPC_L", 22.4, "step", "comprimento Y (−0,15 a 22,25)")
FPC_H = S.d("FPC_H", 5.68, "step", "altura acima da PCB")
SPK_X0 = S.d("SPK_X0", 64.87, "step", "conector MX1.25 2P do alto-falante, x 64,87–68,47")
SPK_Y0 = S.d("SPK_Y0", 40.52, "step", "idem, y 40,52–48,17")
SPK_H = S.d("SPK_H", 4.70, "step", "idem, altura acima da PCB")
SPK_PLUG_DIR = S.d("SPK_PLUG_DIR", -1, "step", "lado de entrada do plugue (−X): inferido da seção (a base avança para −X)", ok=False, unit="sinal")
SH4 = {  # conectores SH1.0 4P verticais (x0, y0, lx, ly)
    "c6_uart": (S.d("SH_C6UART_X0", 1.09, "step", "C6_UART x 1,09–4,69 y 29,70–36,00"), 29.70, 3.6, 6.3),
    "i3c": (S.d("SH_I3C_X0", 33.74, "step", "I3C x 33,74–40,04 y 8,19–11,79"), 8.19, 6.3, 3.6),
    "i2c": (S.d("SH_I2C_X0", 33.74, "step", "I2C x 33,74–40,04 y 1,02–4,62"), 1.02, 6.3, 3.6),
}
SH_H = S.d("SH_H", 4.25, "step", "altura dos SH1.0 acima da PCB")
SH2 = {
    "pwr5v": (S.d("SH_5V_X0", 1.19, "step", "entrada 5 V SH1.0 2P x 1,19–4,80 y 24,33–28,33"), 24.33, 3.61, 4.0),
    "rtc": (S.d("SH_RTC_X0", 17.13, "step", "RTC x 17,13–21,14 y 1,04–4,64"), 1.04, 4.01, 3.6),
}
BTN_Y = (S.d("BTN_RST_Y", 13.4, "desenho", "cota 13,4 (RST)"), S.d("BTN_BOOT_Y", 19.6, "desenho", "cota 19,6 (BOOT)"))
BTN_OUT = S.d("BTN_OUT", 0.35, "step", "botões laterais saem 0,35 além da borda X=0")
SD_X0 = S.d("SD_X0", 1.49, "step", "soquete microSD (face de baixo) x 1,49–16,50 y 19,10–35,20")
SD_Y0 = S.d("SD_Y0", 19.10, "step", "idem")
SD_DROP = S.d("SD_DROP", 1.85, "step", "soquete desce 1,85 abaixo da face de baixo")
POE_X0 = S.d("POE_X0", 58.96, "step", "barra 2×2 PoE x 58,96–64,04 y 6,96–12,04")
JMP_X0 = S.d("JMP_X0", 66.70, "step", "barra 1×3 HOST/DEVICE x 66,70–69,24 y 21,57–29,19")
IND_BOX = (8.26, 14.62, 5.40, 5.90, 2.0)  # indutor 4R7, STEP (x0, y0, lx, ly, h)


def holes():
    i, dx, dy = HOLE_INSET, HOLE_DX, HOLE_DY
    return [(i, i), (i + dx, i), (i, i + dy), (i + dx, i + dy)]


def build() -> Part:
    p = Part("devkit", S)
    t = PCB_T
    p.add("pcb", pcb(PCB_L, PCB_W, t, PCB_R, [(x, y, HOLE_D) for x, y in holes()]), "pcb_black")
    # ESP32-P4-Module: placa + blindagem
    p.add("modulo_pcb", box(MOD_L, MOD_L, MOD_PCB_T, MOD_X0, MOD_Y0, t), "pcb_blue")
    p.add("modulo_blindagem", box(MOD_SHIELD_L, MOD_SHIELD_L, MOD_TOP - MOD_PCB_T, MOD_SHIELD_X0, MOD_SHIELD_Y0, t + MOD_PCB_T), "metal")
    # USB-A duplas empilhadas (2×) e RJ45, abertura para +X
    x1 = LEN_OVER_PORTS
    for k in range(2):
        yc = USBA_Y1 + k * USBA_PITCH
        body = box(x1 - USBA_X0, USBA_W, USBA_TOP + 3.21, USBA_X0, yc - USBA_W / 2, t - 3.21)
        # bocas e linguetas: detalhe cosmético dentro do envelope medido
        for zc in (t + 4.2, t + 12.0):
            body = body.cut(box(8.0, 12.5, 5.2, x1 - 7.9, yc - 6.25, zc - 2.6))
        p.add(f"usb_a_{k}", body, "metal")
        for zc in (t + 4.2, t + 12.0):
            p.add(f"usb_a_{k}_lingua", box(7.5, 11.0, 1.8, x1 - 7.9, yc - 5.5, zc - 0.9), "plastic_black")
        p.anchor(f"usb_a_{k}", (x1, yc, t + USBA_TOP / 2))
    rj = box(87.92 - RJ45_X0, RJ45_W, RJ45_TOP + 3.9, RJ45_X0, RJ45_Y - RJ45_W / 2, t - 3.9)
    rj = rj.cut(box(12.0, 11.8, 8.5, 87.92 - 11.0, RJ45_Y - 5.9, t + 1.5))
    p.add("rj45", rj, "metal")
    p.anchor("rj45", (87.92, RJ45_Y, t + RJ45_TOP / 2))
    # USB-C (2×) na borda Y=0, abertura para −Y
    for k, nome in enumerate(("usbc_uart", "usbc_usb")):
        xc = USBC1_X + k * USBC_PITCH
        y0 = -USBC_OUT
        shell = fbox(USBC_W, USBC_DEPTH, USBC_H, 1.6, "|Y", xc - USBC_W / 2, y0, USBC_Z0)
        shell = shell.cut(fbox(USBC_W - 0.8, 5.5, USBC_H - 0.8, 1.2, "|Y", xc - USBC_W / 2 + 0.4, y0 - 0.01, USBC_Z0 + 0.4))
        p.add(nome, shell, "metal")
        p.add(nome + "_lingua", box(5.6, 5.0, 0.7, xc - 2.8, y0 + 0.6, USBC_Z0 + USBC_H / 2 - 0.35), "plastic_black")
        p.anchor(nome, (xc, y0, USBC_Z0 + USBC_H / 2))
        p.keepout(nome + "_plugue", usbc_plug_keepout(xc, y0, USBC_Z0 + USBC_H / 2))
    # barra de 40 pinos
    body, pins = pin_header(20, 2, HDR_X0 + 1.27, HDR_Y0 + 1.27, t, body_h=HDR_BODY_H, above=HDR_TIP, below=t + HDR_TAIL - t)
    p.add("hdr40_plastico", body, "plastic_black").add("hdr40_pinos", pins, "gold")
    p.anchor("hdr40_pino1", (HDR_X0 + 1.27, HDR_Y0 + 1.27, t + HDR_TIP))
    # jumpers Dupont em todos os 40 pinos (pior caso do protótipo) + curva do cabo
    p.keepout("hdr40_dupont", dupont_keepout(20, 2, HDR_X0 + 1.27, HDR_Y0 + 1.27, t + HDR_BODY_H))
    # 2×2 PoE e 1×3 HOST/DEVICE (com jumper)
    b, pn = pin_header(2, 2, POE_X0 + 1.27, 6.96 + 1.27, t, above=HDR_TIP, below=HDR_TAIL)
    p.add("poe_plastico", b, "plastic_black").add("poe_pinos", pn, "gold")
    b, pn = pin_header(1, 3, JMP_X0 + 1.27, 21.57 + 1.27, t, above=8.3, below=HDR_TAIL)
    p.add("jmp_plastico", b, "plastic_black").add("jmp_pinos", pn, "gold")
    p.add("jumper", box(2.5, 5.0, 6.0, JMP_X0, 21.57 + 2.54, t + 2.5), "plastic_yellow")
    # FPC DSI/CSI
    for x0 in FPC_X:
        p.add("fpc", box(FPC_W, FPC_L, FPC_H, x0, -0.15, t), "plastic_beige")
    # MX1.25 do alto-falante
    p.add("spk_mx125", box(3.6, 7.65, SPK_H, SPK_X0, SPK_Y0, t), "plastic_white")
    p.anchor("spk", (SPK_X0, SPK_Y0 + 3.8, t + 2.0))
    p.keepout("spk_plugue", box(12.0, 7.0, 5.0, SPK_X0 - 12.0, SPK_Y0 + 0.3, t))
    # SH1.0 verticais: plugue entra por cima (+Z); reserva 6 mm de plugue + 6 de curva
    for nome, (x0, y0, lx, ly) in SH4.items():
        p.add("sh4_" + nome, box(lx, ly, SH_H, x0, y0, t), "plastic_white")
    for nome, (x0, y0, lx, ly) in SH2.items():
        p.add("sh2_" + nome, box(lx, ly, SH_H, x0, y0, t), "plastic_white")
    x0, y0, lx, ly = SH2["pwr5v"]
    p.anchor("pwr5v", (x0 + lx / 2, y0 + ly / 2, t + SH_H))
    p.keepout("pwr5v_plugue", box(lx + 1, ly + 1, SH_PLUG_H + 3.0, x0 - 0.5, y0 - 0.5, t + SH_H))
    # botões laterais BOOT/RST na borda X=0
    for yc in BTN_Y:
        p.add("botao", cbox(4.0, 4.6, 3.8, 2.0 - BTN_OUT, yc, t - 0.5 + 0.5), "metal_dark")
    # microSD na face de baixo, cartão entra por X=0
    p.add("microsd", box(15.01, 16.1, SD_DROP, SD_X0, SD_Y0, -SD_DROP), "metal")
    p.keepout("microsd_acesso", box(12.0, 13.0, 1.6, SD_X0 - 12.0, SD_Y0 + 1.5, -SD_DROP))
    p.anchor("microsd", (0.0, SD_Y0 + 8.0, -SD_DROP / 2))
    # indutor e algumas peças visíveis
    x0, y0, lx, ly, h = IND_BOX
    p.add("indutor", box(lx, ly, h, x0, y0, t), "ic")
    p.add("mic", box(2.6, 3.4, 1.0, 65.96, 51.50, t), "metal")
    # rabichos THT da USB-A e RJ45 já estão nas caixas; rabichos da barra de 40 já estão nos pinos
    for nome, (x, y) in zip(("furo_1", "furo_2", "furo_3", "furo_4"), holes()):
        p.anchor(nome, (x, y, 0.0))
    return p
