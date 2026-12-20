// A partida e a memória são compartilhadas com o simulador em firmware/web/audio.js.
let info = null, d = [], chord = '', sounds = [], ultimoMaskVisual = -1;
const MODES = ['chord', 'note', 'strum', 'arp', 'repeat', 'seq', 'loop'];
const audio = OpenChordAudio.criar({
  wasm: wasmBase64, worklet: codigoWorklet, keys: () => 7,
  botao: document.getElementById('power'), podeGravar: () => true, onMessage: fromWorklet,
  textos: { ligado: 'Sound on', pausado: 'Sound paused', ativar: 'Tap to enable sound' },
  onRate: (hz) => { document.getElementById('msg').textContent = `Warning: browser audio is running at ${hz} Hz; the core expects 48 kHz.`; },
  onError: (e) => { document.getElementById('msg').textContent = 'Audio failed to start: ' + (e && e.message ? e.message : e); },
  onStart: (send) => {
    document.getElementById('msg').textContent = '';
    send({ t: 'bat', mv: 3900 }); send({ t: 'jack', v: 0 }); send({ t: 'usb', v: 0 });
  },
});
const { send, powerOn, b64, lerBlocos, gravarBloco } = audio;
let telaDoWorklet = false;
async function iniciarTelaSilenciosa() {
  try {
    const modulo = await WebAssembly.compile(b64(wasmBase64)), imports = {};
    for (const imp of WebAssembly.Module.imports(modulo)) {
      imports[imp.module] = imports[imp.module] || {};
      if (imp.kind === 'function') imports[imp.module][imp.name] = () => 0;
    }
    const instancia = await WebAssembly.instantiate(modulo, imports), e = instancia.exports;
    e._initialize?.();
    lerBlocos().forEach((bloco, area) => {
      if (bloco && bloco.byteLength <= e.sim_store_max()) {
        new Uint8Array(e.memory.buffer, e.sim_store_buf(area), bloco.byteLength).set(new Uint8Array(bloco));
        e.sim_store_load(area, bloco.byteLength);
      }
    });
    e.sim_init(7); e.sim_battery(3900); e.sim_jack(0); e.sim_usb(0);
    // Um bloco silencioso atualiza os indicadores; não abre AudioContext nem mantém um laço.
    e.sim_process(128);
    if (!telaDoWorklet) drawOled(new Uint8Array(e.memory.buffer, e.sim_framebuffer(), 1024));
  } catch (e) {
    if (!telaDoWorklet) document.getElementById('msg').textContent = 'Display preview unavailable: ' + e.message;
  }
}
function fromWorklet(m) {
  if (m.t === 'ready') info = m;
  else if (m.t === 'fb') { telaDoWorklet = true; drawOled(m.fb); }
  else if (m.t === 'dbg') {
    d = m.d; chord = m.chord; sounds = m.sounds;
    document.getElementById('acorde').textContent = d[47] ? chord : '';
    document.getElementById('acorde-inicio').textContent = d[47] ? chord : '';
    document.getElementById('modo').textContent = MODES[d[38]] || '';
    atualizarDicaJoy();
    const mudouTeclas = ultimoMaskVisual !== d[62]; ultimoMaskVisual = d[62];
    if (mudouTeclas) for (let i = 0; i < 7; i++) objetos.get(`tecla_${i + 1}`).grupo.traverse((mesh) => {
      if (mesh.isMesh) { const acesa = d[62] & (1 << i);
        const clara = mesh.userData.corNome === 'plastic_white';
        mesh.material.emissive.set(acesa ? '#e0805f' : clara ? '#fff2d8' : '#000000');
        mesh.material.emissiveIntensity = acesa ? .22 : clara ? .12 : 0; }
    });
    if (mudouTeclas) solicitar();
  } else if (m.t === 'store') gravarBloco(m.area, m.bytes);
  else if (m.t === 'error') document.getElementById('msg').textContent = 'Core error: ' + m.msg;
}
