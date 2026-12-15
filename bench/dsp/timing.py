"""Converte os traços do emulador em ciclos estimados por amostra.

ESP32-P4: modelo próprio de núcleo em ordem, uma instrução por ciclo, com placar de
dependências. Os parâmetros são calibrados contra os ciclos publicados do esp-dsp no P4
(dotprod, FIR e biquad ANSI e o biquad em assembly).
Cortex-M7 (Daisy): llvm-mca com o modelo de pipeline do Cortex-M7 que vem no LLVM,
aplicado ao traço dinâmico de um bloco.

Uso: build/venv/bin/python bench/dsp/timing.py  (depois de trace.py m7 e trace.py p4)
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "build" / "bench"
LLVM = Path("/opt/homebrew/opt/llvm/bin")
BLOCK = 48

# Ciclos publicados no ESP32-P4 (esp-dsp, docs/en/esp-dsp-benchmarks.rst, coluna "ANSI Risc-V", O2).
P4_PUBLISHED = {"dotprod_256": 1563 / 256, "biquad_1024": 21544 / 1024,
                "fir_1024x256": 1606552 / 1024}


# ------------------------------------------------------------------ desmontagem
def disasm(target):
    table = {}
    for line in (B / f"{target}.dis").read_text().splitlines():
        m = re.match(r"\s*([0-9a-f]{8}):\s+(\S+)\s*(.*)$", line)
        if m:
            table[int(m.group(1), 16)] = (m.group(2), m.group(3).strip())
    return table


# ------------------------------------------------------------------ modelo do P4
XREG = {"zero", "ra", "sp", "gp", "tp", "fp"} | {f"t{i}" for i in range(7)} | \
    {f"s{i}" for i in range(12)} | {f"a{i}" for i in range(8)}
FREG = {f"ft{i}" for i in range(12)} | {f"fs{i}" for i in range(12)} | {f"fa{i}" for i in range(8)}
REGS = XREG | FREG
BRANCH = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "bltz", "bgez", "blez",
          "bgtz", "bgt", "ble", "bgtu", "bleu"}
JUMP = {"j", "jal", "jr", "jalr", "ret", "call", "tail"}
LOAD = {"lb", "lbu", "lh", "lhu", "lw", "flw"}
STORE = {"sb", "sh", "sw", "fsw"}


def decode_rv(mn, ops):
    regs = [o for o in re.split(r"[,\s()]+", ops) if o in REGS]
    if mn in STORE or mn in BRANCH:
        return None, regs, mn
    if mn in JUMP:
        dest = "ra" if mn in ("jal", "call") or (mn == "jalr" and len(regs) == 1) else None
        return dest, [r for r in regs if r != "ra"] if mn != "ret" else ["ra"], mn
    if not regs:
        return None, [], mn
    return regs[0], regs[1:], mn


def rv_latency(mn, p):
    if mn in LOAD:
        return p["load"]
    if mn.startswith("fdiv") or mn.startswith("fsqrt"):
        return p["fdiv"]
    if mn.startswith(("div", "rem")):
        return p["idiv"]
    if mn.startswith("mul"):
        return p["imul"]
    if mn.startswith(("fsgnj", "fmv.s", "fneg", "fabs")):
        return p["fmove"]
    if mn.startswith(("fcvt", "fmv.x", "fmv.w", "feq", "flt", "fle", "fclass")):
        return p["fconv"]  # conversões e comparações: a calibração não as exercita
    if mn.startswith("f"):
        return p["fp"]
    return 1


def p4_cycles(trace, dis, p):
    ready = {}
    t = 0  # ciclo em que a próxima instrução pode ser emitida
    for i, addr in enumerate(trace):
        mn, ops = dis[addr]
        dest, srcs, _ = decode_rv(mn, ops)
        issue = max([t] + [ready.get(r, 0) for r in srcs])
        lat = rv_latency(mn, p)
        if mn.startswith(("fdiv", "fsqrt", "div", "rem")):
            t = issue + lat  # unidade não encadeada: bloqueia a emissão
        else:
            t = issue + 1
        if dest and dest != "zero":
            ready[dest] = issue + lat
        nxt = trace[i + 1] if i + 1 < len(trace) else None
        size = 2 if (nxt is not None and nxt == addr + 2) else 4
        if (mn in BRANCH or mn in JUMP) and nxt is not None and nxt != addr + size and nxt != addr + 4:
            t += p["taken"]
    return t


# Hipóteses de parâmetros (ciclos). "fp" = 3 vem do biquad em assembly do esp-dsp (15,03 ciclos
# por amostra para 11 instruções só fecha com latência 3). fdiv, div e mul não são publicados.
P4_PARAMS = {
    # load 1 e desvio previsto sem custo reproduzem os ciclos publicados de dotprod e FIR ANSI.
    "calibrado": {"load": 1, "taken": 0, "fp": 3, "fmove": 1, "fconv": 3, "fdiv": 10, "idiv": 10,
                  "imul": 1},
    "conservador": {"load": 2, "taken": 1, "fp": 3, "fmove": 3, "fconv": 6, "fdiv": 20, "idiv": 34,
                    "imul": 2},
}

# ------------------------------------------------------------------ Cortex-M7 via llvm-mca
COND = r"(eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)"


def m7_asm(trace, dis):
    # O emulador não reporta as instruções falsas de um bloco IT, mas o M7 as emite mesmo
    # assim: cada bloco IT entra inteiro, como está no binário. O llvm-mca não aceita o IT
    # nem instruções predicadas fora dele, então o IT sai e as predicadas perdem a condição
    # (mesmo custo de emissão). Chamadas (bl/blx) viram nop: o llvm-mca supõe 100 ciclos.
    order = sorted(dis)
    index = {a: i for i, a in enumerate(order)}

    def fmt(addr, in_it=False):
        mn, ops = dis[addr]
        ops = re.sub(r"0x[0-9a-f]+ <[^>]*>", ".", ops.split("@")[0]).strip()
        if mn in ("cbz", "cbnz"):  # só aceita alvo à frente; vira uma comparação equivalente
            mn, ops = "cmp", ops.split(",")[0] + ", #0"
        if mn in ("bl", "blx"):
            return "nop"
        if in_it:
            head, dot, tail = mn.partition(".")
            head = re.sub(COND + "$", "", head)
            mn = head + dot + tail
        return f"{mn} {ops}"

    out, skip = [], set()
    for addr in trace:
        if addr in skip:
            continue
        mn = dis[addr][0]
        if re.fullmatch(r"it[te]{0,3}", mn):
            n = len(mn) - 1
            block = order[index[addr] + 1:index[addr] + 1 + n]
            out.extend(fmt(a, in_it=True) for a in block)
            skip = set(block)
        else:
            out.append(fmt(addr))
            skip = set()
    return "\n".join(out) + "\n"


ARM_REG = re.compile(r"\b(r1[0-2]|r[0-9]|sp|lr|pc|s[0-9]{1,2}|d[0-9]{1,2})\b")
ARM_NO_DEST = ("str", "vstr", "vst", "push", "vpush", "cmp", "cmn", "tst", "teq", "vcmp", "b", "cbz",
               "cbnz", "tb", "nop", "bx")
FLAG_WRITERS = ("cmp", "cmn", "tst", "teq", "vmrs")


def m7_dual_cycles(lines, p):
    """Limite otimista do M7: duas instruções por ciclo, no máximo uma de FPU e uma de memória,
    latências do FPU de 3 ciclos e load de 2, desvios previstos sem custo."""
    ready = {}
    cycle, slot, fp_used, mem_used, issued_dest = 0, 0, False, False, set()
    for ln in lines:
        mn, _, ops = ln.partition(" ")
        regs = ARM_REG.findall(ops)
        base = mn.split(".")[0]
        is_fp = mn.startswith("v") and not mn.startswith(("vldr", "vstr", "vld", "vst", "vpush", "vpop", "vmov", "vmrs"))
        is_mem = base.startswith(("ldr", "str", "vldr", "vstr", "vld", "vst", "push", "pop", "vpush", "vpop", "ldm", "stm"))
        if base.startswith(ARM_NO_DEST) or base.startswith(("pop", "vpop", "ldm", "vldm")):
            dest, srcs = [], regs
            if base.startswith(("pop", "vpop", "ldm", "vldm")):
                dest, srcs = regs[1:] if base.startswith(("ldm", "vldm")) else regs, regs[:1]
        elif base in ("ldrd", "strd"):
            dest, srcs = (regs[:2], regs[2:]) if base == "ldrd" else ([], regs)
        else:
            dest, srcs = regs[:1], regs[1:]
            if base.startswith(("vfma", "vfms", "vmla", "vmls", "vfnm", "vnml")):
                srcs = regs  # o acumulador também é lido
        if base.startswith(FLAG_WRITERS) or (base.endswith("s") and base[:-1] in ("add", "sub", "rsb", "mov", "and", "orr", "eor", "lsl", "lsr", "asr", "mul")):
            dest = dest + ["flags"]
        if base.startswith(("b", "cbz", "cbnz", "it", "vmrs", "vsel", "adc", "sbc")):
            srcs = srcs + ["flags"]
        need = max([0] + [ready.get(r, 0) for r in srcs])
        conflict = slot == 1 and ((is_fp and fp_used) or (is_mem and mem_used) or any(r in issued_dest for r in srcs))
        if need > cycle or slot == 2 or conflict:
            cycle = max(cycle + 1, need)
            slot, fp_used, mem_used, issued_dest = 0, False, False, set()
        if mn.startswith("vdiv") or mn.startswith("vsqrt"):
            lat = p["fdiv"]
        elif is_fp:
            lat = p["fp"]
        elif is_mem:
            lat = p["load"]
        elif base.startswith(("mul", "mla", "smul", "umul")):
            lat = 2
        else:
            lat = 1
        for d in dest:
            ready[d] = cycle + lat
        slot += 1
        fp_used |= is_fp
        mem_used |= is_mem
        issued_dest |= set(dest)
    return cycle + 1


M7_DUAL = {"fp": 3, "load": 2, "fdiv": 14}


def m7_cycles(trace, dis, tag):
    src = B / f"m7-{tag}.s"
    text = m7_asm(trace, dis)
    src.write_text(text)
    r = subprocess.run([LLVM / "llvm-mca", "-mtriple=thumbv7em-none-eabihf", "-mcpu=cortex-m7",
                        "-iterations=1", src], capture_output=True, text=True)
    m = re.search(r"Total Cycles:\s+(\d+)", r.stdout)
    if not m:
        raise RuntimeError(f"llvm-mca falhou em {tag}: {r.stderr[:2000]}")
    taken = sum(1 for a, b in zip(trace, trace[1:]) if dis[a][0].startswith(("b", "cb", "tb", "pop"))
                and b not in (a + 2, a + 4))
    return int(m.group(1)), taken, m7_dual_cycles(text.splitlines(), M7_DUAL)


def main():
    p4 = json.loads((B / "p4-traces.json").read_text())
    m7 = json.loads((B / "m7-traces.json").read_text())
    dp4, dm7 = disasm("p4"), disasm("m7")
    rows = []
    for it4, it7 in zip(p4["items"], m7["items"]):
        assert it4["name"] == it7["name"]
        n = it4.get("n", BLOCK)
        row = {"kind": it4["kind"], "name": it4["name"],
               "p4_instr": it4["instr_per_sample"], "m7_instr": it7["instr_per_sample"]}
        for k, prm in P4_PARAMS.items():
            row[f"p4_{k}"] = p4_cycles(it4["trace"], dp4, prm) / n
        cyc, taken, dual = m7_cycles(it7["trace"], dm7, it7["name"])
        row["m7_mca"] = cyc / n
        row["m7_dual"] = dual / n
        row["m7_taken"] = taken / n
        if it4["name"] in P4_PUBLISHED:
            row["p4_publicado"] = P4_PUBLISHED[it4["name"]]
        rows.append(row)
        print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}),
              flush=True)
    (B / "timing.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
