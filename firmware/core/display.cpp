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

// O símbolo da USB (o tridente), 7×7: um computador montou o aparelho (issue #7).
static void usb_icon(Display& d, int x, int y) {
  static const uint8_t rows[7] = {0x08, 0x1C, 0x49, 0x49, 0x2A, 0x1C, 0x08};
  for (int r = 0; r < 7; r++)
    for (int c = 0; c < 7; c++)
      if (rows[r] & (0x40 >> c)) d.pixel(x + c, y + r);
}

// Marca de andamento no canto direito, como na partitura: semínima = 120. Devolve o x onde começa.
int tempo_mark(Display& d, int y, int bpm) {
  char num[8];
  StrBuf b(num, sizeof num);
  b.add("=").add_int(bpm);
  int x = 128 - Display::text_width(num);
  d.text(x, y, num);
  d.fill(x - 3, y, 1, 6);      // haste
  d.fill(x - 5, y + 5, 3, 2);  // cabeça
  return x - 5;
}

static void key_text(char* out, int max, const EngineState& e, bool flats) {
  StrBuf b(out, max);
  b.add(pc_name(e.key, flats)).add(" ").add(kScales[e.scale].name);
}

// Parâmetro do modo, na última linha da tela: oitava, velocidade do strum, divisão e padrão.
static void mode_param_text(char* out, int max, const EngineState& e) {
  StrBuf b(out, max);
  switch (e.mode) {
    case kModeNote: b.add("oit ").add_signed(e.note_octave); break;
    case kModeStrum: b.add_int(e.strum_ms).add("ms ").add(e.strum_down ? "desce" : "sobe"); break;
    case kModeArp: b.add(kDivisions[e.arp_div].name).add(" ").add(arp_pattern_name(e.arp_pattern)); break;
    case kModeRepeat: b.add(kDivisions[e.rep_div].name).add(" ").add_int(e.rep_gate).add("%"); break;
    case kModeSeq: {  // o cursor
      int len = e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)].length;
      if (e.seq_cursor >= len) b.add("passo novo");
      else b.add("passo ").add_int(e.seq_cursor + 1).add("/").add_int(len);
      break;
    }
    case kModeLoop: {
      int t = clampi(e.loop_track, 0, kLoopTracks - 1);
      b.add("trilha ").add_int(t + 1).add(" ");
      if (e.loop_mute[t]) b.add("mudo");
      else b.add_int(e.loop_level[t]).add("%");
      break;
    }
    default: b.add("oit ").add_signed(e.chord_octave); break;
  }
}

