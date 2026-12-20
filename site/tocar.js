const tocar = document.getElementById('tocar');
const grosseiro = matchMedia('(pointer: coarse)');
function tocarVisivel() {
  return (typeof palco!=='undefined' && palco.ativo) || estadoAnimado.posicao===0 || estadoAnimado.posicao===OpenChordMontagem.CENAS.length-1;
}
const dica = document.getElementById('dica-controle');
const caixaDica={left:0,right:0,top:0,bottom:0};
const dedos = new Map(), pressionados = new Map();
function pressionar(c, origem, down) {
  if(typeof palco!=='undefined' && palco.ativo && c.t==='key' && down)palco.ultimaTecla=c.i;
  const chave = `${c.t}:${c.i ?? ''}`;
  const fontes = pressionados.get(chave) || new Set();
  if (down) fontes.add(origem); else fontes.delete(origem);
  pressionados.set(chave, fontes);
  send({ ...c, d: fontes.size ? 1 : 0 });
  solicitar();
}
function curso(nome) {
  const c = OpenChordMontagem.controle(nome);
  return c && pressionados.get(`${c.t}:${c.i ?? ''}`)?.size ? (c.t === 'key' ? 1.5 : c.t === 'fn' ? 1 : 0) : 0;
}
let eUsuario = 0, animacaoExplosao = null;
const range = document.getElementById('explode');
function valorExplosao(v) {
  eUsuario = v; range.value = v;
  document.getElementById('explodir').textContent = v > .5 ? 'Assemble' : 'Explode';
  direcaoOrbita = null;
  solicitar();
}
range.addEventListener('input', () => { animacaoExplosao = null; valorExplosao(+range.value); });
document.getElementById('explodir').addEventListener('click', () => {
  if (movimentoReduzido.matches) { animacaoExplosao = null; valorExplosao(eUsuario > .5 ? 0 : 1); return; }
  animacaoExplosao = { inicio: performance.now(), de: eUsuario, para: eUsuario > .5 ? 0 : 1 };
  solicitar();
});
function atualizarExplosao(agora) {
  if (!animacaoExplosao) return;
  const a = animacaoExplosao, t = movimentoReduzido.matches ? 1 : limitar((agora - a.inicio) / 500);
  valorExplosao(a.de + (a.para - a.de) * (t * t * (3 - 2 * t)));
  if (t === 1) animacaoExplosao = null;
}

