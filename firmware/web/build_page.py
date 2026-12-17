#!/usr/bin/env python3
"""Monta o simulador num HTML só: CSS, JS (cores.js e app.js), o código do worklet e o WebAssembly em base64.

Um arquivo único abre direto no navegador (file://), sem servidor, e o worklet sobe por Blob URL.
Uso: build_page.py <pasta web> <core.wasm> <saída.html>
"""
import base64
import json
import pathlib
import sys

web, wasm, out = (pathlib.Path(a) for a in sys.argv[1:4])
page = (web / "index.html").read_text(encoding="utf-8")
parts = {
    "/*CSS*/": (web / "style.css").read_text(encoding="utf-8"),
    "/*CORES*/": (web / "cores.js").read_text(encoding="utf-8"),
    "/*AUDIO*/": (web / "audio.js").read_text(encoding="utf-8"),
    "/*PALCO*/": (web / "palco.js").read_text(encoding="utf-8"),
    "/*APP*/": (web / "app.js").read_text(encoding="utf-8"),
    "__WASM__": base64.b64encode(wasm.read_bytes()).decode("ascii"),
    "__WORKLET__": json.dumps((web / "worklet.js").read_text(encoding="utf-8")),
}
for marker, text in parts.items():
    if page.count(marker) != 1:
        sys.exit(f"marcador {marker} deve aparecer uma vez em index.html")
    page = page.replace(marker, text)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page, encoding="utf-8")
print(f"{out}: {len(page) // 1024} KiB")
