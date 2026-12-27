# Firmware do sintetizador de acordes: o mesmo núcleo para o simulador web e para o ESP32-P4.
#   make test    testes do núcleo no host (clang++), o alinhamento com o 3D, as cores do simulador (node)
#                e a USB composta (descritores, MIDI, áudio, atualização), com a ferramenta de atualização
#   make sim     simulador: build/sim/index.html (abre direto no navegador), com o visualizador 3D ao lado
#   make site    apresentação: build/site/index.html
#   make artefato  apresentação, simulador e 3D: build/artefato/index.html
#   make serve   serve o simulador em http://localhost:8000
#   make esp     compila o firmware da placa (ESP-IDF)
#   make flash PORT=...    grava pela serial da DEV-KIT (CH343P): a primeira vez e a recuperação
#   make update PORT=...   atualiza pela USB-C da caixa (a serial "OpenChord serial"), sem abrir nada
#   make toolchains   instala emsdk e ESP-IDF em build/toolchains do checkout principal
# As toolchains ficam fora do git, no checkout principal, compartilhadas pelos worktrees.

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
TC ?= $(abspath $(dir $(shell git -C $(ROOT) rev-parse --path-format=absolute --git-common-dir))/build/toolchains)
B := $(ROOT)/build
FW := $(ROOT)/firmware

