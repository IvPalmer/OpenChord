# Firmware do sintetizador de acordes: o mesmo núcleo para o simulador web e para o ESP32-P4.
#   make test    testes do núcleo no host (clang++)
#   make sim     simulador: build/sim/index.html (um arquivo só; abre direto no navegador)
#   make serve   serve o simulador em http://localhost:8000
#   make esp     compila o firmware da placa (ESP-IDF)
#   make toolchains   instala emsdk e ESP-IDF em build/toolchains do checkout principal
# As toolchains ficam fora do git, no checkout principal, compartilhadas pelos worktrees.

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
TC ?= $(abspath $(dir $(shell git -C $(ROOT) rev-parse --path-format=absolute --git-common-dir))/build/toolchains)
B := $(ROOT)/build
FW := $(ROOT)/firmware

CORE_SRC := $(wildcard $(FW)/core/*.cpp)
CORE_HDR := $(wildcard $(FW)/core/*.h) $(ROOT)/bench/dsp/dsp.h
SIM_SRC := $(FW)/sim/sim_hal.cpp
INCLUDES := -I$(FW)/core -I$(FW)/sim -I$(ROOT)/bench/dsp -I$(FW)/esp32p4/main
CXXFLAGS := -std=c++17 -O2 -Wall -Wextra -fno-exceptions -fno-rtti

.PHONY: test sim serve esp toolchains clean

test: $(B)/tests/test_core
	$(B)/tests/test_core

$(B)/tests/test_core: $(CORE_SRC) $(CORE_HDR) $(SIM_SRC) $(FW)/tests/test_core.cpp
	@mkdir -p $(dir $@)
	clang++ $(CXXFLAGS) $(INCLUDES) -o $@ $(CORE_SRC) $(SIM_SRC) $(FW)/tests/test_core.cpp

# --- simulador web ---------------------------------------------------------------------------
EMCC := $(TC)/emsdk/upstream/emscripten/emcc
WASM_EXPORTS := _sim_init,_sim_buf_l,_sim_buf_r,_sim_process,_sim_key,_sim_fn,_sim_enc_sw,\
_sim_joy_sw,_sim_joystick,_sim_encoder,_sim_battery,_sim_jack,_sim_framebuffer,_sim_frame_id,\
_sim_midi_pop,_sim_midi_buf,_sim_debug,_sim_debug_len,_sim_pin,_sim_num_keys,_sim_key_channel,\
_sim_key_degree,_sim_preset_name,_sim_scale_name

sim: $(B)/sim/index.html

$(B)/sim/core.wasm: $(CORE_SRC) $(CORE_HDR) $(SIM_SRC) $(FW)/web/bindings.cpp $(FW)/esp32p4/main/board_pins.h
	@test -x $(EMCC) || { echo "falta o emsdk: rode make toolchains"; exit 1; }
	@mkdir -p $(dir $@)
	EM_CONFIG=$(TC)/emsdk/.emscripten $(EMCC) $(CXXFLAGS) $(INCLUDES) --no-entry -sSTANDALONE_WASM \
	  -sINITIAL_MEMORY=8MB -sSTACK_SIZE=256KB -sALLOW_MEMORY_GROWTH=0 -sFILESYSTEM=0 \
	  -sEXPORTED_FUNCTIONS=$(WASM_EXPORTS) -o $@ $(CORE_SRC) $(SIM_SRC) $(FW)/web/bindings.cpp

$(B)/sim/index.html: $(B)/sim/core.wasm $(wildcard $(FW)/web/*.html $(FW)/web/*.js $(FW)/web/*.css) $(FW)/web/build_page.py
	python3 $(FW)/web/build_page.py $(FW)/web $(B)/sim/core.wasm $@
	@echo "simulador: $@ (abra direto no navegador ou rode make serve)"

serve: sim
	@echo "http://localhost:8000"
	python3 -m http.server 8000 --bind 127.0.0.1 -d $(B)/sim

# --- placa ESP32-P4 --------------------------------------------------------------------------
IDF := $(TC)/esp-idf
esp:
	@test -f $(IDF)/export.sh || { echo "falta o ESP-IDF: rode make toolchains"; exit 1; }
	cd $(FW)/esp32p4 && PATH="$(TC)/bin:$$PATH" IDF_TOOLS_PATH=$(TC)/espressif \
	  bash -c '. $(IDF)/export.sh >/dev/null && idf.py -B $(B)/esp32p4 build'

toolchains:
	$(ROOT)/tools/toolchains.sh all

clean:
	rm -rf $(B)/tests $(B)/sim $(B)/esp32p4
