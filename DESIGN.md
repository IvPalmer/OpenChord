---
name: OpenChord
description: A pocket chord synth you can build, shown face-on, named where it sits, and playable in the page.
colors:
  ground: "#f4efe7"
  ink: "#0c0b0b"
  rust: "#853728"
  lid: "#83443b"
  sides: "#ffeed4"
  hold-grey: "#7a7a7a"
  sound-tan: "#a97945"
  mode-orange: "#9c5324"
typography:
  display:
    fontFamily: "Sora, sans-serif"
    fontSize: "111px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.04em"
  wordmark:
    fontFamily: "Sora, sans-serif"
    fontSize: "46px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Sora, sans-serif"
    fontSize: "clamp(32px, 3.8vw, 48px)"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.04em"
  subline:
    fontFamily: "Zalando Sans, sans-serif"
    fontSize: "39px"
    fontWeight: 400
    lineHeight: 1.05
  nav:
    fontFamily: "Zalando Sans, sans-serif"
    fontSize: "28px"
    fontWeight: 400
    lineHeight: 1.6
  body:
    fontFamily: "Zalando Sans, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.5
  callout:
    fontFamily: "Overpass Mono, monospace"
    fontSize: "25px"
    fontWeight: 300
    lineHeight: 1.2
  part-label:
    fontFamily: "Overpass Mono, monospace"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.2
  hint:
    fontFamily: "Overpass Mono, monospace"
    fontSize: "22px"
    fontWeight: 300
    lineHeight: 1.05
  control:
    fontFamily: "Overpass Mono, monospace"
    fontSize: "13px"
    fontWeight: 300
    lineHeight: 1.5
rounded:
  none: "0"
  dot: "50%"
spacing:
  hairline: "1px"
  leader-gap: "8px"
  control-gap: "10px"
  label-stack: "18px"
  heading-gap: "24px"
  section-x: "6vw"
  section-y: "8svh"
components:
  nav-link:
    textColor: "{colors.ink}"
    typography: "{typography.nav}"
  nav-link-hover:
    textColor: "{colors.rust}"
  callout-dot:
    backgroundColor: "{colors.rust}"
    rounded: "{rounded.dot}"
    size: "9px"
  callout-label:
    textColor: "{colors.ink}"
    typography: "{typography.callout}"
  text-button:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.none}"
    padding: "9px 18px"
  text-button-hover:
    textColor: "{colors.rust}"
  chapter-copy:
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    width: "min(360px, 32vw)"
---

# Design System: OpenChord

## Overview

**Creative North Star: "The Instrument Explains Itself"**

The page is the category's premium product page played straight, with Apple's product pages and Teenage Engineering's instrument pages as the craft bar. The first thing on screen is the real device: a live three.js render of the CAD model, face-on at 0° tilt, large and right of centre, never cropped, playable where it stands. Every control is named in place by a hairline leader ending in a rust dot, so the device is both the hero image and its own manual.

The page carries no decoration of its own. Warm cream paper, near-black ink, and the device's own lid rust, tan and grey are the only colours; type does the rest. Sora bold names the thing, Zalando Sans speaks in sentences, and a light Overpass Mono labels parts the way a technical drawing would. On scroll the device turns, opens into its layers with each part labelled in the same language, and closes again in `#tocar`, face-on at 0° and playable once more.

The visual world rejects the category's empty hero, cards and boxes, gradients, glow, and any colour the device does not own.

**Key Characteristics:**
- The device is the primary action: a live render, face-on at 0° in the hero and in `#tocar`.
- One annotation language everywhere: 1px ink hairline leader, 9px rust dot, lowercase mono label.
- Flat cream paper; the only depth on the page is the render's own soft shadow.
- Three typefaces with fixed jobs: Sora for names, Zalando Sans for prose, Overpass Mono for labels and controls.
- The hero is composed on a 1536×1024 reference frame and scales as one piece.

## Colors

Cream paper and near-black ink, with the device's own PETG colours as the only hue; rust is the single accent the page itself uses.