CORE_SRC := $(wildcard $(FW)/core/*.cpp)
CORE_HDR := $(wildcard $(FW)/core/*.h) $(ROOT)/bench/dsp/dsp.h
SIM_SRC := $(FW)/sim/sim_hal.cpp
# Peças da USB que compilam no host (issue #7): só os testes e a placa as usam, o simulador não.
USB_SRC := $(wildcard $(FW)/usb/*.cpp)
USB_HDR := $(wildcard $(FW)/usb/*.h)
INCLUDES := -I$(FW)/core -I$(FW)/sim -I$(ROOT)/bench/dsp -I$(FW)/esp32p4/main
CXXFLAGS := -std=c++17 -O2 -Wall -Wextra -fno-exceptions -fno-rtti

.PHONY: test sim site artefato serve esp flash update toolchains clean

test: $(B)/tests/test_core $(B)/tests/test_usb $(B)/tests/ota_device
	python3 $(ROOT)/site/manual/test_fios.py
	python3 $(ROOT)/site/manual/passo/test_roteiro.py
	node $(ROOT)/site/test_palco.js
	node $(ROOT)/site/test_sim_palco.js
	node $(ROOT)/site/test_sim_dedos.js
	$(B)/tests/test_core
	python3 $(FW)/tests/alinhamento.py $(B)/tests/test_core
	node $(FW)/tests/test_cores.js
	$(B)/tests/test_usb
	python3 $(FW)/tools/openchord_update.py --selftest --exec $(B)/tests/ota_device

$(B)/tests/test_core: $(CORE_SRC) $(CORE_HDR) $(SIM_SRC) $(FW)/tests/test_core.cpp
	@mkdir -p $(dir $@)
	clang++ $(CXXFLAGS) $(INCLUDES) -o $@ $(CORE_SRC) $(SIM_SRC) $(FW)/tests/test_core.cpp

$(B)/tests/test_usb: $(CORE_SRC) $(CORE_HDR) $(SIM_SRC) $(USB_SRC) $(USB_HDR) $(FW)/tests/test_usb.cpp
	@mkdir -p $(dir $@)
	clang++ $(CXXFLAGS) $(INCLUDES) -I$(FW)/usb -o $@ $(CORE_SRC) $(SIM_SRC) $(USB_SRC) $(FW)/tests/test_usb.cpp

# O aparelho de mentira para a ferramenta de atualização: o protocolo de verdade numa partição de memória.
$(B)/tests/ota_device: $(USB_SRC) $(USB_HDR) $(FW)/tests/ota_device.cpp
	@mkdir -p $(dir $@)
	clang++ $(CXXFLAGS) -I$(FW)/core -I$(FW)/usb -o $@ $(USB_SRC) $(FW)/tests/ota_device.cpp

# --- simulador web ---------------------------------------------------------------------------
EMCC := $(TC)/emsdk/upstream/emscripten/emcc
EXPORTS := sim_init sim_buf_l sim_buf_r sim_process sim_key sim_fn sim_enc_sw sim_joy_sw \
  sim_joystick sim_encoder sim_battery sim_jack sim_framebuffer sim_frame_id sim_midi_pop \
  sim_midi_buf sim_debug sim_debug_len sim_pin sim_num_keys sim_key_channel sim_key_degree \
  sim_preset_name sim_scale_name sim_chord_name sim_dir_label sim_sound_name sim_store_buf \
  sim_store_max sim_store_len sim_store_load sim_store_writes sim_usb sim_hint
comma := ,
empty :=
space := $(empty) $(empty)
WASM_EXPORTS := $(subst $(space),$(comma),$(addprefix _,$(strip $(EXPORTS))))

sim: $(B)/sim/index.html

$(B)/sim/core.wasm: $(CORE_SRC) $(CORE_HDR) $(SIM_SRC) $(FW)/web/bindings.cpp $(FW)/esp32p4/main/board_pins.h
	@test -x $(EMCC) || { echo "falta o emsdk: rode make toolchains"; exit 1; }
	@mkdir -p $(dir $@)
	EM_CONFIG=$(TC)/emsdk/.emscripten $(EMCC) $(CXXFLAGS) $(INCLUDES) --no-entry -sSTANDALONE_WASM \
	  -sINITIAL_MEMORY=16MB -sSTACK_SIZE=256KB -sALLOW_MEMORY_GROWTH=0 -sFILESYSTEM=0 \
	  -sEXPORTED_FUNCTIONS=$(WASM_EXPORTS) -o $@ $(CORE_SRC) $(SIM_SRC) $(FW)/web/bindings.cpp

# A aba 3D carrega o visualizador do modelo (hardware/cad/exports, gerado por build.py) ao lado do index.html.
VIS3D := $(ROOT)/hardware/cad/exports/visualizador.html

$(B)/sim/index.html: $(VIS3D) $(B)/sim/core.wasm $(wildcard $(FW)/web/*.html $(FW)/web/*.js $(FW)/web/*.css) $(FW)/web/build_page.py
	python3 $(FW)/web/build_page.py $(FW)/web $(B)/sim/core.wasm $@
	cp $(FW)/web/worklet.js $(B)/sim/worklet.js
	cp $(VIS3D) $(B)/sim/visualizador.html
	@echo "simulador: $@ (abra direto no navegador ou rode make serve)"

serve: sim
	@echo "http://localhost:8000"
	python3 -m http.server 8000 --bind 127.0.0.1 -d $(B)/sim

# --- placa ESP32-P4 --------------------------------------------------------------------------
IDF := $(TC)/esp-idf
# sdkconfig fica no build, fora do git; o que é do projeto está em sdkconfig.defaults.
IDFPY = cd $(FW)/esp32p4 && PATH="$(TC)/bin:$$PATH" IDF_TOOLS_PATH=$(TC)/espressif \
	  bash -c '. $(IDF)/export.sh >/dev/null && idf.py -B $(B)/esp32p4 -D SDKCONFIG=$(B)/esp32p4/sdkconfig $(1)'
# Um sdkconfig que já existe ignora o que mudou no sdkconfig.defaults: se o defaults for mais novo,
# o sdkconfig do build é gerado de novo.
FRESH_SDKCONFIG = if [ -f $(B)/esp32p4/sdkconfig ] && [ $(FW)/esp32p4/sdkconfig.defaults -nt $(B)/esp32p4/sdkconfig ]; \
	  then echo "sdkconfig.defaults mudou: gerando o sdkconfig de novo"; rm $(B)/esp32p4/sdkconfig; fi
esp:
	@test -f $(IDF)/export.sh || { echo "falta o ESP-IDF: rode make toolchains"; exit 1; }
	@$(FRESH_SDKCONFIG)
	$(call IDFPY,build)

# Grava e abre o monitor serial: make flash PORT=/dev/cu.usbmodemXXXX
flash:
	@test -n "$(PORT)" || { echo "informe a porta: make flash PORT=/dev/cu.usbmodemXXXX"; exit 1; }
	@$(FRESH_SDKCONFIG)
	$(call IDFPY,-p $(PORT) flash monitor)

# Atualiza pela USB-C da caixa com o build atual: make update PORT=/dev/cu.usbmodemXXXX. Roda com o
# Python do ESP-IDF, que já tem o pyserial (firmware/tools/openchord_update.py).
update:
	@test -n "$(PORT)" || { echo "informe a porta: make update PORT=/dev/cu.usbmodemXXXX"; exit 1; }
	@test -f $(B)/esp32p4/openchord.bin || { echo "falta o build: rode make esp"; exit 1; }
	PATH="$(TC)/bin:$$PATH" IDF_TOOLS_PATH=$(TC)/espressif \
	  bash -c '. $(IDF)/export.sh >/dev/null && python $(FW)/tools/openchord_update.py --port $(PORT) $(B)/esp32p4/openchord.bin'

toolchains:
	$(ROOT)/tools/toolchains.sh all

clean:
	rm -rf $(B)/tests $(B)/sim $(B)/esp32p4

# A apresentação reutiliza os artefatos do simulador e a geometria já exportada.
site: $(B)/site/index.html

$(B)/site/index.html: $(B)/sim/index.html $(wildcard $(ROOT)/site/* $(ROOT)/site/fontes/*)
	python3 $(ROOT)/site/build_site.py $(B)/sim $(FW)/web/cores.js $(ROOT)/site $@
	node $(ROOT)/site/test_montagem.js
	node $(ROOT)/site/test_som.js

# O pacote usa os builds originais; o tema do simulador é aplicado só na saída.
artefato: $(B)/artefato/index.html
	node $(ROOT)/site/test_artefato.js

$(B)/artefato/index.html: $(B)/site/index.html $(B)/sim/index.html $(wildcard $(ROOT)/site/* $(ROOT)/site/fontes/* $(ROOT)/site/manual/* $(ROOT)/site/manual/img/* $(ROOT)/site/manual/passo/*)
	python3 $(ROOT)/site/build_artefato.py $(B)/site $(B)/sim $(ROOT)/site $(B)/artefato
