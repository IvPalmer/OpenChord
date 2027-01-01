// Página do simulador: desenha o aparelho, manda as entradas para o worklet (onde roda o núcleo)
// e mostra a tela, o MIDI e o painel de depuração.
(() => {
  const $ = (s) => document.querySelector(s);
  const NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const NOTE_B = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];
  const noteName = (n, flats) => (flats ? NOTE_B : NOTE)[n % 12] + (Math.floor(n / 12) - 1);
  // Direções do joystick 1–8 (JoyDir, theory.h), no sentido horário a partir de cima. O que cada uma
  // faz vem do firmware (info.joymaps, da mensagem 'ready'), no modo do joystick ativo (mapaJoy, que
  // vem do núcleo pelo vetor de depuração).
  const SETAS = ['↑', '↗', '→', '↘', '↓', '↙', '←', '↖'];
  let mapaJoy = 0;
  const rotulosJoy = (m = mapaJoy) => (info && info.joymaps && info.joymaps[m]) || [];
  const dirNome = (d, m) => (d ? `${SETAS[d - 1]} ${rotulosJoy(m)[d - 1] || ''}` : 'centro');
  // Índices do vetor de depuração (bindings.cpp, sim_debug).
  const DBG = {
    sel: 0, pressed: 1, scanned: 2, raw: 3, gpio: 19, fn: 20, encSw: 21, joySw: 22, jack: 23,
    joyRawX: 24, joyRawY: 25, joyX: 26, joyY: 27, joyDir: 28, batAdcMv: 29, batMv: 30, batPct: 31,
    batSim: 32, vChord: 33, vNote: 34, peakL: 35, peakR: 36, clipped: 37, mode: 38, hold: 39,
    key: 40, scale: 41, noteOct: 42, chordOct: 43, volume: 44, sndChord: 45, sndNote: 46,
    chordOn: 47, latched: 48, chordN: 49, chordNotes: 50, lastNote: 56, bend: 57, vib: 58,
    speaker: 59, ms: 60, midiSent: 61, keys: 62, brightChord: 63, brightNote: 64, flats: 65,
    chordDir: 66, bpm: 67, clockOut: 68, style: 69, fxOn: 70, dlyDiv: 71, dlyMs: 72, dlyPeak: 73,
    power: 74, batLevel: 75, blocks: 76, usb: 77, idleS: 78, quietS: 79, joyMap: 80, chordMap: 81,
    loop: 82, loopTrack: 83, loopRec: 84, loopContent: 85, loopLen: 86, loopPos: 87, loopBars: 88,
    loopLimiter: 89, loopSec: 90, seq: 91, seqPlay: 92, seqCursor: 93, seqPat: 94, seqLen: 95,
  };
  const SEQ = ['parado', 'passo a passo', 'espera', 'tocando', 'gravando'];  // engine.h, SeqState
  const LOOP = ['vazio', 'espera', 'gravando', 'tocando', 'somando', 'parado'];  // engine.h, LoopState
  const DELAY_DIVS = ['1/4', '1/8.', '1/4t', '1/8', '1/8t', '1/16', '1/16t'];  // fx.h, kDelayDivs
  const POWER = ['acordado', 'escurecido', 'repouso', 'desligando', 'desligado'];  // power.h, PowerState
  const MODES = ['ACORDE', 'NOTA', 'STRUM', 'ARP', 'REPEAT', 'SEQ', 'LOOP'];  // engine.h, Mode
  const PIN = { SIG: 0, S0: 1, S1: 2, S2: 3, S3: 4, JOY_X: 5, JOY_Y: 6, ENC_A: 7, ENC_B: 8, ENC_SW: 9,
    FN_GRAY: 10, FN_YELLOW: 11, FN_RED: 12, JACK: 13, PCM_BCK: 14, PCM_WS: 15, PCM_DOUT: 16,
    MIDI_TX: 17, SDA: 18, SCL: 19, PA: 20, USB_DM: 21, USB_DP: 22 };

  let ctx = null, node = null;
  let info = null;           // mensagem 'ready' do worklet
  let variant = 7;

  // Tampa do modelo 3D (PR #4, "Peças" de hardware/cad/exports/base/relatorio.md, o arranjo v2l
  // desde o commit dd90868) para 7 teclas; para 14, a variante v2k-14-teclas, descartada, só como
  // referência. As caixas estão em mm na cavidade
  // (x da esquerda, y da frente); a parede tem 2 mm. Funções e OLED: centro na mesma linha, com a
  // barra de pinos para trás. Tecla: [x0, x1, y0, y1] da capa.
  const MM = 4.45;  // px por mm no desenho largo
  const TAMPA = {
    7: {
      w: 146.5, h: 117.2, fundo: 113.21,
      teclas: [[36.8, 59.0, 11.4, 45.9], [36.8, 69.2, 46.5, 71.8], [59.6, 81.9, 11.4, 45.9], [69.8, 94.6, 46.5, 71.8],
        [82.5, 104.7, 11.4, 45.9], [95.2, 127.6, 46.5, 71.8], [105.3, 127.6, 11.4, 45.9]],
      fn: [47.5, 64.5, 81.5], linha: 92.21, oled: 115.25,
      falante: [18.53, 85.56], encoder: [18, 58.05], joystick: [18, 31], jacks: [15.75, 29.25], usbc: 29.4, chave: 81.95,
    },
    14: {
      w: 221.2, h: 112.7, fundo: 108.7,
      teclas: [[34.0, 53.7, 11.4, 44.1], [34.0, 63.9, 44.7, 66.7], [54.3, 74.0, 11.4, 44.1], [64.5, 84.2, 44.7, 66.7],
        [74.6, 94.4, 11.4, 44.1], [84.8, 114.7, 44.7, 66.7], [95.0, 114.7, 11.4, 44.1],
        [133.2, 152.9, 11.4, 44.1], [133.2, 163.1, 44.7, 66.7], [153.5, 173.2, 11.4, 44.1], [163.7, 183.4, 44.7, 66.7],
        [173.8, 193.6, 11.4, 44.1], [184.0, 213.9, 44.7, 66.7], [194.2, 213.9, 11.4, 44.1]],
      fn: [34.5, 51.5, 68.5], linha: 87.6, oled: 95.7,
      falante: [15, 92.5], encoder: [15, 58], joystick: [15, 29.5], jacks: [34.25, 47.75], usbc: 18, chave: 72.55,
    },
  };
  for (const T of Object.values(TAMPA)) {
    T.bx = Math.min(...T.teclas.map((t) => t[0])); T.bx1 = Math.max(...T.teclas.map((t) => t[1]));
    T.by0 = Math.min(...T.teclas.map((t) => t[2])); T.by = Math.max(...T.teclas.map((t) => t[3]));
  }
  let midiOut = null;
  let restaurando = false;
  const { send, powerOn, lerBlocos, gravarBloco, BLOCOS } = OpenChordAudio.criar({
    wasm: WASM_B64, worklet: WORKLET_SRC, keys: () => variant,
    botao: $('#power'), podeGravar: () => !restaurando, onMessage: fromWorklet,
    onContext: (v) => { ctx = v; }, onNode: (v) => { node = v; },
    textos: { ligado: 'Som ligado', pausado: 'Som pausado', ativar: 'Toque para ativar o som' },
    onRate: (hz) => { $('#msg').textContent = `Aviso: o navegador abriu o áudio a ${hz} Hz; o núcleo supõe 48 kHz.`; },
    onError: (e) => { $('#msg').textContent = 'O áudio não iniciou: ' + (e && e.message ? e.message : e); },
    onStart: (send) => {
      $('#msg').textContent = touch
        ? 'Vários dedos valem. Com o dedo num controle, aparece o que ele faz.'
        : 'Passe o mouse sobre um controle para ver o que ele faz.';
      send({ t: 'bat', mv: +$('#bat').value });
      send({ t: 'jack', v: $('#jack').checked ? 1 : 0 });
      send({ t: 'usb', v: $('#usb').checked ? 1 : 0 });
    },
  });

  function fromWorklet(m) {
    if (m.t === 'ready') { info = m; modoDicas = -1; buildKeys(); buildTables(); legendasJoy(); }
    else if (m.t === 'fb') drawOled(m.fb);
    else if (m.t === 'dbg') updateDebug(m.d, m.chord, m.sounds);
    else if (m.t === 'store') gravarBloco(m.area, m.bytes);
    else if (m.t === 'midi') onMidi(m.bytes);
    else if (m.t === 'error') $('#msg').textContent = 'Erro no núcleo: ' + m.msg;
  }

  // ------------------------------------------------------------------ OLED
  const oled = $('#oled').getContext('2d');
  const img = oled.createImageData(128, 64);
  function drawOled(fb) {
    const px = img.data;
    for (let y = 0; y < 64; y++)
      for (let x = 0; x < 128; x++) {
        const on = (fb[(y >> 3) * 128 + x] >> (y & 7)) & 1;
        const i = (y * 128 + x) * 4;
        px[i] = on ? 169 : 0; px[i + 1] = on ? 236 : 0; px[i + 2] = on ? 255 : 0; px[i + 3] = 255;
      }
    oled.putImageData(img, 0, 0);
    $('#oled-espera').hidden = true;
  }
  oled.fillStyle = '#000';
  oled.fillRect(0, 0, 128, 64);

  // ------------------------------------------------------------------ teclas
  const KEYS_TOP = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7'];
  const KEYS_UP = ['KeyQ', 'KeyW', 'KeyE', 'KeyR', 'KeyT', 'KeyY', 'KeyU'];
  const keyEls = [];
  function buildKeys() {
    const box = $('#keys');
    // Trocar de desenho com um dedo numa tecla perderia a soltura: solta antes.
    dedos.limpa();
    keyEls.forEach((el, k) => { if (el.classList.contains('down')) send({ t: 'key', i: k, d: 0 }); });
    box.innerHTML = '';
    keyEls.length = 0;
    const n = info ? info.keymap.length : variant;
    $('#device').className = 'device keys' + n + (phone ? ' phone' : '');
    for (let k = 0; k < n; k++) {
      const deg = info ? info.keymap[k].deg % 7 : k % 7;
      const up = k >= 7;
      const el = document.createElement('button');
      el.className = 'key ' + (deg % 2 ? 'preta' : 'branca');
      el.innerHTML = `<span class="dica"><b>grau ${deg + 1}${up ? ', oitava de cima' : ''}</b>acorde (no NOTA, nota)</span>`;
      el.setAttribute('aria-label', `grau ${deg + 1}${up ? ', oitava de cima' : ''}`);
      if (!phone) {
        const T = TAMPA[n], [x0, x1, y0, y1] = T.teclas[k];
        Object.assign(el.style, {left:(x0-T.bx)*MM+'px',top:(T.by-y1)*MM+'px',width:(x1-x0)*MM+'px',height:(y1-y0)*MM+'px'});
      }
      el.addEventListener('pointerdown', (e) => {
        e.preventDefault(); el.setPointerCapture(e.pointerId); powerOn(); dedos.down(e.pointerId, k);
      });
      comDica(el);
      box.appendChild(el);
      keyEls.push(el);
    }
    placeParts(n);
    fit();
  }

  // ------------------------------------------------------------------ dedos nas teclas
  // Cada dedo (pointerId) segue a tecla debaixo dele: deslizar solta a de antes e aperta a nova,
  // como um glissando; fora das teclas ele fica com a última. Dois dedos na mesma tecla: ela só
  // solta quando o último sair. No NOTA a nova entra antes de a velha sair (legato: o lead mono
  // com glide desliza sem redisparar o envelope); nos modos de acorde a velha sai antes, para a
  // troca não virar por um instante um acorde com o baixo da outra tecla, e com glide as vozes
  // que soltam deslizam até as do acorde novo (synth.cpp, note_on).
  function criaDedos(muda, legato) {
    const dedo = new Map(), conta = [];
    const aperta = (k) => { conta[k] = (conta[k] || 0) + 1; if (conta[k] === 1) muda(k, true); };
    const solta = (k) => { if (!conta[k]) return; if (--conta[k] === 0) muda(k, false); };
    const up = (id) => { const k = dedo.get(id); if (k === undefined) return; dedo.delete(id); solta(k); };
    return {
      down(id, k) { up(id); dedo.set(id, k); aperta(k); },
      move(id, k) {
        const de = dedo.get(id);
        if (de === undefined || k < 0 || k === de) return;
        dedo.set(id, k);
        if (legato()) { aperta(k); solta(de); } else { solta(de); aperta(k); }
      },
      up,
      tecla: (id) => dedo.get(id),
      limpa() { for (const id of [...dedo.keys()]) up(id); },
    };
  }
  // ------------------------------------------------------------------ fim dos dedos
  const dedos = criaDedos((k, d) => {
    keyEls[k]?.classList.toggle('down', d);
    send({ t: 'key', i: k, d: d ? 1 : 0 });
  }, () => MODES[modoAtual] === 'NOTA');
  const teclaEm = (x, y) => { const el = document.elementFromPoint(x, y)?.closest('.key'); return el ? keyEls.indexOf(el) : -1; };
  // Na janela, não na tecla: o dedo sai dela, e soltar fora do aparelho também solta.
  addEventListener('pointermove', (e) => {
    const de = dedos.tecla(e.pointerId);
    if (de === undefined) return;
    if (e.pointerType === 'mouse' && !(e.buttons & 1)) { dedos.up(e.pointerId); return; }
    dedos.move(e.pointerId, teclaEm(e.clientX, e.clientY));
    const k = dedos.tecla(e.pointerId);
    if (k !== de && e.pointerType !== 'mouse') { keyEls[de]?.classList.remove('dica-on'); keyEls[k]?.classList.add('dica-on'); }
  });
  const soltaDedo = (e) => {
    const k = dedos.tecla(e.pointerId);
    if (k !== undefined && e.pointerType !== 'mouse') keyEls[k]?.classList.remove('dica-on');
    dedos.up(e.pointerId);
  };
  addEventListener('pointerup', soltaDedo);
  addEventListener('pointercancel', soltaDedo);
  addEventListener('blur', () => dedos.limpa());

  // Desenho largo: cada peça onde o modelo 3D a põe. No celular em pé vale o CSS de .phone.
  function placeParts(n) {
    const dev = $('#device'), T = TAMPA[n];
    const els = ['.speaker', '.encoder-area', '.joystick', '.fn-row', '.oled-bezel', '#keys'].map((q) => $(q));
    dev.style.width = phone ? '' : T.w * MM + 'px';
    dev.style.height = phone ? '' : T.h * MM + 'px';
    if (phone) { els.forEach((e) => e.removeAttribute('style')); return; }
    const X = (x) => (x + 2) * MM, Y = (y) => (T.fundo + 2 - y) * MM;  // cavidade → px na tela
    const put = (el, l, t, w, h) => {
      Object.assign(el.style, { left: l + 'px', top: t + 'px' });
      if (w) Object.assign(el.style, { width: w + 'px', height: h + 'px' });
    };
    put($('.speaker'), X(T.falante[0] - 7), Y(T.falante[1] + 12), 14 * MM, 24 * MM);  // grade sobre o 20 × 30
    put($('.encoder-area'), X(T.encoder[0]) - 66, Y(T.encoder[1]) - 33);
    put($('.joystick'), X(T.joystick[0] - 13), Y(T.joystick[1] + 13), 26 * MM, 26 * MM);
    put($('.fn-row'), X(T.fn[0] - 6.5), Y(T.linha + 6.5));
    put($('.oled-bezel'), X(T.oled - 17), Y(T.linha + 9.5));  // janela de 34 × 19
    put($('#keys'), X(T.bx), Y(T.by), (T.bx1 - T.bx) * MM, (T.by - T.by0) * MM);
    const jacks = document.querySelectorAll('.porta.jack');
    T.jacks.forEach((x, i) => put(jacks[i], X(x - 5.75), -8, 11.5 * MM, 12));
    put($('#usbc'), -8, Y(T.usbc + 4.5), 12, 9 * MM);
    put($('#chave'), -8, Y(T.chave + 8), 12, 16 * MM);
    const r = 6.5 * MM - 5;  // parafusos da tampa nas torres dos cantos (4,5 da cavidade)
    document.querySelectorAll('.parafuso').forEach((e, i) => put(e, i % 2 ? T.w * MM - r - 10 : r, i < 2 ? r : T.h * MM - r - 10));
  }

  // Legenda de um controle (os .dica dentro dele): com o mouse, ao passar por cima; no toque, só
  // enquanto o dedo está nele. O desenho não tem texto fixo, como a tampa de verdade.
  function comDica(el) {
    const mostra = (v) => el.classList.toggle('dica-on', v);
    el.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') mostra(true); });
    el.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') mostra(false); });
    el.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') mostra(true); });
    const solta = (e) => { if (e.pointerType !== 'mouse') mostra(false); };
    el.addEventListener('pointerup', solta);
    el.addEventListener('pointercancel', solta);
  }
  document.querySelectorAll('.speaker, .encoder-area, .joystick, .fn, .porta').forEach(comDica);

  // Botão de segurar com ponteiro (mouse ou toque, vários dedos).
  function hold(el, fn) {
    el.addEventListener('pointerdown', (e) => { e.preventDefault(); el.setPointerCapture(e.pointerId); powerOn(); fn(true); });
    const up = () => fn(false);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
  }

  document.querySelectorAll('.fn').forEach((el) => {
    const i = +el.dataset.fn;
    hold(el, (d) => { el.classList.toggle('down', d); send({ t: 'fn', i, d: d ? 1 : 0 }); });
  });

  // ------------------------------------------------------------------ encoder
  const enc = $('#encoder'), knob = enc.querySelector('.enc-knob');
  let encAngle = 0, wheelAcc = 0;
  function turn(d) {
    powerOn();
    send({ t: 'enc', d });
    encAngle += d * 18;
    knob.style.transform = `rotate(${encAngle}deg)`;
  }
  enc.addEventListener('wheel', (e) => {
    e.preventDefault();
    wheelAcc += e.deltaY;
    while (Math.abs(wheelAcc) >= 40) { turn(wheelAcc < 0 ? 1 : -1); wheelAcc -= Math.sign(wheelAcc) * 40; }
  }, { passive: false });
  const push = (d) => { knob.classList.toggle('down', d); send({ t: 'encsw', d: d ? 1 : 0 }); };
  let encPtr = null;
  const angle = (e) => Math.atan2(e.clientY - encPtr.cy, e.clientX - encPtr.cx);
  enc.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    enc.setPointerCapture(e.pointerId);
    powerOn();
    const r = enc.getBoundingClientRect();
    encPtr = { id: e.pointerId, cx: r.left + r.width / 2, cy: r.top + r.height / 2, x0: e.clientX, y0: e.clientY,
      mouse: e.pointerType === 'mouse', moved: false, pushed: false, acc: 0 };
    encPtr.a = angle(e);
    if (encPtr.mouse) { encPtr.pushed = true; push(true); return; }  // mouse: clique aperta, a roda gira
    encPtr.timer = setTimeout(() => { if (encPtr && !encPtr.moved) { encPtr.pushed = true; push(true); } }, 300);
  });
  enc.addEventListener('pointermove', (e) => {
    if (!encPtr || encPtr.mouse || e.pointerId !== encPtr.id) return;
    if (!encPtr.moved && Math.hypot(e.clientX - encPtr.x0, e.clientY - encPtr.y0) > 8) encPtr.moved = true;
    if (!encPtr.moved) return;
    const a = angle(e);
    let d = a - encPtr.a;
    if (d > Math.PI) d -= 2 * Math.PI;
    if (d < -Math.PI) d += 2 * Math.PI;
    encPtr.a = a;
    encPtr.acc += d;
    while (Math.abs(encPtr.acc) >= 0.4) {  // um clique a cada ~23°, horário = +
      turn(encPtr.acc > 0 ? 1 : -1);
      encPtr.acc -= Math.sign(encPtr.acc) * 0.4;
    }
  });
  const encUp = (e) => {
    if (!encPtr || e.pointerId !== encPtr.id) return;
    clearTimeout(encPtr.timer);
    if (encPtr.pushed) push(false);
    else if (!encPtr.moved) { push(true); push(false); }  // toque rápido = clique
    encPtr = null;
  };
  enc.addEventListener('pointerup', encUp);
  enc.addEventListener('pointercancel', encUp);
  document.querySelectorAll('.enc-arrow').forEach((b) => b.addEventListener('pointerdown', (e) => {
    e.preventDefault();  // pointerdown, não click: funciona com outro dedo segurando um botão
    turn(+b.dataset.enc);
  }));

  // ------------------------------------------------------------------ joystick
  const joy = $('#joystick'), cap = $('#joycap');
  let joyPtr = null;
  let modoAtual = 0;  // o modo do aparelho, da depuração (engine.h, Mode)
  // As 8 direções em volta do joystick, com o que cada uma faz no mapa ativo (do firmware).
  function legendasJoy() {
    joy.querySelectorAll('.dir').forEach((e) => e.remove());
    rotulosJoy().forEach((txt, i) => {
      if (!txt) return;  // direção sem função no modo (as diagonais do EXPRESSAO)
      const a = (i * Math.PI) / 4, r = 53;  // % da largura do joystick, a partir do centro
      const el = document.createElement('span');
      el.className = 'dica placa dir';
      el.textContent = txt;
      el.style.left = 50 + r * Math.sin(a) + '%';
      el.style.top = 50 - r * Math.cos(a) + '%';
      joy.appendChild(el);
    });
  }
  function setJoy(x, y) {
    const m = Math.hypot(x, y);
    if (m > 1) { x /= m; y /= m; }
    const travel = joy.offsetWidth * 0.28;
    cap.style.transform = `translate(${x * travel}px, ${-y * travel}px)`;
    send({ t: 'joy', x, y });
  }
  function clickJoy() {
    send({ t: 'joysw', d: 1 });
    cap.classList.add('click');
    setTimeout(() => { send({ t: 'joysw', d: 0 }); cap.classList.remove('click'); }, 80);
  }
  // Toque rápido parado: clique de 80 ms. No SEQ e no LOOP o clique é o transporte e segurar 0,5 s tem
  // função (no SEQ, grava ao vivo; no LOOP, para); lá, o dedo ou o mouse que não se mexeu (até 4 px)
  // desde que encostou aperta o clique aos 300 ms e o segura até soltar, e o núcleo decide pelo tempo
  // apertado, como no encoder. Arrastou antes disso, nunca é clique; depois do aperto, a direção ainda
  // vale, como na placa. Nos outros modos o clique vale ao apertar (STOP, trava) e segurar não muda
  // nada: lá o dedo parado não aperta, para que pousar antes de arrastar não solte o acorde.
  const soltarClique = (p) => {
    clearTimeout(p.timer);
    if (!p.pushed) return false;
    p.pushed = false;
    send({ t: 'joysw', d: 0 });
    cap.classList.remove('click');
    return true;
  };
  joy.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    powerOn();
    joy.setPointerCapture(e.pointerId);
    if (joyPtr) soltarClique(joyPtr);  // outro dedo no joystick: o de antes não fica apertado
    const r = joy.getBoundingClientRect();
    const p = joyPtr = { id: e.pointerId, cx: r.left + r.width / 2, cy: r.top + r.height / 2, R: r.width / 3,
      x0: e.clientX, y0: e.clientY, t0: performance.now(), moved: 0, pushed: false };
    if (MODES[modoAtual] === 'SEQ' || MODES[modoAtual] === 'LOOP') {
      p.timer = setTimeout(() => {
        if (joyPtr !== p || p.moved > 4) return;
        p.pushed = true;
        send({ t: 'joysw', d: 1 });
        cap.classList.add('click');
      }, 300);
    }
  });
  joy.addEventListener('pointermove', (e) => {
    if (!joyPtr || e.pointerId !== joyPtr.id) return;
    joyPtr.moved = Math.max(joyPtr.moved, Math.hypot(e.clientX - joyPtr.x0, e.clientY - joyPtr.y0));
    if (joyPtr.moved > 4) setJoy((e.clientX - joyPtr.cx) / joyPtr.R, -(e.clientY - joyPtr.cy) / joyPtr.R);
  });
  const joyUp = (e) => {
    if (!joyPtr || e.pointerId !== joyPtr.id) return;
    if (!soltarClique(joyPtr) && joyPtr.moved <= 4 && performance.now() - joyPtr.t0 < 350) clickJoy();
    joyPtr = null;
    setJoy(0, 0);
  };
  joy.addEventListener('pointerup', joyUp);
  joy.addEventListener('pointercancel', joyUp);

  // ------------------------------------------------------------------ teclado
  const arrows = { ArrowUp: false, ArrowDown: false, ArrowLeft: false, ArrowRight: false };
  let arrowTimer = 0;
  function arrowJoy(released) {
    clearTimeout(arrowTimer);
    const apply = () => {
      const x = (arrows.ArrowRight ? 1 : 0) - (arrows.ArrowLeft ? 1 : 0);
      const y = (arrows.ArrowUp ? 1 : 0) - (arrows.ArrowDown ? 1 : 0);
      setJoy(x, y);
    };
    // Soltar uma diagonal solta duas teclas com alguns ms de diferença; sem esta espera o
    // joystick passaria por ↑ ou → no caminho e trocaria o acorde em hold.
    if (released) arrowTimer = setTimeout(apply, 60); else apply();
  }
  function keyIndex(code) {
    let i = KEYS_TOP.indexOf(code);
    if (i >= 0) return i < keyEls.length ? i : -1;
    i = KEYS_UP.indexOf(code);
    if (i >= 0 && keyEls.length === 14) return 7 + i;
    return -1;
  }
  function onKey(e, down) {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const c = e.code;
    if (c in arrows) { e.preventDefault(); if (e.repeat) return; arrows[c] = down; arrowJoy(!down); if (down) powerOn(); return; }
    if (e.repeat) { if (keyIndex(c) >= 0 || 'KeyZ KeyX KeyC KeyD Enter Space'.includes(c)) e.preventDefault(); return; }
    const k = keyIndex(c);
    if (k >= 0) { e.preventDefault(); powerOn(); keyEls[k].classList.toggle('down', down); send({ t: 'key', i: k, d: down ? 1 : 0 }); return; }
    const fn = { KeyZ: 0, KeyX: 1, KeyC: 2 }[c];
    if (fn !== undefined) {
      e.preventDefault(); powerOn();
      document.querySelector(`.fn[data-fn="${fn}"]`).classList.toggle('down', down);
      send({ t: 'fn', i: fn, d: down ? 1 : 0 });
      return;
    }
    if (c === 'KeyA' || c === 'KeyS') { if (down) { e.preventDefault(); turn(c === 'KeyS' ? 1 : -1); } return; }
    if (c === 'KeyD') { e.preventDefault(); knob.classList.toggle('down', down); send({ t: 'encsw', d: down ? 1 : 0 }); return; }
    if (c === 'Enter' || c === 'Space') {
      e.preventDefault(); powerOn();
      cap.classList.toggle('click', down);
      send({ t: 'joysw', d: down ? 1 : 0 });
    }
  }
  window.addEventListener('keydown', (e) => onKey(e, true));
  window.addEventListener('keyup', (e) => onKey(e, false));
  window.addEventListener('blur', () => {  // solta tudo se a janela perde o foco
    for (let k = 0; k < keyEls.length; k++) { keyEls[k].classList.remove('down'); send({ t: 'key', i: k, d: 0 }); }
    for (let f = 0; f < 3; f++) send({ t: 'fn', i: f, d: 0 });
    for (const a in arrows) arrows[a] = false;
    if (joyPtr) { soltarClique(joyPtr); joyPtr = null; }
    setJoy(0, 0);
  });

  // ------------------------------------------------------------------ painel
  $('#variant').addEventListener('change', (e) => {
    variant = +e.target.value;
    info = null;
    send({ t: 'init', keys: variant, stores: lerBlocos() });
    if (!node) buildKeys();
  });
  $('#bat').addEventListener('input', (e) => send({ t: 'bat', mv: +e.target.value }));
  $('#jack').addEventListener('change', (e) => {
    send({ t: 'jack', v: e.target.checked ? 1 : 0 });
    $('#jack-fone').classList.toggle('plugado', e.target.checked);
  });
  $('#jack-fone').addEventListener('click', () => $('#jack').click());
  // USB ligada: a saída Web MIDI faz o papel da porta USB-MIDI do aparelho (o navegador não tem como
  // receber o áudio UAC2 nem abrir a serial). Os bytes são os mesmos do TRS, como na placa.
  function usbView() {
    const on = $('#usb').checked;
    $('#midi-port').textContent = on ? 'Web MIDI = a porta USB-MIDI "OpenChord MIDI" (e o TRS)' : 'Web MIDI = o jack TRS';
    if (gpioCells.usb) gpioCells.usb.rd.textContent = on ? 'montada: serial, áudio e MIDI' : 'sem computador';
  }
  $('#usb').addEventListener('change', (e) => {
    send({ t: 'usb', v: e.target.checked ? 1 : 0 });
    usbView();
  });
  // Depois de mexer num controle do painel o foco volta para a página; senão as setas e os
  // números ficariam com ele e o aparelho pararia de responder ao teclado.
  ['#variant', '#bat', '#jack', '#usb', '#midi-out'].forEach((q) => $(q).addEventListener('change', (e) => e.target.blur()));

  let muxRows = [], gpioCells = {};
  function chFunction(ch) {
    if (!info) return '';
    const k = info.keymap.findIndex((m) => m.ch === ch);
    if (k >= 0) { const d = info.keymap[k].deg; return `tecla ${k + 1}: grau ${(d % 7) + 1}${d >= 7 ? ' (+8ª)' : ''}`; }
    if (ch === 9) return 'bateria (divisor)';
    if (ch === 15) return 'clique do joystick';
    return 'livre';
  }
  function buildTables() {
    const p = info.pins;
    $('#pin-sig').textContent = 'GPIO' + p[PIN.SIG];
    $('#pin-s').textContent = [PIN.S0, PIN.S1, PIN.S2, PIN.S3].map((i) => 'GPIO' + p[i]).join(', ');
    $('#pin-jack').textContent = 'GPIO' + p[PIN.JACK];
    $('#pin-midi').textContent = 'GPIO' + p[PIN.MIDI_TX];
    const mux = $('#mux');
    mux.innerHTML = '<tr><th>canal</th><th>S3–S0</th><th>ligado a</th><th>ADC (12 bits)</th><th>contato</th></tr>';
    muxRows = [];
    for (let ch = 0; ch < 16; ch++) {
      const tr = document.createElement('tr');
      const bits = ch.toString(2).padStart(4, '0');
      tr.innerHTML = `<td>C${ch}</td><td class="bits">${bits}</td><td>${chFunction(ch)}</td><td><span class="adcbar"><i></i></span><span class="v">–</span></td><td class="st">–</td>`;
      mux.appendChild(tr);
      muxRows.push({ tr, bar: tr.querySelector('i'), v: tr.querySelector('.v'), st: tr.querySelector('.st') });
    }
    const rows = [
      ['fnGray', PIN.FN_GRAY, 'botão HOLD'], ['fnYellow', PIN.FN_YELLOW, 'botão SOM'],
      ['fnRed', PIN.FN_RED, 'botão MODO'], ['encA', PIN.ENC_A, 'encoder CLK'],
      ['encB', PIN.ENC_B, 'encoder DT'], ['encSw', PIN.ENC_SW, 'encoder SW'],
      ['jack', PIN.JACK, 'chave do jack de fone'], ['joyX', PIN.JOY_X, 'joystick VRx (ADC)'],
      ['joyY', PIN.JOY_Y, 'joystick VRy (ADC)'], ['s', PIN.S0, 'S0–S3 do multiplexador (saída)'],
      ['pa', PIN.PA, 'liga o amplificador do alto-falante'], ['tx', PIN.MIDI_TX, 'MIDI TX (UART)'],
      ['i2s', PIN.PCM_BCK, 'I2S do PCM5102A: BCK/WS/DIN'], ['i2c', PIN.SDA, 'I2C: OLED 0x3C + ES8311 0x18'],
      ['usb', PIN.USB_DM, 'USB-C (HW-189): D−/D+ do USB OTG'],
    ];
    const g = $('#gpio');
    g.innerHTML = '<tr><th>GPIO</th><th>sinal</th><th>nível</th><th>leitura</th></tr>';
    gpioCells = {};
    for (const [id, pin, label] of rows) {
      const tr = document.createElement('tr');
      let gp = 'GPIO' + p[pin];
      if (id === 's') gp = [PIN.S0, PIN.S1, PIN.S2, PIN.S3].map((i) => p[i]).join('/');
      if (id === 'i2s') gp = [PIN.PCM_BCK, PIN.PCM_WS, PIN.PCM_DOUT].map((i) => p[i]).join('/');
      if (id === 'i2c') gp = [PIN.SDA, PIN.SCL].map((i) => p[i]).join('/');
      if (id === 'usb') gp = [PIN.USB_DM, PIN.USB_DP].map((i) => p[i]).join('/');
      tr.innerHTML = `<td>${gp}</td><td>${label}</td><td class="lv"></td><td class="rd"></td>`;
      g.appendChild(tr);
      gpioCells[id] = { lv: tr.querySelector('.lv'), rd: tr.querySelector('.rd') };
    }
    gpioCells.usb.lv.textContent = '–';
    usbView();
  }
  const lvl = (h) => (h ? '<span class="lvl-h">H</span>' : '<span class="lvl-l">L</span>');
  const kv = (pairs) => pairs.map(([k, v]) => `<b>${k}</b><span>${v}</span>`).join('');

  // Legendas do clique do joystick e do MODO no modo ativo (no LOOP, o transporte), do firmware.
  let modoDicas = -1;
  function dicasModo(m) {
    const h = info.hints && info.hints[m];
    if (!h) return;
    $('#joystick .dica.clique').textContent = h[0];
    $('.fn.modo .dica.placa').textContent = h[1];
    modoDicas = m;
  }

  let lastMidiSent = 0;
  function updateDebug(d, chord, sounds) {
    if (!info) return;
    if (d[DBG.joyMap] !== mapaJoy) { mapaJoy = d[DBG.joyMap]; legendasJoy(); }  // JOYSTICK > modo
    modoAtual = d[DBG.mode];
    if (d[DBG.mode] !== modoDicas) dicasModo(d[DBG.mode]);
    const flats = d[DBG.flats];
    // Multiplexador.
    for (let ch = 0; ch < 16; ch++) {
      const r = muxRows[ch];
      if (!r) break;
      const scanned = (d[DBG.scanned] >> ch) & 1;
      const raw = d[DBG.raw + ch];
      r.tr.className = (ch === d[DBG.sel] ? 'sel' : '') + (scanned ? '' : ' idle');
      r.bar.style.width = scanned ? (raw / 4095) * 100 + '%' : '0';
      r.v.textContent = scanned ? raw : 'não lido';
      if (ch === 9) r.st.innerHTML = `${d[DBG.batAdcMv]} mV`;
      else r.st.innerHTML = scanned ? ((d[DBG.pressed] >> ch) & 1 ? '<span class="on">fechado</span>' : '<span class="off">aberto</span>') : '–';
    }
    // GPIOs.
    const gp = d[DBG.gpio];
    const fnNames = ['fnGray', 'fnYellow', 'fnRed'];
    fnNames.forEach((id, i) => {
      gpioCells[id].lv.innerHTML = lvl((gp >> i) & 1);
      gpioCells[id].rd.innerHTML = (d[DBG.fn] >> i) & 1 ? '<span class="on">apertado</span>' : 'solto';
    });
    gpioCells.encA.lv.innerHTML = lvl((gp >> 3) & 1);
    gpioCells.encB.lv.innerHTML = lvl((gp >> 4) & 1);
    gpioCells.encA.rd.textContent = 'quadratura';
    gpioCells.encB.rd.textContent = 'quadratura';
    gpioCells.encSw.lv.innerHTML = lvl((gp >> 5) & 1);
    gpioCells.encSw.rd.innerHTML = d[DBG.encSw] ? '<span class="on">apertado</span>' : 'solto';
    gpioCells.jack.lv.innerHTML = lvl((gp >> 6) & 1);
    gpioCells.jack.rd.innerHTML = d[DBG.jack] ? '<span class="on">plugue dentro</span>' : 'sem plugue';
    gpioCells.joyX.lv.textContent = d[DBG.joyRawX];
    gpioCells.joyY.lv.textContent = d[DBG.joyRawY];
    gpioCells.joyX.rd.textContent = (d[DBG.joyX] / 1000).toFixed(2);
    gpioCells.joyY.rd.textContent = (d[DBG.joyY] / 1000).toFixed(2) + ' · ' + dirNome(d[DBG.joyDir]);
    const sel = d[DBG.sel];
    gpioCells.s.lv.innerHTML = [3, 2, 1, 0].map((b) => lvl((sel >> b) & 1)).join('');
    gpioCells.s.rd.textContent = 'canal C' + sel;
    gpioCells.pa.lv.innerHTML = lvl(d[DBG.speaker]);
    gpioCells.pa.rd.innerHTML = d[DBG.speaker] ? '<span class="on">alto-falante ligado</span>' : 'mudo (fone)';
    const sent = d[DBG.midiSent];
    gpioCells.tx.rd.innerHTML = sent !== lastMidiSent ? '<span class="on">transmitindo</span>' : 'ocioso';
    lastMidiSent = sent;
    gpioCells.i2s.rd.textContent = '48 kHz, 32 bits';
    gpioCells.i2c.rd.textContent = '400 kHz';
    // Estado.
    const scale = info.scales[d[DBG.scale]];
    const notes = [];
    for (let i = 0; i < d[DBG.chordN]; i++) notes.push(noteName(d[DBG.chordNotes + i], flats));
    $('#st').innerHTML = kv([
      ['modo', MODES[d[DBG.mode]] + (d[DBG.mode] === 1 ? ` <span class="off">(acorde em ${MODES[d[DBG.style]]})</span>` : '')],
      ['tempo', `${d[DBG.bpm]} BPM · clock out ${d[DBG.clockOut] ? '<span class="on">ligado</span>' : 'desligado'}`],
      ['hold', d[DBG.hold] ? '<span class="on">ligado</span>' : 'desligado'],
      ['tom', `${(flats ? NOTE_B : NOTE)[d[DBG.key]]} ${scale}`],
      ['acorde', d[DBG.chordOn] ? `${chord} <span class="off">(${notes.join(' ')})${d[DBG.latched] ? ' em hold' : ''}</span>` : '–'],
      ['joystick', d[DBG.mode] === 1 || d[DBG.joyMap] === 3
        ? `${dirNome(d[DBG.joyDir])} · bend ${d[DBG.bend]} · vibrato ${d[DBG.vib]}%`
        : `${dirNome(d[DBG.joyDir])} <span class="off">(tipo do acorde: ${dirNome(d[DBG.chordDir], d[DBG.chordMap])})</span>`],
      ['última nota', d[DBG.lastNote] >= 0 ? noteName(d[DBG.lastNote], flats) : '–'],
      ['sons', `acorde ${sounds[0]} · notas ${sounds[1]}`],
      ['oitavas', `acorde ${d[DBG.chordOct]} · notas ${d[DBG.noteOct]}`],
      ['volume', d[DBG.volume] + '%'],
      ['brilho', `acorde ${d[DBG.brightChord]}% · notas ${d[DBG.brightNote]}%`],
      ['loop', !d[DBG.loopSec] ? 'sem memória' : d[DBG.loop] === 0 ? `vazio <span class="off">(${d[DBG.loopSec]} s por trilha)</span>`
        : `${LOOP[d[DBG.loop]]} · T${d[DBG.loopTrack] + 1}${d[DBG.loop] === 2 || d[DBG.loop] === 4 ? ` (gravando na T${d[DBG.loopRec] + 1})` : ''}`
          + (d[DBG.loopLen] ? ` · ${d[DBG.loopBars]} comp. = ${(d[DBG.loopLen] / 48000).toFixed(2)} s · em ${(d[DBG.loopPos] / 48000).toFixed(2)} s` : '')
          + ` <span class="off">(trilhas ${[0, 1, 2, 3].map((t) => (d[DBG.loopContent] >> t) & 1 ? t + 1 : '·').join('')}`
          + `${d[DBG.loopLimiter] < 1000 ? ` · limitador ${(d[DBG.loopLimiter] / 1000).toFixed(2)}` : ''})</span>`],
      ['seq', `${SEQ[d[DBG.seq]]} · padrão ${'ABCD'[d[DBG.seqPat]]} · cursor ${d[DBG.seqCursor] + 1}/${d[DBG.seqLen]}`
        + (d[DBG.seqPlay] >= 0 ? ` · toca o ${d[DBG.seqPlay] + 1}` : '')],
    ]);
    // Teclas reconhecidas pelo núcleo (depois do debounce).
    keyEls.forEach((el, k) => el.classList.toggle('lit', ((d[DBG.keys] >> k) & 1) === 1));
    // Áudio.
    const db = (v) => (v > 0 ? (20 * Math.log10(v)).toFixed(1) + ' dB' : '-∞');
    const pl = d[DBG.peakL] / 1000, pr = d[DBG.peakR] / 1000;
    $('#mL').style.width = Math.min(100, pl * 100) + '%';
    $('#mR').style.width = Math.min(100, pr * 100) + '%';
    $('#mLv').textContent = db(pl);
    $('#mRv').textContent = db(pr);
    $('#audio').innerHTML = kv([
      ['Web Audio', ctx ? `${ctx.state} · ${ctx.sampleRate} Hz · latência ${Math.round((ctx.baseLatency || 0) * 1000)} ms` : '–'],
      ['vozes', `acorde ${d[DBG.vChord]}/8 · notas ${d[DBG.vNote]}/8 (2 osciladores cada)`],
      ['alto-falante', d[DBG.speaker] ? 'ligado' : 'mudo: fone conectado'],
      ['saturou', d[DBG.clipped] + ' amostras'],
      ['delay', d[DBG.fxOn]
        ? `${DELAY_DIVS[d[DBG.dlyDiv]]} a ${d[DBG.bpm]} BPM = ${d[DBG.dlyMs]} ms · ecos ${db(d[DBG.dlyPeak] / 1000)}`
        : 'efeitos desligados'],
    ]);
    $('#speaker').classList.toggle('mudo', !d[DBG.speaker]);
    const bloqueios = ['som', 'modo andando', 'loop ou seq', 'clock MIDI', 'USB']
      .filter((_, b) => d[DBG.blocks] & (1 << b));
    $('#batv').innerHTML = kv([
      ['bateria simulada', (d[DBG.batSim] / 1000).toFixed(2) + ' V'],
      ['no C9 (ADC)', `${d[DBG.batAdcMv]} mV · bruto ${d[DBG.raw + 9]}`],
      ['estimada', `${(d[DBG.batMv] / 1000).toFixed(2)} V · ${d[DBG.batPct]}% · ${['ok', 'baixa', 'crítica'][d[DBG.batLevel]]}`],
      ['energia', `${POWER[d[DBG.power]]} · parado há ${d[DBG.idleS]} s`],
      ['não dorme por', bloqueios.length ? bloqueios.join(', ') : `nada (livre há ${d[DBG.quietS]} s)`],
    ]);
    // Escurecido: a placa baixa o contraste do OLED; aqui, o brilho do canvas.
    $('#oled').style.filter = d[DBG.power] === 1 ? 'brightness(0.35)' : '';
  }

  // ------------------------------------------------------------------ MIDI
  const log = $('#midi-log');
  function describe(s, a, b) {
    const ch = (s & 15) + 1, t = s & 0xf0;
    if (t === 0x90 && b > 0) return `ch${ch} Note On  ${noteName(a)} vel ${b}`;
    if (t === 0x80 || t === 0x90) return `ch${ch} Note Off ${noteName(a)}`;
    if (t === 0xb0) return `ch${ch} CC ${a} = ${b}`;
    if (t === 0xe0) return `ch${ch} Pitch Bend ${((b << 7) | a) - 8192}`;
    if (s === 0xfa) return 'Start (clock 24 PPQN)';
    if (s === 0xfc) return 'Stop';
    return `${s.toString(16)} ${a} ${b}`;
  }
  // Tamanho pelo status, como midi_msg_len no núcleo: tempo real tem 1 byte. O worklet só manda
  // mensagens inteiras.
  const msgLen = (s) => (s >= 0xf8 ? 1 : (s & 0xf0) === 0xc0 || (s & 0xf0) === 0xd0 ? 2 : 3);
  let clocks = 0;
  function onMidi(bytes) {
    const t0 = performance.now() / 1000;
    for (let i = 0; i < bytes.length; ) {
      const n = msgLen(bytes[i]);
      const m = bytes.subarray(i, i + n);
      i += n;
      if (midiOut) { try { midiOut.send(m); } catch (e) { $('#midi-status').textContent = String(e); } }
      if (m[0] === 0xf8) { clocks++; continue; }  // os pulsos só contam, senão enchem o log
      const li = document.createElement('li');
      const hex = [...m].map((x) => x.toString(16).padStart(2, '0')).join(' ');
      li.innerHTML = `<span>${t0.toFixed(2)}s ${hex}</span> ${describe(m[0], m[1], m[2])}`;
      log.prepend(li);
    }
    $('#midi-clock').textContent = clocks ? `clock: ${clocks} pulsos` : '';
    while (log.children.length > 200) log.lastChild.remove();
  }
  $('#midi-on').addEventListener('click', async () => {
    if (!navigator.requestMIDIAccess) { $('#midi-status').textContent = 'navegador sem Web MIDI'; return; }
    try {
      const acc = await navigator.requestMIDIAccess();
      const sel = $('#midi-out');
      const fill = () => {
        const outs = [...acc.outputs.values()];
        sel.innerHTML = '<option value="">não enviar</option>' + outs.map((o) => `<option value="${o.id}">${o.name}</option>`).join('');
        sel.disabled = false;
        $('#midi-status').textContent = outs.length ? `${outs.length} saída(s)` : 'nenhuma saída MIDI';
      };
      fill();
      acc.onstatechange = fill;
      sel.onchange = () => { midiOut = acc.outputs.get(sel.value) || null; };
    } catch (e) {
      $('#midi-status').textContent = 'sem permissão: ' + e.message;
    }
  });

  // ------------------------------------------------------------------ tamanho na tela
  // Vertical: largura lógica 400 e altura proporcional à viewport.
  // Largo: dimensões da tampa do CAD; ambos preenchem a primeira dobra.
  const phoneMQ = matchMedia('(max-width: 700px) and (orientation: portrait)');
  const touch = matchMedia('(pointer: coarse)').matches;
  document.body.classList.toggle('touch', touch);
  // Nada de menu, seleção ou lupa no aparelho nem em volta dele (style.css, .device-wrap).
  for (const ev of ['contextmenu', 'selectstart']) $('.device-wrap').addEventListener(ev, (e) => e.preventDefault());
  let phone = phoneMQ.matches;
  function fit() {
    const box = $('#device-fit');
    const dev=$('#device'),margem=getComputedStyle(box.parentElement);
    const W=Math.min(innerWidth,box.parentElement.clientWidth)-parseFloat(margem.paddingLeft)-parseFloat(margem.paddingRight);
    const H=(window.visualViewport?visualViewport.height:innerHeight)-parseFloat(margem.paddingTop)-parseFloat(margem.paddingBottom);
    const T=TAMPA[info?info.keymap.length:variant],ww=T.w*MM,wh=T.h*MM;
    const was=phone;phone=innerHeight>innerWidth && (touch || phoneMQ.matches);
    if(phone!==was){buildKeys();return;}
    // A proporção acompanha a tela sem reconstruir as teclas mantidas.
    const hauteur=400*Math.max(1.3,Math.min(2.7,H/W));
    const s=Math.min(W/(phone?400:ww),H/(phone?hauteur:wh));
    dev.style.width=(phone?400:ww)+'px';dev.style.height=(phone?hauteur:wh)+'px';
    dev.style.setProperty('--funcao-altura',44/s+'px');
    dev.style.setProperty('--oled-largura',Math.min(232,Math.max(80,(hauteur*.24-44/s-24)*2))+'px');
    dev.style.setProperty('--diametre',Math.min(160,hauteur*.22-16)+'px');
    if(phone){
      const n=keyEls.length,octave=(hauteur*.54-8-(n===14?8:0))/(n===14?2:1);
      keyEls.forEach((el,k)=>{
        const deg=info?info.keymap[k].deg%7:k%7,noire=deg%2===1,col=noire?(deg-1)/2:deg/2;
        const w=(384-(noire?2:3)*8)/(noire?3:4),h=(octave-8)*(noire?.36:.64);
        Object.assign(el.style,{left:col*(w+8)+'px',top:((k>=7?octave+8:0)+(noire?0:(octave-8)*.36+8))+'px',width:w+'px',height:h+'px'});
      });
    }
    dev.style.transform=`scale(${s})`;box.style.width=(phone?400:ww)*s+'px';box.style.height=(phone?hauteur:wh)*s+'px';
  }
  // Dobrar ou desdobrar o aparelho muda o tamanho da janela; girar também.
  addEventListener('resize', fit);
  if (window.visualViewport) visualViewport.addEventListener('resize', fit);
  if (screen.orientation) screen.orientation.addEventListener('change', fit);
  phoneMQ.addEventListener('change', fit);

  // ------------------------------------------------------------------ cores
  // O visualizador 3D (o iframe da aba 3D) manda {tipo: "openchord.cores", tampa, laterais,
  // botoes: [HOLD, SOM, MODO]}, em "#rrggbb". Valem os campos válidos (cores.js), mesmo numa mensagem
  // parcial; eles ficam no localStorage, no mesmo formato, e voltam ao abrir a página. O texto sobre
  // cada cor (legendas na tampa, nome dos botões) fica preto ou branco, o que contrastar mais.
  // {tipo, padrao: true} volta às cores do style.css: apaga a escolha guardada e as variáveis inline.
  const CORES = 'openchord.cores';
  let cores = {};
  function aplicarCores() {
    const dev = $('#device'), st = dev.style;
    if (cores.tampa) st.setProperty('--cor-tampa', cores.tampa);
    if (cores.laterais) st.setProperty('--cor-laterais', cores.laterais);
    if (cores.botoes) ['hold', 'som', 'modo'].forEach((b, i) => st.setProperty('--cor-' + b, cores.botoes[i]));
    const cs = getComputedStyle(dev);
    for (const n of ['tampa', 'hold', 'som', 'modo'])
      st.setProperty('--tinta-' + n, OpenChordCores.tinta(cs.getPropertyValue('--cor-' + n).trim()));
  }
  try { cores = OpenChordCores.validar(JSON.parse(localStorage.getItem(CORES))) || {}; } catch (e) { /* sem localStorage */ }
  aplicarCores();
  addEventListener('message', (e) => {
    const c = OpenChordCores.validar(e.data);
    if (!c) return;
    if (c.padrao) {
      cores = {};
      for (const n of ['tampa', 'laterais', 'hold', 'som', 'modo']) $('#device').style.removeProperty('--cor-' + n);
      aplicarCores();
      try { localStorage.removeItem(CORES); } catch (err) { /* sem localStorage */ }
      return;
    }
    cores = { ...cores, ...c };
    aplicarCores();
    try { localStorage.setItem(CORES, JSON.stringify({ tipo: CORES, ...cores })); } catch (err) { /* sem localStorage */ }
  });

  // ------------------------------------------------------------------ restaurar padrão
  // Apaga a memória do usuário neste navegador (os blocos da NVS e as cores) e recarrega: o aparelho
  // liga de fábrica. Com o 3D já aberto, o visualizador recebe o mesmo {padrao: true} do "Cores do
  // modelo" e volta às cores dele.
  $('#restaurar').addEventListener('click', () => {
    if (!confirm('Restaurar o padrão de fábrica?\n\nApaga o que este navegador guardou: os sons dos slots, '
      + 'os favoritos, os presets P1–P4, os padrões A–D do SEQ, os tempos do SISTEMA e as cores do 3D. '
      + 'O que estiver no LOOP também se perde. A página recarrega e o aparelho liga do zero.')) return;
    restaurando = true;
    for (const k of [...BLOCOS, CORES]) {
      try { localStorage.removeItem(k); } catch (e) { /* sem localStorage */ }
    }
    const vis = $('#vis3d');
    if (vis && vis.getAttribute('src') && vis.contentWindow) {
      try { vis.contentWindow.postMessage({ tipo: CORES, padrao: true }, '*'); } catch (e) { /* sem iframe */ }
    }
    setTimeout(() => location.reload(), 100);  // dá tempo de o iframe receber a mensagem
  });

  buildKeys();
})();