static void draw_overlay(Display& d, const EngineState& e, bool flats) {
  char title[24], value[24];
  StrBuf t(title, sizeof title), v(value, sizeof value);
  int pct = -1;
  int layer = e.mode == kModeNote ? kLayerNote : kLayerChord;
  switch (e.overlay) {
    case kOvVolume: t.add("VOLUME"); v.add_int(e.volume).add("%"); pct = e.volume; break;
    case kOvBright:
      t.add(layer == kLayerChord ? "BRILHO DO ACORDE" : "BRILHO DAS NOTAS");
      v.add_int(e.bright[layer]).add("%");
      pct = e.bright[layer];
      break;
    case kOvSound:
      t.add(layer == kLayerChord ? "SOM DO ACORDE" : "SOM DAS NOTAS");
      sound_label(e, layer, value, sizeof value);
      break;
    case kOvScale: t.add("ESCALA"); v.add(kScales[e.scale].name); break;
    case kOvKey: t.add("TOM"); key_text(value, sizeof value, e, flats); break;
    case kOvOctave: t.add("OITAVA DAS NOTAS"); v.add_signed(e.note_octave); break;
    case kOvChordOctave: t.add("OITAVA DO ACORDE"); v.add_signed(e.chord_octave); break;
    case kOvMode: t.add("MODO"); v.add(mode_name(e.mode)); break;
    case kOvBpm: t.add("TEMPO"); v.add_int(e.bpm).add(" BPM"); break;
    case kOvTap: t.add("TAP: TOQUE DE NOVO"); v.add_int(e.bpm).add(" BPM"); break;
    case kOvModeParam:
      if (e.mode == kModeStrum) {
        t.add("STRUM: VELOCIDADE");
        v.add_int(e.strum_ms).add(" ms");
      } else {
        t.add(e.mode == kModeArp ? "ARP: DIVISAO" : "REPEAT: DIVISAO");
        v.add(kDivisions[e.mode == kModeArp ? e.arp_div : e.rep_div].name);
      }
      break;
    case kOvHold: t.add("HOLD"); v.add(e.hold ? "LIGADO" : "DESLIGADO"); break;
    case kOvStop: t.add("STOP"); v.add("silencio"); break;
    case kOvJack: t.add("FONE"); v.add(e.jack ? "CONECTADO" : "DESCONECTADO"); break;
    case kOvInversion: {
      int inv = e.edit_key >= 0 ? e.key_inv[e.edit_key] : 0;
      t.add("INVERSAO DA TECLA ").add_int(e.edit_key + 1);
      if (inv == 0) v.add(e.lead ? "auto" : "fundamental");
      else v.add_int(inv).add("a");
      break;
    }
    case kOvKeyOctave:
      t.add("OITAVA DA TECLA ").add_int(e.edit_key + 1);
      v.add_signed(e.edit_key >= 0 ? e.key_oct[e.edit_key] : 0);
      break;
    case kOvLock: {
      int k = e.edit_key >= 0 ? e.edit_key : 0;
      JoyDir l = e.key_lock[k];
      t.add("TRAVA DA TECLA ").add_int(k + 1);
      if (l == kDirCenter) v.add("solta");
      // Um empréstimo travado com a tecla soando: o que foi emprestado ("bVI menor").
      else if (e.key_lock_map[k] == kMapBorrow && e.chord_on && e.chord_src == k && e.chord_locked)
        v.add(e.chord_roman).add(" ").add(borrow_source(e.chord));
      else v.add(joy_label(e.key_lock_map[k], l));
      break;
    }
    case kOvLocksCleared: t.add("TRAVAS"); v.add("limpas"); break;
    case kOvSoon:
      t.add("MODO ").add(mode_name(e.ov_arg));
      v.add("em breve");
      break;
    case kOvFav:
      t.add("FAV ").add_int(e.ov_arg + 1).add(layer == kLayerChord ? " NO ACORDE" : " NAS NOTAS");
      sound_label(e, layer, value, sizeof value);
      break;
    case kOvSaved:
      t.add("GRAVADO NO SLOT ").add_int(e.ov_arg + 1);
      v.add(e.user[clampi(e.ov_arg, 0, kNumUserSlots - 1)].name);
      break;
    case kOvPreset:
      t.add("PRESET P").add_int(e.ov_arg + 1);
      sound_label(e, layer, value, sizeof value);
      break;
    case kOvPresetEmpty: t.add("PRESET P").add_int(e.ov_arg + 1); v.add("vazio"); break;
    case kOvPresetSaved: {
      const Preset& r = e.preset[clampi(e.ov_arg, 0, kNumPresets - 1)];
      t.add("PRESET P").add_int(e.ov_arg + 1).add(" GRAVADO");
      v.add(r.sound[r.mode == kModeNote ? kLayerNote : kLayerChord].name);
      break;
    }
    case kOvBattery: t.add("BATERIA BAIXA"); v.add_int(e.battery_pct).add("%"); pct = e.battery_pct; break;
    case kOvResumed:  // depois de desligar pela bateria crítica
      t.add("SESSAO RESTAURADA");
      sound_label(e, layer, value, sizeof value);
      break;
    case kOvLoop: {
      int a = e.ov_arg;
      switch (e.loop_msg) {
        case kLmState:
          t.add("LOOP");
          if (e.loop == kLoopRec || e.loop == kLoopDub) t.add(" T").add_int(e.loop_rec + 1);
          v.add(loop_state_name(e.loop));
          break;
        case kLmTrack:
          t.add("TRILHA DO LOOP");
          v.add("T").add_int(a + 1);
          if (!((e.loop_content >> clampi(a, 0, kLoopTracks - 1)) & 1u)) v.add(" VAZIA");
          else if (e.loop_mute[clampi(a, 0, kLoopTracks - 1)]) v.add(" MUDA");
          else v.add(" ").add_int(e.loop_level[clampi(a, 0, kLoopTracks - 1)]).add("%");
          break;
        case kLmRecTrack: t.add("GRAVANDO NA T").add_int(a + 1); v.add("clique termina"); break;
        case kLmLimit: t.add("LOOP NO LIMITE"); v.add_int(a).add(a == 1 ? " compasso" : " compassos"); break;
        case kLmTempoLocked: t.add("TEMPO TRAVADO"); v.add("apague o loop"); break;
        case kLmNoMemory: t.add("LOOP"); v.add("sem memoria"); break;
        case kLmUndo: t.add("DESFEITO"); v.add("T").add_int(a + 1); break;
        case kLmNothing: t.add("DESFAZER"); v.add("nada"); break;
        case kLmCleared:
          t.add("APAGADO");
          if (a < 0) v.add("LOOP");
          else v.add("T").add_int(a + 1);
          break;
        case kLmEmptyTrack:
          if (a < 0) { t.add("LOOP"); v.add("vazio"); }
          else { t.add("TRILHA T").add_int(a + 1); v.add("vazia"); }
          break;
        case kLmHoldStop:  // clique segurado no LOOP: soltar antes do fim é o clique
          t.add("SEGURE: LOOP");
          v.add(e.loop == kLoopArmed ? "DESARMA" : "PARA");
          pct = e.hold_press;
          break;
        default: return;
      }
      break;
    }
    case kOvSeq: {
      int a = e.ov_arg;
      char pat = (char)('A' + clampi(e.seq_bank.active, 0, kSeqPatterns - 1));
      switch (e.seq_msg) {
        case kSmState: t.add("SEQ"); v.add(seq_state_name(e.seq)); break;
        case kSmCursor:
          t.add("PASSO ").add_int(a + 1);
          seq_step_text(e, a, value, sizeof value);
          break;
        case kSmHold:  // clique segurado no SEQ: soltar antes do fim é o clique
          t.add("SEGURE: SEQ");
          v.add(e.seq == kSqStopped ? "PASSO A PASSO" : e.seq == kSqStep ? "SAI DO PASSO"
                : e.seq == kSqPlay ? "GRAVA"
                : e.seq == kSqRec  ? "SO TOCA"
                                   : "PARA");
          pct = e.hold_press;
          break;
        case kSmTrimmed:
          if (a < 0) {
            t.add("APARAR");
            v.add("NADA");
          } else {
            t.add("APARADO");
            v.add_int(a).add(a == 1 ? " PASSO" : " PASSOS");
          }
          break;
        case kSmMove: {  // ← ou → segurado no passo a passo: para onde o cursor vai
          int len = e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)].length;
          t.add("SEGURE: CURSOR");
          if (a < 0) v.add("+ PAUSA");
          else if (a >= len) v.add("NOVO");
          else v.add("PASSO ").add_int(a + 1);
          pct = e.hold_press;
          break;
        }
        case kSmHoldClear:  // SOM + clique segurado: soltar antes do fim é a pausa
          t.add("SEGURE: APAGA");
          v.add("PADRAO ").put(pat);
          pct = e.hold_press;
          break;
        case kSmRecOnly: t.add("LIGA E PAUSA"); v.add("so gravando"); break;
        case kSmCleared:
          t.add("APAGADO");
          if (a < 0) v.add("PADRAO ").put(pat);
          else v.add("PASSO ").add_int(a + 1);
          break;
        case kSmEmpty:
          if (a < 0) t.add("PADRAO ").put(pat);
          else t.add("PASSO ").add_int(a + 1);
          v.add("vazio");
          break;
        case kSmCopied: t.add("COPIADO"); v.add("PASSO ").add_int(a + 1); break;
        default: return;
      }
      break;
    }
    case kOvHoldPress:  // cinza segurado com uma tecla: soltar antes do fim é oitava -1
      t.add("SEGURE: HOLD");
      v.add(e.hold ? "DESLIGA" : "LIGA");
      pct = e.hold_press;
      break;
    default: return;
  }
  d.fill(6, 12, 116, 42, false);
  d.frame(6, 12, 116, 42);
  centered(d, 16, title, 1);
  // Valor que não cabe em 2x na caixa ("PASSO A PASSO") vai em 1x.
  if (Display::text_width(value, 2) <= 112) centered(d, pct >= 0 ? 27 : 30, value, 2);
  else centered(d, pct >= 0 ? 31 : 34, value, 1);
  if (pct >= 0) bar(d, 14, 45, 100, pct);
}

