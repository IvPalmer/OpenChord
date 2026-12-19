"""Seções do relatório da base (`exports/base/relatorio.md`): caixa, teclas, chave, portas, torres e parafusos M2,
folgas entre corpos, fios, ordem de montagem e o que não foi verificado."""

from __future__ import annotations

import math
import types

import gabinete as gb
import montagem as mt
import pinagem
import verificar
from parts import knob_encoder as kn_
from parts import m2
from parts import teclas as tc
from parts import waveshare_p4_devkit as dk
from parts.common import box, cyl
from parts.painel import P_PITCH, P_T


def f(v):
    return f"{v:.2f}".replace(".", ",").rstrip("0").rstrip(",")


def f1(v):
    """Com uma casa sempre (folgas: 1,5 e 2,0)."""
    return f"{v:.1f}".replace(".", ",")


def _peca(pecas, nome):
    return next(p for _, p in pecas if p.name == nome)


def _cfg_peca(cfg, nome):
    return next(p for p in cfg.pecas if p.nome == nome)


# ------------------------------------------------------------------ medidas usadas só no relatório
CONECTORES = ("rj45", "usb_a_", "hdr40_", "usbc_", "fpc", "poe_", "jmp_", "spk_", "sh4_", "sh2_", "microsd")


def sobre_conectores(pecas):
    """Para cada conector da DEV-KIT: o que fica acima dele em planta e a folga na vertical."""
    dev = _peca(pecas, "devkit")
    out = []
    for pref in CONECTORES:
        its = [s.BoundingBox() for lb, s, _ in dev.items if lb.startswith(pref) and "lingua" not in lb]
        if not its:
            continue
        best = None
        for cb in its:
            prisma = box(cb.xlen, cb.ylen, 100.0, cb.xmin, cb.ymin, cb.zmax)  # tudo o que fica acima, em planta
            for _, p in pecas:
                if p.name in ("devkit", "porcas_fundo"):
                    continue
                for lb, s, _ in p.items:
                    b = s.BoundingBox()
                    if b.xmax <= cb.xmin or b.xmin >= cb.xmax or b.ymax <= cb.ymin or b.ymin >= cb.ymax or b.zmax <= cb.zmax:
                        continue
                    i = s.intersect(prisma)
                    if i.Volume() > 1e-3:
                        d = i.BoundingBox().zmin - cb.zmax
                        if best is None or d < best[0]:
                            best = (d, f"{p.name}.{lb}")
        out.append((pref.rstrip("_"), best))
    return out


def acesso_parafusos(cfg, pecas):
    """Haste Ø6 no eixo de cada parafuso, do lado da cabeça: menor distância até o que está no caminho. Cantos: tampa
    fechada; DEV-KIT: tampa aberta (só o fundo); bloco: tampa de cabeça para baixo (só o que vai nela)."""
    out = []
    for fx in cfg.fixacoes:
        z0 = fx.zh - fx.sentido * m2.CABECA_K  # face da cabeça do lado da chave
        h = cyl(6.0, 80.0, fx.x, fx.y, z0) if fx.sentido < 0 else cyl(6.0, 80.0, fx.x, fx.y, z0 - 80.0)
        hb = h.BoundingBox()
        best = (99.0, "")
        for sp, p in pecas:
            if fx.nome == "trava_usb_carga" and p.name == "ky023":  # o joystick entra depois, por cima
                continue
            if p.name.startswith("porcas_") or (fx.sentido < 0 and not fx.nome.startswith("canto") and sp.tampa) or (fx.na_tampa and not sp.tampa):
                continue
            for lb, s, _ in p.items:
                bz = s.BoundingBox()
                if (p.name == "devkit" and lb == "pcb") or lb == "cabeca_parafuso" or (bz.zmin >= z0 if fx.sentido > 0 else bz.zmax <= z0):
                    continue  # só o que fica do lado da chave de fenda
                if verificar.bb_dist(bz, hb) < best[0]:
                    dd = verificar.dist(s, h)
                    if 0 <= dd < best[0]:
                        best = (dd, f"{p.name}.{lb}")
        out.append((fx, best[0], best[1]))
    return out


