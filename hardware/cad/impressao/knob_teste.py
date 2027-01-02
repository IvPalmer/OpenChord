"""Dois knobs completos para escolher a folga no eixo do encoder, com os ajustes e a orientação do knob da placa 5.

Uso: python impressao/knob_teste.py [pasta do fatiamento]
Grava exports/impressao/knob_teste_A1_PLA.3mf. Rasgos na borda de baixo (a saia, virada para cima na mesa) dizem a
folga por lado: 1 rasgo = 0,10 e 2 rasgos = 0,15. Não muda `knob.FOLGA_EIXO`.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import cadquery as cq

import gerar_3mf as g
import montagem as mt
from parts import knob_encoder as ke
from parts.common import box

RASGO_L, RASGO_P = 1.2, 0.8  # largura e profundidade do rasgo
FOLGAS = ((1, 0.10), (2, 0.15))


def knob(folga: float, rasgos: int) -> cq.Shape:
    kn = mt.knob_medidas(mt.CONFIGS["base"]().bloco_zt)
    atual, ke.FOLGA_EIXO = ke.FOLGA_EIXO, folga
    try:
        k = ke.solido(kn["altura"], kn["rebaixo"])
    finally:
        ke.FOLGA_EIXO = atual
    for i in range(rasgos):  # do lado oposto à marca de posição, a 50° um do outro
        r = box(RASGO_L, ke.D, RASGO_P + 1.0, -RASGO_L / 2, -ke.D, -1.0)
        k = k.cut(r.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 50.0 * (i - (rasgos - 1) / 2)))
    k = k.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    return k.translate(cq.Vector(0, 0, -k.BoundingBox().zmin))


def main():
    c = g.MESA / 2
    itens = [(f"knob {f:.2f} ({n} rasgo{'s' * (n > 1)})", g.malha(knob(f, n)), g.FINA, g.PRETO, c - 30 + 60 * i, c, 0, None)
             for i, (n, f) in enumerate(FOLGAS)]
    destino = g.OUT / "knob_teste_A1_PLA.3mf"
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        g.escrever(destino, g.base_config(tmp), [("Knobs de teste", itens)])
        fat = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else tmp / "fatiado"
        fat.mkdir(parents=True, exist_ok=True)
        rc, log = g.cli("--slice", 0, "--outputdir", fat, "--export-3mf", "fatiado.3mf", destino)
        res = json.loads((fat / "result.json").read_text()) if (fat / "result.json").exists() else {}
        if rc or res.get("return_code"):
            sys.exit(f"fatiamento falhou ({rc}): {res.get('error_string')}\n{log[-3000:]}")
        p = res["sliced_plates"][0]
        gramas = sum(f["total_used_g"] for f in p["filaments"])
        print(f"{p['main_predication'] / 60:.0f} min, {gramas:.1f} g, aviso: {p.get('warning_message') or 'nenhum'}")
    print(f"salvo: {destino}")


if __name__ == "__main__":
    main()