// Gravar por cima de um slot ou de um preset ocupado: a caixa fica até o clique (grava) ou o giro
// (cancela).
static void draw_confirm(Display& d, const EngineState& e, int id) {
  char title[24], what[16];
  StrBuf t(title, sizeof title);
  bool clear = id == kMiLoopClear || id == kMiLoopClearAll || id == kMiSeqClear || id == kMiSeqClearAll;
  if (id == kMiSeqClear) {
    // Apagar no SEQ: o passo do cursor e o que tem nele, ou quantos passos o padrão tem.
    t.add("APAGAR O PASSO ").add_int(e.seq_cursor + 1);
    seq_step_text(e, e.seq_cursor, what, sizeof what);
  } else if (id == kMiSeqClearAll) {
    int n = 0;
    for (const Step& st : e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)].step) n += st.kind != kStepRest;
    t.add("APAGAR O PADRAO ").put((char)('A' + clampi(e.seq_bank.active, 0, kSeqPatterns - 1)));
    StrBuf w(what, sizeof what);
    w.add_int(n).add(n == 1 ? " PASSO" : " PASSOS");
  } else if (clear) {
    // Apagar no looper: a trilha escolhida, ou quantas trilhas o loop tem.
    StrBuf w(what, sizeof what);
    if (id == kMiLoopClear) {
      t.add("APAGAR A TRILHA");
      w.add("T").add_int(e.loop_track + 1);
    } else {
      int n = 0;
      for (int i = 0; i < kLoopTracks; i++) n += (e.loop_content >> i) & 1;
      t.add("APAGAR TODO O LOOP");
      w.add_int(n).add(n == 1 ? " TRILHA" : " TRILHAS");
    }
  } else if (id == kMiPresetSave) {
    t.add("GRAVAR POR CIMA DE");
    preset_text(e, e.preset_sel, what, sizeof what);
  } else {
    t.add("GRAVAR POR CIMA DE");
    StrBuf w(what, sizeof what);
    w.add(e.user[clampi(e.save_slot, 0, kNumUserSlots - 1)].name);
  }
  d.fill(4, 10, 120, 52, false);
  d.frame(4, 10, 120, 52);
  centered(d, 14, title, 1);
  // O nome de um passo pode passar da caixa em 2x ("D#dim(addb9)/C#"): aí vai em 1x.
  if (Display::text_width(what, 2) <= 116) centered(d, 26, what, 2);
  else centered(d, 30, what, 1);
  centered(d, 44, clear ? "clique: apaga" : "clique: grava", 1);
  centered(d, 53, "girar: cancela", 1);
}

