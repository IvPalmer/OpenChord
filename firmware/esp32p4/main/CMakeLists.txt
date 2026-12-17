# O núcleo portátil (firmware/core) e o DSP do benchmark (bench/dsp) entram como fontes deste
# componente: o mesmo código que o simulador web compila para WebAssembly.
set(CORE ${CMAKE_CURRENT_LIST_DIR}/../../core)
set(DSP ${CMAKE_CURRENT_LIST_DIR}/../../../bench/dsp)

idf_component_register(
  SRCS
    main.cpp hal_esp.cpp audio_out.cpp oled.cpp
    ${CORE}/config.cpp ${CORE}/device.cpp ${CORE}/display.cpp ${CORE}/engine.cpp
    ${CORE}/font5x7.cpp ${CORE}/fx.cpp ${CORE}/input.cpp ${CORE}/looper.cpp ${CORE}/power.cpp ${CORE}/preset.cpp
    ${CORE}/seq.cpp ${CORE}/sound.cpp ${CORE}/synth.cpp ${CORE}/theory.cpp
  INCLUDE_DIRS . ${CORE} ${DSP}
  REQUIRES esp_driver_gpio esp_driver_i2s esp_driver_i2c esp_driver_uart esp_adc esp_timer nvs_flash)

# O núcleo é escrito para -O2 (laço de áudio em ponto flutuante).
target_compile_options(${COMPONENT_LIB} PRIVATE -O2)