### Primary
- **Annotation Rust** (#853728): the callout dot, link and text-button hover, focus outline, range-input accent, text caret, and text selection background (with ground as the selected text). Never a fill for areas or buttons.

### Neutral
- **Paper Cream** (#f4efe7): the page ground, behind everything including the footer and the WebGL canvas, which renders with a transparent clear colour.
- **Drafting Ink** (#0c0b0b): all text, every hairline leader, and the bracket that groups a row of controls. There is no secondary grey for text; hierarchy comes from size, weight and family.

### Device (owned by the render, not by page chrome)
These are the `openchord.cores` contract defaults (`localStorage['openchord.cores']` and the `openchord.cores` message). They colour the 3D model, and the user can change them from the colours panel.
- **Lid** (#83443b): the top plate. The render adds a warm emissive fill derived from the chosen lid colour.
- **Sides** (#ffeed4): the enclosure shell.
- **HOLD Grey** (#7a7a7a), **SOUND Tan** (#a97945), **MODE Orange** (#9c5324): the three function buttons, left to right.

### Named Rules
**The Device Owns the Colour Rule.** The page uses no hue beyond what the device is made of. Rust marks the page's own points of attention; every other colour on screen belongs to the model.

**The Ink Only Rule.** Text and lines are Drafting Ink at full strength. If something needs to recede, make it smaller or set it in the mono, not lighter.

## Typography

**Display Font:** Sora (OFL, self-hosted woff2, weights 400 to 700), fallback sans-serif. Geometric and heavy at 700 with tight -0.04em tracking; it names the instrument and heads each chapter.
**Body Font:** Zalando Sans (OFL, 400 to 500), fallback sans-serif. Quiet and neutral, for sentences and navigation.
**Label Font:** Overpass Mono (OFL, 300 to 500), fallback monospace. Light and technical, for every label, hint and control.

All three are bundled in the page; there is no runtime font request.

### Hierarchy
- **Display** (Sora 700, 111px at the 1536×1024 reference, line-height 1.05, -0.04em): "OpenChord" at bottom-left of the hero, one line, no wrap. 49px under 700px wide.
- **Wordmark** (Sora 700, 46px reference, 1.05, -0.04em): top-left navigation home link. 23px under 700px.
- **Headline** (Sora 700, clamp(32px, 3.8vw, 48px), 1.05, -0.04em, balanced wrap): chapter titles in the scroll story, held to the chapter-copy column.
- **Subline** (Zalando Sans 400, 39px reference, 1.05): the one-sentence promise under the display name. 22px under 700px, wraps there.
- **Nav** (Zalando Sans 400, 28px reference, 1.6): Play / Inside / Build / Firmware, spread across the top-right 31% of the frame. 15px under 700px.
- **Body** (Zalando Sans 400, 18px, 1.5; 17px under 700px): chapter paragraphs, measure min(360px, 32vw).
- **Callout** (Overpass Mono 300, 25px reference, 1.2): hero and `#tocar` control names. 12px under 700px.
- **Part label** (Overpass Mono 400, 14px, 1.2, max 210px wide; 148px between 700 and 999px; 12px and 140px under 700px): parts named in the open assembly.
- **Hint** (Overpass Mono 300, 22px reference, 1.05): the play hint and the firmware footnote along the hero's bottom edge.
- **Control** (Overpass Mono 300, 13px, lowercase): the `#tocar` command row and the colours panel.

Hero sizes are written as `calc(N * var(--scale))` with `--scale: min(0.06510417vw, 0.09765625vh)`, i.e. N px on a 1536×1024 frame, so the whole first viewport scales as one composition.

### Named Rules
**The Three Voices Rule.** Sora names, Zalando Sans explains, Overpass Mono labels. A label is never set in the sans and a sentence is never set in the mono.

**The Lowercase Label Rule.** Control and part labels are lowercase ("hold · sound · mode", "speaker", "seven chord keys, I to VII"). Part numbers, proper names and roman numerals keep their own case ("ESP32-P4 · Waveshare DEV-KIT", "PCM5102 · DAC").

## Layout

The hero (`#inicio`) is a fixed 100svh composition placed in percentages of the frame, measured from the approved comp: wordmark at 2.86% / 1.56%, nav from 67.71% across 30.73%, device region at 30.08% / 15.04% spanning 49.61% × 63.67%, display name at 2.47% / 76.95%, subline at 88.09%, hint and footnote on the 93.16% line (footnote from 64.84%). Six callouts sit around the device at fixed frame positions and their leaders route to projected 3D points.

The WebGL canvas is fixed full-viewport behind all content (`pointer-events: none` except while `#tocar` is in view). The scroll story is a column of `.capitulo` sections, each at least 105svh tall, padded 8svh vertical and 6vw horizontal, with the copy at left in a min(360px, 32vw) column and the model framed in the remaining area. Part labels stack in a right-hand column, 210px from the right edge (164px under 1000px), 18px apart, never overlapping the chapter copy.

`#tocar` mirrors the hero: the device face-on, callouts restored, and a single centred row of text controls along the bottom (10px gaps).

Breakpoints: under 700px the hero stacks (callouts fold into a lowercase mono list under the device; part labels become a list above each chapter's copy) and chapter sections gain 64svh of top padding so the model sits above the text; 700 to 999px narrows the part-label column.

## Elevation & Depth

The page is flat. No CSS surface casts a shadow. The only depth is inside the render: a single key light from above and in front with a soft VSM shadow (radius 4, intensity 0.5) falling downward from the device onto the cream, neutral tone mapping, and a small studio environment for reflections on the finish.

### Shadow Vocabulary
- **Render shadow** (three.js `DirectionalLight` at (0, 100, 420), VSMShadowMap, radius 4, 16 blur samples, intensity 0.5): the device's own contact shadow. It belongs to the model, never to page elements.
- **Swatch ring** (`box-shadow: inset 0 0 0 1px #0002`): keeps light PETG swatches visible on the colours panel. Not an elevation.

### Named Rules
**The Paper Is Flat Rule.** Depth belongs to the object. Text, labels, links and controls sit directly on the paper with no shadow, card or fill.

## Shapes

Square and linear. Leaders are 1px ink lines routed orthogonally in three segments (out from the label, vertical, into the target), leaving an 8px gap at the label. A 1px ink bracket groups a row of related controls (open toward the device over HOLD/SOUND/MODE; down the right edge of the chord keys). The only round forms are the 9px rust dot that ends every leader and the 22px colour swatches. Text buttons carry no radius, fill or border.

## Components

### Navigation
Plain text on paper. Wordmark in Sora at left, four Zalando Sans links at right. No underline at rest; hover turns them Annotation Rust. Focus: 2px rust outline, 4px offset.

### Callout (signature component)
The device names itself. Anatomy: a lowercase Overpass Mono label, a 1px ink leader routed orthogonally to the projected point on the 3D model, a 9px rust dot centred on that point, and optionally a 1px ink bracket spanning a control group. The same component labels parts in the open assembly (Part label typography, right-hand stack). Hidden, not faded, when out of its scene.

### Text button
Used for every command in `#tocar` (enable sound, explode, colours, CAD colours). Overpass Mono 300 at 13px, lowercase, ink, underlined (1px, 5px offset), no fill or radius. Hover: rust text. Focus: 2px rust outline, 4px offset. Disabled: 50% opacity.

### Range
The separation slider: native range input with rust `accent-color`, labelled in lowercase mono above it.

### Chapter copy
Sora headline plus one Zalando Sans paragraph, left-aligned in a min(360px, 32vw) column, vertically centred in a 105svh section. One paragraph per chapter.

### Colour swatch
22px circle (20px under 700px) with the 1px inset ring, one per PETG preset, plus a native colour input; rows are labelled Lid, Sides, HOLD, SOUND, MODE. Selecting one posts an `openchord.cores` message to the model.

## Do's and Don'ts

### Do:
- **Do** keep the device face-on at 0° tilt, large, right of centre and uncropped in the hero and in `#tocar`.
- **Do** name parts with the callout: 1px Drafting Ink (#0c0b0b) leader, 9px Annotation Rust (#853728) dot, lowercase Overpass Mono label.
- **Do** set the page on Paper Cream (#f4efe7) end to end, footer included.
- **Do** take every hue from the device: lid #83443b, sides #ffeed4, HOLD #7a7a7a, SOUND #a97945, MODE #9c5324, through the `openchord.cores` contract.
- **Do** use rust only for points of attention: dots, hover, focus (2px outline, 4px offset), selection, range accent.
- **Do** place hero elements as fractions of the 1536×1024 frame via `--scale`, so the composition scales as one.

### Don't:
- **Don't** put copy, controls or labels in cards, boxes or filled panels; no gradients, no glow.
- **Don't** add a hue the device does not own, or grey the text to make it recede.
- **Don't** use filled pill buttons; commands are underlined lowercase mono text.
- **Don't** set labels in the sans or sentences in the mono.
- **Don't** add CSS shadows to page elements; depth belongs to the render.
- **Don't** tilt, crop or decorate the device in the playable views.
