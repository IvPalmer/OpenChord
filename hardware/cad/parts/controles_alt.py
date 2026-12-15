"""Controles da alternativa: Kailh Choc V1 + keycap, Bourns PEC11R, Adafruit #5628.

Convenções:
- Choc: origem no centro da chave, Z=0 no fundo do corpo (face da PCB/perfurada).
- PEC11R: origem no eixo, Z=0 na face de montagem na PCB.
- #5628: origem no eixo do stick, Z=0 no plano de assentamento na PCB.
"""

from .cabos import dupont_keepout
from .common import Part, Spec, box, cyl, fbox

SCH = Spec(
    "choc_v1",
    "Kailh Choc V1 (CPG1350) + keycap MBK 1u",
    {
        "kailh": "desenho Kailh CPG135001D01-12 (espelho Global Sources)",
        "terceiros": "notas de terceiros (github.com/cyril279/keyboards revlp; geekhack 107487)",
        "deskthority": "https://deskthority.net/wiki/Kailh_PG1350_series (espaçamento 18 × 17)",
        "mbk": "keeb.io / splitkb (MBK 17,5 × 16,5), lidos via busca",
        "projeto": "parâmetro de projeto",
    },
)
CH_FL_X = SCH.d("FLANGE_X", 15.0, "kailh", "flange 15,00 × 14,50")
CH_FL_Y = SCH.d("FLANGE_Y", 14.5, "kailh", "idem")
CH_BODY = SCH.d("CORPO", 13.8, "kailh", "corpo inferior 13,80 × 13,80")
CH_FL_Z = SCH.d("FLANGE_Z", 2.2, "kailh", "face de baixo da flange 2,20 acima do fundo do corpo")
CH_FL_T = SCH.d("FLANGE_T", 0.8, "kailh", "espessura da flange 0,80")
CH_TOP = SCH.d("CORPO_TOPO", 5.0, "kailh", "topo da carcaça 5,00 acima do fundo")
CH_STEM = SCH.d("HASTE", 3.0, "kailh", "haste 3,00 acima da carcaça")
CH_TRAVEL = SCH.d("CURSO", 3.0, "kailh", "curso total 3,0 +0/−0,5")
CH_POST = SCH.d("POSTE", 3.0, "kailh", "poste central 3,00 abaixo do corpo")
CH_CUT = SCH.d("RECORTE", 13.8, "terceiros", "recorte de placa 13,8 (não consta no desenho Kailh)", ok=False)
CH_PLATE_T = SCH.d("PLACA_T", 1.2, "terceiros", "placa 1,2 (aço) ou 1,5 (FR4); impressa precisa de outro valor", ok=False)
CH_PITCH_X = SCH.d("PASSO_X", 18.0, "deskthority", "18 × 17")
CH_PITCH_Y = SCH.d("PASSO_Y", 17.0, "deskthority", "idem")
CAP_X = SCH.d("KEYCAP_X", 17.5, "mbk", "MBK 1u 17,5 × 16,5", ok=False)
CAP_Y = SCH.d("KEYCAP_Y", 16.5, "mbk", "idem", ok=False)
CAP_Z0 = SCH.d("KEYCAP_Z0", 8.0, "projeto", "saia da keycap acima do fundo do corpo (sem fonte)", ok=False)
CAP_H = SCH.d("KEYCAP_H", 3.0, "projeto", "altura da keycap (sem fonte)", ok=False)

SPEC = Spec(
    "pec11r",
    "Bourns PEC11R-4220F-S0024 (encoder com chave)",
    {"bourns": "https://www.bourns.com/docs/product-datasheets/pec11r.pdf (rev. 04/26)"},
)
PE_W = SPEC.d("CORPO_W", 12.5, "bourns", "12,5 × 13,4")
PE_L = SPEC.d("CORPO_L", 13.4, "bourns", "idem")
PE_TABS = SPEC.d("ABAS", 14.0, "bourns", "14,0 sobre as abas")
PE_H = SPEC.d("CORPO_H", 6.5, "bourns", "6,5 com chave (S)")
PE_BUSH_D = SPEC.d("BUCHA_D", 7.0, "bourns", "M7 × 0,75")
PE_BUSH_L = SPEC.d("BUCHA_L", 7.0, "bourns", "LB = 7 para L = 20")
PE_SHAFT_L = SPEC.d("EIXO_L", 20.0, "bourns", "L = 20 a partir da face de montagem")
PE_SHAFT_D = SPEC.d("EIXO_D", 6.0, "bourns", "Ø6,0 ± 0,1")
PE_FLAT = SPEC.d("EIXO_CHATO", 4.5, "bourns", "4,5 entre faces, F = 10")
PE_NUT = SPEC.d("PORCA", 10.0, "bourns", "porca 10,0 entre faces × 2,0")

