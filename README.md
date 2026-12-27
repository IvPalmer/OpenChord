<div align="center">

<a href="https://openchord.grooveops.dev"><img src="site/previa/og.png" alt="The OpenChord synth, front view, next to its name" width="820"></a>

# OpenChord

**A pocket chord synth you can build.**

[**▶ Play it in your browser**](https://openchord.grooveops.dev) · [Simulator](https://openchord.grooveops.dev/#simulator) · [3D model](https://openchord.grooveops.dev/#3d) · [Build manual](https://openchord.grooveops.dev/#build)

</div>

Seven keys play the seven chords of a scale. A joystick bends each one into a 7th, a sus, a 9th and more while you hold it. The website runs the same firmware core that is written for the board, compiled to WebAssembly, so you can play the instrument before building one.

> [!NOTE]
> **Status:** the first unit is being assembled. The firmware core passes its tests on a computer and the board firmware compiles, but it has not run on real hardware yet. The manual marks whatever still has to be checked against real parts.

## What it does

- **Chords by degree:** 7 keys, any key and scale, with inversions and octaves.
- **Joystick:** 8 directions change the chord; other joystick modes add borrowed chords, tensions and expression.
- **Three buttons:** HOLD, SOUND and MODE, plus an encoder with a menu on a 128×64 screen.
- **Looper and sequencer:** 4 loop tracks with a mixer, and 16 chord steps.
- **Sound:** editable sounds, effects, and presets you can save.
- **Connections:** headphones, a built-in speaker, MIDI out on a 3.5 mm jack, and USB-C for audio, MIDI, logs and updates.

## Build one

<a href="https://openchord.grooveops.dev/#build"><img src="site/manual/img/explodido.webp" alt="Exploded view of the OpenChord, every part separated" width="640"></a>

The [animated build](https://openchord.grooveops.dev/passo-a-passo.html) shows every screw, wire and solder joint in 3D as you scroll. The [build manual](https://openchord.grooveops.dev/#build) goes from the printer to the first chord in 29 illustrated steps, in English and Portuguese. It shows all 80 wires one at a time, from pin to pin, and there is a [printable wiring diagram](https://openchord.grooveops.dev/manual/fiacao-en.svg).

| Part | Used here |
| --- | --- |
| Processor | Waveshare ESP32-P4-Module-DEV-KIT |
| Audio | PCM5102 DAC, TDA1308 headphone amp |
| Controls | 7 MX switches with printed caps, KY-023 joystick, KY-040 encoder, 3 buttons, CD74HC4067 multiplexer |
| Screen | 1.3″ I²C OLED, 128×64 |
| Power | 3.7 V 4000 mAh LiPo, MH-CD42 charger |
| Enclosure | 147 × 117 × 32 mm, printed in PLA, M2 screws |

A Bambu Studio project for the A1 is in [`hardware/cad/exports/impressao`](hardware/cad/exports/impressao); the print notes are in [`docs/impressao.md`](docs/impressao.md).

## Run it locally

```bash
make toolchains   # once: Emscripten and ESP-IDF, about 6 GB, kept inside build/
make test         # firmware core tests
make serve        # simulator at http://localhost:8000
make artefato     # the whole website, in build/artefato
make esp          # firmware for the board
```

Run `make flash PORT=/dev/cu.usbmodemXXXX` to write the firmware to the board.

## What is where

| Folder | Contents |
| --- | --- |
| [`firmware/`](firmware) | Portable C++ core, web simulator, ESP32-P4 layer and tests |
| [`hardware/cad/`](hardware/cad) | Parametric enclosure in CadQuery, with STL, STEP and 3MF exports |
| [`site/`](site) | The website and the [build manual](site/manual) |
| [`bench/dsp/`](bench/dsp) | DSP benchmark used to choose the processor |
| [`docs/`](docs) | Research, plans and measurements ([index](index.md)) |

Code comments and most documents are in Portuguese.

## Ideas and bugs

Want a feature, or found something broken? [Open an issue](https://github.com/IvPalmer/OpenChord/issues/new), in English or Portuguese.

## License

| What | License |
| --- | --- |
| Case and 3D model ([`hardware/`](hardware)), build manual ([`site/manual/`](site/manual)) | [CC BY-SA 4.0](hardware/LICENSE) |
| Everything else: firmware, simulator, website, tools, docs | [MIT](LICENSE) |

You can build, change and sell it. Keep the credit to OpenChord with a link to this repository, and share modified versions of the case and the manual under the same license. Third-party parts keep their own licenses: three.js (MIT) and the fonts (SIL OFL 1.1).

## Credits

OpenChord is an independent project inspired by the [HiChord](https://hichord.shop) by Pocket Audio. It is not affiliated with them and uses none of their code, art or presets; HiChord is their trademark.

The site uses [three.js](https://threejs.org) (MIT) and the Sora, Zalando Sans and Overpass Mono fonts (SIL OFL 1.1).
