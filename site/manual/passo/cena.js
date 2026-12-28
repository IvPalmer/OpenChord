// Toca o roteiro: tudo na tela é função do tempo `t`, então rolar para trás desfaz a montagem.
// THREE vem de three.js (extraído do visualizador do CAD); ROTEIRO, CAD e ARTE, de dados.js. Unidades: mm, Z para cima.
(() => {
'use strict';
const R = ROTEIRO, $ = q => document.querySelector(q), V = (x, y, z) => new THREE.Vector3(x, y, z);
const raiz = document.documentElement, reduz = matchMedia('(prefers-reduced-motion: reduce)');
const en = () => raiz.lang === 'en', L = v => Array.isArray(v) ? v[en() ? 1 : 0] : v;
const prende = v => Math.max(0, Math.min(1, v)), suave = u => u * u * (3 - 2 * u), rampa = (t, a, b) => b <= a ? Number(t >= a) : prende((t - a) / (b - a));
const PX = 70, FUNDO = '#ece3d3';

// ---------------------------------------------------------------------------------------------- renderizador e luz
const tela = $('#cena');
const renderer = new THREE.WebGLRenderer({ canvas: tela, antialias: true });
renderer.toneMapping = THREE.NeutralToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const cena = new THREE.Scene(); cena.background = new THREE.Color(FUNDO);
const camera = new THREE.PerspectiveCamera(28, 1, 5, 3000); camera.up.set(0, 0, 1);
{
  const sala = new THREE.Scene();
  sala.add(new THREE.Mesh(new THREE.BoxGeometry(12, 12, 12), new THREE.MeshBasicMaterial({ color: 0x8a8580, side: THREE.BackSide })));
  for (const [x, y, z, w, h, k] of [[0, 0, 5.8, 7, 7, 3], [-5.8, 0, 2, 6, 4, 1.6], [5.8, 2, 2, 5, 4, 1.2]]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k, k, k * .96), side: THREE.DoubleSide }));
    p.position.set(x, y, z); p.lookAt(0, 0, 0); sala.add(p);
  }
  const g = new THREE.PMREMGenerator(renderer); cena.environment = g.fromScene(sala, .03).texture; cena.environmentIntensity = .75; g.dispose();
}
cena.add(new THREE.HemisphereLight(0xffffff, 0xd8cbb4, .7));
const sol = new THREE.DirectionalLight(0xfffaf0, 2.1); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -.0006; sol.shadow.normalBias = .25; sol.shadow.radius = 5;
cena.add(sol, sol.target);
const chao = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.ShadowMaterial({ opacity: .2, color: 0x3a1d10 }));
chao.position.z = -2.06; chao.receiveShadow = true; cena.add(chao);

// ---------------------------------------------------------------------------------------------- peças
const mats = new Map();
function material(cor, nome = '', alfa = 1) {
  const k = cor + nome + alfa; if (mats.has(k)) return mats.get(k);
  const metal = /metal|gold|silver/.test(nome), liso = /glass|screen/.test(nome);
  const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(cor), roughness: metal ? .32 : liso ? .12 : .62, metalness: metal ? .75 : 0, side: THREE.DoubleSide, transparent: alfa < 1, opacity: alfa, depthWrite: alfa === 1 });
  mats.set(k, m); return m;
}
const bytes = b => Uint8Array.from(atob(b), c => c.charCodeAt(0)).buffer;
const ents = {}; // nome -> {g: grupo, bb, c: centro}
const quadros = {}; for (const n of Object.keys(R.quadros)) quadros[n] = { m: new THREE.Matrix4(), c: R.quadros[n]?.c ?? [0, 0, 0] };
function nova(nome, bb) {
  const g = new THREE.Group(); g.matrixAutoUpdate = false; g.visible = false; cena.add(g);
  return ents[nome] = { g, bb, c: bb ? [0, 1, 2].map(i => (bb[i] + bb[i + 3]) / 2) : [0, 0, 0] };
}
function malha(geo, mat, sombra = true) { const m = new THREE.Mesh(geo, mat); m.castShadow = sombra && !mat.transparent; m.receiveShadow = true; return m; }
for (const [nome, e] of Object.entries(CAD.ents)) {
  const o = nova(nome, e.bb);
  for (const m of e.m) {
    if (m.i === 'pad') continue; // os pads vêm no desenho da placa, que segue as fotos
    const p = new Int16Array(bytes(m.v)), geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(p, v => v / 100), 3));
    geo.setIndex(new THREE.BufferAttribute(new Uint16Array(bytes(m.t)), 1)); geo.computeVertexNormals();
    const cor = new THREE.Color().setRGB(...m.rgb, THREE.SRGBColorSpace);
    if (nome.startsWith('r10') && m.i !== 'terminal') cor.set('#d9bf8d');
    const x = malha(geo, material('#' + cor.getHexString(), m.i === 'celula' ? 'silver' : m.c)); x.name = m.i; o.g.add(x);
    if (m.i === 'area_visao') { o.visor = x; x.material = material('#0a0d12', 'screen'); }
  }
}
const LADO = (base, eixo) => new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), V(...eixo).normalize());
for (const [nome, fs] of Object.entries(R.prims)) {
  const o = nova(nome), caixa = new THREE.Box3();
  for (const f of fs) {
    let x;
    if (f[0] === 'caixa') { const [, a, l, cor, alfa] = f; x = malha(new THREE.BoxGeometry(...l), material(cor, '', alfa ?? 1)); x.position.set(...a.map((v, i) => v + l[i] / 2)); }
    else { const [, a, eixo, comp, raio, cor] = f; x = malha(new THREE.CylinderGeometry(raio, raio, comp, 28), material(cor, /cobre|estanho|arruela/.test(nome) ? 'metal' : '')); x.quaternion.copy(LADO(0, eixo)); x.position.set(...a.map((v, i) => v + eixo[i] * comp / 2)); }
    x.updateMatrix(); o.g.add(x); caixa.expandByObject(x);
  }
  o.bb = [...caixa.min.toArray(), ...caixa.max.toArray()]; o.c = [0, 1, 2].map(i => (o.bb[i] + o.bb[i + 3]) / 2);
}
// Faixas de cor dos resistores (as de 1/4 W ficam deitadas em X).
for (const [n, e] of Object.entries(ents)) {
  const v = /^(r10k|r100k|r10|r33_3w)_/.exec(n)?.[1]; if (!v) continue;
  const corpo = CAD.ents[n].bb, zc = v === 'r33_3w' ? 13.85 : 19.5, y = (corpo[1] + corpo[4]) / 2, x = e.c[0], raio = v === 'r33_3w' ? 2.78 : 1.33, p = v === 'r33_3w' ? 2.6 : 1.25;
  ({ r10k: ['#80502b', '#111', '#d9731a', '#c9a43a'], r100k: ['#80502b', '#111', '#e0b400', '#c9a43a'], r10: ['#80502b', '#111', '#111', '#c9a43a'], r33_3w: ['#d9731a', '#d9731a', '#111', '#c9a43a'] })[v].forEach((c, i) => {
    const m = malha(new THREE.CylinderGeometry(raio, raio, p * .5, 24, 1, true), material(c), false); m.rotation.z = Math.PI / 2; m.position.set(x + (i - 1.5) * p, y, zc); e.g.add(m);
  });
}
// O desenho de cada placa, o mesmo dos diagramas, vestido na face dos componentes.
let sujo = true;
for (const [nome, t] of Object.entries(R.tex)) {
  const k = t.w > 1000 ? 1.7 : 2, c = document.createElement('canvas'); c.width = t.w * k; c.height = t.h * k;
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const [a, b, d] = t.q, z = t.z + .04, geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([...a, z, ...b, z, ...d, z, b[0] + d[0] - a[0], b[1] + d[1] - a[1], z]), 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 1, 1, 1, 0, 0, 1, 0]), 2)); geo.setIndex([0, 2, 1, 1, 2, 3]);
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tex, transparent: true, roughness: .6, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 })); m.receiveShadow = true; m.visible = false;
  ents[nome].g.add(m);
  const img = new Image();
  img.onload = () => { c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); tex.needsUpdate = true; m.visible = true; sujo = true; };
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${c.width}" height="${c.height}" viewBox="0 0 ${t.w} ${t.h}" font-family="ui-monospace,Menlo,Consolas,monospace"><defs>${ARTE.defs}</defs>${ARTE[t.peca]}</svg>`.replaceAll('var(--ground,#ece3d3)', '#2b2926'));
}
// A tela acesa.
const visor = (() => {
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const x = c.getContext('2d');
  x.fillStyle = '#05070a'; x.fillRect(0, 0, 512, 256); x.fillStyle = '#7fdcf2'; x.font = '700 92px sans-serif'; x.textAlign = 'center'; x.fillText('Cmaj7', 256, 130); x.font = '30px monospace'; x.fillText('I  II  III  IV  V', 256, 205);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const b = CAD.ents.oled.m.length && ents.oled.visor.geometry; b.computeBoundingBox();
  const { min, max } = b.boundingBox, m = new THREE.Mesh(new THREE.PlaneGeometry(max.x - min.x, max.y - min.y), new THREE.MeshBasicMaterial({ map: t })); m.position.set((min.x + max.x) / 2, (min.y + max.y) / 2, max.z + .06); ents.oled.g.add(m); return m;
})();

