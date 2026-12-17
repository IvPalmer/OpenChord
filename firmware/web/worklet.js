// AudioWorklet: roda o núcleo (WebAssembly) inteiro na thread de áudio.
// Entrada: mensagens da página (teclas, botões, joystick...). Saída: áudio, tela, MIDI e depuração.
class OpenChordProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.e = null;
    this.pending = [];
    this.quantum = 0;
    this.t = 0;              // amostras desde o início
    this.pressAt = {};       // quando cada botão foi apertado
    this.releases = [];      // solturas adiadas: { id, at, apply }
    this.lastFrame = -1;
    this.port.onmessage = (ev) => (this.e ? this.handle(ev.data) : this.pending.push(ev.data));
    const { wasm, keys, stores } = options.processorOptions;
    WebAssembly.compile(wasm)
      .then((mod) => {
        // O núcleo não usa nada do ambiente; qualquer import que o Emscripten deixe vira stub.
        const imports = {};
        for (const imp of WebAssembly.Module.imports(mod)) {
          imports[imp.module] = imports[imp.module] || {};
          if (imp.kind === 'function') imports[imp.module][imp.name] = () => 0;
        }
        return WebAssembly.instantiate(mod, imports);
      })
      .then((inst) => {
        const e = inst.exports;
        if (e._initialize) e._initialize();
        this.e = e;
        this.mem = e.memory;
        this.init(keys, stores);
        for (const m of this.pending) this.handle(m);
        this.pending = [];
      })
      .catch((err) => this.port.postMessage({ t: 'error', msg: String(err) }));
  }

  // Strings do núcleo, em UTF-8 (as legendas têm acentos). O escopo do worklet pode não ter TextDecoder.
  str(ptr) {
    const u8 = new Uint8Array(this.mem.buffer);
    let s = '';
    while (u8[ptr]) s += '%' + u8[ptr++].toString(16).padStart(2, '0');
    return decodeURIComponent(s);
  }

  // stores: [sons, presets, seq], os blocos que a página guardou (localStorage), lidos pelo aparelho ao
  // ligar.
  init(keys, stores) {
    const e = this.e;
    (stores || []).forEach((store, area) => {
      if (store && store.byteLength && store.byteLength <= e.sim_store_max()) {
        new Uint8Array(this.mem.buffer, e.sim_store_buf(area), store.byteLength).set(new Uint8Array(store));
        e.sim_store_load(area, store.byteLength);
      }
    });
    e.sim_init(keys);
    this.storeWrites = [0, 1, 2].map((a) => e.sim_store_writes(a));
    this.L = new Float32Array(this.mem.buffer, e.sim_buf_l(), 128);
    this.R = new Float32Array(this.mem.buffer, e.sim_buf_r(), 128);
    const keymap = [];
    for (let k = 0; k < e.sim_num_keys(); k++) keymap.push({ ch: e.sim_key_channel(k), deg: e.sim_key_degree(k) });
    const presets = [];
    for (let i = 0; this.str(e.sim_preset_name(i)); i++) presets.push(this.str(e.sim_preset_name(i)));
    const scales = [];
    for (let i = 0; this.str(e.sim_scale_name(i)); i++) scales.push(this.str(e.sim_scale_name(i)));
    const pins = [];
    for (let i = 0; e.sim_pin(i) >= 0; i++) pins.push(e.sim_pin(i));
    // Legendas do joystick por mapa: joymaps[mapa][d - 1], d = 1–8 no sentido horário a partir de cima.
    const joymaps = [];
    for (let m = 0; this.str(e.sim_dir_label(m, 1)); m++) {
      const l = [];
      for (let d = 1; d <= 8; d++) l.push(this.str(e.sim_dir_label(m, d)));
      joymaps.push(l);
    }
    // Legendas do clique do joystick e do MODO por modo: hints[modo] = [clique, MODO] (control_hint).
    const hints = [];
    for (let m = 0; this.str(e.sim_hint(0, m)); m++) hints.push([this.str(e.sim_hint(0, m)), this.str(e.sim_hint(1, m))]);
    this.lastFrame = -1;
    this.port.postMessage({ t: 'ready', keys, keymap, presets, scales, pins, joymaps, hints });
  }

  // Um clique rápido do mouse (ou o primeiro clique, que liga o som e chega junto com a soltura)
  // duraria menos que o debounce de 3 ms do firmware e se perderia. Toda pressão dura ao menos
  // 30 ms: a soltura que chega antes disso espera.
  press(id, d, apply) {
    const MIN = 1440;  // 30 ms a 48 kHz
    if (d) {
      this.releases = this.releases.filter((r) => r.id !== id);  // vira uma pressão só
      this.pressAt[id] = this.t;
      apply(1);
    } else if (this.t - (this.pressAt[id] ?? -MIN) < MIN) {
      this.releases.push({ id, at: this.pressAt[id] + MIN, apply });
    } else {
      apply(0);
    }
  }

  handle(m) {
    const e = this.e;
    switch (m.t) {
      case 'key': this.press('k' + m.i, m.d, (d) => e.sim_key(m.i, d)); break;
      case 'fn': this.press('f' + m.i, m.d, (d) => e.sim_fn(m.i, d)); break;
      case 'encsw': this.press('e', m.d, (d) => e.sim_enc_sw(d)); break;
      case 'joysw': this.press('j', m.d, (d) => e.sim_joy_sw(d)); break;
      case 'joy': e.sim_joystick(m.x, m.y); break;
      case 'enc': e.sim_encoder(m.d); break;
      case 'bat': e.sim_battery(m.mv); break;
      case 'jack': e.sim_jack(m.v); break;
      case 'usb': e.sim_usb(m.v); break;
      case 'init': this.init(m.keys, m.stores); break;
    }
  }

  process(inputs, outputs) {
    const out = outputs[0];
    const n = out[0].length;
    if (!this.e) {
      for (const ch of out) ch.fill(0);
      return true;
    }
    const e = this.e;
    if (this.releases.length) {
      const due = this.releases.filter((r) => r.at <= this.t);
      this.releases = this.releases.filter((r) => r.at > this.t);
      for (const r of due) r.apply(0);
    }
    e.sim_process(n);
    this.t += n;
    out[0].set(this.L.subarray(0, n));
    if (out[1]) out[1].set(this.R.subarray(0, n));
    const nm = e.sim_midi_pop();
    if (nm > 0) {
      const bytes = new Uint8Array(this.mem.buffer, e.sim_midi_buf(), nm).slice();
      this.port.postMessage({ t: 'midi', bytes }, [bytes.buffer]);
    }
    // ~30 quadros por segundo de tela e de depuração.
    if (++this.quantum % 12 === 0) {
      const fid = e.sim_frame_id();
      if (fid !== this.lastFrame) {
        this.lastFrame = fid;
        const fb = new Uint8Array(this.mem.buffer, e.sim_framebuffer(), 1024).slice();
        this.port.postMessage({ t: 'fb', fb }, [fb.buffer]);
      }
      const d = new Int32Array(this.mem.buffer, e.sim_debug(), e.sim_debug_len()).slice();
      const sounds = [this.str(e.sim_sound_name(0)), this.str(e.sim_sound_name(1))];
      this.port.postMessage({ t: 'dbg', d, chord: this.str(e.sim_chord_name()), sounds }, [d.buffer]);
      // O aparelho gravou os sons do usuário, os presets ou os padrões do SEQ: a página guarda o bloco.
      for (let area = 0; area < this.storeWrites.length; area++) {
        const w = e.sim_store_writes(area);
        if (w === this.storeWrites[area]) continue;
        this.storeWrites[area] = w;
        const bytes = new Uint8Array(this.mem.buffer, e.sim_store_buf(area), e.sim_store_len(area)).slice();
        this.port.postMessage({ t: 'store', area, bytes }, [bytes.buffer]);
      }
    }
    return true;
  }
}

registerProcessor('openchord', OpenChordProcessor);