SJOY = Spec(
    "ada5628",
    "Adafruit #5628 mini thumbstick (K-Silver JP19-012)",
    {
        "desenho": "https://cdn-shop.adafruit.com/product-files/5628/P5628_C17894-001-A+datasheet.png",
        "cad": "https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/5628%20Mini%20Joycon%20Thumbstick (MIT)",
    },
)
J_BX = SJOY.d("CORPO_X", 16.95, "desenho", "16,95 × 19,00 × 5,20")
J_BY = SJOY.d("CORPO_Y", 19.0, "desenho", "idem")
J_BZ = SJOY.d("CORPO_Z", 5.2, "desenho", "idem")
J_LEFT = SJOY.d("EIXO_ESQ", 7.70, "cad", "eixo a 7,70 da borda esquerda; 9,3 da de baixo")
J_BOT = SJOY.d("EIXO_BAIXO", 9.3, "cad", "idem")
J_CAP_D = SJOY.d("BONE_D", 15.0, "desenho", "boné Ø15,00")
J_TOP = SJOY.d("TOPO", 13.68, "desenho", "topo 13,68 acima do assentamento")
J_CAP_Z0 = SJOY.d("BONE_Z0", 9.29, "cad", "base do boné")
J_TILT = SJOY.d("TILT", 16.0, "desenho", "≈16° (tolerância ilegível)", unit="°")


def choc(cor: str = "plastic_white") -> Part:
    p = Part("choc", SCH)
    p.add("corpo", box(CH_BODY, CH_BODY, CH_FL_Z, -CH_BODY / 2, -CH_BODY / 2, 0), "plastic_black")
    p.add("flange", box(CH_FL_X, CH_FL_Y, CH_FL_T, -CH_FL_X / 2, -CH_FL_Y / 2, CH_FL_Z), "plastic_black")
    p.add("topo", box(CH_BODY - 1.0, CH_BODY - 1.0, CH_TOP - CH_FL_Z - CH_FL_T, -(CH_BODY - 1.0) / 2, -(CH_BODY - 1.0) / 2, CH_FL_Z + CH_FL_T), "plastic_black")
    p.add("haste", box(5.0, 3.5, CH_STEM, -2.5, -1.75, CH_TOP), "plastic_red")
    p.add("poste", cyl(3.2, CH_POST, 0, 0, -CH_POST), "plastic_black")
    p.add("keycap", fbox(CAP_X, CAP_Y, CAP_H, 1.0, "|Z", -CAP_X / 2, -CAP_Y / 2, CAP_Z0), cor)
    p.anchor("topo_keycap", (0, 0, CAP_Z0 + CAP_H))
    return p


def pec11r() -> Part:
    p = Part("pec11r", SPEC)
    p.add("corpo", box(PE_L, PE_W, PE_H, -PE_L / 2, -PE_W / 2, 0), "metal")
    p.add("bucha", cyl(PE_BUSH_D, PE_BUSH_L, 0, 0, PE_H), "metal")
    sh = cyl(PE_SHAFT_D, PE_SHAFT_L - PE_BUSH_L, 0, 0, PE_H + PE_BUSH_L)
    sh = sh.cut(box(PE_SHAFT_D, PE_SHAFT_D, 10.0, -PE_SHAFT_D / 2, PE_FLAT - PE_SHAFT_D / 2, PE_H + PE_SHAFT_L - 10.0))
    p.add("eixo", sh, "metal")
    p.add("pinos", box(5.6, 0.8, 3.5, -2.8, -PE_W / 2 - 1.5, -3.5), "metal")
    p.anchor("face", (0, 0, PE_H))
    p.anchor("ponta", (0, 0, PE_H + PE_SHAFT_L))
    return p


def ada5628() -> Part:
    p = Part("ada5628", SJOY)
    p.add("corpo", box(J_BX, J_BY, J_BZ, -J_LEFT, -J_BOT, 0), "plastic_black")
    p.add("pescoco", cyl(5.0, J_CAP_Z0 - J_BZ, 0, 0, J_BZ), "plastic_black")
    p.add("bone", cyl(J_CAP_D, J_TOP - J_CAP_Z0, 0, 0, J_CAP_Z0), "cap_grey")
    p.add("pinos", box(0.6, 11.0, 2.5, 12.75 - 0.3, -1.7, -2.5), "metal")
    p.anchor("bone_base", (0, 0, J_CAP_Z0))
    return p