// Placa perfurada: um ladrilho de 2,54 mm com a ilha de cobre e o furo.
const Z0 = CAD.ents.placa.bb[2], Z1 = CAD.ents.placa.bb[5];
{
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
  x.fillStyle = '#b98a52'; x.fillRect(0, 0, 64, 64); x.fillStyle = '#d99a5b'; x.beginPath(); x.arc(32, 32, 23, 0, 7); x.fill(); x.fillStyle = '#3a2414'; x.beginPath(); x.arc(32, 32, 12, 0, 7); x.fill();
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / 2.54, 1 / 2.54); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  t.offset.set(.5 - (48.13 / 2.54 % 1), .5 - (28.66 / 2.54 % 1));
  const m = new THREE.MeshStandardMaterial({ map: t, roughness: .75, side: THREE.DoubleSide }), lado = material('#a87a45');
  const forma = pts => new THREE.Shape(pts.map(p => new THREE.Vector2(...p)));
  const chapa = f => { const g = new THREE.Group(), e = malha(new THREE.ExtrudeGeometry(f, { depth: Z1 - Z0 - .1, bevelEnabled: false }), lado); e.position.z = Z0 + .05; g.add(e);
    for (const z of [Z0, Z1]) { const q = malha(new THREE.ShapeGeometry(f), m, false); q.position.z = z; g.add(q); } return g; };
  ents.placa.g.clear(); ents.placa.g.add(chapa(forma(R.contorno)));
  const ret = [[22, -1.5], [142, -1.5], [142, 81.5], [22, 81.5]], bb = [22, -1.5, Z0, 142, 81.5, Z1];
  nova('virgem', bb).g.add(chapa(forma(ret)));
  const s = forma(ret); s.holes.push(new THREE.Path(R.contorno.map(p => new THREE.Vector2(...p)))); nova('sobra', bb).g.add(chapa(s));
  // o molde de papel
  const w = 1200, h = 830, p = document.createElement('canvas'); p.width = w; p.height = h; const k = 10, y = p.getContext('2d'), P = (a, b) => [(a - 22) * k, (81.5 - b) * k];
  y.fillStyle = '#fffdf6'; y.fillRect(0, 0, w, h); y.strokeStyle = '#111'; y.lineWidth = 3; y.beginPath(); R.contorno.forEach((q, i) => y[i ? 'lineTo' : 'moveTo'](...P(...q))); y.closePath(); y.stroke();
  for (const [a, b, d] of R.furos) { const [u, v] = P(a, b); y.beginPath(); y.arc(u, v, d * k / 2, 0, 7); y.moveTo(u - 30, v); y.lineTo(u + 30, v); y.moveTo(u, v - 30); y.lineTo(u, v + 30); y.stroke(); }
  const tp = new THREE.CanvasTexture(p); tp.colorSpace = THREE.SRGBColorSpace; const f = malha(new THREE.PlaneGeometry(120, 83), new THREE.MeshStandardMaterial({ map: tp, roughness: .9, transparent: true, opacity: .86, side: THREE.DoubleSide }), false);
  f.position.set(82, 40, Z1 + .15); nova('molde', bb).g.add(f);
  R.furos.forEach(([a, b, d], i) => { const o = nova('furo_' + i, [a - 2, b - 2, Z0, a + 2, b + 2, Z1]); o.g.add(Object.assign(malha(new THREE.CylinderGeometry(d / 2, d / 2, Z1 - Z0 + .08, 28), new THREE.MeshBasicMaterial({ color: '#1a100a' }), false), { name: 'f' })); o.g.children[0].rotation.x = Math.PI / 2; o.g.children[0].position.set(a, b, (Z0 + Z1) / 2); });
}
// Linha do corte e as ligações do verso.
function tubo(pts, raio, mat, tension = .001) {
  const p = new THREE.CurvePath(); for (let i = 1; i < pts.length; i++) p.add(new THREE.LineCurve3(pts[i - 1], pts[i]));
  return malha(new THREE.TubeGeometry(p, Math.max(8, (pts.length - 1) * 14), raio, 7, false), mat);
}
const corte = tubo([...R.contorno, R.contorno[0]].map(([x, y]) => V(x, y, Z1 + .35)), .45, new THREE.MeshBasicMaterial({ color: '#853728' }));
nova('corte', [22, 0, Z0, 142, 81, Z1]).g.add(corte);
const elos = R.elos.map(e => {
  const ts = e.tr.map(tr => tubo(tr.map(([x, y]) => V(x, y, e.z)), .42, material(e.cor))); ts.forEach(x => ents.placa.g.add(x)); return ts;
});

// ---------------------------------------------------------------------------------------------- linha do tempo
let T = 0; const cenas = R.cenas; for (const c of cenas) { c.t = T; T += c.d; }
const TOTAL = T;
const poses = {}, vis = {}, numeros = {}, fiosT = R.fios.map(() => []), juntasT = R.juntas.map(() => null), elosT = R.elos.map(() => [1e9, 1e9]);
for (const n of [...Object.keys(quadros), ...Object.keys(ents)]) { poses[n] = [{ t0: -1, t1: -1, p: n.startsWith('furo_') || n === 'corte' ? 'blocoF' : 'mundo', d0: [0, 0, 0], r0: [0, 0, 0], d: [0, 0, 0], r: [0, 0, 0] }]; vis[n] = [[-1, 0]]; }
const efeitos = [];
cenas.forEach((c, i) => {
  const em = u => c.t + u * c.d; c.i = i; c.rotulos = []; c.medida = null;
  for (const o of c.ops) {
    if (o[0] === 'limpa') for (const n in vis) vis[n].push([c.t, 0]);
    else if (o[0] === 'v') vis[o[1]].push([em(o[3]), o[2]]);
    else if (o[0] === 'p') {
      const l = poses[o[1]], u = l[l.length - 1], q = o[2], mesmo = u.p === q.p;
      if (o[3] === o[4]) l.push({ t0: em(o[3]), t1: em(o[3]), p: q.p, d0: q.d, r0: q.r, d: q.d, r: q.r }); else l.push({ t0: em(o[3]), t1: em(o[4]), p: q.p, d0: mesmo ? u.d : q.d, r0: mesmo ? u.r : q.r, d: q.d, r: q.r });
    } else if (o[0] === 'f') fiosT[o[1]].push({ t0: em(o[3]), t1: em(o[4]), s: o[2] });
    else if (o[0] === 's') { const s = { k: 's', j: o[1], t0: em(o[2]), t1: em(o[3]), modo: o[4], c }; juntasT[o[1]] ??= s; efeitos.push(s); c.rotulos.push({ j: o[1], n: R.juntas[o[1]].nome }); }
    else if (o[0] === 't') efeitos.push({ k: 't', e: o[1], t0: em(o[2]), t1: em(o[3]), c });
    else if (o[0] === 'b') { efeitos.push({ k: 'b', i: o[1], t0: em(o[2]), t1: em(o[3]), c }); vis['furo_' + o[1]].push([em((o[2] + o[3]) / 2), 1]); }
    else if (o[0] === 'e') elosT[o[1]] = [em(o[2]), em(o[3])];
    else if (o[0] === 'm') { c.medida = o; for (const j of [o[1], o[2]]) c.rotulos.push({ j, n: R.juntas[j].nome }); }
    else if (o[0] === 'l') c.rotulos.push(typeof o[1] === 'number' ? { j: o[1], n: o[2] } : { e: o[1], n: o[2] });
    else if (o[0] === 'n') { (numeros[o[1]] ??= []).push([em(o[4]), em(o[5]), o[2], o[3]]); if (o[1] === 'corte') vis.corte.push([em(o[4]), o[3] || o[2] ? 1 : 0]); }
  }
});
for (const l of Object.values(vis)) l.sort((a, b) => a[0] - b[0]);
function ultimo(l, t, chave) { let a = 0, b = l.length - 1; while (a < b) { const m = (a + b + 1) >> 1; if (chave(l[m]) <= t) a = m; else b = m - 1; } return l[a]; }
const seg = (n, t) => ultimo(poses[n], t, s => s.t0), visivel = (n, t) => ultimo(vis[n], t, s => s[0])[1];
function numero(n, t) { const l = numeros[n]; if (!l || t < l[0][0]) return 0; const [a, b, x, y] = ultimo(l, t, s => s[0]); return x + (y - x) * rampa(t, a, b); }
const _r = new THREE.Matrix4(), _e = new THREE.Euler(), G = Math.PI / 180;
function matriz(n, t, pais, saida) {
  const s = seg(n, t), u = suave(rampa(t, s.t0, s.t1)), c = (quadros[n] ?? ents[n]).c, m = [0, 1, 2].map(i => s.d0[i] + (s.d[i] - s.d0[i]) * u);
  _e.set(...[0, 1, 2].map(i => (s.r0[i] + (s.r[i] - s.r0[i]) * u) * G));
  _r.makeRotationFromEuler(_e); const e = _r.elements; // T(d) T(c) R T(-c)
  for (let i = 0; i < 3; i++) e[12 + i] = m[i] + c[i] - (e[i] * c[0] + e[4 + i] * c[1] + e[8 + i] * c[2]);
  return n === 'mundo' ? saida.identity() : saida.multiplyMatrices(pais[s.p]?.m ?? quadros.mundo.m, _r);
}
function quadrosEm(t, q) { for (const n in q) matriz(n, t, q, q[n].m); return q; }
const qTmp = Object.fromEntries(Object.keys(quadros).map(n => [n, { m: new THREE.Matrix4(), c: quadros[n].c }]));

