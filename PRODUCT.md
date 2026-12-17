# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primarily people who follow Palmer's work: the site is a showcase of the OpenChord project. It must also serve two other audiences fully:
- makers and musicians who want to build their own, who need the build in detail (parts, circuit, firmware);
- musicians and curious visitors who only want to play it, who get the full synth in the browser.

## Product Purpose

OpenChord is a pocket chord synthesizer that Palmer is building himself: seven chord keys by scale degree, a joystick that changes the chord, an encoder, HOLD/SOM/MODO buttons and a small OLED. The presentation page shows the device, explains how it is built, and lets anyone play it, because the same firmware core that runs on the board runs in the page as WebAssembly.

## Positioning

An open project, not a product for sale: hardware (CAD model, wiring, ready-made modules) and firmware are open for anyone to build. There is no shop, price, kit or pre-order. The page plays the real firmware, not a mock-up.

## Operating Context

- Board: Waveshare ESP32-P4-Module-DEV-KIT. Firmware core in portable C++ (`firmware/core`), web simulator (WASM + AudioWorklet, `firmware/web`), ESP-IDF layer.
- Enclosure: parametric CAD in CadQuery (`hardware/cad`), printed in PETG, M2 screws; ready-made modules (PCM5102 DAC, TDA1308 headphone amp, LiPo with MH-CD42, USB-C, MX switches with printed caps, KY-023 joystick, KY-040 encoder, OLED, CD74HC4067 multiplexer).
- The page is published as a claude.ai artifact: it must be self-contained (no runtime CDN or network).

## Capabilities and Constraints

- The 3D model comes from the CAD export (`hardware/cad/exports/visualizador.html`); the site does not change CAD geometry. Presentation-only detail inside a CAD envelope is allowed and must be disclosed (the joystick cap).
- Colors contract: `localStorage['openchord.cores']` and the `openchord.cores` message; defaults lid #83443b, sides #ffeed4, HOLD #7a7a7a, SOM #a97945, MODO #9c5324.
- Site copy in English (Palmer, 2026-12-16). Code comments stay in Portuguese.

## Brand Commitments

- The name is OpenChord. HiChord is a Pocket Audio trademark and the reference for the interaction model only: never copy its art, names, presets, copy or visual style.
- Third-party code: no code from unlicensed or GPL clones (see `docs/research/2026-12-15-clones.md`).
- Visual direction (Palmer, 2026-12-16): the familiar premium product page, played straight. The craft bar is Apple's product pages and Teenage Engineering's instrument pages: the device large and face-on on a warm cream ground, generous space, the device's own colours as the page's only colour. Pinned: cream ground, device face-on with zero tilt, large and right of centre, "OpenChord" big at bottom-left.

## Evidence on Hand

- The playable firmware itself (WASM), the CAD model and its build report (`hardware/cad/exports/base/relatorio.md`), research notes (`index.md`, `docs/`).
- No testimonials, users, press, benchmarks or tested hardware yet: never fabricate them.

## Product Principles

1. Show the real thing: the actual firmware plays, the actual CAD model is shown.
2. Open by default: every part and decision can be traced to the repo.
3. Detail for builders, immediacy for players: depth is available without getting in the way of playing.
