"""Visualizador 3D interativo: um HTML só, com as malhas embutidas (three.js via CDN).

`dados_config(...)` tessela peças, exclusões, casco e tampa de uma configuração;
`gerar(lista, caminho)` grava o HTML a partir de `visualizador_modelo.html`.
Coordenadas em mm, Z para cima, as mesmas da montagem.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import cadquery as cq
import numpy as np

import montagem as mt
import pinagem
from parts import cabos, m2
from parts.common import COLORS, cyl

AQUI = Path(__file__).parent
VENDOR = AQUI.parent.parent / "build" / "vendor" / "three"  # three.js r170 (MIT), baixado fora do git
CDN = "https://cdn.jsdelivr.net/npm/three@0.170.0/"
TOL, ANG = 0.05, 0.3  # tolerâncias de tesselação (mm, rad)
ESCALA = 100  # posições em int16, centésimos de mm


def _b64(a: np.ndarray) -> str:
    return base64.b64encode(a.tobytes()).decode("ascii")


def _malha(shapes, cor):
    ps, ts, off = [], [], 0
    for s in shapes:
        v, t = s.tessellate(TOL, ANG)
        if not t:
            continue
        ps.append(np.array([(p.x, p.y, p.z) for p in v], dtype=np.float64))
        ts.append(np.array(t, dtype=np.int64) + off)
        off += len(v)
    if not ps:
        return None
    p = np.round(np.concatenate(ps) * ESCALA).astype(np.int16)
    t = np.concatenate(ts)
    idx = t.astype(np.uint16) if off < 65536 else t.astype(np.uint32)
    c = list(COLORS[cor]) if isinstance(cor, str) else list(cor)
    return {"cor": c[:3], "a": c[3] if len(c) > 3 else 1.0, "p": _b64(p), "i": _b64(idx), "i32": off >= 65536}


def _objeto(nome, itens, **extra):
    """itens: lista de (shape, cor). Junta por cor para ter poucas malhas."""
    por_cor: dict = {}
    for s, c in itens:
        por_cor.setdefault(c, []).append(s)
    malhas = [m for c, ss in por_cor.items() if (m := _malha(ss, c))]
    return {"nome": nome, "malhas": malhas, **extra}


# peça do modelo → trechos do nome do módulo nas linhas de `pinagem.LIGACAO` (a DEV-KIT recebe todas)
PINAGEM_PECA = {
    "ky023": ("ky-023",), "ky040": ("ky-040",), "funcao_1": ("funções",), "funcao_2": ("funções",),
    "funcao_3": ("funções",), "oled": ("oled",), "mux": ("cd74hc4067", "multiplexador"), "pcm5102": ("gy-pcm5102",),
    "jack_midi": ("pj-324 nº 2",), "jack_audio": ("pj-324 nº 1",), "usbc_painel": ("hw-189",), "mhcd42": ("mh-cd42",),
    "placa_teclas": ("placa perfurada",),
}


def _pinagem() -> list[dict]:
    return [{"m": mod, "s": sinal, "g": list(nomes), "p": list(fw), "n": nota} for mod, sinal, nomes, fw, nota in pinagem.LIGACAO]


def _pinos_da_peca(nome: str) -> list[int]:
    """Índices das linhas de `pinagem.LIGACAO` ligadas a uma peça."""
    if nome == "devkit":
        return list(range(len(pinagem.LIGACAO)))
    chaves = PINAGEM_PECA.get(nome, ())
    return [i for i, (mod, *_) in enumerate(pinagem.LIGACAO) if any(k in mod.lower() for k in chaves)]


def _parafusos(cfg) -> list[dict]:
    """Os parafusos M2 de `cfg.fixacoes` (o modelo só tem as porcas e as cabeças do bloco, na placa perfurada).
    Só para ver: ficam fora da checagem de folgas, porque a rosca passa por dentro da porca."""
    grupos = {"canto": ("parafusos_tampa", True, "fixacao"), "bloco": ("parafusos_bloco", True, "fixacao"),
              "devkit": ("parafusos_devkit", False, "placa")}
    por_obj: dict = {}
    for f in cfg.fixacoes:
        nome, tampa, grupo = grupos[f.nome.split("_")[0]]
        lo, hi = sorted((f.zh, f.ponta))
        ss = por_obj.setdefault((nome, tampa, grupo), [])
        ss.append(cyl(2.0, hi - lo, f.x, f.y, lo))
        if f.sentido < 0:  # de cima: a cabeça fica acima de zh (as do bloco, de baixo, já estão na placa perfurada)
            ss.append(m2.cabeca(f.x, f.y, f.zh))
    out = []
    for (nome, tampa, grupo), ss in por_obj.items():
        b = cq.Compound.makeCompound(ss).BoundingBox()
        n = sum(1 for f in cfg.fixacoes if grupos[f.nome.split("_")[0]][0] == nome)
        Ls = sorted({f.L for f in cfg.fixacoes if grupos[f.nome.split("_")[0]][0] == nome})
        out.append(_objeto(nome, [(s, "metal") for s in ss], tipo="peca", grupo=grupo, tampa=tampa,
                           titulo=f"{n} parafusos M2 × {' / '.join(map(str, Ls))} cabeça panela (ISO 7045)",
                           caixa=[round(v, 2) for v in (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)], exclusoes=[]))
    return out


def dados_config(cfg, pecas, casco, tampa, probs) -> dict:
    ix, iy, iz = cfg.inner
    objs = [
        _objeto("casco", [(casco, "case")], tipo="casco", grupo="gabinete"),
        _objeto("tampa", [(tampa, "case_top")], tipo="tampa", grupo="gabinete"),
    ]
    for spec, p in pecas:
        bb = p.bbox()
        exc = []
        for k, s in p.keepouts.items():
            m = _malha([s], "keepout")
            if m:
                exc.append({"nome": k, **m})
        o = _objeto(
            p.name,
            [(s, c) for _, s, c in p.items],
            tipo="peca",
            grupo=spec.grupo or "outros",
            tampa=bool(spec.tampa),
            titulo=p.spec.title if p.spec else p.name,
            caixa=[round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)],
            exclusoes=exc,
            pinos=_pinos_da_peca(p.name),
        )
        objs.append(o)
    objs += _parafusos(cfg)
    return {
        "nome": cfg.nome,
        "titulo": cfg.titulo,
        "externo": [ix + 2 * mt.WALL, iy + 2 * mt.WALL, mt.FLOOR + iz + mt.LID],
        "cavidade": [ix, iy, iz],
        "piso": -mt.FLOOR,
        "fiacao": cabos.FIACAO,
        "problemas": probs,
        "notas": list(cfg.notas),
        "escala": ESCALA,
        "pinagem": _pinagem(),
        "header": [[n, pinagem.HEADER[n]] for n in sorted(pinagem.HEADER)],
        "objetos": objs,
    }


def gerar(configs: list[dict], caminho: Path) -> Path:
    modelo = (AQUI / "visualizador_modelo.html").read_text(encoding="utf-8")
    # three.js embutido (funciona sem rede) se estiver em build/vendor/three; senão, CDN
    arqs = {f"{CDN}build/three.module.js": VENDOR / "three.module.min.js", f"{CDN}examples/jsm/controls/OrbitControls.js": VENDOR / "OrbitControls.js"}
    if all(a.exists() for a in arqs.values()):
        for url, a in arqs.items():
            modelo = modelo.replace(url, "data:text/javascript;base64," + base64.b64encode(a.read_bytes()).decode("ascii"))
        lic = VENDOR / "LICENSE"
        if lic.exists():  # MIT pede o aviso junto das cópias (o OrbitControls não traz cabeçalho)
            modelo = modelo.replace("<head>", "<head>\n<!-- three.js r170 e OrbitControls embutidos abaixo:\n" + lic.read_text(encoding="utf-8") + "-->", 1)
    dados = json.dumps({"configs": configs}, ensure_ascii=False, separators=(",", ":"))
    caminho.write_text(modelo.replace("/*DADOS*/{}", dados), encoding="utf-8")
    return caminho


if __name__ == "__main__":
    import sys

    import build
    import verificar

    nomes = sys.argv[1:] or list(mt.CONFIGS)
    lista = []
    for n in nomes:
        cfg, pecas, casco, tampa = build.montar(n)
        probs = verificar.checar(pecas, casco, tampa, getattr(cfg, "ignorar", ()))
        lista.append(dados_config(cfg, pecas, casco, tampa, probs))
    out = gerar(lista, build.OUT / "visualizador.html")
    print(out, f"{out.stat().st_size / 1e6:.1f} MB")