def acesso_solda(pecas):
    """Menor distância de um terminal sob a placa perfurada (chaves e resistores) até uma cabeça de parafuso ou o 33 Ω."""
    pl, ch = _peca(pecas, "placa_teclas"), _peca(pecas, "chaves_teclas")
    obs = [(lb, s) for lb, s, _ in pl.items if lb in ("r33_3w", "cabeca_parafuso")]
    yr = [(s.BoundingBox().ymin + s.BoundingBox().ymax) / 2 for lb, s in obs if lb == "r33_3w"]
    best = (99.0, "")
    for dono, p in (("chave", ch), ("resistor", pl)):
        for lb, s, _ in p.items:
            bb = s.BoundingBox()
            if lb != "terminal" or any(abs((bb.ymin + bb.ymax) / 2 - y) < 0.3 for y in yr):
                continue  # os terminais do próprio 33 Ω
            for lo, o in obs:
                if verificar.bb_dist(bb, o.BoundingBox()) < best[0]:
                    dd = verificar.dist(s, o)
                    if 0 <= dd < best[0]:
                        best = (dd, f"terminal de {dono} × {lo}")
    return best


# ------------------------------------------------------------------ seções
def _caixa(cfg):
    ix, iy, iz = cfg.inner
    lay = cfg.bloco_lay
    return [
        "## Caixa", "",
        f"- Externo **{f(ix + 2 * mt.WALL)} × {f(iy + 2 * mt.WALL)} × {f(iz + mt.LID + mt.FLOOR)}** (L × P × A); cavidade "
        f"{f(ix)} × {f(iy)} × {f(iz)}.",
        f"- Largura: joystick + 2,0 + placa perfurada ({f(lay.placa_x[1] - lay.placa_x[0])}); a parede da direita vem da "
        f"RJ45, à direita da tecla 6 ({f(round(cfg.rj_gx, 2))} de lado da carcaça de baixo dela, 2,0 na diagonal), com a "
        f"DEV-KIT e as portas a {f(mt.GAP)} da parede.",
        f"- Fundo: torres da frente do bloco a 2,0 da parede; bloco de capas {f(lay.ymax)}; atrás dele, as torres de trás "
        f"do bloco (Ø{f(m2.TORRE_D)}, 2,0 de cada lado) e a fileira das funções com {f(mt.FIOS_FUNCOES)} de fiação até a parede.",
        f"- Altura: placa perfurada a {f(tc.PLACA_Z)} (0,35 acima do topo da RJ45, que fica ao lado da tecla 6, não "
        f"embaixo), a chave MX e a capa: topo da tampa a {f(iz + mt.LID)} do chão interno.", "",
    ]


# Controles com furo na tampa, na ordem do relatório; o nome é o do recorte (`build.recortes`).
FUROS_TAMPA = (("ky023", "joystick"), ("ky040", "encoder"), ("alto_falante", "alto-falante (grade)"),
               ("funcao_1", "botão cinza"), ("funcao_2", "botão amarelo"), ("funcao_3", "botão vermelho"),
               ("oled", "janela do OLED"))


def furos_tampa(cfg, pecas) -> list[tuple[str, str, float, float, float, float, str]]:
    """(nome, rótulo, x, y, largura, fundo, forma) do furo de cada controle na tampa, pela caixa do próprio
    recorte: o centro de um furo, de uma janela ou da grade simétrica do alto-falante."""
    import build  # build importa este módulo

    rs = {r.nome: r for r in build.recortes(cfg, pecas)[0] if r.alvo == "tampa"}
    out = []
    for nome, rotulo in FUROS_TAMPA:
        b = rs[nome].solido.BoundingBox()
        sol = rs[nome].solido
        forma = "grade" if len(sol.Solids()) > 1 else "furo" if len(sol.Faces()) == 3 else "janela"  # cilindro: 3 faces
        out.append((nome, rotulo, round(b.center.x, 2), round(b.center.y, 2), round(b.xlen, 2), round(b.ylen, 2), forma))
    return out


def _furos_tampa(cfg, pecas):
    linhas = ["## Furos dos controles na tampa (centro, nas coordenadas da cavidade)", "",
              "Pelo recorte de cada controle: x da parede da esquerda, y da parede da frente, em mm (as mesmas da "
              "lista de peças). O teste `firmware/tests/alinhamento.py` compara o desenho do simulador com estes "
              "centros.", ""]
    for nome, rotulo, x, y, lx, ly, forma in furos_tampa(cfg, pecas):
        tam = f"Ø {lx:.2f}" if forma == "furo" else f"{lx:.2f} × {ly:.2f}"
        linhas.append(f"- furo {nome}: centro x {x:.2f} y {y:.2f}; {forma} {tam} ({rotulo})")
    return linhas + [""]


