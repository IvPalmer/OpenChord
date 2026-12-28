"""Junta os PNG e JSON do Blender em img/*.webp e img/pontos.json. uso: converter.py <pasta do render>
Precisa de numpy e Pillow. A sombra do chão some antes da borda, para a imagem não aparecer como um retângulo na página."""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

aqui = pathlib.Path(__file__).resolve().parent
de, para = pathlib.Path(sys.argv[1]), aqui / "img"
para.mkdir(exist_ok=True)
antes = json.loads((para / "pontos.json").read_text()) if (para / "pontos.json").exists() else {}
pontos = {}
for c in json.loads((aqui / "cenas.json").read_text(encoding="utf-8")):
    if not (de / f"{c['id']}.png").exists():  # cena não refeita: fica a imagem de antes
        pontos[c["id"]] = antes[c["id"]]
        continue
    im = Image.open(de / f"{c['id']}.png").convert("RGBA")
    p = np.asarray(im).astype(np.float32) / 255
    a, sombra = p[..., 3], (p[..., :3].max(-1) < 0.12) & (p[..., 3] < 0.97)
    h, w = a.shape
    if "foco" not in c:
        borda = np.concatenate([a[:8].ravel(), a[-8:].ravel(), a[:, :8].ravel(), a[:, -8:].ravel()])
        a0 = float(np.median(borda))
        y, x = np.mgrid[0:h, 0:w]
        d = np.minimum(np.minimum(x, w - 1 - x) / (w * 0.09), np.minimum(y, h - 1 - y) / (h * 0.09)).clip(0, 1)
        nova = ((a - a0) / (1 - a0)).clip(0, 1) * d * d * (3 - 2 * d)
        p[..., 3] = np.where(sombra, nova, a)
    Image.fromarray((p * 255 + 0.5).astype(np.uint8), "RGBA").save(para / f"{c['id']}.webp", quality=88, method=6)
    pontos[c["id"]] = {"cotas": [], **json.loads((de / f"{c['id']}.json").read_text()), "tam": im.size}
(para / "pontos.json").write_text(json.dumps(pontos, indent=0))
