"""Alto-falante de cavidade 2030, 8 Ω 2 W (Waveshare "8Ω 2W Speaker (B)").

O kit DEV-KIT inclui "8Ω 2W speaker x1"; a foto do kit mostra um alto-falante
retangular preto com par trançado, igual ao tipo B (2 pinos). Qual modelo exato vem
no kit não está escrito: tratamos como tipo B.

Convenção local: origem no centro da planta, Z=0 na face traseira, frente (som) em
+Z; o cabo sai pela face +X.
"""

from .common import Part, Spec, box, cyl, rbox

S = Spec(
    "alto_falante",
    "Alto-falante 2030 8 Ω 2 W (Waveshare tipo B)",
    {
        "medido": "peça na mão, paquímetro (2027-01-01)",
        "desenho": "https://www.waveshare.com/8ohm-2w-speaker-b.htm (imagem 'outline dimensions')",
        "kit": "https://www.waveshare.com/esp32-p4-module-dev-kit.htm?sku=30560 (Package Content)",
    },
)
L = S.d("L", 30.02, "medido", "comprimento (desenho: 30 ± 0,2)")
W = S.d("W", 20.26, "medido", "largura (desenho: 20 ± 0,2)")
H = S.d("H", 7.09, "medido", "espessura (desenho: 6,8 ± 0,3)")
R = S.d("R_CANTO", 2.5, "desenho", "raio dos cantos: desenhado, sem cota", ok=False)
CABO = S.d("CABO", 120.0, "desenho", "cabo 120 ± 10, housing 1.25-2P")
MODELO_NO_KIT = S.d("MODELO_NO_KIT", 1, "medido", "plugue de 2 fios e 7,09 de espessura: é o tipo B", unit="—")
ABERTURA = (S.d("ABERTURA_L", 26.0, "desenho", "elipse da membrana, medida na imagem", ok=False), 16.0)


def build() -> Part:
    p = Part("alto_falante", S)
    body = rbox(L, W, H, R, -L / 2, -W / 2, 0)
    p.add("corpo", body, "plastic_black")
    # membrana (cosmético): elipse levemente rebaixada
    p.add("membrana", cyl(ABERTURA[1], 0.3, 0, 0, H - 0.3), "metal_dark")  # cosmético
    p.add("cabo", box(8.0, 1.6, 0.8, L / 2, 2.0, 2.0), "wire_red")  # saída do par trançado antes da curva
    p.anchor("frente", (0, 0, H))
    p.anchor("cabo", (L / 2, 2.8, 2.4))
    return p