def _teclas(cfg, pecas):
    lay, zt = cfg.bloco_lay, cfg.bloco_zt
    x0, y0 = cfg.bloco_xy
    u = 19.05
    c2u = tc.canto(2 * u - (u - tc.CAPA_1U), tc.CAPA_1U)
    cf = tc.canto(lay.teclas[1].w, lay.teclas[1].dp)
    lin = []
    for gr in tc.GRAUS:
        k = lay.teclas[gr]
        topo = max(s.BoundingBox().zmax for lb, s, _ in _peca(pecas, f"tecla_{gr}").items if lb == "capa") - zt
        lin.append(f"| {gr} | {f(k.w)} × {f(k.dp)} | {f(round(x0 + k.sx, 2))}, {f(round(y0 + k.sy, 2))} | {k.rot}° | {f(round(topo, 2))} |")
    return [
        "## Teclas: bloco MX (arranjo v2l)", "",
        "| Grau | Capa (L × P) | Haste (x, y) | Giro da chave | Topo acima da tampa |", "| --- | --- | --- | --- | --- |",
        *lin, "",
        f"- **Grade:** passo de {f(tc.PASSO)} (9 furos, 1,2u) entre as hastes da frente; {f(tc.FILEIRAS)} (12 furos) "
        "entre as fileiras: as duas fileiras caem na grade de 2,54 da placa perfurada (a base anterior tinha as fileiras "
        "a 22,0, fora dela). A 2 e a 6 têm a haste no centro, a 2 e a 25 furos da 1; a 4, a 13,5 furos (meio furo em X). "
        "Os dois terminais de uma MX ficam a 6,35 (2,5 furos) um do outro, então em cada chave um deles cai entre dois "
        "furos (na 4, o outro), e o pino central (Ø3,85) pede furo de 4,0: a placa é furada para as chaves. Os resistores "
        "ficam na grade.",
        f"- **Canto até a haste:** {f(round(cf, 2))} na capa da frente e nas de trás largas, abaixo do de uma 2u comum "
        f"({f(round(c2u, 2))}), onde a Cherry põe nivelador: {f(round(100 * cf / c2u, 1))} %. **Risco:** imprimir uma capa da "
        "frente e uma de trás larga e apertar no canto antes das 7.",
        f"- Capas com {f(tc.VAO)} entre vizinhas num poço só da tampa; placa das chaves de {f(tc.MX_PLACA_T)} em PETG "
        f"preto; placa perfurada de {f(lay.placa_x[1] - lay.placa_x[0])} × {f(lay.placa_y[1] - lay.placa_y[0])}, cortada de "
        "uma 8 × 12 (deitada), com recorte sobre a RJ45 e as USB-A a 2,0.",
        "- 9 pull-ups de 10 kΩ deitados entre as carcaças das fileiras (4 furos à frente e 6 atrás de cada haste da frente: "
        "7 teclas e o contato do jack nº 1; o 9º, do clique do joystick, 4 furos atrás da haste da 1); 2× 100 kΩ, 10 Ω e "
        "5,1 kΩ na borda da frente; o 33 Ω 3 W por baixo, sobre o multiplexador.", "",
    ]