// Câmera de cada cena, resolvida com as peças onde elas estarão no fim dela.
for (const c of cenas) {
  const t = c.t + c.d * .97, m = new THREE.Matrix4(), k = c.cam, q = quadrosEm(t, qTmp), b = new THREE.Box3();
  if (k.p) b.expandByPoint(V(...k.p).applyMatrix4(q[k.f ?? 'mundo'].m));
  else if (k.j !== undefined) { const j = R.juntas[k.j]; b.expandByPoint(V(...j.p).applyMatrix4(matriz(j.e, t, q, m))); }
  else for (const e of k.e) { const x = ents[e]; b.union(new THREE.Box3(V(...x.bb.slice(0, 3)), V(...x.bb.slice(3))).applyMatrix4(matriz(e, t, q, m))); }
  c.olho = { p: b.getCenter(V(0, 0, 0)), az: k.az, el: k.el, r: k.r };
}
// O que fica entre a câmera e a solda (ou o parafuso) vira vulto enquanto a cena dura.
for (const c of cenas) {
  c.vulto = new Set(); const k = c.cam; if (k.j === undefined && c.parafuso === undefined) continue;
  const t = c.t + c.d * .97, q = quadrosEm(t, qTmp), a = k.az * G, e = k.el * G, d = V(Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)), m = new THREE.Matrix4();
  const lado = V(-Math.sin(a), Math.cos(a), 0), cima = V(0, 0, 0).crossVectors(d, lado), fora = new Set([k.j === undefined ? k.e[0] : R.juntas[k.j].e, 'casco', 'tampa', 'placa', 'quadro']);
  const raios = [[0, 0], [.3, 0], [-.3, 0], [0, .3], [0, -.3]].map(([x, y]) => new THREE.Ray(c.olho.p.clone().addScaledVector(d, 2.5).addScaledVector(lado, x * k.r).addScaledVector(cima, y * k.r), d));
  for (const n in ents) { if (fora.has(n) || n.startsWith('furo_') || !visivel(n, t)) continue; const b = new THREE.Box3(V(...ents[n].bb.slice(0, 3)), V(...ents[n].bb.slice(3))).applyMatrix4(matriz(n, t, q, m)); if (raios.some(r => !b.containsPoint(r.origin) && r.intersectsBox(b))) c.vulto.add(n); }
}
const vultos = new Map(), VULTO = .13;
function atualizarVultos(c, u) {
  const ant = c.corte ? null : cenas[c.i - 1], ns = new Set([...c.vulto, ...(ant?.vulto ?? []), ...vultos.keys()]);
  for (const n of ns) {
    const f = (ant?.vulto.has(n) ? 1 - u : 0) + (c.vulto.has(n) ? u : 0);
    if (f <= 0) { for (const [x, m] of vultos.get(n) ?? []) x.material = m; vultos.delete(n); continue; }
    if (!vultos.has(n)) { const l = []; ents[n].g.traverse(x => { if (x.isMesh) l.push([x, x.material]); }); vultos.set(n, l); }
    for (const [x, m] of vultos.get(n)) { x.vulto ??= Object.assign(m.clone(), { transparent: true, depthWrite: false }); x.vulto.opacity = m.opacity * (1 - f * (1 - VULTO)); x.material = x.vulto; }
  }
  const w = (ant ? ant.cam.j !== undefined ? 1 - u : 0 : 0) + (c.cam.j !== undefined ? u : 0), a = cam.az * G, e = cam.el * G, d = V(Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)), q = V(0, 0, 0), raio = cam.r * .22;
  fios.forEach((o, i) => {
    if (!o.m.visible || R.fios[i].meio) return; let k = 1;
    if (w > 0 && i !== c.fio && o.pts) { let menor = 1e9; for (const p of o.pts) { q.subVectors(p, cam.p); const s = q.dot(d); if (s > 2) menor = Math.min(menor, Math.sqrt(Math.max(0, q.lengthSq() - s * s))); } k = 1 - w * (1 - VULTO) * (1 - suave(rampa(menor, raio * .55, raio))); }
    o.m.material.opacity = k; o.m.material.depthWrite = k > .95; o.m.castShadow = k > .5;
  });
}
const cam = { p: V(0, 0, 0), az: 0, el: 0, r: 60 };
function filmar(c, t) {
  const ant = cenas[c.i - 1], b = c.olho, GIRO = 4, u = c.corte || !ant || reduz.matches ? 1 : suave(rampa(t, c.t, c.t + Math.min(1.3, c.d * .48))), a = ant?.olho ?? b;
  cam.u = u; cam.p.lerpVectors(a.p, b.p, u); let da = b.az - (a.az + GIRO); da -= 360 * Math.round(da / 360);
  cam.az = b.az - da * (1 - u) + GIRO * prende((t - c.t) / c.d) * (u < 1 ? u : 1); cam.el = a.el + (b.el - a.el) * u;
  const salto = Math.min(1.1, a.p.distanceTo(b.p) / (Math.min(a.r, b.r) * 7));
  cam.r = Math.exp(Math.log(a.r) * (1 - u) + Math.log(b.r) * u) * (1 + salto * Math.sin(Math.PI * u) * (u < 1 ? 1 : 0));
}

// ---------------------------------------------------------------------------------------------- fios
const SOLTO = { usbc_painel: [.8, .6, 0], mhcd42: [1, .1, 0], pcm5102: [-.5, .8, 0], tda1308: [-.9, .4, 0], mux: [1, .3, 0], ky023: [1, -.2, 0], chave: [1, -.3, 0], jack_audio: [.8, -.7, 0], jack_midi: [.8, -.7, 0], ky040: [1, .4, 0], funcao_1: [0, .9, 0], funcao_2: [0, .9, 0], funcao_3: [0, .9, 0], oled: [-.3, -1, 0], placa: [0, 1, 0], conector_f: [-1, 0, 0], alto_falante: [1, -.3, 0] };
const naTampa = (e, t) => { const p = seg(e, t).p; return p === 'tampaF' || p === 'blocoF'; }, _inv = new THREE.Matrix4();
function contido(pts, q, f) { const m = quadros[q].m; _inv.copy(m).invert(); for (const p of pts) { p.applyMatrix4(_inv); f(p); p.applyMatrix4(m); } return pts; }
const VIA = { 'usbc_painel>devkit': [[25, 49.8, 8.5], [29, 73, 12], [43, 101, 17]], 'mhcd42>devkit': [[29, 73, 12], [43, 101, 17]], 'chave>devkit': [[27, 88, 14], [43, 101, 17]], 'ky023>devkit': [[32, 10, 15], [32, 47, 15], [31, 76, 15], [43, 101, 18]], 'ky023>mux': [[32, 10, 15], [32, 47, 15]],
  'pcm5102>devkit': [[31.5, 52, 10], [31, 78, 13], [43, 101, 17]], 'tda1308>jack_audio': [[32.4, 22, 12], [31, 48, 14], [28, 76, 14], [23, 93, 9]], 'mux>devkit': [[54, 84, 12], [55, 100, 17]], 'jack_midi>devkit': [[42, 96, 10]], 'alto_falante>devkit': null };
