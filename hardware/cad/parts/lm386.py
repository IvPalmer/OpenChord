"""Módulo amplificador LM386 (SmartKits SK1484, placa azul 41 × 14 genérica)."""

from . import cabos
from .common import Part, Spec, box, cyl

S = Spec(
    "lm386",
    "Módulo amplificador de áudio LM386 (SmartKits SK1484)",
    {
        "smartkits": "https://www.smartkits.com.br/modulo-amplificador-de-audio-lm386",
        "proto": "https://protosupplies.com/product/lm386-audio-amplifier-module/",
        "foto": "foto de cima da listagem SmartKits, escala pelo comprimento de 41",
        "projeto": "parâmetro de projeto",
    },
)
L = S.d("PCB_L", 41.0, "smartkits", "41 × 14 (SmartKits e ProtoSupplies)")
W = S.d("PCB_W", 14.0, "smartkits", "idem")
H = S.d("TOTAL_H", 12.0, "smartkits", "envelope 41 × 14 × 12 da listagem")
T = S.d("PCB_T", 1.6, "foto", "espessura não publicada", ok=False)
BORNE_L = S.d("BORNE_L", 7.5, "foto", "borne de 2 vias, passo 5,0, na aresta curta esquerda", ok=False)
BORNE_W = S.d("BORNE_W", 10.0, "foto", "idem", ok=False)
BORNE_H = S.d("BORNE_H", 10.0, "foto", "peça mais alta: ≈ 12 − PCB", ok=False)
POT = S.d("POT", 6.0, "foto", "trimpot 10k azul junto do header, ≈5–6 de lado", ok=False)
POT_H = S.d("POT_H", 5.0, "foto", "altura do trimpot", ok=False)
CAP_D = S.d("CAP_D", 5.0, "foto", "eletrolítico junto do borne, Ø4–5", ok=False)
CAP_H = S.d("CAP_H", 7.0, "foto", "altura do eletrolítico", ok=False)
HDR_X = S.d("HDR_X", 1.5, "foto", "4 pinos (GND, GND, IN, VCC), passo 2,54, na aresta curta direita", ok=False)


def build() -> Part:
    """Origem no canto da PCB; borne em X=0, header em X=L; Z=0 embaixo da PCB."""
    p = Part("lm386", S)
    p.add("pcb", box(L, W, T), "pcb_blue")
    p.add("borne", box(BORNE_L, BORNE_W, BORNE_H, 0.5, (W - BORNE_W) / 2, T), "plastic_green")
    p.add("ci", box(5.0, 4.0, 1.6, L / 2 - 2.5, W / 2 - 2.0, T), "ic")
    p.add("capacitor", cyl(CAP_D, CAP_H, BORNE_L + 4.0, W / 2, T), "cap_blue")
    p.add("trimpot", box(POT, POT, POT_H, L - HDR_X - 3.0 - POT, W - POT - 0.5, T), "plastic_blue")
    y0 = W / 2 - 1.5 * 2.54
    for k in range(4):
        p.add("pad", cyl(1.6, 0.05, L - HDR_X, y0 + k * 2.54, T), "gold")
    p.keepout("fios", box(2.54, 4 * 2.54, cabos.SOLDA_FOLGA, L - HDR_X - 1.27, y0 - 1.27, T))
    p.keepout("ajuste", box(POT, POT, 4.0, L - HDR_X - 3.0 - POT, W - POT - 0.5, T + POT_H))
    return p