const tela = document.createElement('canvas');
tela.width = 128; tela.height = 64;
const oled = tela.getContext('2d'), imagem = oled.createImageData(128, 64);
oled.fillStyle = '#000'; oled.fillRect(0, 0, 128, 64);
const textura = new THREE.CanvasTexture(tela);
textura.minFilter = textura.magFilter = THREE.NearestFilter;
textura.colorSpace = THREE.SRGBColorSpace;
objetos.get('oled').grupo.traverse((mesh) => {
  if (!mesh.isMesh || mesh.userData.corNome !== 'screen') return;
  const g = mesh.geometry; g.computeBoundingBox();
  const b = g.boundingBox, pos = g.attributes.position, uv = [];
  for (let i = 0; i < pos.count; i++) uv.push((pos.getX(i) - b.min.x) / (b.max.x - b.min.x), (pos.getY(i) - b.min.y) / (b.max.y - b.min.y));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  mesh.material.dispose();
  mesh.material = new THREE.MeshBasicMaterial({ map: textura, side: THREE.DoubleSide, toneMapped: false });
});
function drawOled(fb) {
  for (let y = 0; y < 64; y++) for (let x = 0; x < 128; x++) {
    const on = (fb[(y >> 3) * 128 + x] >> (y & 7)) & 1, i = (y * 128 + x) * 4;
    imagem.data[i]=on?169:0;imagem.data[i+1]=on?236:0;imagem.data[i+2]=on?255:0;imagem.data[i+3]=255;
  }
  oled.putImageData(imagem, 0, 0); textura.needsUpdate = true; solicitar();
}
function criarPivo(nome, base) {
  const o = objetos.get(nome), caixa = cfg.objetos.find((o) => o.nome === nome).caixa;
  const center = new THREE.Vector3((caixa[0] + caixa[3]) / 2, (caixa[1] + caixa[4]) / 2, base ? caixa[2] : (caixa[2] + caixa[5]) / 2);
  const eixo = new THREE.Group(); eixo.position.copy(center);
  for (const mesh of [...o.grupo.children]) { mesh.position.sub(center); eixo.add(mesh); }
  o.grupo.add(eixo); return eixo;
}
const eixoEncoder = criarPivo('knob_encoder', false), eixoJoy = criarPivo('ky023', true);
let anguloEncoder = 0, joyX = 0, joyY = 0;
function atualizarPivos() {
  eixoEncoder.rotation.z = -anguloEncoder * Math.PI / 180;
  eixoJoy.rotation.set(-joyY * Math.PI / 12, joyX * Math.PI / 12, 0);
}
function turn(d) { powerOn(); send({ t: 'enc', d }); anguloEncoder += d * 18; solicitar(); }
function setJoy(x, y) {
  const norma = Math.max(1, Math.hypot(x, y)); joyX = x / norma; joyY = y / norma;
  send({ t: 'joy', x: joyX, y: joyY }); solicitar();
}
let cliqueJoy = null;
function clickJoy() {
  clearTimeout(cliqueJoy); pressionar({ t: 'joysw' }, 'clique', true);
  cliqueJoy = setTimeout(() => pressionar({ t: 'joysw' }, 'clique', false), 80);
}
const raio = new THREE.Raycaster();
function atingir(x, y) {
  if (!tocarVisivel()) return null;
  raio.setFromCamera(new THREE.Vector2(x / janela.w * 2 - 1, 1 - y / janela.h * 2), camera);
  const hit = raio.intersectObject(pivo, true)[0];
  if (!hit) return null;
  const nome = hit.object.userData.nome;
  const c = OpenChordMontagem.controle(nome);
  return c ? { ...c, nome } : null;
}
function projetar(nome, dx = 0, saida = {x:0,y:0}, dy = 0) {
  const o=objetos.get(nome), c=o.dados ? o.dados.caixa : cfg.objetos.find((o)=>o.nome===nome).caixa;
  if(c) vetorProjecao.set((c[0]+c[3])/2+dx,(c[1]+c[4])/2+dy,c[5]);
  else { o.caixaLocal.getCenter(vetorProjecao);vetorProjecao.x+=dx;vetorProjecao.y+=dy;vetorProjecao.z=o.caixaLocal.max.z; }
  o.grupo.localToWorld(vetorProjecao);vetorProjecao.project(camera);
  saida.x=(vetorProjecao.x+1)*janela.w/2;saida.y=(1-vetorProjecao.y)*janela.h/2;return saida;
}
// A linha para na borda da peça voltada para a legenda: dentro do visor, o ponto parecia defeito da tela.
const pontoBorda={x:0,y:0};
function projetarBorda(nome, saida) {
  const c=cfg.objetos.find((o)=>o.nome===nome).caixa, mx=(c[3]-c[0])/2, my=(c[4]-c[1])/2;
  saida.x=-Infinity;
  for(let i=0;i<4;i++){
    projetar(nome,i===0?mx:i===1?-mx:0,pontoBorda,i===2?my:i===3?-my:0);
    if(pontoBorda.x>saida.x){saida.x=pontoBorda.x;saida.y=pontoBorda.y;}
  }
  return saida;
}
function legenda(c) {
  if (!info) return c.t === 'key' ? `key ${c.i + 1}` : c.t === 'fn' ? ['HOLD', 'SOUND', 'MODE'][c.i] : c.t === 'enc' ? 'encoder · Shift + wheel to turn' : 'joystick';
  if (c.t === 'key') return `degree ${c.i + 1}`;
  if (c.t === 'enc') return 'KEY; Shift + wheel to turn; hold and turn: scale; click: menu';
  if (c.t === 'fn') return ['tap: HOLD; + turn: volume', 'tap: next sound; + turn: brightness', OpenChordMontagem.traduzir(info.hints?.[d[38] || 0]?.[1]) || 'MODE'][c.i];
  return OpenChordMontagem.traduzir(info.hints?.[d[38] || 0]?.[0]) || '';
}
// Joystick: rosa dos ventos no mouse; no toque, só a direção em que o dedo está.
const SETAS_JOY = ['↑', '↗', '→', '↘', '↓', '↙', '←', '↖'], CASAS_JOY = [7, 0, 1, 6, -1, 2, 5, 4, 3];
let dicaJoy = null;
function preencherDica(c, toque) {
  const mapa = c.t === 'joy' && info?.joymaps?.[d[80] || 0];
  dicaJoy = mapa ? { c, toque } : null;
  dica.classList.toggle('joy', Boolean(mapa) && !toque);
  if (!mapa) { dica.textContent = legenda(c); return; }
  const dir = (d[28] || 0) - 1, nome = (i) => OpenChordMontagem.traduzir(mapa[i] || '');
  if (toque) { dica.textContent = nome(dir) ? `${SETAS_JOY[dir]} ${nome(dir)}` : 'drag to change the chord'; return; }
  dica.replaceChildren(...CASAS_JOY.map((i) => {
    const casa = document.createElement('span');
    casa.textContent = nome(i) ? `${SETAS_JOY[i]} ${nome(i)}` : '';
    casa.classList.toggle('ativa', i >= 0 && i === dir);
    return casa;
  }), Object.assign(document.createElement('p'), { textContent: legenda(c) }));
}
// A direção vem do firmware, um quadro depois do gesto. Com o stick seguro, a dica volta se a troca
// do nome do acorde refez o layout e a escondeu.
function atualizarDicaJoy() {
  const s = [...dedos.values()].find((s) => s.c.t === 'joy');
  if (s && dica.hidden) mostrarDica(s.c, s.x, s.y, !s.mouse);
  else if (dicaJoy && !dica.hidden) preencherDica(dicaJoy.c, dicaJoy.toque);
}
function mostrarDica(c, x, y, toque = false) {
  if(typeof palco!=='undefined' && palco.ativo){dica.hidden=true;return;}
  dica.hidden = !c;
  canvas.style.cursor = c ? 'pointer' : '';
  if (!c) return;
  preencherDica(c, toque);
  // Mede apenas no evento de entrada; o loop de render não consulta layout.
  const medida=dica.getBoundingClientRect(),b=retanguloAparelho;
  const posicoes=[[x+14,y+18],[b.right+12,y],[b.left-medida.width-12,y],...[0,.25,.5,.75,1].map(f=>[x-medida.width*f,b.bottom+12]),[x,b.top-medida.height-12]];
  for(const [px,py] of posicoes){
    const left=Math.max(8,Math.min(px,janela.w-medida.width-8)),top=Math.max(8,Math.min(py,janela.h-medida.height-8));
    const right=left+medida.width,bottom=top+medida.height;
    if(left<b.right+8&&right>b.left-8&&top<b.bottom+8&&bottom>b.top-8)continue;
    if(layoutTextos.some(r=>r.visivel&&left<r.right+8&&right>r.left-8&&top<r.bottom+8&&bottom>r.top-8))continue;
    const q={left,right,top,bottom};
    if(anotacoesQuadro.some(r=>r.alfa>0&&(OpenChordMontagem.cruzaRetangulo(r.caixa,q)||OpenChordMontagem.fioCruza(r.linha,r.trechos,q))))continue;
    Object.assign(caixaDica,q);
    dica.style.transform=`translate3d(${left}px,${top}px,0)`;dica.style.left='0';dica.style.top='0';return;
  }
  dica.hidden=true;
}
// O listener de captura impede que um controle musical inicie também a órbita.
canvas.addEventListener('pointerdown', (e) => {
  const c = atingir(e.clientX, e.clientY);
  if (!c) { if (e.pointerType !== 'mouse') e.stopImmediatePropagation(); return; }
  e.stopImmediatePropagation(); e.preventDefault(); canvas.setPointerCapture(e.pointerId); powerOn();
  const center = c.t === 'enc' ? projetar('knob_encoder') : c.t === 'joy' ? projetar('ky023') : { x: 0, y: 0 };
  const s = { c, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, center, inicio: performance.now(), moved: 0, mouse: e.pointerType === 'mouse', acc: 0, a: Math.atan2(e.clientY - center.y, e.clientX - center.x) };
  dedos.set(e.pointerId, s);
  if (c.t === 'key' || c.t === 'fn') pressionar({ t: c.t, i: c.i }, e.pointerId, true);
  if (c.t === 'enc') {
    const push = () => { s.pushed = true; pressionar({ t: 'encsw' }, e.pointerId, true); };
    if (s.mouse) push(); else s.timer = setTimeout(() => { if (s.moved <= 8) push(); }, 300);
  }
  mostrarDica(c, e.clientX, e.clientY, !s.mouse);
}, true);
canvas.addEventListener('pointermove', (e) => {
  const s = dedos.get(e.pointerId);
  if (!s) { if (e.pointerType === 'mouse') mostrarDica(atingir(e.clientX, e.clientY), e.clientX, e.clientY); return; }
  s.x = e.clientX; s.y = e.clientY;
  s.moved = Math.max(s.moved, Math.hypot(e.clientX - s.x0, e.clientY - s.y0));
  // Deslizar entre teclas troca de acorde, como um glissando; fora das teclas fica a última.
  if (s.c.t === 'key') {
    const alvo = atingir(e.clientX, e.clientY);
    if (alvo?.t === 'key' && alvo.i !== s.c.i) {
      const de = s.c.i; s.c = alvo;
      OpenChordPalco.deslizar(de, alvo.i, d[38] === 1, (i, v) => pressionar({ t: 'key', i }, e.pointerId, v));
    }
  }
  if (s.c.t === 'joy' && s.moved > 4) {
    const ponta = projetar('ky023', 10), center = projetar('ky023');
    const R = Math.max(8, Math.hypot(ponta.x - center.x, ponta.y - center.y));
    if(typeof palco!=='undefined' && palco.ativo){
    // Inverte a base do aparelho na tela: retrato não troca os eixos musicais.
    const baseY=new THREE.Vector3(0,10,0),baseX=new THREE.Vector3(10,0,0),origem=new THREE.Vector3();
    const grupo=objetos.get('ky023').grupo;
    grupo.localToWorld(origem);grupo.localToWorld(baseX);grupo.localToWorld(baseY);
    origem.project(camera);baseX.project(camera);baseY.project(camera);
    const ex={x:(baseX.x-origem.x)*janela.w/2,y:-(baseX.y-origem.y)*janela.h/2},ey={x:(baseY.x-origem.x)*janela.w/2,y:-(baseY.y-origem.y)*janela.h/2};
    const [x,y]=OpenChordPalco.eixos(e.clientX-s.center.x,e.clientY-s.center.y,ex,ey);setJoy(x,y);
    }else setJoy((e.clientX-s.center.x)/R,-(e.clientY-s.center.y)/R);
  }
  if (s.c.t === 'enc' && !s.mouse && s.moved > 8) {
    const a = Math.atan2(e.clientY - s.center.y, e.clientX - s.center.x);
    s.acc += Math.atan2(Math.sin(a - s.a), Math.cos(a - s.a)); s.a = a;
    while (Math.abs(s.acc) >= .4) { const d = Math.sign(s.acc); turn(d); s.acc -= d * .4; }
  }
  mostrarDica(s.c, e.clientX, e.clientY, !s.mouse);
});
function soltarPonteiro(e) {
  const s = dedos.get(e.pointerId); if (!s) return;
  clearTimeout(s.timer);
  const cancelado = e.type !== 'pointerup';
  if (s.c.t === 'key' || s.c.t === 'fn') pressionar({ t: s.c.t, i: s.c.i }, e.pointerId, false);
  if (s.c.t === 'enc') {
    if (!cancelado && !s.pushed && s.moved <= 8) pressionar({ t: 'encsw' }, e.pointerId, true);
    pressionar({ t: 'encsw' }, e.pointerId, false);
  }
  if (s.c.t === 'joy') { setJoy(0, 0); if (!cancelado && s.moved <= 4 && performance.now() - s.inicio < 350) clickJoy(); }
  dedos.delete(e.pointerId); mostrarDica(null);
}
for (const tipo of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(tipo, soltarPonteiro);
canvas.addEventListener('pointerleave', () => { if (!dedos.size) mostrarDica(null); });
let roda = 0;
canvas.addEventListener('wheel', (e) => {
  // Só o gesto explícito com Shift gira o encoder. A roda livre e o
  // pinch de zoom devem continuar mesmo quando o knob passa sob o cursor.
  if (!e.shiftKey || e.ctrlKey || atingir(e.clientX, e.clientY)?.t !== 'enc') return;
  e.preventDefault(); roda += e.deltaY;
  while (Math.abs(roda) >= 40) { turn(roda < 0 ? 1 : -1); roda -= Math.sign(roda) * 40; }
}, { passive: false });
canvas.addEventListener('touchstart', (e) => {
  if ([...e.changedTouches].some((t) => atingir(t.clientX, t.clientY))) e.preventDefault();
}, { passive: false });
// Segurar um controle não abre o menu do navegador; fora deles, a página segue como sempre.
canvas.addEventListener('contextmenu', (e) => { if (dedos.size || atingir(e.clientX, e.clientY)) e.preventDefault(); });
let direcaoOrbita = null, ajustandoOrbita = false;
const orbita = new OrbitControls(camera, canvas);
orbita.enableZoom = false; orbita.enablePan = false; orbita.enableDamping = false;
orbita.touches.ONE = null; orbita.touches.TWO = null;
canvas.style.touchAction = 'pan-y';
orbita.addEventListener('change', () => {
  if (ajustandoOrbita) return;
  direcaoOrbita = camera.position.clone().sub(orbita.target).normalize(); solicitar();
});
canvas.addEventListener('dblclick', (e) => { if (!atingir(e.clientX, e.clientY)) { direcaoOrbita = null; solicitar(); } });
const setas = { ArrowUp: false, ArrowDown: false, ArrowLeft: false, ArrowRight: false };
const teclado = new Set();
let esperaSetas;
function onKey(e, down) {
  if (down && (!tocarVisivel() || /INPUT|SELECT|BUTTON|TEXTAREA/.test(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey)) return;
  if (!down && !teclado.has(e.code)) return;
  const c = e.code, i = /^Digit([1-7])$/.exec(c), fn = { KeyZ: 0, KeyX: 1, KeyC: 2 }[c];
  if (!(i || fn !== undefined || c in setas || ['KeyA', 'KeyS', 'KeyD', 'Enter', 'Space'].includes(c))) return;
  e.preventDefault(); if (e.repeat) return;
  if (down) { teclado.add(c); powerOn(); } else teclado.delete(c);
  if (i) pressionar({ t: 'key', i: +i[1] - 1 }, c, down);
  else if (fn !== undefined) pressionar({ t: 'fn', i: fn }, c, down);
  else if (c === 'KeyD') pressionar({ t: 'encsw' }, c, down);
  else if (c === 'Enter' || c === 'Space') pressionar({ t: 'joysw' }, c, down);
  else if (c === 'KeyA' || c === 'KeyS') { if (down) turn(c === 'KeyS' ? 1 : -1); }
  else {
    setas[c] = down; clearTimeout(esperaSetas);
    const aplicar = () => setJoy(+setas.ArrowRight - +setas.ArrowLeft, +setas.ArrowUp - +setas.ArrowDown);
    if (down) aplicar(); else esperaSetas = setTimeout(aplicar, 60);
  }
}
addEventListener('keydown', (e) => onKey(e, true));
addEventListener('keyup', (e) => onKey(e, false));
addEventListener('blur', () => {
  clearTimeout(esperaSetas); clearTimeout(cliqueJoy);
  for (const s of dedos.values()) clearTimeout(s.timer);
  dedos.clear(); teclado.clear();
  for (const [chave] of pressionados) { const [t, i] = chave.split(':'); send(i ? { t, i: +i, d: 0 } : { t, d: 0 }); }
  pressionados.clear(); for (const c in setas) setas[c] = false;
  setJoy(0, 0); mostrarDica(null); solicitar();
});
function ajudaTocar() {
  document.getElementById('ajuda-tocar').textContent = grosseiro.matches ? 'Tap keys with multiple fingers. Drag the joystick and turn the knob.' : 'Play the model or use 1–7, Z/X/C, A/S, D, arrows and Enter/Space.';
  document.querySelector('.convite').textContent = grosseiro.matches ? 'Tap a key to play · scroll to open it' : 'Tap a key to play · scroll to open it';
  solicitar();
}
grosseiro.addEventListener('change', ajudaTocar);
ajudaTocar();
