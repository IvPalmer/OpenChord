#include "display.h"

#include "engine.h"
#include "input.h"
#include "synth.h"
#include "util.h"

namespace openchord {

int Display::text_width(const char* s, int scale) {
  int n = 0;
  while (s && s[n]) n++;
  return n ? (n * 6 - 1) * scale : 0;
}

int Display::text(int x, int y, const char* s, int scale, bool on) {
  int x0 = x;
  for (; s && *s; s++) {
    const uint8_t* rows = font_rows(*s);
    for (int r = 0; r < 7; r++)
      for (int c = 0; c < 5; c++)
        if (rows[r] & (1u << (4 - c))) fill(x + c * scale, y + r * scale, scale, scale, on);
    x += 6 * scale;
  }
  return x - x0;
}

int Display::label(int x, int y, const char* s) {
  int w = text_width(s) + 4;
  fill(x, y, w, 9, true);
  text(x + 2, y + 1, s, 1, false);
  return w;
}

static void centered(Display& d, int y, const char* s, int scale) {
  int w = Display::text_width(s, scale);
  if (w > 124 && scale > 1) { scale--; w = Display::text_width(s, scale); }
  d.text((Display::kW - w) / 2, y, s, scale);
}

static void bar(Display& d, int x, int y, int w, int pct) {
  d.frame(x, y, w, 5);
  d.fill(x + 1, y + 1, (w - 2) * clampi(pct, 0, 100) / 100, 3);
}

static void battery(Display& d, int x, int y, int pct) {
  d.frame(x, y, 14, 7);
  d.fill(x + 14, y + 2, 2, 3);
  d.fill(x + 2, y + 2, 10 * clampi(pct, 0, 100) / 100, 3);
}

static void key_text(char* out, int max, const EngineState& e, bool flats) {
  StrBuf b(out, max);
  b.add(pc_name(e.key, flats)).add(" ").add(kScales[e.scale].name);
}

static void draw_overlay(Display& d, const EngineState& e, bool flats) {
  char title[24], value[24];
  StrBuf t(title, sizeof title), v(value, sizeof value);
  int pct = -1;
  int layer = e.mode == kModeChord ? kLayerChord : kLayerNote;
  switch (e.overlay) {
    case kOvVolume: t.add("VOLUME"); v.add_int(e.volume).add("%"); pct = e.volume; break;
    case kOvBright:
      t.add(layer == kLayerChord ? "BRILHO DO ACORDE" : "BRILHO DAS NOTAS");
      v.add_int(e.bright[layer]).add("%");
      pct = e.bright[layer];
      break;
    case kOvSound:
      t.add(layer == kLayerChord ? "SOM DO ACORDE" : "SOM DAS NOTAS");
      v.add(kPresets[e.sound[layer]].name);
      break;
    case kOvScale: t.add("ESCALA"); v.add(kScales[e.scale].name); break;
    case kOvKey: t.add("TOM"); key_text(value, sizeof value, e, flats); break;
    case kOvOctave: t.add("OITAVA DAS NOTAS"); v.add_signed(e.note_octave); break;
    case kOvChordOctave: t.add("OITAVA DO ACORDE"); v.add_signed(e.chord_octave); break;
    case kOvMode: t.add("MODO"); v.add(e.mode == kModeChord ? "ACORDE" : "NOTA"); break;
    case kOvHold: t.add("HOLD"); v.add(e.hold ? "LIGADO" : "DESLIGADO"); break;
    case kOvStop: t.add("STOP"); v.add("silencio"); break;
    case kOvJack: t.add("FONE"); v.add(e.jack ? "CONECTADO" : "DESCONECTADO"); break;
    default: return;
  }
  d.fill(6, 12, 116, 42, false);
  d.frame(6, 12, 116, 42);
  centered(d, 16, title, 1);
  centered(d, pct >= 0 ? 27 : 30, value, 2);
  if (pct >= 0) bar(d, 14, 45, 100, pct);
}

void draw_ui(Display& d, const EngineState& e, const InputState& in, const Synth& s, bool flats) {
  d.clear();
  char buf[32];
  // Cabeçalho: modo, hold, fone, bateria.
  int x = d.label(0, 0, e.mode == kModeChord ? "ACORDE" : "NOTA") + 3;
  if (e.hold) x += d.label(x, 0, "HOLD") + 3;
  if (in.jack_inserted) d.text(x, 1, "FONE");
  battery(d, 110, 1, in.battery_pct);
  {
    StrBuf b(buf, sizeof buf);
    b.add_int(in.battery_pct);
    d.text(108 - Display::text_width(buf), 1, buf);
  }

  int layer = e.mode == kModeChord ? kLayerChord : kLayerNote;
  if (e.mode == kModeChord) {
    if (e.chord_on) {
      int sc = Display::text_width(e.chord_name, 3) <= 124 ? 3 : 2;
      centered(d, sc == 3 ? 13 : 17, e.chord_name, sc);
      StrBuf b(buf, sizeof buf);
      b.add(e.chord_roman);
      if (e.chord_latched) b.add("  hold");
      d.text(0, 38, buf);
      const char* lbl = dir_label(e.chord_dir);
      if (lbl[0]) d.text(127 - Display::text_width(lbl), 38, lbl);
    } else {
      centered(d, 13, pc_name(e.key, flats), 3);
      centered(d, 38, "toque um grau", 1);
    }
  } else {
    if (e.last_note >= 0) {
      note_name(e.last_note, flats, buf, sizeof buf);
      centered(d, 13, buf, 3);
    } else {
      centered(d, 13, "--", 3);
    }
    StrBuf b(buf, sizeof buf);
    b.add("acorde ").add(e.chord_on ? e.chord_name : "--");
    d.text(0, 38, buf);
    if (e.bend) {  // bend: marca no meio, barra para o lado
      int w = e.bend * 20 / 8192;
      d.fill(w < 0 ? 107 + w : 107, 40, w < 0 ? -w : w, 3);
      d.fill(107, 38, 1, 7);
    }
  }
  key_text(buf, sizeof buf, e, flats);
  d.text(0, 47, buf);
  const char* sound = kPresets[e.sound[layer]].name;
  d.text(127 - Display::text_width(sound), 47, sound);
  {
    StrBuf b(buf, sizeof buf);
    if (e.mode == kModeChord) b.add("oit ").add_signed(e.chord_octave);
    else b.add("oit ").add_signed(e.note_octave);
    d.text(0, 56, buf);
    StrBuf v(buf, sizeof buf);
    v.add("vozes ").add_int(s.active_voices(kLayerChord)).add("+").add_int(s.active_voices(kLayerNote));
    d.text(127 - Display::text_width(buf), 56, buf);
  }
  if (e.overlay != kOvNone) draw_overlay(d, e, flats);
}

}  // namespace openchord