// Menu do encoder: página ou itens, 5 linhas de 10 px, a escolhida invertida.
static void draw_menu(Display& d, const EngineState& e) {
  const MenuPage& p = kMenuPages[e.menu_page];
  char title[24];
  StrBuf tb(title, sizeof title);
  tb.add(e.menu_level == 1 ? "MENU" : p.name);
  // Nas subpáginas do editor, a camada que elas ajustam.
  if (e.menu_level > 1 && p.parent == kPageSound && p.items[0] >= kMiParam1)
    tb.add(e.edit_layer == kLayerChord ? " ACORDE" : " NOTAS");
  int lw = d.label(0, 0, title);
  const char* hint = e.menu_level == 3 ? "girar muda" : "clique entra";
  int hx = 127 - Display::text_width(hint);
  if (hx > lw + 2) d.text(hx, 1, hint);  // a dica só cabe ao lado de um título curto
  int n = e.menu_level == 1 ? kNumRootPages : p.n;
  int sel = e.menu_level == 1 ? e.menu_page : e.menu_item;
  int first = sel >= 5 ? sel - 4 : 0;
  for (int r = 0; r < 5 && first + r < n; r++) {
    int i = first + r, y = 12 + r * 10;
    bool on_row = i == sel && e.menu_level != 3;
    if (on_row) d.fill(0, y - 1, 128, 9);
    if (e.menu_level == 1) {
      d.text(2, y, kMenuPages[i].name, 1, !on_row);
      continue;
    }
    int id = p.items[i];
    d.text(2, y, menu_item_name(id), 1, !on_row);
    char val[16];
    Engine::menu_value(e, id, val, sizeof val);
    int w = Display::text_width(val);
    if (i == sel && e.menu_level == 3) {
      d.fill(125 - w, y - 1, w + 3, 9);
      d.text(126 - w, y, val, 1, false);
    } else {
      d.text(126 - w, y, val, 1, !on_row);
    }
  }
  if (e.confirm) draw_confirm(d, e, p.items[e.menu_item]);
}