const SEG = 40, LADOS = 7;
const fios = R.fios.map((f, i) => {
  const geo = new THREE.BufferGeometry(), n = (SEG + 1) * LADOS, idx = [];
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  for (let s = 0; s < SEG; s++) for (let k = 0; k < LADOS; k++) { const a = s * LADOS + k, b = s * LADOS + (k + 1) % LADOS; idx.push(a, b, a + LADOS, b, b + LADOS, a + LADOS); }
  geo.setIndex(idx); const m = malha(geo, new THREE.MeshStandardMaterial({ color: f.cor, roughness: .5, emissive: f.cor, emissiveIntensity: 0, transparent: true })); m.frustumCulled = false; m.visible = false; cena.add(m);
  let corpo = null;
  if (f.meio) { corpo = f.meio.includes('nF') ? malha(new THREE.SphereGeometry(1.9, 20, 14).scale(1, .55, 1), material('#d99a3a')) : malha(new THREE.CylinderGeometry(.95, .95, 4.6, 20), material('#d9bf8d')); corpo.visible = false; cena.add(corpo); m.material = material('#b9b6af', 'metal'); }
  return { m, corpo, raio: f.meio ? .28 : f.local ? .42 : f.awg === 22 ? .85 : f.awg === 26 ? .62 : .8, chave: '' };
});
const noMundo = (j, m = ents[R.juntas[j].e].g.matrix) => V(...R.juntas[j].p).applyMatrix4(m), direcao = j => V(...R.juntas[j].n).transformDirection(ents[R.juntas[j].e].g.matrix);
function amostrar(pts, n) { return new THREE.CatmullRomCurve3(pts, false, 'centripetal').getPoints(n - 1); }
function saidaDe(j, i) { // os fios da placa das teclas saem todos juntos, ao lado do resistor de 33 Ω
  const J = R.juntas[j], m = ents[J.e].g.matrix, p = noMundo(j), n = direcao(j);
  if (J.e === 'placa') return [p, p.clone().addScaledVector(n, 3 + i % 4), V(37 + (i % 9) * .95, 73.5, Z0 - 4 - i % 2).applyMatrix4(m)];
  return [p, p.clone().addScaledVector(n, (J.e === 'devkit' ? 5.5 : 4) + i % 3 * .6)];
}
function curvaSolta(j, i) {
  const J = R.juntas[j], m = ents[J.e].g.matrix, pts = saidaDe(j, i), n = direcao(j), d = V(...(SOLTO[J.e] ?? [0, -1, 0])).transformDirection(m), z = V(0, 0, 1), f = pts[pts.length - 1], l = V(0, 0, 0).crossVectors(d, z).normalize();
  const abre = (i % 5 - 2) * 1.5;
  const r = amostrar([...pts, f.clone().addScaledVector(d, 11).addScaledVector(n, 2).addScaledVector(l, abre), f.clone().addScaledVector(d, 24).addScaledVector(n, -.5).addScaledVector(l, abre * 2)], 12);
  return seg(J.e, tAgora).p === 'caixaF' ? contido(r, 'caixaF', p => { p.x = Math.max(3, Math.min(139, p.x)); p.y = Math.max(3, Math.min(109, p.y)); p.z = Math.max(3, p.z); }) : r;
}
function curvaPresa(f, i) {
  const ja = R.juntas[f.a], jb = R.juntas[f.b], a = saidaDe(f.a, i), b = saidaDe(f.b, i).reverse(), A = a[a.length - 1], B = b[0], dist = A.distanceTo(B);
  if (f.local || f.meio) { const c = noMundo(f.a), d = noMundo(f.b), n = direcao(f.a), h = f.meio ? 3.2 : 1.6 + i % 2 * 1.2; return amostrar([c, c.clone().lerp(d, .15).addScaledVector(n, h), c.clone().lerp(d, .85).addScaledVector(n, h), d], 12); }
  let v = VIA[ja.e + '>' + jb.e], jeito = (i % 7 - 3) * .8;
  if (v && seg(ja.e, tAgora).p === 'caixaF' && seg(jb.e, tAgora).p === 'caixaF') v = v.map(([x, y, z]) => V(x + jeito, y + jeito * .6, z + (i % 4) * .9).applyMatrix4(quadros.caixaF.m));
  else v = [A.clone().lerp(B, .5).add(V(jeito, jeito, Math.min(26, 3 + dist * .14) + i % 5))];
  const tampa = naTampa(ja.e, tAgora) || naTampa(jb.e, tAgora); if (tampa) contido(v, 'tampaF', p => { p.z = Math.min(p.z, 14 + i % 3); });
  const r = amostrar([...a, ...v, ...b], 24); return tampa ? contido(r, 'tampaF', p => { p.z = Math.min(p.z, 23.6); }) : r;
}
const _n = V(0, 0, 0), _b = V(0, 0, 0), _t = V(0, 0, 0);
function desenharFio(o, pts) {
  const p = new THREE.CatmullRomCurve3(pts, false, 'centripetal').getPoints(SEG), P = o.m.geometry.attributes.position, N = o.m.geometry.attributes.normal;
  _t.subVectors(p[1], p[0]).normalize(); _n.set(Math.abs(_t.x) < .8 ? 1 : 0, Math.abs(_t.x) < .8 ? 0 : 1, 0).cross(_t).normalize();
  for (let s = 0, k = 0; s <= SEG; s++) {
    _t.subVectors(p[Math.min(SEG, s + 1)], p[Math.max(0, s - 1)]).normalize(); _n.addScaledVector(_t, -_n.dot(_t)).normalize(); _b.crossVectors(_t, _n);
    for (let l = 0; l < LADOS; l++, k++) { const a = l / LADOS * 2 * Math.PI, c = Math.cos(a), q = Math.sin(a), x = _n.x * c + _b.x * q, y = _n.y * c + _b.y * q, z = _n.z * c + _b.z * q; N.setXYZ(k, x, y, z); P.setXYZ(k, p[s].x + x * o.raio, p[s].y + y * o.raio, p[s].z + z * o.raio); }
  }
  P.needsUpdate = N.needsUpdate = true; o.pts = p;
  if (o.corpo) { const a = p[SEG * .4 | 0], b = p[SEG * .6 | 0]; o.corpo.position.lerpVectors(a, b, .5); o.corpo.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize()); }
}
let tAgora = 0;
function atualizarFios(t, c) {
  R.fios.forEach((f, i) => {
    const o = fios[i], l = fiosT[i]; let s = null, ini = 0;
    if (l.length && t >= l[0].t0) { s = ultimo(l, t, x => x.t0); ini = l[0].s; }
    const j0 = ini === -1 ? f.b : f.a, ea = ents[R.juntas[f.a].e], eb = ents[R.juntas[f.b].e], curto = f.local || f.meio;
    const u = !s ? 0 : curto ? 1 : s.s === 2 ? suave(rampa(t, s.t0, s.t1)) : 0;
    const v = !!s && (u > 0 ? ea.g.visible && eb.g.visible : ents[R.juntas[j0].e].g.visible);
    o.m.visible = v; if (o.corpo) o.corpo.visible = v; if (!v) return;
    if (!f.meio) o.m.material.emissiveIntensity = c.fio === i ? .28 : 0;
    const cresce = l[0].t0 === s.t0 ? prende((t - s.t0) / (s.t1 - s.t0 || 1)) : 1; o.m.scale.setScalar(1);
    const e = x => x.g.matrix.elements, k = [u.toFixed(3), cresce.toFixed(2), ...[ea, eb].flatMap(x => [0, 1, 5, 9, 12, 13, 14].map(q => e(x)[q].toFixed(2))), seg(R.juntas[f.a].e, t).p, seg(R.juntas[f.b].e, t).p].join();
    if (k === o.chave) return; o.chave = k;
    let pts;
    if (u === 1) pts = curvaPresa(f, i);
    else {
      let solta = curvaSolta(j0, i); solta = amostrar(solta, 24);
      if (u === 0) pts = solta; else { let presa = curvaPresa(f, i); if (j0 === f.b) presa = presa.reverse(); pts = solta.map((p, q) => p.lerp(presa[q], u).add(V(0, 0, Math.sin(Math.PI * u) * q * .5))); }
    }
    if (cresce < 1) { const alto = (1 - suave(cresce)) * 26, n = direcao(j0); pts.forEach(p => p.addScaledVector(n, alto)); }
    desenharFio(o, pts);
  });
}

