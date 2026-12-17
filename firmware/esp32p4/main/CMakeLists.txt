# O núcleo portátil (firmware/core) e o DSP do benchmark (bench/dsp) entram como fontes deste
# componente: o mesmo código que o simulador web compila para WebAssembly.
set(CORE ${CMAKE_CURRENT_LIST_DIR}/../../core)
set(DSP ${CMAKE_CURRENT_LIST_DIR}/../../../bench/dsp)
# As peças da USB que também compilam no host (descritores, áudio, atualização): firmware/usb.
set(USB ${CMAKE_CURRENT_LIST_DIR}/../../usb)

idf_component_register(
  SRCS
    main.cpp hal_esp.cpp audio_out.cpp oled.cpp usb_dev.cpp
    ${USB}/usb_desc.cpp ${USB}/update.cpp
    ${CORE}/config.cpp ${CORE}/device.cpp ${CORE}/display.cpp ${CORE}/engine.cpp
    ${CORE}/font5x7.cpp ${CORE}/fx.cpp ${CORE}/input.cpp ${CORE}/looper.cpp ${CORE}/power.cpp ${CORE}/preset.cpp
    ${CORE}/seq.cpp ${CORE}/sound.cpp ${CORE}/synth.cpp ${CORE}/theory.cpp
  INCLUDE_DIRS . ${CORE} ${DSP} ${USB}
  REQUIRES esp_driver_gpio esp_driver_i2s esp_driver_i2c esp_driver_uart esp_adc esp_timer nvs_flash
           app_update esp_app_format)

# O tusb_config.h do esp_tinyusb não liga o áudio (UAC2): as opções vão para a biblioteca dele e,
# por serem PUBLIC, também para este componente. Os valores são conferidos em usb_dev.cpp.
#   endpoint IN de 196 bytes (49 quadros estéreo de 16 bits), FIFO de dois pacotes, sem o controle
#   de fluxo do TinyUSB (o tamanho de cada pacote vem do UacPacer, firmware/usb/uac.h).
idf_component_get_property(tusb_lib espressif__esp_tinyusb COMPONENT_LIB)
target_compile_definitions(${tusb_lib} PUBLIC
  CFG_TUD_AUDIO=1
  CFG_TUD_AUDIO_ENABLE_EP_IN=1
  CFG_TUD_AUDIO_EP_IN_FLOW_CONTROL=0
  CFG_TUD_AUDIO_FUNC_1_EP_IN_SZ_MAX=196
  CFG_TUD_AUDIO_FUNC_1_EP_IN_SW_BUF_SZ=392)

# O núcleo é escrito para -O2 (laço de áudio em ponto flutuante).
target_compile_options(${COMPONENT_LIB} PRIVATE -O2)