// Bateria crítica: o aviso fica na tela até a plataforma desligar. Diz o que fazer e quanto a bateria
// tem, porque ligar com ela abaixo de 3,5 V também cai aqui, ~5 s depois, e parecia travamento.
static void draw_shutdown(Display& d, const EngineState& e) {
  char buf[16];
  battery_text(e.battery_mv, e.battery_pct, buf, sizeof buf);
  d.frame(0, 0, 128, 64);
  centered(d, 4, "CARREGUE", 2);
  centered(d, 21, "A BATERIA", 2);
  centered(d, 40, buf, 1);
  // O loop fica na PSRAM, que o desligar apaga: ele não volta com a sessão.
  centered(d, 52, e.loop_content ? "salvo; loop perdido" : "salvo, desligando", 1);
}

// Linha de baixo do acorde: o romano à esquerda; à direita, "trava " e o que a direção fez (no
// EMPRESTIMO, a origem; "sem grau" na b5 do blues), ou a barra do bend no EXPRESSAO.
static void chord_line(Display& d, const EngineState& e) {
  char left[24], right[24];
  StrBuf l(left, sizeof left), r(right, sizeof right);
  if (e.chord_dir != kDirCenter) {
    if (e.chord_locked) r.add("trava ");
    if (e.chord_map == kMapBorrow) r.add(e.chord.source ? borrow_source(e.chord) : "sem grau");
    else r.add(joy_label(e.chord_map, e.chord_dir));
  }
  int rw = Display::text_width(right);
  l.add(e.chord_roman);
  // "hold" só cabe com folga; o cabeçalho já mostra o HOLD.
  if (e.chord_latched && Display::text_width(left) + Display::text_width("  hold") + 4 + rw <= 128) l.add("  hold");
  d.text(0, 38, left);
  if (right[0]) d.text(127 - rw, 38, right);
  if (e.joy_map == kMapExpr && e.bend) {  // bend: marca no meio, barra para o lado
    int w = e.bend * 20 / 8192;
    d.fill(w < 0 ? 107 + w : 107, 40, w < 0 ? -w : w, 3);
    d.fill(107, 38, 1, 7);
  }
}

// Posição no loop: compasso.tempo e, com o comprimento já conhecido, o total ("2.3/4").
static void loop_position(char* out, int max, const EngineState& e) {
  StrBuf b(out, max);
  int bpm = e.bpm > 0 ? e.bpm : 120;
  uint32_t q = (uint32_t)((uint64_t)e.loop_pos * (uint32_t)bpm * 4u / 11520000u);  // semínimas
  b.add_int((int)(q / 4 + 1)).add(".").add_int((int)(q % 4 + 1));
  if (e.loop_len) b.add("/").add_int(loop_bars_near(e.loop_len, bpm));
}

