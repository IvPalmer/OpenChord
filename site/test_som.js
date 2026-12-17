// Verifica a partida e a persistência com a API de áudio simulada, sem navegador.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const compartilhado = fs.readFileSync(require('node:path').join(__dirname, '../firmware/web/audio.js'), 'utf8');
const fonte = compartilhado + '\n' + fs.readFileSync(require('node:path').join(__dirname, 'som.js'), 'utf8');
async function testar(falhaBlob) {
  const mensagens = [], modulos = [], eventos = {}, memoria = new Map();
  const elementos = new Map();
  let opcoes, fechado = 0;
  const sandbox = {
    console, Uint8Array, DataView, atob, btoa, Blob,
    wasmBase64: btoa('wasm'), codigoWorklet: '// worklet', grosseiro: { matches: false },
    URL: { createObjectURL: () => 'blob:teste', revokeObjectURL: () => fechado++ },
    localStorage: { getItem: (k) => memoria.get(k), setItem: (k, v) => memoria.set(k, v) },
    document: { getElementById: (id) => {
      if (!elementos.has(id)) elementos.set(id, { textContent: '', classList: { toggle() {} }, addEventListener: (t, fn) => eventos[id + t] = fn });
      return elementos.get(id);
    } },
    window: { addEventListener: (t, fn) => eventos[t] = fn }, navigator: {},
    Audio: class { constructor() { this.paused = true; } setAttribute() {} play() { this.paused = false; return Promise.resolve(); } pause() { this.paused = true; } },
    AudioContext: class {
      constructor(o) { assert.equal(o.sampleRate, 48000); assert.equal(o.latencyHint, 'interactive'); this.sampleRate = 48000; this.state = 'suspended'; this.destination = {}; this.audioWorklet = { addModule: async (url) => { modulos.push(url); if (falhaBlob && url.startsWith('blob:')) throw Error('CSP'); } }; }
      resume() { this.state = 'running'; return Promise.resolve(); }
      suspend() { this.state = 'suspended'; return Promise.resolve(); }
    },
    AudioWorkletNode: class { constructor(ctx, nome, o) { assert.equal(nome, 'openchord'); opcoes = o; this.port = { postMessage: (m) => mensagens.push(m) }; } connect() {} },
    objetos: new Map(Array.from({ length: 7 }, (_, i) => [`tecla_${i + 1}`, { grupo: { traverse() {} } }])),
    solicitar() {}, drawOled() {},
  };
  vm.createContext(sandbox);
  vm.runInContext(fonte, sandbox);
  vm.runInContext("gravarBloco(0, new Uint8Array([1, 2])); gravarBloco(1, new Uint8Array([3])); send({t:'key', i:0, d:1});", sandbox);
  await vm.runInContext('powerOn()', sandbox);
  assert.equal(opcoes.processorOptions.keys, 7);
  assert.deepEqual(Array.from(new Uint8Array(opcoes.processorOptions.stores[0])), [1, 2]);
  assert.deepEqual(Array.from(new Uint8Array(opcoes.processorOptions.stores[1])), [3]);
  assert.equal(opcoes.outputChannelCount[0], 2);
  assert.equal(mensagens[0].t, 'key');
  assert.equal(JSON.stringify(mensagens.slice(1)), JSON.stringify([{ t: 'bat', mv: 3900 }, { t: 'jack', v: 0 }, { t: 'usb', v: 0 }]));
  assert.deepEqual(modulos, falhaBlob ? ['blob:teste', 'worklet.js'] : ['blob:teste']);
  assert.equal(fechado, 1);
  for (const evento of ['pointerup', 'touchend', 'click']) assert.equal(typeof eventos[evento], 'function');
  await eventos.powerclick();
  assert.equal(elementos.get('power').textContent, 'Sound paused');
  await eventos.powerclick();
  assert.equal(elementos.get('power').textContent, 'Sound on');
  vm.runInContext("fromWorklet({t:'error', msg:'teste'})", sandbox);
  assert.equal(elementos.get('msg').textContent, 'Core error: teste');
  // Usa a ligação real do simulador: variante, controles e restauração continuam locais.
  const app = fs.readFileSync(require('node:path').join(__dirname, '../firmware/web/app.js'), 'utf8');
  const ligacao = app.slice(app.indexOf('  let midiOut ='), app.indexOf('  function fromWorklet('));
  elementos.get('power').textContent = '';
  sandbox.document.getElementById('bat').value = '3750';
  sandbox.document.getElementById('jack').checked = true;
  sandbox.document.getElementById('usb').checked = false;
  sandbox.WASM_B64 = btoa('wasm'); sandbox.WORKLET_SRC = '// worklet';
  const resultado = await vm.runInContext(`(async () => {
    let ctx = null, node = null; const variant = 14, touch = false;
    const $ = (s) => document.getElementById(s.slice(1));
    const fromWorklet = () => {};
    ${ligacao}
    restaurando = true; gravarBloco(2, new Uint8Array([9]));
    await powerOn(); return { contexto: ctx.state, node: !!node };
  })()`, sandbox);
  assert.equal(opcoes.processorOptions.keys, 14);
  assert.equal(resultado.contexto, 'running'); assert.equal(resultado.node, true);
  assert.equal(memoria.has('openchord.seq'), false);
  assert.equal(JSON.stringify(mensagens.slice(-3)), JSON.stringify([{t:'bat',mv:3750},{t:'jack',v:1},{t:'usb',v:0}]));
  assert.equal(elementos.get('power').textContent, 'Som ligado');
  assert.equal(elementos.get('msg').textContent, 'Passe o mouse sobre um controle para ver o que ele faz.');

}
(async () => {
  await testar(false); await testar(true);
  console.log('som: partida, fila, memória, pausa e fallback passaram');
})().catch((e) => { console.error(e); process.exitCode = 1; });

