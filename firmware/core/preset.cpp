#include "preset.h"

#include "theory.h"
#include "util.h"

namespace openchord {

static uint32_t fnv1a(const uint8_t* p, int n) {
  uint32_t h = 2166136261u;
  for (int i = 0; i < n; i++) h = (h ^ p[i]) * 16777619u;
  return h;
}

static void put16(uint8_t* p, int v) { p[0] = (uint8_t)(v & 0xFF); p[1] = (uint8_t)((v >> 8) & 0xFF); }
static int get16(const uint8_t* p) { return (int16_t)(uint16_t)(p[0] | (p[1] << 8)); }
static void put32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (8 * i)); }
static uint32_t get32(const uint8_t* p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int record_len(int fields, int keys, int params) {
  return 1 + fields + 3 * keys + kNumLayers * (1 + kSoundName + 2 * params);
}

static uint8_t* put_record(uint8_t* p, const Preset& r) {
  *p++ = r.used ? 1 : 0;
  // Os kPresetFields bytes, na ordem de Preset.
  *p++ = (uint8_t)r.key;
  *p++ = (uint8_t)r.scale;
  *p++ = r.mode;
  *p++ = r.style;
  put16(p, r.bpm);
  p += 2;
  *p++ = r.strum_ms;
  *p++ = r.strum_down ? 1 : 0;
  *p++ = r.arp_pattern;
  *p++ = r.arp_div;
  *p++ = r.rep_div;
  *p++ = r.rep_gate;
  for (int l = 0; l < kNumLayers; l++) *p++ = r.bright[l];
  *p++ = (uint8_t)r.chord_octave;
  *p++ = (uint8_t)r.note_octave;
  *p++ = r.lead ? 1 : 0;
  *p++ = r.bass;
  *p++ = r.two_key_slash ? 1 : 0;
  *p++ = r.fx_on ? 1 : 0;
  *p++ = r.dly_div;
  *p++ = r.dly_fb;
  *p++ = r.dly_tone;
  *p++ = r.reverb;
  *p++ = r.joy_map;
  for (int k = 0; k < kMaxKeys; k++) {
    *p++ = (uint8_t)r.key_oct[k];
    *p++ = (uint8_t)r.key_inv[k];
    *p++ = (uint8_t)((r.key_lock[k] & 0x0F) | (r.key_lock_map[k] << 4));
  }
  for (int l = 0; l < kNumLayers; l++) {
    *p++ = r.sound_id[l];
    for (int i = 0; i < kSoundName; i++) *p++ = (uint8_t)(i < kSoundName - 1 ? r.sound[l].name[i] : 0);
    for (int k = 0; k < kNumSoundParams; k++, p += 2) put16(p, r.sound[l].v[k]);
  }
  return p;
}

// Trava gravada: a direção e o modo do joystick dela. Fora da faixa, ou num modo que não escolhe
// acorde: sem trava. Na versão 1 o byte é só a direção (modo PADRAO).
static void get_lock(uint8_t v, int version, Preset& r, int k) {
  int dir = version < 2 ? v : v & 0x0F, map = version < 2 ? kMapDefault : v >> 4;
  bool ok = dir > kDirCenter && dir < kDirCount && map < kNumJoyMaps && joy_map_types(map);
  r.key_lock[k] = ok ? (uint8_t)dir : (uint8_t)kDirCenter;
  r.key_lock_map[k] = ok ? (uint8_t)map : (uint8_t)kMapDefault;
}

// Lê um registro gravado com fields bytes de campos, keys teclas e params parâmetros por som, e põe
// tudo na faixa.
static const uint8_t* get_record(const uint8_t* p, int version, int fields, int keys, int params, Preset& r) {
  r = Preset{};
  const uint8_t* end = p + 1 + fields;  // onde acabam os campos (os a mais são pulados)
  r.used = *p++ != 0;
  r.key = (int8_t)wrap12((int8_t)*p++);
  r.scale = (int8_t)clampi((int8_t)*p++, 0, kNumScales - 1);
  r.mode = *p++;
  r.style = *p++;
  r.bpm = (uint16_t)get16(p);
  p += 2;
  r.strum_ms = *p++;
  r.strum_down = *p++ != 0;
  r.arp_pattern = *p++;
  r.arp_div = *p++;
  r.rep_div = *p++;
  r.rep_gate = *p++;
  for (int l = 0; l < kNumLayers; l++) r.bright[l] = (uint8_t)clampi(*p++, 0, 100);
  r.chord_octave = (int8_t)clampi((int8_t)*p++, -2, 2);
  r.note_octave = (int8_t)clampi((int8_t)*p++, -2, 2);
  r.lead = *p++ != 0;
  r.bass = *p++;
  r.two_key_slash = *p++ != 0;
  r.fx_on = *p++ != 0;
  r.dly_div = *p++;
  r.dly_fb = *p++;
  r.dly_tone = *p++;
  r.reverb = *p++;
  r.joy_map = fields > kPresetFieldsV1 ? *p++ : (uint8_t)kMapDefault;
  if (r.joy_map >= kNumJoyMaps) r.joy_map = kMapDefault;
  p = end;
  for (int k = 0; k < keys; k++) {
    int8_t oct = (int8_t)*p++, inv = (int8_t)*p++;
    uint8_t lock = *p++;
    if (k >= kMaxKeys) continue;
    r.key_oct[k] = (int8_t)clampi(oct, -2, 2);
    r.key_inv[k] = (int8_t)clampi(inv, 0, kMaxChordTones - 1);
    get_lock(lock, version, r, k);
  }
  for (int l = 0; l < kNumLayers; l++) {
    Sound& s = r.sound[l];
    r.sound_id[l] = *p++;
    for (int i = 0; i < kSoundName; i++) s.name[i] = (char)*p++;
    s.name[kSoundName - 1] = 0;
    for (int i = 0; s.name[i]; i++)  // só ASCII visível no nome
      if (s.name[i] < 32 || s.name[i] > 126) s.name[i] = '?';
    for (int k = 0; k < kNumSoundParams; k++) s.v[k] = kParams[k].def;
    for (int k = 0; k < params; k++, p += 2)
      if (k < kNumSoundParams) s.v[k] = (int16_t)get16(p);
    sound_clamp(s);
  }
  return p;
}

int preset_encode(const PresetBank& b, uint8_t* out, int max) {
  int len = kPresetHeader + 8 + kPresetRecords * record_len(kPresetFields, kMaxKeys, kNumSoundParams);
  if (!out || max < len) return 0;
  uint8_t* p = out + kPresetHeader;
  *p++ = kPresetRecords;
  *p++ = kMaxKeys;
  *p++ = kNumSoundParams;
  *p++ = kPresetFields;
  *p++ = b.dim_time;
  *p++ = b.sleep_time;
  *p++ = 0;
  *p++ = 0;
  for (int i = 0; i < kNumPresets; i++) p = put_record(p, b.preset[i]);
  put_record(p, b.resume);
  put32(out, kPresetMagic);
  put16(out + 4, kPresetVersion);
  put16(out + 6, len - kPresetHeader);
  put32(out + 8, fnv1a(out + kPresetHeader, len - kPresetHeader));
  return len;
}

bool preset_decode(const uint8_t* in, int n, PresetBank& b) {
  if (!in || n < kPresetHeader + 8) return false;
  uint16_t version = (uint16_t)get16(in + 4);
  if (get32(in) != kPresetMagic || version < 1 || version > kPresetVersion) return false;
  int len = (uint16_t)get16(in + 6);
  if (len != n - kPresetHeader || fnv1a(in + kPresetHeader, len) != get32(in + 8)) return false;
  const uint8_t* p = in + kPresetHeader;
  int records = p[0], keys = p[1], params = p[2];
  int fields = version < 2 ? kPresetFieldsV1 : p[3];
  if (records < 1 || keys < 1 || params < 1 || params > kNumSoundParams || fields < kPresetFieldsV1) return false;
  if (8 + records * record_len(fields, keys, params) != len) return false;
  // Daqui em diante a leitura não falha (tamanho e soma conferidos): lê direto em b, sem uma cópia
  // do banco na pilha (a tarefa principal da placa tem pouca).
  b.dim_time = p[4];
  b.sleep_time = p[5];
  p += 8;
  for (int i = 0; i < kPresetRecords; i++) {
    Preset& dst = i < kNumPresets ? b.preset[i] : b.resume;
    if (i < records) p = get_record(p, version, fields, keys, params, dst);
    else dst = Preset{};
  }
  return true;
}

}  // namespace openchord