// ---------------------------------------------------------------------------------------------- soldas e ferramentas
const gota = new THREE.LatheGeometry([[0, 1.15], [.22, 1.1], [.4, .75], [.62, .3], [.95, .06], [1, 0]].map(p => new THREE.Vector2(...p)).reverse(), 20), estanho = new THREE.MeshStandardMaterial({ color: '#d5d6d6', metalness: .85, roughness: .22 });
const pingos = R.juntas.map((j, i) => {
  const s = juntasT[i]; if (!s) return null;
  const m = malha(gota, estanho.clone(), false), n = V(...j.n).normalize(); m.quaternion.setFromUnitVectors(V(0, 1, 0), n); m.position.set(...j.p); m.scale.setScalar(0); ents[j.e].g.add(m);
  let tuboT = null; if (s.modo === 1) { tuboT = malha(new THREE.CylinderGeometry(.98, .98, 7, 18), material('#1b1b1c')); ents[j.e].g.add(tuboT); }
  return { m, s, tuboT };
});
function cil(r0, r1, h, cor, z, metal) { const m = malha(new THREE.CylinderGeometry(r1, r0, h, 28), material(cor, metal ? 'metal' : '')); m.rotation.x = Math.PI / 2; m.position.z = z + h / 2; return m; }
function ferramenta(...ms) { const g = new THREE.Group(); g.add(...ms); g.visible = false; cena.add(g); return g; }
const ferro = ferramenta(cil(.12, 1.1, 5, '#c9a27a', 0, 1), cil(1.1, 1.1, 5, '#c9c9c9', 5, 1), cil(2, 2.4, 22, '#b9b9bd', 10, 1), cil(4.6, 4.6, 2.5, '#1b1b1c', 32), cil(4.2, 5, 60, '#853728', 34.5));
const arame = ferramenta(cil(.32, .32, 60, '#dfe0e0', 0, 1)), chaveF = ferramenta(cil(.5, 1.15, 2, '#8d8d90', 0, 1), cil(1.15, 1.15, 34, '#b5b5b8', 2, 1), cil(3.2, 4.6, 5, '#0c0b0b', 36), cil(4.6, 4.2, 42, '#853728', 41));
const broca = ferramenta(cil(.1, .5, 1, '#8d8d90', 0, 1), cil(.5, .5, 24, '#a5a5a8', 1, 1), cil(5, 6, 14, '#2a2a2b', 24, 1)), serra = ferramenta(malha(new THREE.BoxGeometry(18, .5, 16).translate(0, 0, 6), material('#c9c9cc', 'metal')), malha(new THREE.BoxGeometry(22, 2.4, 5).translate(0, 0, 16), material('#853728')));
const pontaV = ferramenta(cil(.1, .7, 9, '#d8d8d8', 0, 1), cil(1.6, 2.2, 42, '#c4301f', 9)), pontaP = ferramenta(cil(.1, .7, 9, '#d8d8d8', 0, 1), cil(1.6, 2.2, 42, '#1b1b1c', 9));
const fumaca = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 2, 32, 32, 30); g.addColorStop(0, 'rgba(120,110,100,.55)'); g.addColorStop(1, 'rgba(120,110,100,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); return [0, 1, 2, 3].map(() => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false })); s.visible = false; cena.add(s); return s; }); })();
const aponta = (g, p, d) => { g.position.copy(p); g.quaternion.setFromUnitVectors(V(0, 0, 1), d.normalize()); g.visible = true; };
const direitaCam = () => V(-Math.sin(cam.az * G), Math.cos(cam.az * G), 0);
const _m = new THREE.Matrix4(), Y = V(0, 1, 0);
function atualizarEfeitos(t, c) {
  for (const g of [ferro, arame, chaveF, broca, serra, pontaV, pontaP, ...fumaca]) g.visible = false;
  R.juntas.forEach((j, i) => {
    const o = pingos[i]; if (!o) return; const { s, m, tuboT } = o, u = suave(rampa(t, s.t0 + (s.t1 - s.t0) * .3, s.t0 + (s.t1 - s.t0) * .85)), lado = s.modo === 2 ? .6 : 1.02;
    m.visible = u > 0; m.scale.set(lado * u || 1e-4, (s.modo === 1 ? 1.5 : 1.15) * u * (s.modo === 2 ? .5 : 1) || 1e-4, lado * u || 1e-4);
    const quente = u > 0 ? 1 - rampa(t, s.t1, s.t1 + .5) : 0; m.material.roughness = .32 - quente * .26; m.material.emissive.set('#ff7a2a'); m.material.emissiveIntensity = quente * .22;
    if (tuboT) { const d = rampa(t, s.t1 + .1, s.t1 + .55), z = 6.5 * (1 - suave(d)); tuboT.visible = t > s.t0 - .4; const n = V(...j.n); tuboT.position.set(...j.p).addScaledVector(n, -.6 + z); tuboT.quaternion.setFromUnitVectors(Y, n); tuboT.scale.set(1.16 - .16 * d, 1, 1.16 - .16 * d); }
  });
  elos.forEach((ts, i) => { const [a, b] = elosT[i], u = rampa(t, a, b); ts.forEach((m, k) => { const w = prende(u * ts.length - k), n = m.geometry.index.count; m.visible = w > 0; m.geometry.setDrawRange(0, Math.floor(n * w / 42) * 42); }); });
  for (const e of c.efeitos) {
    if (e.k === 's') {
      const j = R.juntas[e.j], p = noMundo(e.j), n = direcao(e.j), d = direitaCam(), q = (e.t1 - e.t0), chega = suave(rampa(t, e.t0 - .45, e.t0)) * (1 - suave(rampa(t, e.t1, e.t1 + .4)));
      if (chega <= 0) continue; const topo = p.clone().addScaledVector(n, .5), a = n.clone().addScaledVector(d, .85).addScaledVector(V(Math.cos(cam.az * G), Math.sin(cam.az * G), 0), -.25);
      aponta(ferro, topo.clone().addScaledVector(d, .55).addScaledVector(a.clone().normalize(), (1 - chega) * 34), a);
      const f = suave(rampa(t, e.t0 + q * .15, e.t0 + q * .35)) * (1 - suave(rampa(t, e.t0 + q * .8, e.t1)));
      const b = n.clone().addScaledVector(d, -1.1); aponta(arame, topo.clone().addScaledVector(d, -.5).addScaledVector(b.clone().normalize(), (1 - f) * 22), b); arame.visible = f > .02;
      fumaca.forEach((s, k) => { const u = (rampa(t, e.t0 + q * .3, e.t1 + .5) * 1.6 + k / 4) % 1, w = rampa(t, e.t0 + q * .3, e.t0 + q * .5) * chega; s.visible = w > 0; s.position.copy(topo).add(V(Math.sin(u * 5 + k) * 1.4, 0, 2 + u * 14)); s.scale.setScalar(2.5 + u * 6); s.material.opacity = w * (1 - u) * .7; });
    } else if (e.k === 't') {
      const f = R.fix.find(x => 'par_' + x.n === e.e), o = ents[e.e], m = o.g.matrix, k = suave(rampa(t, e.t0 - .2, e.t0 + .05)) * (1 - suave(rampa(t, e.t1 - .05, e.t1 + .12))); if (k <= 0) continue;
      const p = V(o.c[0], o.c[1], f.s < 0 ? o.bb[5] - .4 : o.bb[2] + .4).applyMatrix4(m), n = V(0, 0, -f.s).transformDirection(m); aponta(chaveF, p.addScaledVector(n, (1 - k) * 40), n);
    } else if (e.k === 'b') {
      const [x, y, dd] = R.furos[e.i], m = quadros.blocoF.m, u = rampa(t, e.t0, e.t1); if (u <= 0 || u >= 1) continue;
      const n = V(0, 0, 1).transformDirection(m), z = Math.abs(u - .5) * 2, p = V(x, y, Z0 - 1 + 16 * suave(z)).applyMatrix4(m); aponta(broca, p, n); broca.children[0].scale.set(dd, 1, dd); broca.children[1].scale.set(dd, 1, dd); broca.rotateZ(t * 40);
    }
  }
  const k = numero('corte', t); corte.geometry.setDrawRange(0, Math.floor(corte.geometry.index.count * k / 42) * 42);
  if (k > 0 && k < 1) { const n = R.contorno.length, x = k * n, i = Math.floor(x), a = R.contorno[i], b = R.contorno[(i + 1) % n], u = x - i; serra.visible = true; serra.position.set(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, Z1 - 1 + Math.sin(t * 22) * 1.5).applyMatrix4(quadros.blocoF.m); serra.rotation.set(0, 0, Math.atan2(b[1] - a[1], b[0] - a[0])); }
  if (c.medida) {
    const [, a, b] = c.medida, w = suave(rampa(t, c.t + c.d * .3, c.t + c.d * .5)); [[pontaV, a, 1], [pontaP, b, -1]].forEach(([g, j, s]) => { const n = direcao(j), d = n.clone().addScaledVector(direitaCam(), .6 * s).add(V(-Math.cos(cam.az * G) * .55, -Math.sin(cam.az * G) * .55, .5)); aponta(g, noMundo(j).addScaledVector(d.clone().normalize(), .6 + (1 - w) * 30), d); });
  }
}
for (const e of efeitos) (e.c.efeitos ??= []).push(e); for (const c of cenas) c.efeitos ??= [];

// ---------------------------------------------------------------------------------------------- texto e painel
const caixaRot = $('#rotulos'), rot = [0, 1, 2].map(() => { const b = document.createElement('b'); caixaRot.append(b); return b; });
const PASSOS = R.partes.flatMap(p => p.passos), INICIO = Object.fromEntries(PASSOS.map(p => [p, cenas.find(c => c.passo === p)]));
const soldas = cenas.filter(c => c.ops.some(o => o[0] === 's')); soldas.forEach((c, i) => { c.solda = i + 1; });
let atual = null, idiomaVisto = '';
const lupas = [...document.querySelectorAll('.lupa')], arteAtual = ['', ''];
function escrever(c) {
  atual = c; idiomaVisto = raiz.lang; const n = PASSOS.indexOf(c.passo);
  $('#num').textContent = n + 1; $('#titulo').textContent = L(R.passos[c.passo]); $('#texto').textContent = L(c.tx); $('#texto').classList.toggle('aviso', !!c.aviso); $('#painel').classList.toggle('abre', !!c.titulo);
  $('#ler').href = 'manual.html#' + c.passo;
  const doPasso = cenas.filter(x => x.passo === c.passo); $('#conta').textContent = `${en() ? 'scene' : 'cena'} ${doPasso.indexOf(c) + 1}/${doPasso.length}` + (c.solda ? ` · ${en() ? 'solder joint' : 'solda'} ${c.solda}/${soldas.length}` : '');
  const f = c.fio === undefined ? null : R.fios[c.fio]; $('#ficha').hidden = !f;
  if (f) { $('#ficha i').style.background = f.cor; [[f.pa, f.oa, f.na, f.uv[0]], [f.pb, f.ob, f.nb, f.uv[1]]].forEach(([p, o, nome, [x, y]], k) => {
    const el = lupas[k], svg = el.querySelector('svg'), g = svg.querySelector('g'); if (arteAtual[k] !== p) { g.innerHTML = ARTE[p]; arteAtual[k] = p; }
    svg.setAttribute('viewBox', `${x - 104} ${y - 78} 208 156`); const ci = svg.querySelector('.alvo'); ci.setAttribute('cx', x); ci.setAttribute('cy', y);
    el.classList.toggle('agora', c.ponta === (k ? 'b' : 'a')); el.querySelector('strong').textContent = L(nome); el.querySelector('span').textContent = L(o); }); }
  $('#medidor').hidden = !c.medida; if (c.medida) $('#medidor output').textContent = L(c.medida[3]);
}
function rotular(c, t) {
  const { w, h } = medir;
  rot.forEach((b, i) => {
    const r = c.rotulos[i]; const v = r && t > c.t + c.d * (r.e ? .55 : .2); b.hidden = !v; if (!v) return;
    const p = r.e ? V(ents[r.e].c[0], ents[r.e].c[1], ents[r.e].c[2]).applyMatrix4(ents[r.e].g.matrix) : noMundo(r.j); p.project(camera);
    b.textContent = L(r.n); const lado = c.medida && i ? 1 : -1; b.classList.toggle('dir', lado > 0);
    b.style.transform = `translate(${((p.x + 1) / 2 * w).toFixed(1)}px,${((1 - p.y) / 2 * h).toFixed(1)}px) translate(${lado > 0 ? '26px' : 'calc(-100% - 26px)'},${c.medida ? '-10px' : '18px'})`;
  });
}

// ---------------------------------------------------------------------------------------------- quadro
const cenaEm = t => ultimo(cenas, t, c => c.t);
function medir() {
  const { width: w, height: h } = tela.getBoundingClientRect(); medir.w = w; medir.h = h;
  renderer.setPixelRatio(Math.min(devicePixelRatio, innerWidth < 800 ? 1.75 : 2)); renderer.setSize(w, h, false); camera.aspect = w / h;
  document.body.style.height = TOTAL * PX + innerHeight + 'px'; sujo = true;
}
function enquadrarCamera() {
  const a = cam.az * G, el = cam.el * G, tan = Math.tan(camera.fov * G / 2), dist = cam.r / tan * Math.max(1, medir.h / medir.w * .95);
  camera.position.set(Math.cos(el) * Math.cos(a), Math.cos(el) * Math.sin(a), Math.sin(el)).multiplyScalar(dist).add(cam.p); camera.lookAt(cam.p); camera.near = Math.max(1, dist * .08); camera.far = dist * 8 + 900; camera.updateProjectionMatrix();
  const s = Math.max(28, cam.r * 1.9); sol.target.position.copy(cam.p); sol.position.copy(cam.p).add(V(-.45, -.35, 1).normalize().multiplyScalar(260)); Object.assign(sol.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 20, far: 520 }); sol.shadow.camera.updateProjectionMatrix(); sol.shadow.radius = 4;
}
function desenhar(t) {
  tAgora = t = Math.max(0, Math.min(TOTAL - .001, t)); let c = cenaEm(t); if (reduz.matches) tAgora = t = c.t + c.d * (c.ops.some(o => o[0] === 't' || o[0] === 's') ? .6 : .97);
  if (c !== atual || idiomaVisto !== raiz.lang) escrever(c);
  quadrosEm(t, quadros);
  for (const n in ents) { const o = ents[n], v = !!visivel(n, t); o.g.visible = v; matriz(n, t, quadros, o.g.matrix); o.g.matrixWorldNeedsUpdate = true; }
  visor.visible = numero('ligado', t) > .5;
  filmar(c, t); atualizarFios(t, c); atualizarEfeitos(t, c); atualizarVultos(c, cam.u);
  enquadrarCamera();
  renderer.render(cena, camera); rotular(c, t);
  let veu = 0; const prox = cenas[c.i + 1]; if (c.corte && c.i) veu = 1 - rampa(t, c.t, c.t + .45); if (prox?.corte) veu = Math.max(veu, rampa(t, prox.t - .35, prox.t)); $('#veu').style.opacity = reduz.matches ? 0 : veu;
  $('#feito').style.transform = `scaleX(${t / TOTAL})`; const m = v => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}`; $('#tempo').textContent = `${m(t)} / ${m(TOTAL)}`; $('#linha').setAttribute('aria-valuenow', Math.round(t)); $('#linha').setAttribute('aria-valuetext', m(t));
}

// ---------------------------------------------------------------------------------------------- visão geral
// O aparelho pronto, separado peça por peça: etapas e peças apontam umas para as outras e levam à cena certa.
const PECAS = R.geral.grupos.flatMap(g => g.pecas), DONA = {}; for (const p of PECAS) for (const e of p.e) DONA[e] = p;
const g3 = { az: -62, el: 24, zoom: 1, sep: 1, alvoSep: 1, p: V(71, 56, 60), alvoP: V(71, 56, 60), r: 130, alvoR: 130 };
let geral = false, aba = 'etapas', sel = null, sobre = null; // sel: {peca} ou {etapa}
const pecasDa = id => PECAS.filter(p => p.etapas.some(x => x[0] === id));
const naEtapa = (p, id) => p.etapas.find(x => x[0] === id)[2], quantas = (p, id) => naEtapa(p, id).filter(e => !/_porca$|^porca_encoder$|^ky023_capa$/.test(e)).length || 1;
const acesas = s => !s ? null : s.peca ? new Set(s.peca.e) : new Set(s.etapa === 'pecas' || s.etapa === 'imprimir' ? [] : pecasDa(s.etapa).flatMap(p => naEtapa(p, s.etapa)));
const el = (tag, props = {}, ...filhos) => { const x = Object.assign(document.createElement(tag), props); x.append(...filhos); return x; };
const irCena = k => { history.pushState(null, '', '#' + cenas[k].passo); fecharGeral(); ir(cenas[k].t + (cenas[k].titulo ? .5 : .02)); };
function listar() {
  if (!geral) return; const a = en(), raizG = $('#geral'), t = (pt, i) => a ? i : pt, filhos = [];
  const linha = (n, nome, dir, clique, cls = '') => el('button', { type: 'button', className: 'item ' + cls, onclick: clique }, n, el('span', { textContent: nome }), el('small', { textContent: dir }));
  const num = n => el('b', { textContent: n }), linhaEtapa = (id, clique, dir = '') => linha(num(PASSOS.indexOf(id) + 1), L(R.passos[id]), dir, clique), linhaPeca = (p, q) => { const x = linha(num((q ?? p.qtd) + '×'), L(p.nome), '', () => escolher({ peca: p })); x.onpointerenter = e => { if (e.pointerType === 'mouse') { sobre = p; sujo = true; } }; x.onpointerleave = () => { sobre = null; sujo = true; }; return x; };
  const dica = x => el('p', { textContent: x }), h2 = x => el('h2', { textContent: x });
  if (!sel) {
    const meio = alvo > 1 && alvo < TOTAL - 1, m = `${Math.floor(alvo / 60)}:${String(Math.floor(alvo % 60)).padStart(2, '0')}`;
    filhos.push(el('h1', { textContent: t('Visão geral', 'Overview') }), dica(t('Escolha uma etapa ou toque numa peça. Arraste para girar.', 'Pick a step or tap a part. Drag to rotate.')),
      el('button', { type: 'button', className: 'acao', textContent: meio ? t('Continuar de ', 'Resume at ') + m : t('Começar a montagem', 'Start the build'), onclick: () => { const c = cenaEm(alvo); history.pushState(null, '', '#' + c.passo); fecharGeral(); ir(alvo); } }));
    const abas = el('div', { className: 'abas' }); for (const [k, n] of [['etapas', t('Etapas', 'Steps')], ['pecas', t('Peças', 'Parts')]]) { const b = el('button', { type: 'button', textContent: n, onclick: () => { aba = k; listar(); } }); b.setAttribute('aria-pressed', aba === k); abas.append(b); }
    filhos.push(abas);
    if (aba === 'etapas') for (const p of R.partes) filhos.push(h2(L(p.nome)), ...p.passos.map(id => linhaEtapa(id, () => escolher({ etapa: id }))));
    else for (const g of R.geral.grupos) filhos.push(h2(L(g.nome)), ...g.pecas.map(p => linhaPeca(p)));
  } else {
    filhos.push(el('button', { type: 'button', id: 'voltar', textContent: t('← Visão geral', '← Overview'), onclick: () => escolher(null) }));
    if (sel.etapa) {
      const id = sel.etapa, cs = cenas.filter(c => c.passo === id), s = cs.reduce((x, c) => x + c.d, 0), ps = pecasDa(id);
      filhos.push(el('h1', { textContent: `${PASSOS.indexOf(id) + 1}. ${L(R.passos[id])}` }), el('p', { className: 'conta', textContent: `${cs.length} ${t('cenas', 'scenes')} · ${s < 60 ? Math.round(s) + ' s' : Math.round(s / 60) + ' min'}` }),
        el('button', { type: 'button', className: 'acao', textContent: t('Ver a animação', 'Watch the animation'), onclick: () => irCena(cs[0].i) }), el('a', { href: 'manual.html#' + id, textContent: t('Ler no manual', 'Read in the manual') }));
      if (ps.length) filhos.push(h2(t('Peças desta etapa', 'Parts in this step')), ...ps.map(p => linhaPeca(p, quantas(p, id))));
    } else {
      const p = sel.peca, ligs = p.fios.map(i => [i, cenas.find(c => c.fio === i && p.e.includes(R.juntas[R.fios[i][c.ponta]].e)) ?? cenas.find(c => c.fio === i)]).filter(x => x[1]);
      filhos.push(el('h1', { textContent: L(p.nome) }), el('p', { className: 'conta', textContent: p.qtd + (p.qtd > 1 ? t(' unidades', ' units') : t(' unidade', ' unit')) }), h2(t('Aparece nas etapas', 'Appears in steps')), ...p.etapas.map(([id, k]) => linhaEtapa(id, () => irCena(k), '▸')));
      if (ligs.length) filhos.push(h2(`${t('Ligações', 'Connections')} (${ligs.length})`), ...ligs.map(([i, c]) => { const f = R.fios[i], cor = el('i'); cor.style.background = f.cor; const ponta = (o, n) => `${L(o)} (${L(n)})`; return linha(cor, `${f.meio ? f.meio + ': ' : ''}${ponta(f.oa, f.na)} → ${ponta(f.ob, f.nb)}`, '▸', () => irCena(c.i), 'fio'); }));
    }
  }
  raizG.replaceChildren(...filhos);
}
function escolher(s, grava = true) {
  if (sel === null && s) listar.rolagem = $('#geral').scrollTop; sel = s; sobre = null; listar(); $('#geral').scrollTop = s ? 0 : listar.rolagem ?? 0;
  if (grava) history.replaceState(null, '', s?.peca ? '#peca-' + s.peca.id : s ? '#etapa-' + s.etapa : '#visao-geral'); mirar(); sujo = true;
}
const deslocar = (e, k) => (R.geral.sobe[e] ?? 0) * k;
function mirar() { // a câmera chega perto do que foi escolhido, sem perder o conjunto de vista
  const a = acesas(sel), b = new THREE.Box3(), todos = !a?.size; for (const e of todos ? Object.keys(DONA) : a) { const d = deslocar(e, g3.alvoSep), q = ents[e].bb; b.union(new THREE.Box3(V(q[0], q[1], q[2] + d), V(q[3], q[4], q[5] + d))); }
  const t = b.getSize(V(0, 0, 0)).length() / 2; b.getCenter(g3.alvoP); g3.alvoR = todos ? t * 1.06 : Math.max(46, t * 1.25); g3.zoom = 1;
}
function moverGeral(dt) {
  const k = reduz.matches ? 1 : 1 - Math.exp(-dt / .16), perto = Math.abs(g3.alvoSep - g3.sep) < .001 && g3.p.distanceTo(g3.alvoP) < .05 && Math.abs(g3.alvoR - g3.r) < .05; if (perto) return;
  g3.sep += (g3.alvoSep - g3.sep) * k; g3.p.lerp(g3.alvoP, k); g3.r += (g3.alvoR - g3.r) * k; sujo = true;
}
function soltarVultos() { for (const l of vultos.values()) for (const [x, m] of l) x.material = m; vultos.clear(); }
function desenharGeral() {
  const c = cenas[cenas.length - 1], t = TOTAL - .001; tAgora = t; quadrosEm(t, quadros); soltarVultos();
  cam.az = g3.az; cam.el = g3.el; cam.p.copy(g3.p); cam.r = g3.r * g3.zoom; cam.u = 1; atualizarEfeitos(t, c);
  const a = acesas(sobre ? { peca: sobre } : sel);
  for (const n in ents) { const o = ents[n], v = !!DONA[n]; o.g.visible = v; if (!v) continue; o.g.matrix.makeTranslation(0, 0, deslocar(n, g3.sep)); o.g.matrixWorldNeedsUpdate = true;
    if (a?.size && !a.has(n)) { const l = []; o.g.traverse(x => { if (x.isMesh) l.push([x, x.material]); }); vultos.set(n, l); for (const [x, m] of l) { x.vulto ??= Object.assign(m.clone(), { transparent: true, depthWrite: false }); x.vulto.opacity = m.opacity * .1; x.material = x.vulto; } } }
  for (const o of fios) { o.m.visible = false; if (o.corpo) o.corpo.visible = false; }
  visor.visible = true; chao.visible = false; enquadrarCamera(); renderer.render(cena, camera); chao.visible = true; $('#veu').style.opacity = 0;
  const p = sobre ?? sel?.peca; rot.forEach((b, i) => { b.hidden = i > 0 || !p; }); if (p) {
    const e = p.e[0], q = ents[e].bb, dz = deslocar(e, g3.sep), b = rot[0]; let x0 = 1e9, x1 = -1e9, y = 0; b.textContent = L(p.nome); // ao lado da peça, sem tapar
    for (let i = 0; i < 8; i++) { const v = V(q[i & 1 ? 3 : 0], q[i & 2 ? 4 : 1], q[i & 4 ? 5 : 2] + dz).project(camera), x = (v.x + 1) / 2 * medir.w; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y += (1 - v.y) / 16 * medir.h; }
    const esq = x0 < b.offsetWidth + 34, x = esq ? Math.min(x1, medir.w - b.offsetWidth - 30) : x0; b.classList.toggle('dir', esq);
    b.style.transform = `translate(${x.toFixed(1)}px,${Math.max(60, Math.min(medir.h - 80, y)).toFixed(1)}px) translate(${esq ? '26px' : 'calc(-100% - 26px)'},-50%)`; }
}
function abrirGeral(s) { tocar(false); geral = true; raiz.classList.add('geral'); $('#passos').setAttribute('aria-pressed', true); medir(); sel = null; escolher(s, false); g3.p.copy(g3.alvoP); g3.r = g3.alvoR; g3.sep = reduz.matches ? g3.alvoSep : 0; }
function fecharGeral() { if (!geral) return; geral = false; soltarVultos(); fios.forEach(o => { o.chave = ''; }); raiz.classList.remove('geral'); $('#passos').setAttribute('aria-pressed', false); atual = null; medir(); }
function abrirHash() {
  const h = location.hash.slice(1), p = PECAS.find(x => '#peca-' + x.id === '#' + h), e = h.startsWith('etapa-') && INICIO[h.slice(6)] ? h.slice(6) : null;
  if (INICIO[h]) { fecharGeral(); ir(INICIO[h].t + .5); } else if (h === 'visao-geral' || p || e) abrirGeral(p ? { peca: p } : e ? { etapa: e } : null); else return false; return true;
}
$('#passos').onclick = () => { if (geral) return escolher(null); history.pushState(null, '', '#visao-geral'); abrirGeral(null); };
$('#separar input').oninput = e => { g3.alvoSep = e.target.value / 100; mirar(); sujo = true; };
{
  const raioP = new THREE.Raycaster(), dedos = new Map(); let andou = 0, pinca = 0;
  const pegar = e => { const r = tela.getBoundingClientRect(); raioP.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera);
    const l = raioP.intersectObjects(Object.keys(DONA).map(n => ents[n].g), true).filter(x => x.object.visible).map(x => { let o = x.object; while (o && !o.dona) o = o.parent; return o.dona; }), a = acesas(sel); return (a?.size && l.find(p => p.e.some(n => a.has(n)))) || l[0] || null; };
  for (const n in DONA) ents[n].g.dona = DONA[n];
  tela.addEventListener('pointerdown', e => { if (!geral) return; tela.setPointerCapture(e.pointerId); dedos.set(e.pointerId, [e.clientX, e.clientY]); if (dedos.size === 1) andou = 0; pinca = 0; });
  tela.addEventListener('pointermove', e => {
    if (!geral) return; const d = dedos.get(e.pointerId);
    if (!d) { if (e.pointerType === 'mouse') { const p = pegar(e); tela.classList.toggle('peca', !!p); if (p !== sobre && !sel) { sobre = p; sujo = true; } } return; }
    const dx = e.clientX - d[0], dy = e.clientY - d[1]; andou += Math.abs(dx) + Math.abs(dy); d[0] = e.clientX; d[1] = e.clientY;
    if (dedos.size === 2) { const [a, b] = [...dedos.values()], q = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinca) g3.zoom = Math.max(.25, Math.min(2, g3.zoom * pinca / q)); pinca = q; }
    else if (andou > 6) { tela.classList.add('gira'); g3.az -= dx * .4; g3.el = Math.max(-80, Math.min(88, g3.el + dy * .35)); } sujo = true;
  });
  const solta = e => { if (!dedos.delete(e.pointerId)) return; tela.classList.remove('gira'); if (e.type === 'pointerup' && andou <= 6 && !dedos.size) { const p = pegar(e); escolher(p ? { peca: p } : null); } };
  tela.addEventListener('pointerup', solta); tela.addEventListener('pointercancel', solta); tela.addEventListener('pointerleave', () => { if (geral && sobre && !dedos.size) { sobre = null; sujo = true; } });
  tela.addEventListener('wheel', e => { if (!geral) return; e.preventDefault(); g3.zoom = Math.max(.25, Math.min(2, g3.zoom * Math.exp(e.deltaY * .0012))); sujo = true; }, { passive: false });
}

let alvo = 0, mostrado = 0, tocando = false, vel = 1, ultimoT = 0, meu = -1;
const rolar = t => { meu = Math.round(t * PX); scrollTo({ top: meu, behavior: 'instant' }); };
function ir(t, ja = true) { alvo = Math.max(0, Math.min(TOTAL - .01, t)); if (ja) mostrado = alvo; rolar(alvo); sujo = true; }
function tocar(v) { tocando = v && !reduz.matches; if (tocando && alvo > TOTAL - .1) ir(0); const b = $('#tocar'); b.setAttribute('aria-pressed', tocando); b.classList.toggle('on', tocando); }
function laco(agora) {
  const dt = Math.min(.1, (agora - ultimoT) / 1000); ultimoT = agora;
  if (tocando) { alvo = Math.min(TOTAL - .01, alvo + dt * vel); mostrado = alvo; rolar(alvo); if (alvo >= TOTAL - .02) tocar(false); sujo = true; }
  else if (Math.abs(alvo - mostrado) > .002) { mostrado = Math.abs(alvo - mostrado) > 12 ? alvo : alvo + (mostrado - alvo) * Math.exp(-dt / .09); sujo = true; }
  if (geral) moverGeral(dt); if (sujo) { sujo = false; geral ? desenharGeral() : desenhar(mostrado); } requestAnimationFrame(laco);
}
addEventListener('scroll', () => { if (geral || Math.abs(scrollY - meu) <= 1.5) return; if (tocando) tocar(false); meu = -1; alvo = Math.min(TOTAL - .01, scrollY / PX); sujo = true; }, { passive: true });
const cenaVizinha = d => { const c = cenaEm(alvo); return cenas[Math.max(0, Math.min(cenas.length - 1, d < 0 && alvo - c.t > .9 ? c.i : c.i + d))]; };
const pular = d => { const c = cenaVizinha(d); ir(c.t + (reduz.matches ? .01 : 0)); };
$('#tocar').onclick = () => tocar(!tocando); $('#antes').onclick = () => pular(-1); $('#depois').onclick = () => pular(1);
$('#vel').onclick = () => { const l = [1, 2, 4, .5]; vel = l[(l.indexOf(vel) + 1) % l.length]; $('#vel').textContent = String(vel).replace('.', en() ? '.' : ',') + '×'; };
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return; if (geral) { if (e.key === 'Escape') escolher(null); return; } const naLinha = e.target.id === 'linha', botao = e.target.closest?.('button,a');
  if (e.key === ' ' && !botao) { e.preventDefault(); tocar(!tocando); } else if (e.key === 'ArrowRight') { e.preventDefault(); pular(1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); pular(-1); }
  else if (naLinha && e.key === 'Home') { e.preventDefault(); ir(0); }
});
const linha = $('#linha'); linha.setAttribute('aria-valuemax', Math.round(TOTAL));
const naLinha = e => { const r = linha.getBoundingClientRect(); ir(prende((e.clientX - r.left) / r.width) * TOTAL); };
linha.addEventListener('pointerdown', e => { linha.setPointerCapture(e.pointerId); tocar(false); naLinha(e); }); linha.addEventListener('pointermove', e => { if (linha.hasPointerCapture(e.pointerId)) naLinha(e); });
for (const p of PASSOS) { const m = document.createElement('i'); m.style.left = INICIO[p].t / TOTAL * 100 + '%'; $('#marcas').append(m); }
function idioma(l) { raiz.lang = l; for (const b of document.querySelectorAll('[data-l]')) b.setAttribute('aria-pressed', b.dataset.l === l); listar(); sujo = true; }
for (const b of document.querySelectorAll('[data-l]')) b.onclick = () => { try { localStorage.setItem('openchord.idioma', b.dataset.l); } catch (_) {} idioma(b.dataset.l); };
addEventListener('resize', () => { const t = alvo; medir(); if (!geral) rolar(t); }); reduz.addEventListener('change', () => { tocar(false); sujo = true; });
addEventListener('hashchange', () => abrirHash());
addEventListener('pagehide', () => { if (alvo > 0) try { localStorage.setItem('openchord.passo', String(alvo)); } catch (_) {} });
history.scrollRestoration = 'manual'; idioma(raiz.lang); medir();
try { alvo = mostrado = prende((Number(localStorage.getItem('openchord.passo')) || 0) / TOTAL) * (TOTAL - .01); } catch (_) {}
if (!abrirHash()) abrirGeral(null); document.body.classList.add('pronto'); requestAnimationFrame(laco);
window.PASSO = { ir, g3, PECAS, escolher, cenas, TOTAL, ents, camera, renderer, desenhar, info: () => ({ t: mostrado, cena: atual?.i }) };
})();
