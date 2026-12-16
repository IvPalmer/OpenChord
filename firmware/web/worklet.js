// AudioWorklet: roda o núcleo (WebAssembly) inteiro na thread de áudio.
// Entrada: mensagens da página (teclas, botões, joystick...). Saída: áudio, tela, MIDI e depuração.
class GrauProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.e = null;
    this.pending = [];
    this.quantum = 0;
    this.lastFrame = -1;
    this.port.onmessage = (ev) => (this.e ? this.handle(ev.data) : this.pending.push(ev.data));
    const { wasm, keys } = options.processorOptions;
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
        this.init(keys);
        for (const m of this.pending) this.handle(m);
        this.pending = [];
      })
      .catch((err) => this.port.postMessage({ t: 'error', msg: String(err) }));
  }

  str(ptr) {
    const u8 = new Uint8Array(this.mem.buffer);
    let s = '';
    while (u8[ptr]) s += String.fromCharCode(u8[ptr++]);
    return s;
  }

  init(keys) {
    const e = this.e;
    e.sim_init(keys);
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
    this.lastFrame = -1;
    this.port.postMessage({ t: 'ready', keys, keymap, presets, scales, pins });
  }

  handle(m) {
    const e = this.e;
    switch (m.t) {
      case 'key': e.sim_key(m.i, m.d); break;
      case 'fn': e.sim_fn(m.i, m.d); break;
      case 'encsw': e.sim_enc_sw(m.d); break;
      case 'joysw': e.sim_joy_sw(m.d); break;
      case 'joy': e.sim_joystick(m.x, m.y); break;
      case 'enc': e.sim_encoder(m.d); break;
      case 'bat': e.sim_battery(m.mv); break;
      case 'jack': e.sim_jack(m.v); break;
      case 'init': this.init(m.keys); break;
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
    e.sim_process(n);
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
      this.port.postMessage({ t: 'dbg', d, chord: this.str(e.sim_chord_name()) }, [d.buffer]);
    }
    return true;
  }
}

registerProcessor('grau', GrauProcessor);
