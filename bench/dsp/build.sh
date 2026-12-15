#!/usr/bin/env bash
# Compila o benchmark para o Mac e para as duas arquiteturas alvo (imagens bare-metal).
# Requer: clang do Xcode, LLVM do Homebrew (clang, llvm-objdump, llvm-mca) e o rust-lld do rustup.
set -euo pipefail
cd "$(dirname "$0")"
B=../../build/bench
mkdir -p "$B"
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-$(ls ~/.rustup/toolchains/*/lib/rustlib/*/bin/rust-lld 2>/dev/null | head -1)}

clang++ -std=c++17 -O2 -fno-vectorize -fno-slp-vectorize -Wall -Wextra \
  -o "$B/host_bench" host_bench.cpp workload.cpp

COMMON=(-std=c++17 -O2 -ffreestanding -fno-exceptions -fno-rtti -fno-threadsafe-statics
        -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall)
build_target() {
  local name=$1; shift
  for f in workload target_entry; do
    "$LLVM/clang++" "${COMMON[@]}" "$@" -c "$f.cpp" -o "$B/$name-$f.o"
  done
  "$LLD" -flavor gnu -T link.ld -o "$B/$name.elf" "$B/$name-workload.o" "$B/$name-target_entry.o"
  "$LLVM/llvm-objdump" -d --no-show-raw-insn $DIS_FLAGS "$B/$name.elf" > "$B/$name.dis"
}
# Daisy Seed: STM32H750, Cortex-M7 com FPU de precisão dupla (fpv5-d16).
DIS_FLAGS="--triple=thumbv7em-none-eabihf --mcpu=cortex-m7" \
  build_target m7 --target=thumbv7em-none-eabihf -mcpu=cortex-m7 -mfpu=fpv5-d16 -mfloat-abi=hard -mthumb
# ESP32-P4: RV32IMAFC (as extensões próprias da Espressif ficam de fora).
DIS_FLAGS="--triple=riscv32 --mattr=+m,+a,+f,+c" \
  build_target p4 --target=riscv32-unknown-elf -march=rv32imafc -mabi=ilp32f -mno-relax -msmall-data-limit=0
echo "ok: $B/host_bench, $B/m7.elf, $B/p4.elf"
