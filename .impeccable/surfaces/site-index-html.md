---
version: 1
slug: "site-index-html"
primary_target: "site/index.html"
related_targets: []
---

## Scope

`site/index.html` (built to `build/site/index.html` by `make site`): the OpenChord presentation page. One page, single file plus `worklet.js`, no runtime CDN.

## Mode

Experience: the instrument leads from the first viewport and is playable there.

## Audience and job

Showcase first for people following Palmer's work; full build detail for makers; the full synth for players. The visitor plays the device in the first viewport, scrolls to see it open and learn how it is built, and plays it again at the end.

## Proof

The page runs the real firmware core (WebAssembly) and the real CAD model. Nothing invented: no price, shop, kit, benchmark or claim the project does not hold.

## Constraints

Pinned by Palmer: cream ground; device face-on with zero tilt, large, a little right of centre, never cropped; "OpenChord" big at bottom-left; all copy in English. Colours contract and CAD rules in PRODUCT.md. HiChord is reference only.

## Approved comp

`.impeccable/mocks/comp-3.png` ("Labelled synth", approved by Palmer in chat, 2026-12-16). Decision comp of the chosen direction: `.impeccable/mocks/decision/canon.png`.

## Direction contract

THESIS: The instrument explains itself. The page is the category's premium product page played straight (Apple and Teenage Engineering as the craft bar), and it refuses the category's empty hero: the first thing on screen is the real device, face-on and playable, with every control named where it sits.

OWN-WORLD: Warm cream ground, near-black ink, the device's own rust, tan and grey as the only colours. Sora bold for the name, a quiet sans for sentences, a light technical monospace for labels. Hairline leader lines in ink ending in small rust dots; no cards, no boxes, no gradients, no glow.

STORY: The visitor sees the device, reads what each control does, taps a key and hears a chord, then scrolls: the device turns, opens into its layers with each part labelled the same way, and closes again at the end, playable.

FIRST VIEWPORT: As comp-3: wordmark top-left, Play / Inside / Build / Firmware top-right; device face-on, large, centre-right, with six hairline callouts (hold · sound · mode, speaker, encoder, joystick changes the chord, 128×64 screen, seven chord keys I to VII); "OpenChord" very large bottom-left with "A pocket chord synth you can build." and the mono hint "Tap a key to play · scroll to open it"; mono footnote "Runs the real firmware in your browser" bottom-right. The primary action is the device itself.

FORM: The category standard (canon), chosen by Palmer over the rolled direction; seed:11338f621f0eb54b.

FINISH: "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"

## Open decisions

- Mobile: the six callouts cannot sit around a phone-width device; they fold into a labelled list under it or reduce to the three that matter for playing.
