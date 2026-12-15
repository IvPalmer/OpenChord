"""Opção MX para os 7 acordes (`build.py --mx`): chave Cherry MX presa na tampa (a tampa
faz de placa), estabilizador 2u de placa estilo Cherry e a tecla larga impressa por nós.

A tecla não é comprada: é peça nossa, no estilo de `tecla_impressa` (cantos, chanfro,
folga de encaixe), com encaixe em cruz para a haste da chave e para as duas hastes do
estabilizador.

Convenção: origem no centro da chave, Z=0 na face de cima da placa (a tampa); eixo longo da
tecla 2u em X, estabilizadores em X = ±ESTAB_X, fio do estabilizador para +Y e entalhe do
recorte para −Y (orientação de teclado, +Y = longe do usuário). A montagem gira a peça.
"""

from __future__ import annotations

import cadquery as cq

from . import cabos, tecla_impressa
from .common import Part, Spec, box, cyl, rbox

FONTES = {
    "cherry": "https://cdn.sparkfun.com/datasheets/Components/Switches/MX%20Series.pdf (Cherry, MX Series Keyswitch, 052-MX-KS/981062: vista lateral, recortes de placa e de estabilizador, kits G99-0742)",
    "mx2a": "https://cdn.sparkfun.com/assets/f/4/4/1/4/MX2A_BLUE-Datasheet-EN_US.pdf (Cherry MX2A Blue: curso 4, pré-curso 2,2, largura 15,63, altura total 18,5)",
    "deskthority": "https://deskthority.net/wiki/Cherry_MX_mount (encaixe da keycap pela especificação Cherry de 1983, citada e não vista; medidas não oficiais da haste)",
    "ai03": "https://github.com/ai03-2725/another-keyboard-builder (plategen.py: 1u = 19,05; estabilizadores 2u a ±11,938; recorte simplificado de estabilizador 6,75 × 14, de +6 a −8)",
    "projeto": "parâmetro de projeto ou estimativa sem desenho",
}

S = Spec("mx", "Chave Cherry MX, montagem em placa (opção dos acordes)", dict(FONTES))
RECORTE = S.d("RECORTE", 14.0, "cherry", "0,551 ± 0,002 in (14,0 ± 0,05)")
RECORTE_R = S.d("RECORTE_R", 0.3, "cherry", "raio de canto 0,012 in máx.")
PLACA_T = S.d("PLACA_T", 1.5, "cherry", "0,06 ± 0,004 in (1,5 ± 0,1): a tampa é afinada a isso em volta de cada tecla")
TOPO_L = S.d("CARCACA_L", 15.6, "cherry", "0,61 in (15,6) quadrada; MX2A: 15,63")
ACIMA = S.d("HASTE_TOPO", 11.6, "cherry", "0,46 in: topo da haste acima da placa")
HASTE_H = S.d("HASTE_H", 3.6, "cherry", "0,14 in: haste acima da carcaça")
ABAIXO = S.d("CORPO_ABAIXO", 5.0, "cherry", "0,20 in: carcaça de baixo abaixo da placa")
PINOS = S.d("PINOS", 3.3, "cherry", "0,13 in abaixo da carcaça")
CURSO = S.d("CURSO", 4.0, "cherry", "0,16 in (MX2A: 4 mm)")
PRE = S.d("PRE_CURSO", 2.0, "cherry", "0,08 in nas lineares (MX2A Blue: 2,2)")
BAIXO_L = S.d("CORPO_BAIXO_L", 14.0, "projeto", "carcaça de baixo não cotada: no máximo o recorte de 14", ok=False)
TOPO_ESTREITO = S.d("CARCACA_TOPO_L", 11.0, "projeto", "a carcaça de cima afina até ≈11 no topo (proporção do desenho)", ok=False)
BASE_H = S.d("CARCACA_BASE_H", 1.0, "projeto", "faixa reta da carcaça de cima antes de afinar (proporção do desenho)", ok=False)
CRUZ = S.d("CRUZ_L", 4.0, "deskthority", "haste em cruz ≈4 × 4 (medida não oficial)", ok=False)
CRUZ_W = S.d("CRUZ_W", 1.3, "deskthority", "braços 1,25–1,30 e 1,05–1,10 (medidas não oficiais; usamos o maior)", ok=False)
PINO_1 = S.d("PINO_1_X", -3.81, "cherry", "terminais em (−3,81; 2,54) e (2,54; 5,08) e poste Ø4 no centro: leitura da grade de 0,05 in", ok=False)
FOLGA_RECORTE = S.d("FOLGA_RECORTE", 0.05, "projeto", "folga por lado no recorte impresso; a trava pede 14,0 ± 0,05: testar na impressora", ok=False)

