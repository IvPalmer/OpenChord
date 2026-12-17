// Copiado de firmware/web/app.js; manter em sincronia com a partida e a memória do simulador.
let ctx = null, node = null, starting = null, info = null;
let d = [], chord = '', sounds = [];
let ultimoMaskVisual = -1;
const MODES = ['chord', 'note', 'strum', 'arp', 'repeat', 'seq', 'loop'];
const outbox = [];
const send = (m) => node ? node.port.postMessage(m) : outbox.push(m);
  function b64(s) {
    const bin = atob(s);
    const u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return u.buffer;
  }

  // Memória do usuário: os blocos que a placa guarda na NVS ficam aqui no localStorage, em base64, e
  // voltam ao aparelho quando ele liga. Área 0: slots de som e favoritos; área 1: presets P1–P4 e os
  // tempos do SISTEMA. O núcleo confere cada bloco e ignora o que estiver corrompido.
  const BLOCOS = ['openchord.sons', 'openchord.presets'];
  function lerBlocos() {
    return BLOCOS.map((k) => {
      try { const s = localStorage.getItem(k); return s ? b64(s) : null; } catch (e) { return null; }
    });
  }
  function gravarBloco(area, bytes) {
    let s = '';
    for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    try { localStorage.setItem(BLOCOS[area], btoa(s)); } catch (e) { /* sem localStorage */ }
  }

  // iOS: o Web Audio fica mudo com a chave de silêncio, a menos que a sessão de áudio da página
  // seja de "playback". navigator.audioSession faz isso no iOS 17+; nos outros, um <audio> em
  // loop tocando silêncio faz o mesmo. Os dois só valem dentro de um gesto (toque ou clique).
  let keepAlive = null;
  function silentWav() {
    const n = 4000, b = new Uint8Array(44 + n);
    const v = new DataView(b.buffer);
    const str = (o, t) => { for (let i = 0; i < t.length; i++) b[o + i] = t.charCodeAt(i); };
    str(0, 'RIFF'); v.setUint32(4, 36 + n, true); str(8, 'WAVEfmt '); v.setUint32(16, 16, true);
    v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 8000, true); v.setUint32(28, 8000, true);
    v.setUint16(32, 1, true); v.setUint16(34, 8, true); str(36, 'data'); v.setUint32(40, n, true);
    b.fill(128, 44);  // 8 bits sem sinal: 128 é o zero
    let bin = '';
    for (const x of b) bin += String.fromCharCode(x);
    return 'data:audio/wav;base64,' + btoa(bin);
  }
  function playbackSession() {
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) {}
    if (!keepAlive) {
      keepAlive = new Audio(silentWav());
      keepAlive.loop = true;
      keepAlive.setAttribute('playsinline', '');
    }
    if (keepAlive.paused) keepAlive.play().catch(() => {});
  }

  // O botão mostra o estado real do áudio (no iPhone ele pode ficar suspenso até um toque).
  function audioStatus() {
    const b = document.getElementById('power');
    if (!ctx) return;
    const on = ctx.state === 'running';
    b.textContent = on ? 'Sound on' : paused ? 'Sound paused' : 'Tap to enable sound';
    b.classList.toggle('on', on);
  }

  async function powerOn() {
    if (node) return;
    if (starting) return starting;
    starting = (async () => {
      ctx = new AudioContext({ sampleRate: 48000, latencyHint: 'interactive' });
      ctx.onstatechange = audioStatus;
      if (ctx.sampleRate !== 48000) document.getElementById('msg').textContent = `Warning: browser audio is running at ${ctx.sampleRate} Hz; the core expects 48 kHz.`;
      try {
        const url = URL.createObjectURL(new Blob([codigoWorklet], { type: 'application/javascript' }));
        try { await ctx.audioWorklet.addModule(url); } finally { URL.revokeObjectURL(url); }
      } catch (e) {
        await ctx.audioWorklet.addModule('worklet.js');  // quando o CSP da página bloqueia blob:
      }
      node = new AudioWorkletNode(ctx, 'openchord', {
        numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [2],
        processorOptions: { wasm: b64(wasmBase64), keys: 7, stores: lerBlocos() },
      });
      node.port.onmessage = (e) => fromWorklet(e.data);
      node.connect(ctx.destination);
      for (const m of outbox.splice(0)) node.port.postMessage(m);
      ctx.resume().catch(() => {});  // no toque, o navegador só libera o áudio ao levantar o dedo
      audioStatus();
      document.getElementById('msg').textContent = '';
      send({ t: 'bat', mv: 3900 });
      send({ t: 'jack', v: 0 });
      send({ t: 'usb', v: 0 });
    })().catch((e) => {
      document.getElementById('msg').textContent = 'Audio failed to start: ' + (e && e.message ? e.message : e);
      starting = null;
      node = null;
    });
    return starting;
  }
  let paused = false;
  document.getElementById('power').addEventListener('click', () => {
    if (!node) { paused = false; powerOn(); }
    else if (ctx.state === 'running') { paused = true; ctx.suspend().then(audioStatus); if (keepAlive) keepAlive.pause(); }
    else { paused = false; ctx.resume().then(audioStatus, audioStatus); }
    playbackIfOn();
  });
  const playbackIfOn = () => { if (!paused) playbackSession(); };
  // Toque não conta como gesto no pointerdown (só no pointerup/touchend): é aí que o áudio destrava.
  const unlock = () => {
    if (!ctx || paused) return;
    playbackSession();
    if (ctx.state !== 'running') ctx.resume().then(audioStatus, audioStatus);
  };
  window.addEventListener('pointerup', unlock, true);
  window.addEventListener('touchend', unlock, true);
  window.addEventListener('click', unlock, true);


function fromWorklet(m) {
  if (m.t === 'ready') info = m;
  else if (m.t === 'fb') drawOled(m.fb);
  else if (m.t === 'dbg') {
    d = m.d; chord = m.chord; sounds = m.sounds;
    document.getElementById('acorde').textContent = d[47] ? chord : '';
    document.getElementById('acorde-inicio').textContent = d[47] ? chord : '';
    document.getElementById('modo').textContent = MODES[d[38]] || '';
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
