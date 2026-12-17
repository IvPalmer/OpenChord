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
    for (const nome of lista) check((cena.id === 'por-dentro' || cena.pecas.includes(nome)) && cfg.objetos.some((o) => o.nome === nome), 'etiqueta ancorada em peça existente do passo');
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
check(CENAS[0].elevacao === 90 && CENAS.at(-1).elevacao === 90, 'vistas tocáveis a oito graus da perpendicular');
const { traduzir } = require('./montagem.js');
check(traduzir('filtro') === 'filter' && traduzir('paralelo') === 'parallel', 'legendas conhecidas traduzidas');
check(traduzir('nova legenda') === 'nova legenda', 'legenda desconhecida preservada');
for (const [w, h] of [[1536,1024],[1440,900],[1280,800],[1920,1080]]) {
  const pontos = [[-71.89,-58.455,0],[-71.89,58.455,0],[71.89,-58.455,0],[71.89,58.455,0]];
  const b = enquadrar(pontos, Math.tan(35*Math.PI/360), w/h, .463, .562);
  const largura = (b.x1-b.x0)/2, altura = (b.y1-b.y0)/2;
  check(largura <= .463001 && altura <= .562001, 'tampa contida na região aprovada em cada janela');
  check(.5435-largura/2 >= .312-.00001 && .449+altura/2 <= .730001, 'limites da tampa sem corte');
}
const { areaLivre } = require('./montagem.js');
const igualArea = (a, b) => JSON.stringify(a) === JSON.stringify(b);
check(igualArea(areaLivre(1536, 1024, [], false), { left: 0, top: 0, right: 1536, bottom: 1024 }), 'abertura sem recorte');
const textoDesktop = [{ top: 200, bottom: 280, right: 340 }, { top: 300, bottom: 430, right: 360 }];
const livreDesktop = areaLivre(800, 600, textoDesktop, false);
check(livreDesktop.left === 384 && livreDesktop.right === 800, 'modelo à direita de toda a coluna com margem de 24px');
for (const [w, h] of [[390,844], [375,812]]) {
  for (const textos of [[{top: h*.65, bottom: h*.94, right: w-24}], [{top: 0, bottom: h*.3, right: w-24}], [{top: -80, bottom: 40, right: w-24}, {top: h*.7, bottom: h, right: w-24}]]) {
    const area = areaLivre(w, h, textos, true);
    check(area.bottom > area.top && textos.every((r) => area.bottom <= r.top - 24 || area.top >= r.bottom + 24), 'modelo acima ou abaixo do texto no celular');
    const caixa = [[-72,-58,-20],[-72,58,-20],[72,-58,20],[72,58,20]];
    const b = enquadrar(caixa, Math.tan(35*Math.PI/360), w/h, .85, (area.bottom-area.top)/h*.85);
    const y = 1-(area.top+area.bottom)/h;
    check((1-y-(b.y1-b.y0)/2)*h/2 >= area.top-.001 && (1-y+(b.y1-b.y0)/2)*h/2 <= area.bottom+.001, 'foco projetado cabe no intervalo sem texto');
  }
}
check(igualArea(areaLivre(800,600,[{top: 700,bottom:800,right:360}],false), { left:0,top:0,right:800,bottom:600 }), 'texto fora da janela não muda composição');
// Projeta vértices reais do CAD, incluindo profundidade e mudanças entre grupos.
const vm = require('node:vm');
const threeEmb = html.match(/^const THREE = \(\(\) => \{\n.*?^\}\)\(\);/ms)[0];
const THREE = vm.runInNewContext(threeEmb + '\nTHREE;');
const vertices = new Map();
for (const passo of PASSOS) for (const nome of passo.pecas) {
  const o = cfg.objetos.find((o) => o.nome === nome), deslocamento = explodir(o, PASSOS.indexOf(passo));
  const pontos = [];
  for (const m of o.malhas) {
    const b = Buffer.from(m.p, 'base64');
    for (let i = 0; i < b.length; i += 6) pontos.push(new THREE.Vector3(b.readInt16LE(i)/cfg.escala, b.readInt16LE(i+2)/cfg.escala, b.readInt16LE(i+4)/cfg.escala));
  }
  vertices.set(nome, { pontos, deslocamento });
}
for (const posicao of [2, 2.25, 2.75, 3, 3.5, 4, 4.75, 5]) for (const [w,h] of [[800,600],[1440,900],[390,844]]) {
  const e = interpolar(posicao), selecionados = new Set([
    ...(e.mistura < 1 ? CENAS[e.indice].pecas : []), ...(e.mistura > 0 ? CENAS[e.indice+1].pecas : []),
  ]);
  const pontos = [...selecionados].flatMap((nome) => {
    const v = vertices.get(nome);
    return v.pontos.map((p) => p.clone().addScaledVector(new THREE.Vector3(...v.deslocamento), e.aberto));
  });
  const caixa = new THREE.Box3().setFromPoints(pontos), centro = caixa.getCenter(new THREE.Vector3());
  const cam = new THREE.PerspectiveCamera(35,w/h,1,5000); cam.up.set(0,1,0);
  const az = e.azimute*Math.PI/180, el = e.elevacao*Math.PI/180;
  const direcao = new THREE.Vector3(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el));
  cam.position.copy(centro).add(direcao); cam.lookAt(centro);
  const inversa = cam.quaternion.clone().invert(), cantos = [];
  for (const x of [caixa.min.x,caixa.max.x]) for (const y of [caixa.min.y,caixa.max.y]) for (const z of [caixa.min.z,caixa.max.z]) cantos.push(new THREE.Vector3(x,y,z).sub(centro).applyQuaternion(inversa).toArray());
  const area = areaLivre(w,h,w<700 ? [{top:h*.65,bottom:h*.95,right:w-24}] : textoDesktop,w<700);
  const ajuste = enquadrar(cantos,Math.tan(35*Math.PI/360),w/h,(area.right-area.left)/w*.75,(area.bottom-area.top)/h*.75);
  cam.position.copy(centro).addScaledVector(direcao,ajuste.distancia);
  cam.projectionMatrix.elements[8] = (ajuste.x0+ajuste.x1)/2-((area.left+area.right)/w-1);
  cam.projectionMatrix.elements[9] = (ajuste.y0+ajuste.y1)/2-(1-(area.top+area.bottom)/h);
  cam.updateMatrixWorld(true);
  const margemX = (area.right-area.left)*.125, margemY = (area.bottom-area.top)*.125;
  check(pontos.every((p) => {
    const v = p.clone().project(cam), x = (v.x+1)*w/2, y = (1-v.y)*h/2;
    return x>=area.left+margemX-.01 && x<=area.right-margemX+.01 && y>=area.top+margemY-.01 && y<=area.bottom-margemY+.01 && v.z>=-1 && v.z<=1;
  }), `CAD inteiro dentro da área livre com folga: cena ${posicao}, ${w}×${h}`);
}
const luminancia = (hex) => {
  const rgb = [1,3,5].map((i) => parseInt(hex.slice(i,i+2),16)/255).map((v) => v<=.04045 ? v/12.92 : ((v+.055)/1.055)**2.4);
  return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722;
};
check((luminancia('#ece3d3')+.05)/(luminancia('#0c0b0b')+.05)>=4.5, 'tinta das etiquetas com contraste mínimo 4,5:1');
// Amostra deslocamentos em pixels com layouts de teste, não apenas índices de cena.
const { posicaoRolagem, enquadrarTransicao } = require('./montagem.js');
const caixasCad = new Map([...vertices].map(([nome, v]) => [nome, new THREE.Box3().setFromPoints(v.pontos)]));
let amostras = 0;
for (const [w,h] of [[1440,900],[390,844]]) {
  const celular = w < 700, secoes = [];
  let offset = 0;
  CENAS.forEach((c, i) => {
    const height = i === 0 || i === CENAS.length-1 ? h : h * (celular ? 1.2 : 1.05);
    secoes.push({ id: c.id, top: offset, height }); offset += height;
  });
  if (!celular) check(secoes[2].top === 1845, 'regressão: início de cerebro em scrollY 1845');
  for (const secao of secoes) for (let passo = 0; passo <= 20; passo++) {
    const scrollY = secao.top + secao.height * passo / 20;
    const e = interpolar(posicaoRolagem(secoes.map((s) => ({top:s.top-scrollY,height:s.height})),h));
    const textos = secoes.slice(1,-1).flatMap((s) => {
      const top = s.top-scrollY+(celular ? h*.67 : s.height*.35);
      return [{top,bottom:top+70,right:celular?w*.93:Math.min(360,w*.32)+w*.06}, {top:top+94,bottom:top+(celular?260:210),right:celular?w*.93:Math.min(360,w*.32)+w*.06}];
    });
    const areaTexto = areaLivre(w,h,textos,celular);
    const area = require('./montagem.js').reservarEtiquetas(areaTexto,w,celular,require('./montagem.js').etiquetasDoEstado(e).length>0), caixas = new Map(), inteira = new THREE.Box3();
    for (const [nome,b] of caixasCad) {
      const pose=require('./montagem.js').posePeca(e.aberto,nome,e.indice===5),centroPeca=b.getCenter(new THREE.Vector3());
      const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(pose.rx,pose.ry,pose.rz));
      const pos=new THREE.Vector3(pose.x,pose.y,pose.z).add(centroPeca).sub(centroPeca.clone().applyQuaternion(q));
      const atual=b.clone().applyMatrix4(new THREE.Matrix4().compose(pos,q,new THREE.Vector3(1,1,1)));
      caixas.set(nome,atual); inteira.union(atual);
    }
    const alvo = (i) => {
      const b = new THREE.Box3(), foco = CENAS[i].pecas;
      if (!foco.length) return caixas.get('tampa').clone();
      foco.forEach((nome) => b.union(caixas.get(nome))); return b;
    };
    const a=alvo(e.indice), b=alvo(e.indice+1);
    a.min.lerp(b.min,e.mistura); a.max.lerp(b.max,e.mistura);
    const centro=a.getCenter(new THREE.Vector3());
    const cam=new THREE.PerspectiveCamera(35,w/h,1,5000);cam.up.set(0,1,0);
    const az=e.azimute*Math.PI/180, el=e.elevacao*Math.PI/180;
    const direcao=new THREE.Vector3(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el));
    cam.position.copy(centro).add(direcao);cam.lookAt(centro);
    const inversa=cam.quaternion.clone().invert(), cantos=[];
    for(const x of [inteira.min.x,inteira.max.x]) for(const y of [inteira.min.y,inteira.max.y]) for(const z of [inteira.min.z,inteira.max.z]) cantos.push(new THREE.Vector3(x,y,z).sub(centro).applyQuaternion(inversa).toArray());
    // Uma proposta intermediária muito próxima precisa ser corrigida pelo mesmo solver do site.
    const ajuste=enquadrarTransicao(cantos,Math.tan(35*Math.PI/360),w/h,area,w,h,{distancia:1,x:.087,y:.102});
    cam.position.copy(centro).addScaledVector(direcao,ajuste.distancia);
    cam.projectionMatrix.elements[8]=ajuste.deslocamentoX;cam.projectionMatrix.elements[9]=ajuste.deslocamentoY;cam.updateMatrixWorld(true);
    const margemX=(area.right-area.left)*.125,margemY=(area.bottom-area.top)*.125;
    let cabe=true;
    for(const caixa of caixas.values()) for(const x of [caixa.min.x,caixa.max.x]) for(const y of [caixa.min.y,caixa.max.y]) for(const z of [caixa.min.z,caixa.max.z]) {
      const v=new THREE.Vector3(x,y,z).project(cam), px=(v.x+1)*w/2,py=(1-v.y)*h/2;
      cabe &&= px>=area.left+margemX-.01 && px<=area.right-margemX+.01 && py>=area.top+margemY-.01 && py<=area.bottom-margemY+.01 && v.z>=-1 && v.z<=1;
    }
    check(cabe, `rolagem ${secao.id} ${passo*5}% em ${w}×${h}: todas as peças dentro da área livre`);
    amostras++;
  }
}
console.log(`rolagem: ${amostras} amostras, incluindo inícios e fins de todas as seções`);
const { etiquetasDoEstado, reservarEtiquetas } = require('./montagem.js');
check(etiquetas('por-dentro').length === 4, 'quatro camadas anotadas no primeiro estado aberto');
check(etiquetasDoEstado(interpolar(5)).length === 7, 'controles abertos mantêm sete etiquetas');
for (const p of [5.000001,5.05,5.25,5.5,5.95,6]) check(etiquetasDoEstado(interpolar(p)).length === 0, 'nenhuma etiqueta velha no fechamento');
for (const w of [800,1440]) {
  const area = {left:360,top:0,right:w,bottom:900};
  const livre = reservarEtiquetas(area,w,false,true), xLabel = w-(w<1000?164:210);
  check(livre.right+16 <= xLabel, 'etiquetas à direita de toda a área de renderização');
  check(reservarEtiquetas(area,w,false,false).right === w, 'vistas tocáveis mantêm a área original');
}
const fonteSite = fs.readFileSync(path.join(__dirname, 'site.js'), 'utf8');
const acabamento = vm.runInNewContext(fonteSite.slice(fonteSite.indexOf('function acabamento('),fonteSite.indexOf('const aparelho ='))+'\nacabamento;');
check(acabamento('plastic_black','tecla_2').roughness === .4 && acabamento('plastic_black','tecla_4').envMapIntensity === .3, 'teclas pretas com acabamento acetinado uniforme');
check(acabamento('metal','parafusos_tampa').roughness === .62 && cfg.objetos.some((o) => o.nome === 'parafusos_tampa'), 'parafusos existentes com metal fosco');
// Executa a atualização real das anotações com DOM mínimo e caixas reais do CAD.
// O teste anterior de projeção não executava este caminho, que falhava em casco e tampa.
const nos = new Map();
function elemento() {
  return { style: {}, hidden: false, children: [], classList: { add() {} },
    appendChild(el) { this.children.push(el); }, prepend(el) { this.children.unshift(el); },
    get offsetHeight() { return 24; },
    getBoundingClientRect() { const left=parseFloat(this.style.left)||0, top=parseFloat(this.style.top)||0; return { left,top,right:left+140,bottom:top+24,width:140,height:24 }; },
  };
}
const objetosTeste = new Map();
for (const [nome, b] of caixasCad) {
  const grupo=new THREE.Group(), tamanho=b.getSize(new THREE.Vector3());
  const mesh=new THREE.Mesh(new THREE.BoxGeometry(tamanho.x,tamanho.y,tamanho.z),new THREE.MeshBasicMaterial());
  mesh.position.copy(b.getCenter(new THREE.Vector3())); grupo.add(mesh); grupo.updateMatrixWorld(true);
  objetosTeste.set(nome,{grupo,caixaLocal:b.clone()});
}
const camTeste=new THREE.PerspectiveCamera(35,1440/960,1,5000);
camTeste.up.set(0,1,0);camTeste.position.set(70,58,500);camTeste.lookAt(70,58,0);camTeste.updateMatrixWorld(true);
const ambienteEtiquetas = {
  THREE, cfg, vetorProjecao:new THREE.Vector3(), pontoA:{x:0,y:0},pontoB:{x:0,y:0},camera:camTeste, objetos:objetosTeste, innerWidth:1440, innerHeight:960,
  OpenChordMontagem:require('./montagem.js'), tocando:false,
  document:{ createElement:elemento, getElementById(id){ if(!nos.has(id)) nos.set(id,elemento());return nos.get(id); } },
};
ambienteEtiquetas.nomesEtiquetas=require('./montagem.js').etiquetasDoEstado;
ambienteEtiquetas.ordenarRotulos=(a,b)=>a[1].p.y-b[1].p.y;
ambienteEtiquetas.tocarVisivel=()=>ambienteEtiquetas.tocando;
vm.createContext(ambienteEtiquetas);
const tocarFonte=fs.readFileSync(path.join(__dirname,'tocar.js'),'utf8');
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function projetar('),tocarFonte.indexOf('function legenda(')),ambienteEtiquetas);
vm.runInContext(fonteSite.slice(fonteSite.indexOf('const camadaEtiquetas'),fonteSite.indexOf('const PETG')),ambienteEtiquetas);
vm.runInContext('var ordemRotulos=Array.from(rotulos);for(const r of [...rotulos.values(),...chamadas]) r.medida={left:0,top:0,width:140,height:24};',ambienteEtiquetas);
check(vm.runInContext('[...rotulos.values(),...chamadas].every(r=>r.el.hidden && r.el.style.display === "none")',ambienteEtiquetas), 'anotações nascem ocultas antes do primeiro quadro');
for(const nome of ['casco','tampa']) check(vm.runInContext(`Number.isFinite(projetar('${nome}').x) && Number.isFinite(projetar('${nome}').y)`,ambienteEtiquetas), 'projeção de peça sem caixa não lança erro');
for (const largura of [1440,390]) {
  ambienteEtiquetas.innerWidth=largura;
  for(let i=0;i<CENAS.length;i++) {
    ambienteEtiquetas.tocando=i===0 || i===CENAS.length-1;
    vm.runInContext(`atualizarEtiquetas(OpenChordMontagem.interpolar(${i}))`,ambienteEtiquetas);
    check(vm.runInContext('[...rotulos.values(),...chamadas].every(r=>r.el.hidden ? r.el.style.display === "none" : r.el.style.display === "block")',ambienteEtiquetas), 'visibilidade real de todas as anotações');
    if(i>0 && i<CENAS.length-1 && largura===1440) {
      const visiveis=vm.runInContext('[...rotulos.values()].filter(r=>!r.el.hidden)',ambienteEtiquetas);
      check(visiveis.length===etiquetas(CENAS[i].id).length && visiveis.every((r)=>r.label.style.transform.startsWith('translate3d(')), 'cada passo mostra rótulos posicionados fora da origem');
    }
    if(largura===390) check(vm.runInContext('[...rotulos.values()].every(r=>r.el.hidden)',ambienteEtiquetas), 'celular não desenha etiquetas flutuantes');
  }
}
const {separacaoPeca}=require('./montagem.js');
for(let i=0;i<nomes.length;i++) {
  check(separacaoPeca(0,i,nomes.length)===0 && separacaoPeca(1,i,nomes.length)===1,'extremos da cronologia por peça');
  let anterior=0;
  for(let j=0;j<=100;j++){const v=separacaoPeca(j/100,i,nomes.length);check(v>=anterior && v<=1,'separação monotônica e reversível');anterior=v;}
}
check(separacaoPeca(.2,0,nomes.length)>separacaoPeca(.2,nomes.length-1,nomes.length),'atraso escalonado entre primeira e última peça');
const animacaoFonte=fs.readFileSync(path.join(__dirname,'animacao.js'),'utf8');
const quadro=animacaoFonte.slice(animacaoFonte.indexOf('function desenhar('),animacaoFonte.indexOf("document.getElementById('transparent')"));
check(!/getBoundingClientRect|offsetHeight|querySelector|new THREE\./.test(quadro),'quadro sem leitura de layout nem novos objetos THREE');
const etiquetasFonte=fonteSite.slice(fonteSite.indexOf('function atualizarEtiquetas('),fonteSite.indexOf('const PETG'));
check(!/getBoundingClientRect|offsetHeight|new THREE\.|style\.left|style\.top/.test(etiquetasFonte),'etiquetas usam cache e transform');
// Executa o novo quadro com THREE real e renderer sem GPU; qualquer leitura de layout no quadro falha.
const raizTeste=new THREE.Group();
for(const [nome,o] of objetosTeste){
  o.dados=cfg.objetos.find(o=>o.nome===nome);o.deslocamento=vertices.get(nome).deslocamento;
  raizTeste.add(o.grupo);
  o.grupo.traverse(m=>{if(m.isMesh){m.material=new THREE.MeshPhysicalMaterial({color:'#83443b'});m.userData={corNome:'detalhe',corEscolhida:new THREE.Color('#83443b'),alfaCAD:1};}});
}
let bloquearLayout=false,rendersTeste=0;
const documentoTeste={
  createElement:elemento,
  getElementById(id){const el=elemento();el.id=id;el.addEventListener=()=>{};el.setAttribute=()=>{};return el;},
  querySelectorAll(){if(bloquearLayout)throw Error('layout dentro do quadro');return [];},fonts:{ready:{then(fn){fn();}}},
};
const secoesTeste=CENAS.map((c,i)=>({id:c.id,getBoundingClientRect(){if(bloquearLayout)throw Error('layout dentro do quadro');return {top:i*960,height:960};}}));
const contextoQuadro={
  THREE,cfg,objetos:objetosTeste,nomes,pivo:raizTeste,camera:camTeste,cena:new THREE.Scene(),
  OpenChordMontagem:require('./montagem.js'),document:documentoTeste,secoesCenas:secoesTeste,innerWidth:1440,innerHeight:960,scrollY:0,
  devicePixelRatio:1,window:{},location:{search:'?perf=1'},URLSearchParams,performance,console,
  pressionados:new Map(),anguloEncoder:0,joyX:0,joyY:0,direcaoOrbita:null,ajustandoOrbita:false,orbita:{target:new THREE.Vector3()},
  grosseiro:{matches:false},movimentoReduzido:{matches:false},canvas:{style:{},setAttribute(){},removeAttribute(){}},sombra:{material:{},scale:{setScalar(){}}},pendente:false,animacaoExplosao:null,eUsuario:0,
  solicitar(){},redimensionar(){},atualizarExplosao(){},atualizarPivos(){},iniciarTelaSilenciosa(){},
  renderer:{info:{render:{calls:35}},shadowMap:{},setSize(){},setPixelRatio(){},compile(){},setScissorTest(){},clear(){},setScissor(){},render(){rendersTeste++;}},
};
vm.createContext(contextoQuadro);
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function tocarVisivel('),tocarFonte.indexOf('const dica')),contextoQuadro);
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function projetar('),tocarFonte.indexOf('function legenda(')),contextoQuadro);
vm.runInContext(fonteSite.slice(fonteSite.indexOf('const camadaEtiquetas'),fonteSite.indexOf('const PETG')),contextoQuadro);
vm.runInContext(animacaoFonte.replace('while(true){projetarLimites', 'for(let guarda=0;guarda<60;guarda++){projetarLimites'),contextoQuadro);bloquearLayout=true;
for(let i=0;i<12;i++){contextoQuadro.scrollY=i*220;vm.runInContext(`desenhar(${16+i*16})`,contextoQuadro);}
check(rendersTeste===14,'quadros de rolagem executados sem leitura de layout');
check(contextoQuadro.window.__perf.frames===12 && Number.isFinite(contextoQuadro.window.__perf.p95Ms),'medidor perf expõe média e p95');
const {TRAJETORIAS,posePeca}=require('./montagem.js');
for(const nome of nomes){
  const t=TRAJETORIAS[nome];check(t.duracao>0 && t.atraso+t.duracao<=1,'trajetória termina antes do fim');
  for(const volta of [false,true]){
    const inicio=posePeca(0,nome,volta),fim=posePeca(1,nome,volta);
    check(Object.values(inicio).every(v=>v===0),'peça montada sem deslocamento nem rotação');
    check(Object.values(fim).every(Number.isFinite),'pose final finita');
  }
}
check(contextoQuadro.window.__perf.drawCalls===35 && Number.isFinite(contextoQuadro.window.__perf.gapP95),'perf expõe draw calls e intervalos');
// Conta a cena construída de verdade antes/depois da fusão, sem inventar medidas de GPU.
const ctx2d={beginPath(){},moveTo(){},lineTo(){},closePath(){},fill(){},drawImage(){}};
const contagemContexto={
  THREE:{...THREE,WebGLRenderer:class{constructor(){this.shadowMap={};}setPixelRatio(){}setClearColor(){}},PMREMGenerator:class{fromScene(){return {texture:new THREE.Texture()};}dispose(){}}},
  cfg,document:{getElementById(){return {};},createElement(){return {getContext(){return ctx2d;}};}},
  devicePixelRatio:1,matchMedia(){return {matches:false};},OpenChordMontagem:require('./montagem.js'),OpenChordGeometria:require('./geometria.js'),
  atob,Uint8Array,Int16Array,Uint16Array,Uint32Array,Float32Array,
};
vm.createContext(contagemContexto);
vm.runInContext(fonteSite.slice(0,fonteSite.indexOf('const montagem =')),contagemContexto);
const contagem=vm.runInContext('chamadasMalhas',contagemContexto);
check(contagem.depois<contagem.antes,'fusão reduz chamadas estruturais sem retirar peças');
console.log(`draw calls estruturais, cena inteira e um passe: ${contagem.antes+1} antes, ${contagem.depois+1} depois (GPU não medida)`);
// Varre o render real com retângulos de layout determinísticos (sem motor CSS/GPU).
contextoQuadro.console={info(){}};
let colisoes16=0,amostras16=0,colisoesFios=0,etiquetasVistas=0;
for(const [w,h] of [[390,844],[473,465],[768,1024],[1024,640],[1280,600],[1280,720],[1440,900],[1920,1080]]) {
  const hero=h, alturas=[hero,...Array(5).fill(h*1.05),h];
  let topo=0;const secoes=alturas.map((altura,i)=>{const t=topo;topo+=altura;return {id:CENAS[i].id,getBoundingClientRect(){return {top:t-contextoQuadro.scrollY,height:altura};}};});
  const textos=[];
  function texto(left,top,width,height,secundario=false){const el=elemento();el.dataset={};el.matches=()=>secundario;el.getBoundingClientRect=()=>({left,right:left+width,top:top-contextoQuadro.scrollY,bottom:top+height-contextoQuadro.scrollY,width,height});textos.push(el);}
  texto(w*.025,hero*.77,w*.46,hero*.1);texto(w*.025,hero*.88,w*.55,hero*.045);texto(w*.026,hero*.932,w*.55,20);texto(w*.648,hero*.932,w*.34,20,true);
  texto(w*.03,hero*.02,w*.94,32);
  if(w<700)texto(w*.05,hero*.56,w*.9,72,true);
  let t=hero;
  for(let i=1;i<6;i++){texto(w*.06,t+h*.40,w<700?w*.88:Math.min(360,w*.32),h*.23);t+=h*1.05;}
  texto(w*.03,t+h*.84,w*.94,h*.13);
  contextoQuadro.innerWidth=w;contextoQuadro.innerHeight=h;contextoQuadro.secoesCenas=secoes;
  documentoTeste.querySelectorAll=seletor=>seletor.includes('#inicio')?textos:textos.slice(w<700?6:5, w<700?11:10);
  bloquearLayout=false;vm.runInContext('medirLayout()',contextoQuadro);bloquearLayout=true;
  for(let i=0;i<7;i++)for(let j=0;j<=50;j++){
    contextoQuadro.scrollY=alturas.slice(0,i).reduce((a,b)=>a+b,0)+alturas[i]*j/50;
    vm.runInContext(`scrollAlvo=scrollSuave=scrollY;desenhar(${1000+amostras16*16})`,contextoQuadro);
    const b=new THREE.Box3().setFromObject(raizTeste),rect={left:Infinity,right:-Infinity,top:Infinity,bottom:-Infinity};
    for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const v=new THREE.Vector3(x,y,z).project(camTeste);rect.left=Math.min(rect.left,(v.x+1)*w/2);rect.right=Math.max(rect.right,(v.x+1)*w/2);rect.top=Math.min(rect.top,(1-v.y)*h/2);rect.bottom=Math.max(rect.bottom,(1-v.y)*h/2);}
    if(!Object.values(rect).every(Number.isFinite)||rect.left<8-.01||rect.right>w-8+.01||rect.top<8-.01||rect.bottom>h-8+.01)colisoes16++;
    const labels=vm.runInContext('[...chamadas,...rotulos.values()].filter(r=>!r.el.hidden && r.alfa>.05).map(r=>({linha:Array.from(r.linha),trechos:r.trechos,left:r.medida.left+r.lx,right:r.medida.left+r.lx+r.medida.width,top:r.medida.top+r.ly,bottom:r.medida.top+r.ly+r.medida.height}))',contextoQuadro);
    for(const r of labels)if(rect.left<r.right+8&&rect.right>r.left-8&&rect.top<r.bottom+8&&rect.bottom>r.top-8)colisoes16++;
    for(const el of textos){if(el.style.visibility==='hidden')continue;const r=el.getBoundingClientRect();if(r.bottom<=0||r.top>=h)continue;if(rect.left<r.right+8&&rect.right>r.left-8&&rect.top<r.bottom+8&&rect.bottom>r.top-8)colisoes16++;}
    etiquetasVistas+=labels.length;
    const M=require('./montagem.js');
    for(let a=0;a<labels.length;a++){
      const r=labels[a];
      for(const el of textos){if(el.style.visibility==='hidden')continue;const q=el.getBoundingClientRect();if(q.bottom<=0||q.top>=h)continue;if(M.cruzaRetangulo(r,q)||M.fioCruza(r.linha,r.trechos,q))colisoesFios++;}
      for(let b=0;b<a;b++){const q=labels[b];if(M.cruzaRetangulo(r,q)||M.fioCruza(r.linha,r.trechos,q)||M.fioCruza(q.linha,q.trechos,r))colisoesFios++;
        for(let k=0;k<q.trechos*4;k+=4)if(M.fioCruza(r.linha,r.trechos,{left:Math.min(q.linha[k],q.linha[k+2]),right:Math.max(q.linha[k],q.linha[k+2]),top:Math.min(q.linha[k+1],q.linha[k+3]),bottom:Math.max(q.linha[k+1],q.linha[k+3])},2))colisoesFios++;
      }
    }
    amostras16++;
  }
}
console.log(`rodada 16: ${amostras16} quadros, ${colisoes16} colisões de texto (layout sintético, render real)`);
check(etiquetasVistas>0,'a varredura inclui anotações visíveis, não só estados ocultos');
check(colisoesFios===0,'rótulos e fios não cruzam textos nem outras anotações');
console.log(`anotações: ${colisoesFios} colisões entre textos, rótulos e fios`);
check(typeof contextoQuadro.window.__layout==='function','perf fornece diagnóstico de layout sob demanda');
check(colisoes16===0,'nenhum texto cruza o aparelho com margem de 8 px nos oito tamanhos');
console.log(`montagem: ${n} verificações, ${falhas} falhas`);
process.exit(falhas ? 1 : 0);