SE = Spec("estab_2u", "Estabilizador 2u de placa estilo Cherry (fio + duas carcaças + hastes)", dict(FONTES))
ESTAB_X = SE.d("CENTRO_X", 11.938, "cherry", "A = 0,94 in (23,88) entre os recortes no 1×2: ±11,94 (ai03: ±11,938)")
ER_W = SE.d("RECORTE_W", 6.65, "cherry", "0,262 ± 0,004 in")
ER_L = SE.d("RECORTE_L", 12.3, "cherry", "0,484 ± 0,004 in")
ER_LT = SE.d("RECORTE_L_TOTAL", 13.46, "cherry", "0,53 ± 0,006 in, com o entalhe")
ER_ENT = SE.d("ENTALHE_W", 3.05, "cherry", "0,12 ± 0,004 in: leitura do desenho (largura do entalhe)", ok=False)
ER_Y0 = SE.d("RECORTE_TOPO_Y", 6.0, "ai03", "borda de trás do recorte a +6 do centro da chave (o recorte simplificado da ai03 vai de +6 a −8)", ok=False)
EC_W = SE.d("CARCACA_W", 6.4, "projeto", "carcaça encaixada no recorte: estimativa sem desenho", ok=False)
EC_L = SE.d("CARCACA_L", 12.0, "projeto", "idem", ok=False)
EC_ABAIXO = SE.d("CARCACA_ABAIXO", 7.0, "projeto", "carcaça abaixo da placa: estimativa sem desenho", ok=False)
EC_ACIMA = SE.d("CARCACA_ACIMA", 1.0, "projeto", "aba acima da placa: estimativa", ok=False)
EF_D = SE.d("FIO_D", 1.4, "projeto", "fio de aço (1,2–1,6 nos kits): estimativa", ok=False)
EF_Y = SE.d("FIO_Y", 7.6, "projeto", "trecho reto do fio logo atrás do recorte da chave: estimativa", ok=False)
EF_Z = SE.d("FIO_Z", 2.5, "projeto", "fio sob a placa (centro 2,5 abaixo da face de cima): estimativa", ok=False)

ST = Spec("tecla_mx_2u", "Tecla larga 2u impressa (projeto nosso) para chave MX + estabilizador", dict(FONTES))
U = ST.d("PASSO_U", 19.05, "ai03", "1u = 19,05 (0,75 in)")
TK_L = ST.d("COMPRIMENTO", 37.0, "projeto", "2u: 2 × 19,05 − 1,1 de folga entre teclas")
TK_W = ST.d("LARGURA", 18.0, "projeto", "1u: 19,05 − 1,05")
TK_TOPO = ST.d("TOPO_T", 1.6, "projeto", "tampo acima do encaixe")
TK_PAREDE = ST.d("PAREDE", 1.2, "projeto", "parede da saia")
TK_SAIA = ST.d("SAIA_Z", 6.0, "projeto", "base da saia acima da placa em repouso: no fim do curso sobram 2 até a tampa")
TK_COL = ST.d("COLUNA_D", 5.5, "projeto", "coluna do encaixe: desce na abertura da carcaça no fim do curso (conferir na chave)", ok=False)
TK_PROF = ST.d("PROF_ENCAIXE", 3.5, "projeto", "profundidade do encaixe: haste de 3,6 menos 0,1")
ENC_L = ST.d("ENCAIXE_L", 4.1, "deskthority", "fenda em cruz 4,1 +0,05 (especificação Cherry de 1983, citada)", ok=False)
ENC_W = ST.d("ENCAIXE_W", 1.17, "deskthority", "braço 1,17 ± 0,02 (idem)", ok=False)
# reaproveitados da tecla 12×12: raio, chanfro e folga do encaixe (registrados em `tecla_impressa`)
R = tecla_impressa.R
CHANFRO = tecla_impressa.CHANFRO
FOLGA_ENC = tecla_impressa.FOLGA_ENCAIXE


def _cruz(L: float, w: float, h: float, x: float = 0, y: float = 0, z: float = 0):
    return box(L, w, h, x - L / 2, y - w / 2, z).fuse(box(w, L, h, x - w / 2, y - L / 2, z))


def _recorte_estab(sx: float) -> list[tuple[float, float, float, float]]:
    """Recorte de um estabilizador em X = sx: rasgo principal + entalhe para −Y."""
    return [(sx - ER_W / 2, ER_Y0 - ER_L, ER_W, ER_L), (sx - ER_ENT / 2, ER_Y0 - ER_LT, ER_ENT, ER_LT - ER_L + 0.01)]


def recortes_locais(tol: float = 0.0) -> dict[str, list[tuple]]:
    """Recortes da placa em coordenadas locais: {rótulo: [(x0, y0, lx, ly, raio), ...]}.
    'rebaixo' é a área onde a tampa é afinada a PLACA_T por baixo."""
    f = FOLGA_RECORTE
    h = RECORTE / 2 + f
    out = {"chave": [(-h, -h, 2 * h, 2 * h, RECORTE_R)]}
    for k, sx in enumerate((-ESTAB_X, ESTAB_X)):
        out[f"estab_{k + 1}"] = [(x0 - f, y0 - f, lx + 2 * f, ly + 2 * f, 0.0) for x0, y0, lx, ly in _recorte_estab(sx)]
    out["rebaixo"] = [(-TK_L / 2 - tol, -TK_W / 2 - tol, TK_L + 2 * tol, TK_W + 2 * tol, 0.0)]
    return out


