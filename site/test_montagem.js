// A geometria exportada é a referência: uma peça nova exige um capítulo explícito.
const fs = require('node:fs');
const path = require('node:path');
const { PASSOS, explodir, linhaDoTempo } = require('./montagem.js');
const html = fs.readFileSync(path.join(__dirname, '../build/sim/visualizador.html'), 'utf8');
const cfg = JSON.parse(html.match(/<script type="application\/json" id="dados">(.*?)<\/script>/s)[1]).configs[0];
let n = 0, falhas = 0;
const check = (ok, msg) => { n++; if (!ok) { falhas++; console.log('  FALHOU ' + msg); } };
const nomes = PASSOS.flatMap((p) => p.pecas);
for (const o of cfg.objetos) {
  check(nomes.filter((nome) => nome === o.nome).length === 1, `${o.nome}: exatamente um capítulo`);
  const indice = PASSOS.findIndex((p) => p.pecas.includes(o.nome));
  const vetor = explodir(o, indice);
  check(vetor.length === 3 && vetor.every(Number.isFinite), `${o.nome}: vetor finito`);
  if (o.nome === 'casco') check(vetor.every((v) => v === 0), 'casco parado');
  else check(vetor[2] === 16 + 18 * indice, `${o.nome}: altura por capítulo`);
}
for (const nome of nomes) check(cfg.objetos.some((o) => o.nome === nome), `${nome}: existe no CAD`);
for (const p of [-1, 0, 1, 2]) check(linhaDoTempo(p, nomes.length).every((t) => t === (p <= 0 ? 0 : 1)), `extremo ${p}`);
for (const sobreposicao of [1, 3, 5]) {
  let anterior = linhaDoTempo(0, nomes.length, sobreposicao);
  const entradas = Array(nomes.length).fill(null);
  for (let k = 1; k <= 1000; k++) {
    const tempos = linhaDoTempo(k / 1000, nomes.length, sobreposicao);
    check(tempos.every((t, i) => Number.isFinite(t) && t >= anterior[i] && t >= 0 && t <= 1), 'progresso monotônico e limitado');
    check(tempos.every((t, i) => i === 0 || tempos[i - 1] >= t), 'ordem dos PASSOS');
    tempos.forEach((t, i) => { if (t > 0 && entradas[i] === null) entradas[i] = k; });
    check(tempos.filter((t) => t > 0 && t < 1).length <= sobreposicao, 'janela de peças simultâneas');
    anterior = tempos;
  }
  check(entradas.every((v, i) => v !== null && (i === 0 || v > entradas[i - 1])), 'ordem estrita de entrada');
}
check(Math.abs(linhaDoTempo(.25, 1)[0] - .0625) < 1e-9, 'easing cúbico');
const { controle, explosao } = require('./montagem.js');
for (let i = 1; i <= 7; i++) check(JSON.stringify(controle(`tecla_${i}`)) === JSON.stringify({ t: 'key', i: i - 1 }), 'tecla na ordem física');
for (let i = 1; i <= 3; i++) check(JSON.stringify(controle(`funcao_${i}`)) === JSON.stringify({ t: 'fn', i: i - 1 }), 'função na ordem física');
for (const nome of ['knob_encoder', 'ky040']) check(controle(nome).t === 'enc', 'encoder');
check(controle('ky023').t === 'joy', 'joystick');
for (const nome of ['casco', 'oled', 'tecla_0', 'tecla_8', 'funcao_4', 'tecla_1_extra']) check(controle(nome) === null, 'objeto sem controle');
for (const t of [0, .25, .5, 1]) for (const e of [0, .3, 1]) {
  const v = explosao(t, e);
  check(v >= e && v >= 1 - t && (v === e || v === 1 - t), 'máximo do scroll e do usuário');
}
const { CENAS, ETIQUETAS, interpolar, etiquetas, enquadrar } = require('./montagem.js');
const modelo = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const ids = [...modelo.matchAll(/id="([^"]+)"/g)].map((m) => m[1]);
check(new Set(ids).size === ids.length, 'ids únicos em todo o HTML');
for (const cena of CENAS) {
  check(ids.filter((id) => id === cena.id).length === 1, `${cena.id}: seção única no HTML`);
  for (const nome of cena.pecas) check(cfg.objetos.some((o) => o.nome === nome), `${nome}: foco existe no CAD`);
}
for (const nome of Object.keys(ETIQUETAS)) check(cfg.objetos.some((o) => o.nome === nome), `${nome}: etiqueta existe no CAD`);
for (let i = 1; i < CENAS.length - 1; i++) {
  const antes = interpolar(i - 1e-6), limite = interpolar(i), depois = interpolar(i + 1e-6);
  for (const chave of ['aberto', 'casco', 'azimute', 'elevacao']) {
    check(Math.abs(antes[chave] - limite[chave]) < 1e-6 && Math.abs(depois[chave] - limite[chave]) < 1e-6, `${chave}: continuidade no limite ${i}`);
  }
  for (const nome of nomes) check(Math.abs(antes.foco[nome] - depois.foco[nome]) < 1e-6, `${nome}: foco contínuo`);
}
for (let i = 0; i < CENAS.length; i++) {
  const estado = interpolar(i);
  check(estado.aberto === CENAS[i].aberto && estado.casco === CENAS[i].casco, 'valores exatos nos centros das cenas');
  check(Object.values(estado.foco).every((f) => f >= .3 && f <= 1), 'opacidade limitada');
}
check(interpolar(-10).aberto === 0 && interpolar(100).aberto === 0, 'extremos montados');
for (const cena of CENAS) {
  for (const celular of [false, true]) {
    const lista = etiquetas(cena.id, celular);
    check(lista.length <= (celular ? 5 : 7), 'limite de etiquetas por passo e tela');
    for (const nome of lista) check(cena.pecas.includes(nome) && cfg.objetos.some((o) => o.nome === nome), 'etiqueta ancorada em peça existente do passo');
  }
}
check(etiquetas('controles').length === 7, 'controles agrupados em sete etiquetas');
for (const [w, h, alvo] of [[800, 600, .62], [375, 812, .94]]) {
  const pontos = [];
  for (const x of [-72, 72]) for (const y of [-35, 35]) for (const z of [-20, 20]) pontos.push([x, y, z]);
  const b = enquadrar(pontos, Math.tan(35 * Math.PI / 360), w / h, alvo);
  check(Math.abs((b.x1 - b.x0) / 2 - alvo) < 1e-8, 'largura projetada no desktop e celular');
  check(b.distancia > 20, 'caixa à frente da câmera');
  const foco = enquadrar(pontos, .3, w / h, .3, .3);
  check(foco.x1 - foco.x0 <= .600001 && foco.y1 - foco.y0 <= .600001, 'foco cabe na área livre');
}
const { normais, capa } = require('./geometria.js');
const vinco = normais([0,0,0, 1,0,0, 0,1,0, 0,0,0, 0,0,1, 1,0,0]);
check(vinco[2] === 1 && vinco[10] === 1, 'aresta de 90 graus preservada');
const suave = normais([0,0,0, 1,0,0, 0,1,0, 0,0,0, 0,-1,-.2, 1,0,0]);
check(suave[1] < 0 && suave[2] > .9 && suave[1] === suave[10], 'faces próximas compartilham a normal');
for (const o of cfg.objetos.filter((o) => o.nome === 'ky023')) for (const m of o.malhas.filter((m) => m.c === 'plastic_black')) {
  const bytes = Buffer.from(m.p, 'base64');
  const posicoes = Array.from({length: bytes.length / 2}, (_, i) => bytes.readInt16LE(i * 2) / cfg.escala);
  const c = capa(posicoes);
  check(Math.abs(c.topo - c.base - 12) < .01 && Math.abs(c.raio - 13.5) < .06, 'envelope da capa recuperado dos vértices');
  check(Number.isFinite(c.x) && Number.isFinite(c.y), 'centro da capa finito');
}
check(CENAS[0].elevacao === 82 && CENAS.at(-1).elevacao === 82, 'vistas tocáveis a oito graus da perpendicular');
console.log(`montagem: ${n} verificações, ${falhas} falhas`);
process.exit(falhas ? 1 : 0);
