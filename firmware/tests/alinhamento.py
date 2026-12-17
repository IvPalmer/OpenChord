"""Alinhamento entre o firmware, o simulador e o circuito do modelo 3D (issue #8).

Roda no `make test`, depois dos testes do núcleo. Falha se o 3D mudar e o firmware ou o simulador não
acompanharem:
- `firmware/esp32p4/main/board_pins.h` contra `hardware/cad/pinagem.py` (LIGACAO e HEADER);
- os canais do multiplexador do `Config` (lidos do binário dos testes) contra a nota do SIG na LIGACAO;
- a ordem dos pinos do simulador (`bindings.cpp` e o `PIN` do `app.js`) e o tooltip da USB-C;
- a tabela `TAMPA[7]` do `app.js` contra "Peças" e "Furos dos controles na tampa" de
  `hardware/cad/exports/base/relatorio.md`;
- as legendas do joystick no simulador: vêm das tabelas de cada modo do firmware (`kJoyMaps`), não de
  texto fixo.
  A tampa impressa não tem texto, então não há legenda para comparar com o 3D.

Uso: python3 alinhamento.py <binário test_core>
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "hardware" / "cad"))
import pinagem  # noqa: E402  (só biblioteca padrão)

falhas: list[str] = []
verificacoes = 0


def check(ok: bool, msg: str) -> None:
    global verificacoes
    verificacoes += 1
    if not ok:
        falhas.append(msg)
        print(f"  FALHOU {msg}")


def ler(rel: str) -> str:
    return (RAIZ / rel).read_text(encoding="utf-8")


# --- board_pins.h contra pinagem.py -------------------------------------------------------------

defs = {m[1]: int(m[2]) for m in re.finditer(r"^#define PIN_(\w+) (\d+)", ler("firmware/esp32p4/main/board_pins.h"), re.M)}

for erro in pinagem.conferir():  # o próprio 3D: pinos da LIGACAO contra o HEADER
    check(False, erro)
check(True, "pinagem.conferir")

# Cada linha da LIGACAO com GPIO e os #define do firmware que a implementam, na mesma ordem.
DEFINES = {
    ("CD74HC4067", "S0, S1, S2, S3"): ["MUX_S0", "MUX_S1", "MUX_S2", "MUX_S3"],
    ("CD74HC4067", "SIG"): ["MUX_SIG"],
    ("KY-023", "VRx, VRy"): ["JOY_X", "JOY_Y"],
    ("KY-040", "CLK, DT, SW"): ["ENC_A", "ENC_B", "ENC_SW"],
    ("Funções", "cinza, amarela, vermelha"): ["FN_GRAY", "FN_YELLOW", "FN_RED"],
    ("GY-PCM5102", "BCK, LCK, DIN"): ["PCM_BCK", "PCM_WS", "PCM_DOUT"],
    ("PJ-324 nº 2 (MIDI)", "TX"): ["MIDI_TX"],
    ("PJ-324 nº 1", "contato de chave"): ["JACK_DET"],
    ("OLED + codec", "SDA, SCL"): ["I2C_SDA", "I2C_SCL"],
    ("HW-189", "D−, D+"): ["USB_DM", "USB_DP"],
}
# GPIOs do header que o firmware usa na própria placa, sem fio da LIGACAO.
SO_NA_PLACA = {"PA_CTRL": "GPIO53 liga o amplificador do alto-falante da DEV-KIT"}

usados = set()
for mod, sinal, nomes, _, _ in pinagem.LIGACAO:
    if not nomes[0].startswith("GPIO"):
        continue
    chave = (mod, sinal)
    check(chave in DEFINES, f"LIGACAO {mod} {sinal}: sem #define correspondente no teste")
    if chave not in DEFINES:
        continue
    for nome_gpio, d in zip(nomes, DEFINES[chave]):
        usados.add(d)
        check(d in defs, f"board_pins.h: falta PIN_{d}")
        check(defs.get(d) == int(nome_gpio[4:]), f"PIN_{d} = {defs.get(d)}, LIGACAO {mod} {sinal} = {nome_gpio}")

gpios_header = {int(n[4:]) for n in pinagem.HEADER.values() if n.startswith("GPIO")}
for d, gpio in defs.items():
    if gpio in gpios_header and d not in usados:
        check(d in SO_NA_PLACA, f"PIN_{d} (GPIO{gpio}) está no header mas não na LIGACAO do 3D")

# A tabela "GPIO -> pino" do comentário de board_pins.h.
tabela = re.findall(r"(?<!\w)(\d+)\s*->\s*(\d+)\b", ler("firmware/esp32p4/main/board_pins.h"))
check(len(tabela) >= 22, f"board_pins.h: tabela GPIO -> pino com {len(tabela)} pares")
for gpio, pino in tabela:
    check(pinagem.HEADER.get(int(pino)) == f"GPIO{gpio}",
          f"board_pins.h: GPIO{gpio} -> {pino}, mas o pino {pino} é {pinagem.HEADER.get(int(pino))}")

# --- canais do multiplexador ---------------------------------------------------------------------

cfg = json.loads(subprocess.run([sys.argv[1], "--placa"], capture_output=True, text=True, check=True).stdout)
nota_sig = next(n for mod, s, _, _, n in pinagem.LIGACAO if mod == "CD74HC4067" and s == "SIG")
m = re.search(r"C(\d+)–C(\d+) teclas, C(\d+) bateria, C(\d+) clique do joystick", nota_sig)
check(m is not None, f"nota do SIG no 3D mudou de forma: {nota_sig!r}")
if m:
    a, b, bat, sw = map(int, m.groups())
    check(cfg["teclas"] == list(range(a, b + 1)), f"teclas nos canais {cfg['teclas']}, 3D: C{a}–C{b}")
    check(cfg["bateria"] == bat, f"bateria no C{cfg['bateria']}, 3D: C{bat}")
    check(cfg["clique_joystick"] == sw, f"clique do joystick no C{cfg['clique_joystick']}, 3D: C{sw}")
nota_ky023 = next(n for mod, _, _, _, n in pinagem.LIGACAO if mod == "KY-023")
check(f"C{cfg['clique_joystick']} " in nota_ky023, f"nota do KY-023 no 3D: {nota_ky023!r}")

# --- simulador: ordem dos pinos e tooltip -------------------------------------------------------

app = ler("firmware/web/app.js")
kpins = re.findall(r"PIN_(\w+)", re.search(r"kPins\[\] = \{(.*?)\};", ler("firmware/web/bindings.cpp"), re.S)[1])
js = dict((k, int(v)) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"const PIN = \{(.*?)\};", app, re.S)[1]))
APELIDO = {"SIG": "MUX_SIG", "S0": "MUX_S0", "S1": "MUX_S1", "S2": "MUX_S2", "S3": "MUX_S3", "JACK": "JACK_DET",
           "SDA": "I2C_SDA", "SCL": "I2C_SCL", "PA": "PA_CTRL"}
check(len(js) == len(kpins), f"app.js PIN tem {len(js)} pinos, bindings.cpp {len(kpins)}")
for nome, i in js.items():
    d = APELIDO.get(nome, nome)
    check(i < len(kpins) and kpins[i] == d, f"app.js PIN.{nome} = {i}, mas bindings.cpp kPins[{i}] = "
          f"{kpins[i] if i < len(kpins) else '-'}")
usb = re.search(r"dados no GPIO(\d+)/(\d+)", ler("firmware/web/index.html"))
check(usb is not None and (int(usb[1]), int(usb[2])) == (defs["USB_DM"], defs["USB_DP"]),
      "index.html: o tooltip da USB-C não traz os GPIOs de PIN_USB_DM/DP")

# --- TAMPA[7] do app.js contra o relatório do 3D -------------------------------------------------

rel = ler("hardware/cad/exports/base/relatorio.md")
pecas = {n: tuple(map(float, v)) for n, *v in
         re.findall(r"^- (\w+): x\[(-?[\d.]+), (-?[\d.]+)\] y\[(-?[\d.]+), (-?[\d.]+)\]", rel, re.M)}
furos = {n: (float(x), float(y)) for n, x, y in
         re.findall(r"^- furo (\w+): centro x (-?[\d.]+) y (-?[\d.]+);", rel, re.M)}
check(len(furos) == 7, f"relatório com {len(furos)} furos de controle na tampa, esperava 7")
ext = re.search(r"Externo \*\*([\d,]+) × ([\d,]+) ×", rel)
cav = re.search(r"cavidade ([\d,]+) × ([\d,]+) ×", rel)
num = lambda s: float(s.replace(",", "."))  # noqa: E731
bloco = re.search(r"\n    7: \{(.*?)\n    \},", app, re.S)[1]


def campo(nome: str) -> list[float]:
    return [float(v) for v in re.findall(r"-?[\d.]+", re.search(rf"\b{nome}: (\[[^\]]*\]|[\d.]+)", bloco)[1])]


def centro(peca: str, eixo: int) -> float:
    lo, hi = pecas[peca][2 * eixo], pecas[peca][2 * eixo + 1]
    return round((lo + hi) / 2, 2)


def perto(a: float, b: float, tol: float = 0.051) -> bool:
    return abs(a - b) <= tol


check(perto(campo("w")[0], num(ext[1])), f"TAMPA w = {campo('w')[0]}, 3D externo {ext[1]}")
check(perto(campo("h")[0], num(ext[2])), f"TAMPA h = {campo('h')[0]}, 3D externo {ext[2]}")
check(perto(campo("fundo")[0], num(cav[2]), 0.005), f"TAMPA fundo = {campo('fundo')[0]}, 3D cavidade {cav[2]}")
teclas = re.findall(r"\[([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\]", re.search(r"teclas: \[(.*?)\]\],", bloco, re.S)[0] + "]")
check(len(teclas) == 7, f"TAMPA tem {len(teclas)} teclas")
for i, t in enumerate(teclas):
    check(tuple(map(float, t)) == pecas[f"tecla_{i + 1}"], f"tecla {i + 1}: TAMPA {t}, 3D {pecas[f'tecla_{i + 1}']}")
# Funções, OLED, falante, encoder e joystick: o ponto exato do furo de cada um na tampa.
for i, x in enumerate(campo("fn")):
    fx, fy = furos.get(f"funcao_{i + 1}", (None, None))
    check(fx is not None and perto(x, fx), f"função {i + 1}: x {x}, furo na tampa {fx}")
    check(fy is not None and perto(campo("linha")[0], fy), f"linha das funções {campo('linha')[0]}, furo da funcao_{i + 1} em y {fy}")
ox = furos.get("oled", (None,))[0]
check(ox is not None and perto(campo("oled")[0], ox), f"OLED x {campo('oled')[0]}, centro da janela na tampa {ox}")
jacks = campo("jacks")
check(perto(jacks[0], centro("jack_audio", 0)), f"jack do fone x {jacks[0]}, 3D {centro('jack_audio', 0)}")
check(perto(jacks[1], centro("jack_midi", 0)), f"jack do MIDI x {jacks[1]}, 3D {centro('jack_midi', 0)}")
check(perto(campo("usbc")[0], centro("usbc_painel", 1)), f"USB-C y {campo('usbc')[0]}, 3D {centro('usbc_painel', 1)}")
check(perto(campo("chave")[0], centro("chave", 1)), f"chave y {campo('chave')[0]}, 3D {centro('chave', 1)}")
for nome, peca in (("falante", "alto_falante"), ("encoder", "ky040"), ("joystick", "ky023")):
    x, y = campo(nome)
    fx, fy = furos.get(peca, (None, None))
    check(fx is not None and perto(x, fx) and perto(y, fy), f"{nome} ({x}, {y}), furo na tampa ({fx}, {fy})")

# --- legendas do joystick: do firmware ---------------------------------------------------------
# O simulador mostra as 8 direções do modo do joystick ativo ao passar o mouse no joystick. Elas saem
# das tabelas de cada modo (kJoyMaps em theory.cpp) pela ligação sim_dir_label e pela mensagem 'ready'
# do worklet (joymaps), e não podem estar escritas na página.

theory = ler("firmware/core/theory.cpp")
mapas = re.search(r"kJoyMaps\[kNumJoyMaps\] = \{(.*?)\n\};", theory, re.S)
tabelas = re.findall(r'\{"([^"]*)", "[^"]*", (k\w+)\}', mapas[1]) if mapas else []
check(len(tabelas) >= 2 and tabelas[0] == ("padrao", "kDirLabels"),
      f"theory.cpp: kJoyMaps com {len(tabelas)} modos, esperava o padrão (kDirLabels) primeiro e os outros")
rotulos_por_mapa = {}
for nome, tabela in tabelas:
    bloco = re.search(tabela + r"\[kDirCount\] = \{(.*?)\};", theory, re.S)
    rot = re.findall(r'"([^"]*)"', bloco[1]) if bloco else []
    # O worklet lista os modos até um ↑ vazio: todo modo tem o ↑.
    check(len(rot) == 9 and rot[0] == "" and rot[1] != "",
          f"theory.cpp: {tabela} ({nome}) com {len(rot)} rótulos, esperava o centro vazio, o ↑ e mais 7")
    rotulos_por_mapa[nome] = rot
check(re.search(r"const char\* sim_dir_label\(int map, int dir\) \{[^}]*return joy_label\(map, \(JoyDir\)dir\);",
                ler("firmware/web/bindings.cpp")) is not None, "bindings.cpp: sim_dir_label não devolve joy_label do núcleo")
check(re.search(r"^EXPORTS :=(?:.*\\\n)*.*\bsim_dir_label\b", ler("Makefile"), re.M) is not None,
      "Makefile: sim_dir_label fora dos EXPORTS do WASM")
check(re.search(r"postMessage\(\{ t: 'ready',[^}]*\bjoymaps\b", ler("firmware/web/worklet.js")) is not None,
      "worklet.js: a mensagem 'ready' não leva joymaps")
check(re.search(r"info\.joymaps\[m\]", app) is not None and re.search(r"mapaJoy = d\[DBG\.joyMap\]", app) is not None,
      "app.js: as legendas não vêm de info.joymaps no modo ativo (DBG.joyMap)")
# As legendas do clique do joystick e do MODO mudam com o modo (no LOOP, o transporte): também saem do
# firmware (control_hint), e o texto inicial da página é o do ACORDE.
check(re.search(r"const char\* sim_hint\(int control, int mode\) \{ return control_hint\(control, mode\); \}",
                ler("firmware/web/bindings.cpp")) is not None, "bindings.cpp: sim_hint não devolve control_hint do núcleo")
check(re.search(r"^EXPORTS :=(?:.*\\\n)*.*\bsim_hint\b", ler("Makefile"), re.M) is not None,
      "Makefile: sim_hint fora dos EXPORTS do WASM")
check(re.search(r"postMessage\(\{ t: 'ready',[^}]*\bhints\b", ler("firmware/web/worklet.js")) is not None,
      "worklet.js: a mensagem 'ready' não leva hints")
check(re.search(r"info\.hints && info\.hints\[m\]", app) is not None and "dicasModo(d[DBG.mode])" in app,
      "app.js: as legendas do clique e do MODO não vêm de info.hints no modo ativo (DBG.mode)")
dicas = set(re.findall(r'return "((?:clique|toque)[^"]*)";\n  \}', ler("firmware/core/engine.cpp")))
html = ler("firmware/web/index.html")
for classe, texto in (("dica placa clique", "clique: STOP; com tecla: trava o acorde"),
                      ("dica placa", "toque: próximo modo; + girar: parâmetro do modo")):
    check(texto in dicas and f'<span class="{classe}">{texto}</span>' in html,
          f"index.html: a legenda inicial {texto!r} não é a de control_hint no ACORDE")

pagina = app + ler("firmware/web/index.html")
for nome, rot in rotulos_por_mapa.items():
    for r in rot[1:]:
        if not re.search(r"[A-Za-z]", r):  # 7, 9 e 6 sozinhos aparecem em outros contextos
            continue
        # Do padrão, nem no meio de outro texto; dos outros ("vibrato", "lidio" também aparecem nas
        # explicações da página), não como texto entre aspas.
        escrito = r in pagina if nome == "padrao" else re.search(r"""['"`]""" + re.escape(r) + r"""['"`]""", pagina)
        check(not escrito, f"app.js ou index.html escreve a legenda {r!r} do joystick ({nome}): ela deve vir de theory.cpp")

print(f"alinhamento simulador × circuito: {verificacoes} verificações, {len(falhas)} falhas")
sys.exit(1 if falhas else 0)