def chave() -> Part:
    """Só a chave MX (sem tecla)."""
    p = Part("mx", S)
    p.add("carcaca_baixo", box(BAIXO_L, BAIXO_L, ABAIXO, -BAIXO_L / 2, -BAIXO_L / 2, -ABAIXO), "plastic_black")
    topo = ACIMA - HASTE_H
    p.add("carcaca_base", box(TOPO_L, TOPO_L, BASE_H, -TOPO_L / 2, -TOPO_L / 2, 0), "plastic_black")
    cone = cq.Workplane("XY").workplane(offset=BASE_H).rect(TOPO_L, TOPO_L).workplane(offset=topo - BASE_H).rect(TOPO_ESTREITO, TOPO_ESTREITO).loft()
    p.add("carcaca_cima", cone, "plastic_black")
    p.add("haste", _cruz(CRUZ, CRUZ_W, HASTE_H, 0, 0, topo), "plastic_red")
    z0 = -ABAIXO - PINOS
    p.add("poste", cyl(3.9, PINOS, 0, 0, z0), "plastic_black")
    for x, y in ((PINO_1, 2.54), (2.54, 5.08)):
        p.add("pino", box(1.5, 0.3, PINOS, x - 0.75, y - 0.15, z0), "gold")
    p.keepout("fios", box(9.0, 5.5, cabos.SOLDA_FOLGA, PINO_1 - 1.0, 1.3, z0 - cabos.SOLDA_FOLGA))
    return p


def estabilizador() -> Part:
    p = Part("estab_2u", SE)
    yc = ER_Y0 - ER_L / 2
    for sx in (-ESTAB_X, ESTAB_X):
        p.add("carcaca", box(EC_W, EC_L, EC_ABAIXO, sx - EC_W / 2, yc - EC_L / 2, -EC_ABAIXO), "plastic_black")
        p.add("carcaca", box(EC_W + 1.0, EC_L + 1.0, EC_ACIMA, sx - EC_W / 2 - 0.5, yc - EC_L / 2 - 0.5, 0), "plastic_black")
        p.add("haste", _cruz(CRUZ, CRUZ_W, ACIMA - EC_ACIMA, sx, 0, EC_ACIMA), "plastic_black")
        p.add("fio", cyl(EF_D, EF_Y, sx, 0, -EF_Z, axis=(0, 1, 0)), "metal")
    p.add("fio", cyl(EF_D, 2 * ESTAB_X + EF_D, -ESTAB_X - EF_D / 2, EF_Y, -EF_Z, axis=(1, 0, 0)), "metal")
    return p


def tecla(cor: str = "plastic_beige") -> Part:
    """Tecla larga impressa: casca com saia, encaixe em cruz no centro e nos dois estabilizadores."""
    p = Part("tecla_mx_2u", ST)
    topo = ACIMA + TK_TOPO
    h = topo - TK_SAIA
    casca = cq.Workplane("XY").box(TK_L, TK_W, h, centered=(True, True, False)).edges("|Z").fillet(R).faces(">Z").edges().fillet(CHANFRO)
    casca = casca.translate((0, 0, TK_SAIA)).val()
    oco = rbox(TK_L - 2 * TK_PAREDE, TK_W - 2 * TK_PAREDE, ACIMA - TK_SAIA + 1.0, max(R - TK_PAREDE, 0.3),
               -TK_L / 2 + TK_PAREDE, -TK_W / 2 + TK_PAREDE, TK_SAIA - 1.0)
    casca = casca.cut(oco)
    z_col = ACIMA - TK_PROF
    for x in (-ESTAB_X, 0.0, ESTAB_X):
        col = cyl(TK_COL, ACIMA - z_col + 0.01, x, 0, z_col)
        col = col.cut(_cruz(ENC_L + 2 * FOLGA_ENC, ENC_W + 2 * FOLGA_ENC, TK_PROF + 0.1, x, 0, z_col - 0.1))
        casca = casca.fuse(col)
    p.add("tecla", casca.clean(), cor)
    p.anchor("topo", (0, 0, topo))
    p.keepout("curso", box(TK_L, TK_W, CURSO, -TK_L / 2, -TK_W / 2, TK_SAIA - CURSO))
    return p


def build(cor: str = "plastic_beige") -> Part:
    """Conjunto de um acorde: chave + estabilizador + tecla impressa."""
    p = Part("mx_2u", ST)
    for parte in (chave(), estabilizador(), tecla(cor)):
        p.items += parte.items
        p.keepouts.update({f"{parte.name}_{k}": v for k, v in parte.keepouts.items()})
    p.anchor("mx_centro", (0, 0, 0))
    p.anchor("mx_eixo", (1, 0, 0))  # direção do eixo longo, para girar os recortes
    p.anchor("topo_capa", (0, 0, ACIMA + TK_TOPO))
    return p