// Modo SEQ: o estado, o padrão e a divisão; os passos do comprimento, 8 px cada (cheio: acorde; traço:
// liga; ponto: pausa), com o que toca marcado em cima e o cursor embaixo; e o acorde do passo (tocando,
// o que soa; parado, o do cursor). y 12–45; as duas linhas de baixo são as de sempre.
static void draw_seq(Display& d, const EngineState& e) {
  const Pattern& p = e.seq_bank.pat[clampi(e.seq_bank.active, 0, kSeqPatterns - 1)];
  d.text(0, 12, seq_state_name(e.seq));
  char buf[24];
  StrBuf b(buf, sizeof buf);
  b.put((char)('A' + clampi(e.seq_bank.active, 0, kSeqPatterns - 1))).add(" ");
  b.add(kSeqDivs[clampi(p.div, 0, kNumSeqDivs - 1)].name);
  if (p.swing > kSeqSwingMin) b.add(" sw");
  d.text(127 - Display::text_width(buf), 12, buf);
  int len = clampi(p.length, 1, kSeqSteps);
  for (int i = 0; i < len; i++) {
    int x = i * 8;
    uint8_t kind = p.step[i].kind;
    if (kind == kStepChord) d.fill(x + 1, 24, 6, 7);
    else if (kind == kStepTie) d.fill(x, 26, 8, 3);
    else d.fill(x + 3, 27, 2, 2);
    if (i == e.seq_play) d.fill(x + 1, 21, 6, 2);
    if (i == e.seq_cursor) d.fill(x + 1, 33, 6, 2);
  }
  if (e.seq_cursor >= len && e.seq_cursor < kSeqSteps) d.fill(e.seq_cursor * 8 + 1, 33, 6, 2);  // o passo novo
  if (e.seq_play >= 0 && e.chord_on) {
    d.text(0, 37, e.chord_name);
  } else if (!seq_has_chords(p) && e.seq != kSqStep) {
    d.text(0, 37, "clique: passo a passo");
  } else {
    seq_step_text(e, e.seq_play >= 0 ? e.seq_play : e.seq_cursor, buf, sizeof buf);
    d.text(0, 37, buf);
  }
}

// Modo LOOP, com loop (ou gravando o primeiro): o estado, a volta com a marca de cada compasso, a
// posição e o acorde, e as trilhas (cheia: com conteúdo; contorno: muda; ponto: gravando; traço: a
// escolhida). Volta 1–4 em y 12–55; a última linha é a de sempre.
static void draw_loop(Display& d, const EngineState& e, bool flats) {
  centered(d, 12, e.loop_cue ? "ESPERA" : loop_state_name(e.loop), 2);
  int bpm = e.bpm > 0 ? e.bpm : 120;
  d.frame(0, 29, 128, 5);
  if (e.loop_len) {
    int bars = loop_bars_near(e.loop_len, bpm);
    d.fill(1, 30, (int)((uint64_t)126 * e.loop_pos / e.loop_len), 3);
    for (int k = 1; k < bars; k++) d.fill(1 + 126 * k / bars, 34, 1, 2);
  } else {  // primeira gravação aberta: a barra anda dentro do compasso, com a marca de cada tempo
    uint32_t bar = loop_bar_frames(1, bpm);
    d.fill(1, 30, (int)((uint64_t)126 * (e.loop_pos % bar) / bar), 3);
    for (int k = 1; k < 4; k++) d.fill(1 + 126 * k / 4, 34, 1, 2);
  }
  char buf[24];
  loop_position(buf, sizeof buf, e);
  int px = d.text(0, 37, buf);
  const char* right = e.chord_on ? e.chord_name : pc_name(e.key, flats);
  int rw = Display::text_width(right);
  if (127 - rw >= px + 6) d.text(127 - rw, 37, right);  // um nome longo demais não cobre a posição
  for (int t = 0; t < kLoopTracks; t++) {
    int x = t * 32;
    char name[4] = {'T', (char)('1' + t), 0, 0};
    bool has = (e.loop_content >> t) & 1u;
    if (has && !e.loop_mute[t]) d.label(x, 46, name);
    else if (has) { d.frame(x, 46, 15, 9); d.text(x + 2, 47, name); }
    else d.text(x + 2, 47, name);
    if (t == e.loop_track) d.fill(x, 55, 15, 1);
    if ((e.loop == kLoopRec || e.loop == kLoopDub) && t == e.loop_rec) d.fill(x + 18, 49, 3, 3);
  }
}