// A leitura inicial não deve regravar cores, e a escrita mantém o contrato do simulador.
{
  const cores = require('../firmware/web/cores.js');
  const site = fs.readFileSync(require('node:path').join(__dirname, 'site.js'), 'utf8');
  const funcao = site.slice(site.indexOf('let cores = {}'), site.indexOf('const montagem ='));
  const gravacoes = [], removidas = [];
  const ambiente = {
    OpenChordCores: cores, objetos: new Map(), cfg: { botoes: [] }, solicitar() {},
    localStorage: { setItem: (k, v) => gravacoes.push([k, JSON.parse(v)]), removeItem: (k) => removidas.push(k) },
  };
  vm.createContext(ambiente); vm.runInContext(funcao, ambiente);
  vm.runInContext("aplicarCores({tipo:'openchord.cores', tampa:'#123456'}, false)", ambiente);
  assert.equal(gravacoes.length, 0);
  vm.runInContext("aplicarCores({tipo:'openchord.cores', laterais:'#abcdef'})", ambiente);
  assert.equal(gravacoes[0][0], 'openchord.cores');
  assert.deepEqual(cores.validar(gravacoes[0][1]), { tampa: '#123456', laterais: '#abcdef' });
  vm.runInContext("aplicarCores({tipo:'openchord.cores', padrao:true})", ambiente);
  assert.deepEqual(removidas, ['openchord.cores']);
  console.log('cores do site: leitura sem escrita e contrato de persistência passaram');
}

// A prévia usa o mesmo binário que o primeiro bloco silencioso do worklet.
(async () => {
  const wasm = fs.readFileSync(require('node:path').join(__dirname, '../build/sim/core.wasm'));
  let frame = null, desenhos = 0, contextos = 0;
  const elementos = new Map();
  const ambiente = {
    WebAssembly, Uint8Array, DataView, atob, btoa, Blob, console,
    wasmBase64: wasm.toString('base64'), codigoWorklet: '',
    window: { addEventListener() {} },
    localStorage: { getItem() { return null; } },
    document: { getElementById(id) { if (!elementos.has(id)) elementos.set(id, { textContent: '', addEventListener() {} }); return elementos.get(id); } },
    AudioContext: class { constructor() { contextos++; } },
    drawOled(fb) { frame = new Uint8Array(fb); desenhos++; },
  };
  vm.createContext(ambiente); vm.runInContext(fonte, ambiente);
  await vm.runInContext('iniciarTelaSilenciosa()', ambiente);
  assert.equal(contextos, 0);
  assert.equal(frame.length, 1024);
  assert.ok(frame.some((b) => b !== 0));
  const modulo = await WebAssembly.compile(wasm), imports = {};
  for (const imp of WebAssembly.Module.imports(modulo)) {
    imports[imp.module] ||= {};
    if (imp.kind === 'function') imports[imp.module][imp.name] = () => 0;
  }
  const instancia = await WebAssembly.instantiate(modulo, imports), e = instancia.exports;
  e._initialize?.(); e.sim_init(7); e.sim_battery(3900); e.sim_jack(0); e.sim_usb(0); e.sim_process(128);
  assert.deepEqual(frame, new Uint8Array(e.memory.buffer, e.sim_framebuffer(), 1024));
  vm.runInContext('fromWorklet({t:"fb",fb:new Uint8Array(1024)})', ambiente);
  const antes = desenhos;
  await vm.runInContext('iniciarTelaSilenciosa()', ambiente);
  assert.equal(desenhos, antes);
  console.log('OLED: quadro inicial real, sem AudioContext, e transferência exclusiva para o worklet passaram');
})().catch((e) => { console.error(e); process.exitCode = 1; });
