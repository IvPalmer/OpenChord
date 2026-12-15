"""Roda a imagem bare-metal no Unicorn e grava o traço de instruções de cada módulo e cenário.

Uso: build/venv/bin/python bench/dsp/trace.py {m7|p4}
Saída: build/bench/<alvo>-traces.json com, para cada medida, as instruções por amostra e o
traço (endereços) de um bloco de 48 amostras, que alimenta os modelos de tempo.
"""
import json
import subprocess
import sys
from pathlib import Path

from unicorn import UC_ARCH_ARM, UC_ARCH_RISCV, UC_HOOK_CODE, UC_MODE_RISCV32, UC_MODE_THUMB, Uc
from unicorn import arm_const as A
from unicorn import riscv_const as R

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "build" / "bench"
LLVM = Path("/opt/homebrew/opt/llvm/bin")
BASE, IMG_SIZE = 0x10000000, 32 << 20
STACK, STACK_SIZE = 0x20000000, 1 << 20
MAGIC = 0x30000000
BLOCK = 48
WARM, MEASURE = 3, 4  # blocos de aquecimento e blocos medidos

MODULES = ["base", "osc_saw", "osc_fm", "osc_sample", "delay", "filter", "tremolo", "vocoder",
           "chorus", "flanger", "gate", "drive", "tape", "reverb", "drums", "looper", "output"]
SCENARIOS = ["A_hichord_max", "B_all_on", "C_vocoder"]
KERNELS = [("dotprod_256", 256), ("biquad_1024", 1024), ("fir_1024x256", 1024)]


def symbols(elf):
    out = subprocess.run([LLVM / "llvm-nm", elf], capture_output=True, text=True, check=True).stdout
    return {p[2]: int(p[0], 16) for p in (l.split() for l in out.splitlines()) if len(p) == 3}


def make_cpu(target):
    elf = B / f"{target}.elf"
    binf = B / f"{target}.bin"
    subprocess.run([LLVM / "llvm-objcopy", "-O", "binary", elf, binf], check=True)
    if target == "m7":
        # Cortex-M7 roda Thumb-2; o modelo "max" (ARMv8 AArch32) decodifica as instruções de FPv5.
        uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_MAX)
        uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))
        uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
    else:
        uc = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
        uc.reg_write(R.UC_RISCV_REG_MSTATUS, uc.reg_read(R.UC_RISCV_REG_MSTATUS) | 0x6000)  # FS on
    uc.mem_map(BASE, IMG_SIZE)
    uc.mem_write(BASE, binf.read_bytes())
    uc.mem_map(STACK, STACK_SIZE)
    uc.mem_map(MAGIC, 0x1000)
    return uc, symbols(elf)


def call(uc, target, addr, arg=0):
    if target == "m7":
        uc.reg_write(A.UC_ARM_REG_SP, STACK + STACK_SIZE - 64)
        uc.reg_write(A.UC_ARM_REG_R0, arg)
        uc.reg_write(A.UC_ARM_REG_LR, MAGIC | 1)
        uc.emu_start(addr | 1, MAGIC)
    else:
        uc.reg_write(R.UC_RISCV_REG_SP, STACK + STACK_SIZE - 64)
        uc.reg_write(R.UC_RISCV_REG_A0, arg)
        uc.reg_write(R.UC_RISCV_REG_RA, MAGIC)
        uc.emu_start(addr, MAGIC)


def traced(uc, target, addr, arg):
    trace = []
    h = uc.hook_add(UC_HOOK_CODE, lambda _u, a, _s, _d: trace.append(a))
    uc.ctl_flush_tb()  # blocos já traduzidos não veem ganchos novos
    call(uc, target, addr, arg)
    uc.hook_del(h)
    uc.ctl_flush_tb()
    return trace


def main(target):
    uc, sym = make_cpu(target)
    call(uc, target, sym["bench_init"])
    result = {"target": target, "items": []}
    groups = [("module", "bench_module", MODULES), ("scenario", "bench_scenario", SCENARIOS)]
    for kind, fn, names in groups:
        for i, name in enumerate(names):
            for _ in range(WARM):
                call(uc, target, sym[fn], i)
            traces = [traced(uc, target, sym[fn], i) for _ in range(MEASURE)]
            per_sample = sum(len(t) for t in traces) / (MEASURE * BLOCK)
            result["items"].append({"kind": kind, "name": name, "instr_per_sample": per_sample,
                                    "trace": traces[-1]})
            print(f"{target} {kind:8s} {name:14s} {per_sample:9.1f} instr/amostra", flush=True)
    for i, (name, n) in enumerate(KERNELS):
        call(uc, target, sym["bench_kernel"], i)  # aquece e inicializa
        t = traced(uc, target, sym["bench_kernel"], i)
        result["items"].append({"kind": "kernel", "name": name, "n": n,
                                "instr_per_sample": len(t) / n, "trace": t})
        print(f"{target} kernel   {name:14s} {len(t) / n:9.2f} instr/amostra", flush=True)
    (B / f"{target}-traces.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1])