def _chave(cfg, pecas):
    zt = cfg.bloco_zt
    g = tc.geo(zt)
    fund = []
    for c_ in (3.2, tc.CURSO, 3.8, tc.MX_CURSO):
        pc = dict((p.name, p) for _, p in tc.afundar(pecas, c_))
        caps = [[s for lb, s, _ in pc[f"tecla_{gr}"].items if lb == "capa"][0].BoundingBox() for gr in (1, 2)]
        saia = min(b.zmin for b in caps) - g.P
        nota = " (nominal)" if c_ == tc.CURSO else (" (padrão MX, para comparar)" if c_ == tc.MX_CURSO else "")
        fund.append(f"| {f(c_)}{nota} | {f(round(saia, 2))} | {f(round(caps[0].zmax - zt, 2))} | {f(round(caps[1].zmax - zt, 2))} |")
    return [
        "## Chave: Redragon Tiger A118L-PC", "",
        "- Compra ainda não confirmada pelo operador.",
        "- **Do vendedor (Amazon B0FQYZDMXK, não verificado):** haste em cruz MX, linear, 3 pinos (sem pinos plásticos de "
        "fixação), POM, lente difusora para LED SMD, 50 ± 5 gf (60 gf no fim), curso total 3,5 ± 0,3, pré-curso 2,0 ± 0,5.",
        f"- **Fixação:** placa de {f(tc.MX_PLACA_T)} com recorte de {f(tc.MX_RECORTE)}, o padrão MX (Cherry e Gateron). Os "
        "3 pinos (pino central e 2 terminais) entram na placa perfurada nas posições do padrão MX.",
        f"- **Fim do curso (medido nas capas do modelo):** a capa é desenhada para {f(tc.MX_CURSO)}; com {f(tc.CURSO)} ela "
        "para mais alto:", "",
        "| Curso | Capa até a placa das chaves | Topo da frente acima da tampa | Topo de trás acima da tampa |",
        "| --- | --- | --- | --- |", *fund, "",
        "- **Medidas da chave:** as do padrão MX (desenhos da Cherry e da Gateron; tabela `chave_mx` do plano). A Redragon "
        "não publica desenho: não medido; medir na peça quando chegar. A posição dos 3 pinos: não verificado; segue o "
        "padrão MX pela descrição do vendedor.", "",
    ]


def _portas(cfg, pecas):
    conn = sobre_conectores(pecas)
    return [
        "## DEV-KIT e portas", "",
        "- RJ45 e as duas USB-A nas aberturas da parede da direita (corpo de cada porta + 0,25 por lado); USB-C de dados e "
        "carga pela HW-189 na parede da esquerda; UART, microSD e o SH1.0 de 5 V por dentro (tampa aberta).",
        "- O que fica acima de cada conector da DEV-KIT (em planta) e a folga na vertical:", "",
        "| Conector | Acima dele | Folga na vertical |", "| --- | --- | --- |",
        *[f"| {n} | `{b[1]}` | {f(round(b[0], 2))} |" if b else f"| {n} | nada | — |" for n, b in conn], "",
        "A tabela só olha as peças; do casco, só a torre suspensa passa sobre um conector (a USB-A de trás, 2,0 acima; "
        "seção seguinte).", "",
    ]


