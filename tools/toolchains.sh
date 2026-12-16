#!/usr/bin/env bash
# Instala as toolchains do firmware isoladas no projeto, fora do git e sem nada global:
#   <checkout principal>/build/toolchains/emsdk       Emscripten (simulador web)
#   <checkout principal>/build/toolchains/esp-idf     ESP-IDF (placa ESP32-P4)
#   <checkout principal>/build/toolchains/espressif   ferramentas do ESP-IDF (IDF_TOOLS_PATH)
# Num worktree, o caminho aponta para o checkout principal, então os worktrees compartilham as
# toolchains. Uso: tools/toolchains.sh [emsdk|idf|all]   (padrão: all)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
COMMON=$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)
TC=${HICHORD_TOOLCHAINS:-$(dirname "$COMMON")/build/toolchains}
EMSDK_VERSION=${EMSDK_VERSION:-7.0.5}
IDF_VERSION=${IDF_VERSION:-v6.1.1}
# O ESP-IDF ainda não aceita o Python 3.15 do sistema; usa o 3.12 do Homebrew por um atalho local.
IDF_PY=${IDF_PY:-$(command -v python3.12 || command -v python3)}
mkdir -p "$TC/bin"
ln -sf "$IDF_PY" "$TC/bin/python3"
ln -sf "$IDF_PY" "$TC/bin/python"

emsdk() {
  [ -d "$TC/emsdk" ] || git clone --depth 1 https://github.com/emscripten-core/emsdk.git "$TC/emsdk"
  (cd "$TC/emsdk" && ./emsdk install "$EMSDK_VERSION" && ./emsdk activate "$EMSDK_VERSION")
  echo "emsdk $EMSDK_VERSION pronto em $TC/emsdk"
}

idf() {
  [ -d "$TC/esp-idf" ] || git clone --depth 1 --branch "$IDF_VERSION" --recursive \
    --shallow-submodules https://github.com/espressif/esp-idf.git "$TC/esp-idf"
  (cd "$TC/esp-idf" && PATH="$TC/bin:$PATH" IDF_TOOLS_PATH="$TC/espressif" ./install.sh esp32p4)
  echo "ESP-IDF $IDF_VERSION pronto em $TC/esp-idf"
}

case "${1:-all}" in
  emsdk) emsdk ;;
  idf) idf ;;
  all) emsdk; idf ;;
  *) echo "uso: $0 [emsdk|idf|all]" >&2; exit 2 ;;
esac