void draw_ui(Display& d, const EngineState& e, const InputState& in, bool flats) {
  d.clear();
  // No repouso e desligado a tela fica apagada (a placa ainda desliga o OLED).
  if (e.power == kPowerSleep || e.power == kPowerOff) return;
  if (e.power == kPowerShutdown) {
    draw_shutdown(d, e);
    return;
  }
  if (e.menu_level) {
    draw_menu(d, e);
    if (e.overlay != kOvNone) draw_overlay(d, e, flats);
    return;
  }
  char buf[32];
  // Cabeçalho: modo, modo do joystick (fora do PADRAO, nos modos de acorde), hold, fone, USB, bateria.
  // Sem espaço antes da bateria, o FONE sai (a troca do fone já tem aviso); a USB tem lugar fixo.
  int x = d.label(0, 0, mode_name(e.mode)) + 3;
  if (e.mode != kModeNote && e.joy_map != kMapDefault) x += d.label(x, 0, joy_map_tag(e.joy_map)) + 3;
  if (e.hold) x += d.label(x, 0, "HOLD") + 3;
  int right = 108;  // até onde vai o texto antes da bateria
  if (e.usb) {
    usb_icon(d, 101, 1);
    right = 99;
  }
  if (in.jack_inserted && x + Display::text_width("FONE") <= right) x += d.text(x, 1, "FONE") + 2;
  // Bateria baixa: o ícone pisca (meio segundo aceso, meio apagado).
  if (e.battery != kBatteryLow || e.blink) battery(d, 110, 1, in.battery_pct);
  {
    StrBuf b(buf, sizeof buf);
    b.add_int(in.battery_pct);
    int bx = right - Display::text_width(buf);
    if (bx >= x) d.text(bx, 1, buf);  // sem espaço (HOLD e FONE com um modo longo), só o ícone
  }

  int layer = e.mode == kModeNote ? kLayerNote : kLayerChord;
  bool loop_body = e.mode == kModeLoop && e.loop != kLoopEmpty && e.loop != kLoopArmed;
  if (loop_body) {
    draw_loop(d, e, flats);
  } else if (e.mode == kModeSeq) {
    draw_seq(d, e);
  } else if (e.mode == kModeLoop) {
    // Sem loop: o que o clique faz, e que o loop não fica salvo.
    centered(d, 12, loop_state_name(e.loop), 2);
    centered(d, 30, e.loop == kLoopArmed ? "toque para gravar" : "clique: arma", 1);
    centered(d, 39, e.loop == kLoopArmed ? "clique: cancela" : "nao fica salvo", 1);
  } else if (e.mode != kModeNote) {
    if (e.chord_on) {
      int sc = Display::text_width(e.chord_name, 3) <= 124 ? 3 : 2;
      centered(d, sc == 3 ? 13 : 17, e.chord_name, sc);
      chord_line(d, e);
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
  if (!loop_body) {
    key_text(buf, sizeof buf, e, flats);
    int kx = d.text(0, 47, buf);
    // Som da camada à direita; com um tom de nome longo, o fim do nome do som é cortado.
    char sound[16];
    sound_label(e, layer, sound, sizeof sound);
    int len = 0;
    while (sound[len]) len++;
    while (len > 0 && 127 - Display::text_width(sound) < kx + 5) sound[--len] = 0;
    d.text(127 - Display::text_width(sound), 47, sound);
  }
  {
    // Última linha: o parâmetro do modo (o que vermelho + encoder muda) e o tempo.
    mode_param_text(buf, sizeof buf, e);
    d.text(0, 56, buf);
    tempo_mark(d, 56, e.bpm);
  }
  if (e.overlay != kOvNone) draw_overlay(d, e, flats);
}

}  // namespace openchord