def _fixacao(cfg, pecas):
    ix, iy, iz = cfg.inner
    zt_t = gb.topo_torre(cfg)
    d = _cfg_peca(cfg, "devkit")
    zu = d.z + dk.PCB_T + dk.USBA_TOP
    rt = gb.BOSS_D / 2
    lin = ["## Torres e parafusos", ""]
    for i, zs in cfg.suspensas.items():
        x, y = cfg.torres[i]
        fx = next(f_ for f_ in cfg.fixacoes if f_.nome == f"canto_{i + 1}")
        eng, passa = fx.rosca()
        bloco = gb.torre_suspensa(cfg, x, y, zs).intersect(box(ix, iy, iz, 0, 0, 0))
        perto = min(((verificar.dist(s, bloco), f"{p.name}.{lb}") for _, p in pecas if not p.name.startswith("porcas_")
                     for lb, s, _ in p.items if verificar.bb_dist(s.BoundingBox(), bloco.BoundingBox()) < 4.0), default=(99.0, "nada"))
        # o fundo que uma torre inteira pediria: 2,0 das USB-A e do canto da PCB
        cx = dk.LEN_OVER_PORTS + mt.GAP - dk.PCB_L + dk.PCB_R - mt.TORRE_C
        dt = max(d.y + dk.USBA_Y1 + dk.USBA_PITCH + dk.USBA_W / 2 + mt.FOLGA_ALVO + rt + mt.TORRE_C,
                 d.y + dk.PCB_W - dk.PCB_R + math.sqrt((dk.PCB_R + rt + mt.FOLGA_ALVO) ** 2 - cx ** 2) + mt.TORRE_C)
        mais8 = fx.zh - 8 - zu
        lin += [
            f"- **Tampa:** 4 M2 de cima, nos cantos, com o centro a {f(mt.TORRE_C)} das paredes de dentro, até porcas presas "
            "nas torres do casco.",
            f"- **Torre suspensa (canto {i + 1}, x {f(x)}, y {f(y)}):** o canto fica sobre a USB-A de trás e o canto da DEV-KIT. "
            f"Uma torre do fundo ali, a 2,0 das USB-A e do canto da PCB, pediria {f(round(dt, 2))} de fundo na cavidade "
            f"(+{f(round(dt - iy, 2))}). A torre é só a parte de cima: a torre Ø{f(gb.BOSS_D)} e o quadrante até as duas "
            f"paredes, de z {f(zs)} a {f(zt_t)} ({f(round(zt_t - zs, 2))}), fundida nelas. A face de baixo fica "
            f"{f(round(perto[0], 2))} acima de `{perto[1]}` (topo das USB-A em z {f(round(zu, 2))}).",
            f"  - Porca num sextavado com piso de {f(gb.PISO_SUSPENSA)} e rasgo para dentro da caixa; entre a porca e o topo "
            f"da torre, {f(round(zt_t - fx.zn - m2.PORCA_M - 0.1, 2))} de plástico (nas outras torres, 1,5). Parafuso "
            f"**M2 × {fx.L}**: rosca dentro da porca {f(round(eng, 2))} (a porca inteira, {f(round(eng / m2.PASSO))} fios), "
            f"a ponta {f(round(passa, 2))} abaixo da porca e {f(round(fx.ponta - zs, 2))} acima da face de baixo da torre: "
            f"não sai dela. Um M2 × 8 desceria a {f(round(mais8, 2))} das USB-A.",
            "  - Imprimir com suporte só embaixo dela (balanço de 8 × 8 preso em duas paredes; o fundo da caixa fica livre "
            "ali). Não cabe rampa de 45°: logo abaixo estão a USB-A e a abertura dela na parede.",
        ]
    lay = cfg.bloco_lay
    lin += [
        f"- **Bloco:** 4 torres Ø{f(m2.TORRE_D)} na tampa: 2 na frente (x {f(lay.postes[0][0])} e {f(lay.postes[1][0])} do "
        f"bloco, entre os resistores da borda) e 2 atrás (x {f(lay.postes[2][0])} e {f(lay.postes[3][0])}, à direita da "
        "descida dos fios e à esquerda da OLED); M2 × 10 de baixo, pela placa perfurada e pela placa das chaves.",
        f"- **DEV-KIT:** 4 pilares Ø{f(m2.TORRE_D)} de {f(mt.STANDOFF)}, com a porca por baixo; M2 × 6 de cima.", "",
    ]
    grupos = {}
    for fx in cfg.fixacoes:
        grupos.setdefault((fx.L, fx.onde), []).append(fx)
    lin += [
        "### Parafusos e porcas (só M2 do kit)", "",
        f"Parafuso M2 cabeça panela Phillips (ISO 7045: cabeça Ø{f(m2.CABECA_D)} × {f(m2.CABECA_K)}) e porca sextavada M2 "
        f"(ISO 4032: s = {f(m2.PORCA_S)}, m = {f(m2.PORCA_M)}; passo {f(m2.PASSO)}, ISO 261). Cada porca fica num sextavado "
        f"impresso de {f(m2.BOLSO_S)} com rasgo de lado: entra de lado com pinça, não gira e não cai.", "",
        "| Parafuso | Qtd. | Onde | Sentido | Pilha presa (da cabeça à porca) | Rosca dentro da porca | Passa da porca |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    usados = {}
    for (L, onde), v in grupos.items():
        eng, passa = v[0].rosca()
        ok = "a porca inteira" if eng >= m2.PORCA_M - 1e-6 else "**menos que a porca**"
        lin.append(f"| M2 × {L} | {len(v)} | {onde} | {'de cima' if v[0].sentido < 0 else 'de baixo'} | {v[0].pilha} | "
                   f"{f(eng)} ({ok}) | {f(round(passa, 2))} ({f(round(passa / m2.PASSO, 1))} fios) |")
        usados[L] = usados.get(L, 0) + len(v)
    fora = [L for L in usados if L not in m2.KIT or usados[L] > m2.KIT_N]
    lin += ["", "**Kit:** " + "; ".join(f"M2 × {L}: {usados.get(L, 0)} de {m2.KIT_N}" for L in m2.KIT)
            + f"; porcas: {len(cfg.fixacoes)} de {m2.PORCAS_N}." + (f" **Fora do kit: {fora}.**" if fora else ""), "",
            "Sem M2: DEV-KIT com furos Ø3,0 (para M2,5): o M2 passa com 0,5 de folga por lado e a cabeça apoia num anel de "
            "0,5 (uma arruela M2, fora do kit, daria mais apoio). Encoder e jacks pelas porcas das próprias buchas; gangorra "
            "de pressão. HW-189, MH-CD42, PCM5102 e TDA1308 entram sob um ressalto do fundo e levam uma trava impressa; "
            "joystick e multiplexador, parafuso nos furos da própria placa; LiPo numa baia com duas travas; funções, OLED e "
            "alto-falante, molduras aparafusadas na tampa (`suportes.py`). Nenhuma peça usa fita nem cola.", ""]
    par = acesso_parafusos(cfg, pecas)
    sol = acesso_solda(pecas)
    lin += ["### Montagem à mão", "",
            f"- **Soldas sob a placa perfurada:** o mais perto de um terminal é {sol[1]}, a {f(round(sol[0], 2))}.",
            "- **Chave de fenda** (do eixo do parafuso até o que está mais perto no caminho; cantos com a tampa fechada, "
            "DEV-KIT com a tampa aberta, bloco com a tampa de cabeça para baixo):",
            *[f"  - {fx.nome} (x {f(round(fx.x, 2))}, y {f(round(fx.y, 2))}): " + (f"{f(round(dd + 3.0, 2))} até `{o}`" if o else "livre")
              for fx, dd, o in par], ""]
    return lin


def _folgas(cfg, medidas):
    baixo = sorted(((v[0], a, b, v) for (a, b), v in medidas.items() if v[0] < mt.FOLGA_ALVO), key=lambda t: t[0])
    capas = [t for t in baixo if verificar.excecao(t[1], t[2]) and "tecla_" in t[1] + t[2] and "lipo" not in t[1] + t[2]]
    lin = [
        "## Folgas entre corpos", "",
        f"Mínima {f1(mt.FOLGA_MIN)}, alvo {f1(mt.FOLGA_ALVO)}; medida sólido a sólido (OCCT), em repouso e com as teclas no "
        "fundo; paredes, tampa, torres dos cantos, torres da tampa, reserva de inchaço da LiPo, RJ45 e USB-A entram como "
        "corpos à parte. Pares abaixo do alvo:", "",
        "| Par | Folga | Por quê |", "| --- | --- | --- |",
    ]
    if capas:
        lin.append(f"| capa × capa e capa × poço da tampa ({len(capas)} pares) | {f(min(t[0] for t in capas))} | "
                   f"{verificar.excecao('tecla_', 'tecla_')} |")
    for dd, a, b, v in baixo:
        if (dd, a, b, v) in capas:
            continue
        why = verificar.excecao(a, b) or ("suporte impresso, parado: mínima 0,4" if verificar.de_suporte(a, b) and dd >= verificar.MIN_SUPORTE else "**abaixo da mínima**" if dd < mt.FOLGA_MIN else f"entre {f1(mt.FOLGA_MIN)} e {f1(mt.FOLGA_ALVO)}")
        lin.append(f"| `{a}.{v[1]}` × `{b}.{v[2]}` | {f1(dd) if abs(dd - round(dd, 1)) < 0.005 else f(round(dd, 2))}{' (tecla no fundo)' if v[3] == 'fundo' else ''} | {why} |")
    return lin + [""]


def _fios(cfg):
    a1 = math.pi / 4 * mt.FIO_D ** 2
    dx0, dx1, dy0, dy1, *_ = cfg.fios["descida"]
    fx0, fx1, fy0, fy1, fz0, fz1 = cfg.fios["faixa"]
    jx0, jx1, jy0, jy1, jz0, jz1 = cfg.fios["joystick"]
    nb, nt, nj, nm = int(mt.FIOS_BLOCO), int(mt.FIOS_TAMPA), int(mt.FIOS_JOYSTICK), int(mt.FIOS_MUX)

    def pede(n):
        return f"{f(round(n * a1 / mt.OCUPACAO, 1))} mm²"
    return [
        "## Fios", "",
        f"Fio 26 AWG de silicone, Ø{f(mt.FIO_D)} (não verificado), {f(round(a1, 2))} mm²; ocupação do feixe "
        f"{f(mt.OCUPACAO)} (não verificado). Os três canais são exclusões na checagem.", "",
        "| Feixe | Fios | Área pedida | Onde passa | Área livre |", "| --- | --- | --- | --- | --- |",
        f"| Joystick → placa perfurada (VRx, VRy, SW, 3V3, GND) | {nj} | {pede(nj)} | pinos para a frente, junto da parede "
        f"(`fios_joystick`), x {f(round(jx0, 2))}–{f(round(jx1, 2))}, y {f(round(jy0, 2))}–{f(round(jy1, 2))}, z "
        f"{f(round(jz0, 2))}–{f(round(jz1, 2))}, acima do TDA1308 | {f(round((jy1 - jy0) * (jz1 - jz0), 1))} mm² de seção |",
        f"| Placa perfurada → multiplexador (7 teclas e o clique em C0–C6 e C15, 3V3, GND, VRx e VRy) | {nb} | {pede(nb)} | "
        f"descida atrás da placa perfurada (`fios_bloco_descida`), x {f(round(dx0, 2))}–{f(round(dx1, 2))}, sobre o "
        f"multiplexador | {f(round((dx1 - dx0) * (dy1 - dy0)))} mm² em planta |",
        f"| Tampa → header (OLED 4, funções 5, encoder 5, alto-falante 2) | {nt} | {pede(nt)} | "
        f"faixa sob as funções (`fios_tampa_faixa`), x {f(round(fx0, 2))}–{f(round(fx1, 2))}, y {f(round(fy0, 2))}–"
        f"{f(round(fy1, 2))}, z {f(round(fz0, 2))}–{f(round(fz1, 2))} | {f(round((fy1 - fy0) * (fz1 - fz0)))} mm² de seção |",
        f"| Multiplexador → header (S0–S3, SIG, 3V3, GND, VRx, VRy) | {nm} | {pede(nm)} | pelo fundo, por cima da borda "
        "esquerda da DEV-KIT (sem canal modelado) | — |",
        "",
        "Os 5 fios do joystick vão à placa perfurada, 2,0 ao lado dele, e não entram na faixa da tampa. O clique vai ao C15 do "
        "multiplexador com o pull-up de 10 kΩ na placa perfurada (sem o pull-up interno do GPIO atrás do multiplexador); "
        "os eixos descem com o feixe da placa e seguem com os fios do multiplexador até os pinos 11 e 12.", "",
    ]


def _pinagem():
    return [
        "## Pinagem (header de 40 pinos)", "",
        "Proposta do firmware (PR #6, `board_pins.h`), conferida pino a pino contra a imagem \"Pin Definitions\" da "
        "DEV-KIT (`pinagem.py`; a checagem acusa o que não bater). Conferir a serigrafia da placa antes de soldar.", "",
        *pinagem.tabela(), "",
    ]


def _montagem(cfg):
    n8 = sum(1 for fx in cfg.fixacoes if fx.nome.startswith("canto") and fx.L == 8)
    sus = [fx for fx in cfg.fixacoes if fx.onde.startswith("torre suspensa")]
    g = tc.geo(cfg.bloco_zt)
    kn = mt.knob_medidas(cfg.bloco_zt)
    return [
        "## Ordem de montagem", "",
        "1. Imprimir caixa (suporte só sob a torre suspensa), tampa, placa das chaves (PETG preto), as 7 capas e 4 "
        f"espaçadores (`espacador.stl`: Ø{f(tc.ESP_D)} × {f(g.P - tc.MX_PLACA_T - g.zp)}, furo {f(tc.ESP_FURO)}, entre a "
        "placa perfurada e a placa das chaves) e o knob do encoder (`knob_encoder.stl`: Ø"
        f"{f(kn_.D)} × {f(kn['altura'])}, de cabeça para baixo, sem suporte); antes, uma capa da frente e uma de trás "
        "larga para o teste do canto, e o knob para testar o encaixe no eixo.",
        f"2. Porcas M2 nos sextavados, de lado, com pinça ({len(cfg.fixacoes)} ao todo): as do casco (torres dos cantos, a suspensa "
        "pela esquerda, pilares da DEV-KIT, postes do joystick, do multiplexador e das travas) e as das torres da tampa.",
        "3. Placa perfurada: 9 × 10 kΩ, os 4 da borda da frente e o 33 Ω por baixo; chaves na placa das chaves, descer a "
        f"perfurada, virar e soldar; soldar os {int(mt.FIOS_BLOCO)} fios que descem (compridos, até o multiplexador) e os "
        f"{int(mt.FIOS_JOYSTICK)} do joystick.",
        "4. Fundo, cada peça com os fios já soldados: HW-189 e MH-CD42 sob os ressaltos e a `trava_usb_carga` sobre os "
        "dois (M2 × 8); TDA1308 e `trava_tda` (M2 × 8, a trava corre ±1,5 até encostar na placa); PCM5102 e `trava_pcm` "
        "(M2 × 8); multiplexador nos dois postes (2 × M2 × 6); joystick nos quatro postes, por cima do USB-C e do MH-CD42 "
        "(4 × M2 × 12); LiPo na baia, sem ligar, e as duas `trava_lipo` (2 × M2 × 12); gangorra e jacks com as porcas.",
        f"5. DEV-KIT de cima nos pilares (4 × M2 × 6), portas nas aberturas da parede da direita; os {int(mt.FIOS_MUX)} fios "
        "do multiplexador ao header (pinagem acima). Joystick, encoder, funções, OLED, multiplexador e placa perfurada no "
        "3V3 (pino 1 ou 17), nunca no 5 V.",
        "6. Tampa de cabeça para baixo: encoder no encaixe, com a porca da bucha por cima da tampa (o eixo fica inteiro); "
        "alto-falante entre as cantoneiras e a `travessa_som` (2 × M2 × 8); as três funções com as teclas e a "
        "`bandeja_funcoes` (4 × M2 × 10); OLED e a `moldura_oled` (2 × M2 × 6); o bloco nas torres, 4 × M2 × 10 pela placa "
        "perfurada.",
        "7. Tampa em pé atrás da caixa: fios da tampa pela faixa até o header; os do bloco descem atrás da placa até o "
        "multiplexador; LiPo no MH-CD42.",
        f"8. Fechar a tampa: {n8} × M2 × 8 nos cantos" + "".join(f" e 1 × M2 × {fx.L} no {fx.nome.replace('_', ' ')} (torre suspensa)"
                                                              for fx in sus) + f"; encaixar as capas e o knob, com a saia a {f(kn_.FOLGA_PORCA)} da porca do encoder "
        f"(o clique desce até {f(kn_.CURSO)}).", "",
    ]


def _nao_verificado(cfg):
    return [
        "## Não verificado", "",
        "- O canto das capas (99 % do de uma 2u): teste com a capa impressa.",
        f"- Torre suspensa: o balanço e o piso de {f(gb.PISO_SUSPENSA)} impressos com suporte; o aperto do parafuso sobre "
        "pouco mais de 1 de plástico (conferir na primeira caixa).",
        "- Medidas da Redragon: as do padrão MX, não medidas; medir na peça quando chegar.",
        "- Medidas dos módulos sem desenho (multiplexador, TDA1308, MH-CD42, HW-189, PCM5102), o diâmetro do fio e a "
        "ocupação do feixe.",
        "- Pinagem: os números de pino seguem a imagem \"Pin Definitions\"; conferir na serigrafia, e o 5 V com multímetro.",
        "- Aberturas da RJ45 e das USB-A: do tamanho do corpo de cada porta + 0,25 por lado; conferir com o plugue.",
        "- A lista inteira está na tabela gerada do plano (`docs/plans/2026-12-15-modelo-3d.md`).", "",
    ]


def secoes(cfg, pecas, medidas):
    return (_caixa(cfg) + _teclas(cfg, pecas) + _furos_tampa(cfg, pecas) + _chave(cfg, pecas) + _portas(cfg, pecas) + _fixacao(cfg, pecas)
            + _folgas(cfg, medidas) + _fios(cfg) + _pinagem() + _montagem(cfg) + _nao_verificado(cfg))
