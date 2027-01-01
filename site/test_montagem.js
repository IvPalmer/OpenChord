// A geometria exportada é a referência: uma peça nova exige um capítulo explícito.
const fs = require('node:fs');
const path = require('node:path');
const { PASSOS, explodir, linhaDoTempo } = require('./montagem.js');
const html = fs.readFileSync(path.join(__dirname, '../build/sim/visualizador.html'), 'utf8');
const cfg = JSON.parse(html.match(/<script type="application\/json" id="dados">(.*?)<\/script>/s)[1]).configs[0];
// Os envelopes ausentes (casco e tampa) são recuperados dos vértices exportados.
const caixasFisicas = cfg.objetos.map(o => {
  if(o.caixa)return {nome:o.nome,caixa:o.caixa};
  const c=[Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity];
  for(const m of o.malhas){const b=Buffer.from(m.p,'base64');for(let i=0;i<b.length;i+=2){const eixo=(i/2)%3,v=b.readInt16LE(i)/cfg.escala;c[eixo]=Math.min(c[eixo],v);c[eixo+3]=Math.max(c[eixo+3],v);}}
  return {nome:o.nome,caixa:c};
});
require('./montagem.js').configurarExplosao(caixasFisicas);
let n = 0, falhas = 0;
const check = (ok, msg) => { n++; if (!ok) { falhas++; console.log('  FALHOU ' + msg); } };
const nomes = PASSOS.flatMap((p) => p.pecas);
for (const o of cfg.objetos) {
  check(nomes.filter((nome) => nome === o.nome).length === 1, `${o.nome}: exatamente um capítulo`);
  const indice = PASSOS.findIndex((p) => p.pecas.includes(o.nome));
  const vetor = explodir(o, indice);
  check(vetor.length === 3 && vetor.every(Number.isFinite), `${o.nome}: vetor finito`);
  if (o.nome === 'casco') check(vetor.every((v) => v === 0), 'casco parado');
  else check(vetor[2] > 0, `${o.nome}: sai inteira para cima`);
}
for (const nome of nomes) check(cfg.objetos.some((o) => o.nome === nome), `${nome}: existe no CAD`);
const fisicas=caixasFisicas.filter(o=>o.nome!=='casco');
const intersecao=(a,b)=>[0,1,2].reduce((v,i)=>v*Math.max(0,Math.min(a[i+3],b[i+3])-Math.max(a[i],b[i])),1);
const caixaPosada=(o,p,volta)=>{const pose=require('./montagem.js').posePeca(p,o.nome,volta);return o.caixa.map((v,i)=>v+(i%3===2?pose.z:0));};
let paresAmostrados=0;
for(let i=0;i<fisicas.length;i++)for(let j=0;j<i;j++){
  const a=fisicas[i],b=fisicas[j],montada=intersecao(a.caixa,b.caixa);
  check(intersecao(caixaPosada(a,1,false),caixaPosada(b,1,false))<1e-7,`explodida sem interseção: ${a.nome}/${b.nome}`);
  for(const volta of [false,true])for(let k=0;k<=1000;k++){
    const p=volta?1-k/1000:k/1000;
    check(intersecao(caixaPosada(a,p,volta),caixaPosada(b,p,volta))<=montada+1e-7,`interseção não cresce: ${a.nome}/${b.nome} p=${p} volta=${volta}`);
    paresAmostrados++;
  }
}
for(const o of fisicas){const pose=require('./montagem.js').posePeca(1,o.nome);check(['x','y','rx','ry','rz'].every(k=>pose[k]===0),'aberta alinhada sem rotação');}
console.log(`explosão: ${fisicas.length} peças, ${paresAmostrados} pares/poses (1001 amostras por sentido)`);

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
let comparacoesFoco=0;
for(let k=0;k<=600;k++){
  const e=require('./montagem.js').interpolar(k/100);
  const atuais=fisicas.map(o=>{const p=require('./montagem.js').poseCena(e,o.nome);return o.caixa.map((v,i)=>v+[p.x,p.y,p.z][i%3]);});
  for(let i=0;i<fisicas.length;i++)for(let j=0;j<i;j++){
    check(intersecao(atuais[i],atuais[j])<=intersecao(fisicas[i].caixa,fisicas[j].caixa)+1e-7,`curso lateral sem colisão: ${fisicas[i].nome}/${fisicas[j].nome} cena=${k/100}`);comparacoesFoco++;
  }
}
console.log(`focos: ${comparacoesFoco} comparações de pares em 601 posições de cena (mesmo caminho na volta)`);
let azAnterior=interpolar(1).azimute,menorVelocidade=Infinity;
for(let k=1;k<=4000;k++){
  const p=1+k/1000,e=interpolar(p),velocidade=(e.azimute-azAnterior)*1000;
  check(velocidade>0,'azimute cresce sem inversões nem parada nos pontos internos');
  menorVelocidade=Math.min(menorVelocidade,velocidade);azAnterior=e.azimute;
  for(const nome of CENAS[Math.round(p)].pecas){
    const pose=require('./montagem.js').poseCena(e,nome),a=e.azimute*Math.PI/180;
    check(pose.x*Math.cos(a)+pose.y*Math.sin(a)>=-1e-8 && Math.abs(-pose.x*Math.sin(a)+pose.y*Math.cos(a))<1e-8,'deslize acompanha a direita da tela');
  }
}
const arco=interpolar(5).azimute-interpolar(1).azimute;
check(arco>=120,'giro total mínimo de 120 graus');
for(let i=1;i<6;i++)for(const k of ['azimute','elevacao']){
  const h=1e-4,c=interpolar(i)[k],antes=(c-interpolar(i-h)[k])/h,depois=(interpolar(i+h)[k]-c)/h;
  check(Math.abs(antes-depois)<.05,'tangentes contínuas nos pontos da câmera');
}
console.log(`órbita: ${arco} graus, 4000 amostras monotônicas, velocidade mínima ${menorVelocidade.toFixed(2)} graus/capítulo`);
for(const nome of ['pcm5102','tda1308']){
  const deslocamento=require('./montagem.js').cursoFoco(nome,70);
  check(Math.hypot(...deslocamento)>50,'placa de áudio sai mais de 50 mm da pilha');
}
const rolagem=require('./rolagem.js');
check(Math.abs(rolagem.amortecer(0,120,100)-rolagem.amortecer(rolagem.amortecer(0,120,40),120,60))<1e-10,'amortecimento independente do FPS');
const eventosScroll={},framesScroll=new Map();let idFrame=0,scrollAplicado=0;
const navegador={scrollY:0,innerHeight:900,document:{documentElement:{scrollHeight:6000}},addEventListener(t,f){eventosScroll[t]=f;},requestAnimationFrame(f){framesScroll.set(++idFrame,f);return idFrame;},cancelAnimationFrame(i){framesScroll.delete(i);},scrollTo({top}){this.scrollY=top;scrollAplicado++;}};
const reduzScroll={matches:false,addEventListener(t,f){this.change=f;}};
rolagem.iniciar(navegador,reduzScroll);
let impedidos=0;const rodaScroll={deltaY:120,preventDefault(){impedidos++;}};
eventosScroll.wheel(rodaScroll);
check(impedidos===1 && navegador.scrollY===0 && framesScroll.size===1,'roda acumula alvo sem saltar o documento');
for(let t=16;t<1500 && framesScroll.size;t+=16){const [i,f]=framesScroll.entries().next().value;framesScroll.delete(i);f(t);eventosScroll.scroll();}
check(navegador.scrollY===120 && scrollAplicado>10 && !framesScroll.size,'posição real converge e encerra os quadros');
for(const e of [{shiftKey:true},{ctrlKey:true},{defaultPrevented:true}])eventosScroll.wheel({...rodaScroll,...e});
check(impedidos===1,'encoder, zoom e eventos consumidos preservados');
reduzScroll.matches=true;eventosScroll.wheel(rodaScroll);check(impedidos===1,'movimento reduzido mantém roda nativa');
reduzScroll.matches=false;eventosScroll.wheel(rodaScroll);eventosScroll.pointerdown();check(!framesScroll.size,'barra, âncoras e toque cancelam a inércia');
eventosScroll.wheel(rodaScroll);navegador.scrollY=700;eventosScroll.scroll();check(!framesScroll.size,'rolagem externa e restauração vencem o alvo pendente');
const internas=CENAS.slice(1,6);
let menorAngulo=180;
for(let i=0;i<internas.length;i++)for(let j=0;j<i;j++){
  const dir=c=>{const a=c.azimute*Math.PI/180,e=c.elevacao*Math.PI/180;return [Math.sin(a)*Math.cos(e),-Math.cos(a)*Math.cos(e),Math.sin(e)];};
  const a=dir(internas[i]),b=dir(internas[j]),angulo=Math.acos(Math.min(1,a.reduce((v,x,k)=>v+x*b[k],0)))*180/Math.PI;
  menorAngulo=Math.min(menorAngulo,angulo);check(angulo>=15,'direções das cenas separadas por pelo menos 15 graus');
}
console.log(`câmera: menor ângulo entre cenas ${menorAngulo.toFixed(2)} graus`);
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
    check(Math.abs(antes[chave] - limite[chave]) < .001 && Math.abs(depois[chave] - limite[chave]) < .001, `${chave}: continuidade no limite ${i}`);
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
  check(Math.abs(c.topo - c.base - 17.54) < .02 && Math.abs(c.raio - 13.04) < .06, 'envelope da capa recuperado dos vértices');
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
    for(const x of [a.min.x,a.max.x]) for(const y of [a.min.y,a.max.y]) for(const z of [a.min.z,a.max.z]) cantos.push(new THREE.Vector3(x,y,z).sub(centro).applyQuaternion(inversa).toArray());
    // Uma proposta intermediária muito próxima precisa ser corrigida pelo mesmo solver do site.
    const ajuste=enquadrarTransicao(cantos,Math.tan(35*Math.PI/360),w/h,area,w,h,{distancia:1,x:.087,y:.102});
    cam.position.copy(centro).addScaledVector(direcao,ajuste.distancia);
    cam.projectionMatrix.elements[8]=ajuste.deslocamentoX;cam.projectionMatrix.elements[9]=ajuste.deslocamentoY;cam.updateMatrixWorld(true);
    const margemX=(area.right-area.left)*.125,margemY=(area.bottom-area.top)*.125;
    let cabe=true;
    for(const caixa of [a]) for(const x of [caixa.min.x,caixa.max.x]) for(const y of [caixa.min.y,caixa.max.y]) for(const z of [caixa.min.z,caixa.max.z]) {
      const v=new THREE.Vector3(x,y,z).project(cam), px=(v.x+1)*w/2,py=(1-v.y)*h/2;
      cabe &&= px>=area.left+margemX-.01 && px<=area.right-margemX+.01 && py>=area.top+margemY-.01 && py<=area.bottom-margemY+.01 && v.z>=-1 && v.z<=1;
    }
    check(cabe, `rolagem ${secao.id} ${passo*5}% em ${w}×${h}: foco dentro da área livre`);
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
  return { style: {setProperty(){}}, dataset:{}, toggleAttribute(){}, hidden: false, children: [], firstElementChild:{prepend(){}}, classList: { add() {} },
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
ambienteEtiquetas.janela={w:1440,h:960,celular:false};
ambienteEtiquetas.etiquetasDesktop=new Map(CENAS.map(c=>[c.id,etiquetas(c.id)]));
ambienteEtiquetas.ordenarRotulos=(a,b)=>a[1].p.y-b[1].p.y;
ambienteEtiquetas.tocarVisivel=()=>ambienteEtiquetas.tocando;
vm.createContext(ambienteEtiquetas);
const tocarFonte=fs.readFileSync(path.join(__dirname,'tocar.js'),'utf8');
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function projetar('),tocarFonte.indexOf('function legenda(')),ambienteEtiquetas);
vm.runInContext(fonteSite.slice(fonteSite.indexOf('const camadaEtiquetas'),fonteSite.indexOf('const PETG')),ambienteEtiquetas);
vm.runInContext('var ordemRotulos=Array.from(rotulos);for(const r of [...rotulos.values(),...chamadas]) r.medida={left:0,top:0,width:140,height:24};',ambienteEtiquetas);
check(vm.runInContext('[...rotulos.values(),...chamadas].every(r=>r.el.style.visibility === "hidden")',ambienteEtiquetas), 'anotações nascem ocultas antes do primeiro quadro');
for(const nome of ['casco','tampa']) check(vm.runInContext(`Number.isFinite(projetar('${nome}').x) && Number.isFinite(projetar('${nome}').y)`,ambienteEtiquetas), 'projeção de peça sem caixa não lança erro');
for (const largura of [1440,390]) {
  Object.assign(ambienteEtiquetas.janela,{w:largura,celular:largura<700});
  for(let i=0;i<CENAS.length;i++) {
    ambienteEtiquetas.tocando=i===0 || i===CENAS.length-1;
    vm.runInContext(`atualizarEtiquetas({...OpenChordMontagem.interpolar(${i}),rotulos:1})`,ambienteEtiquetas);
    check(vm.runInContext('[...rotulos.values(),...chamadas].every(r=>r.ativa || r.el.style.visibility === "hidden")',ambienteEtiquetas), 'visibilidade real de todas as anotações');
    if(i>0 && i<CENAS.length-1 && largura===1440) {
      const visiveis=vm.runInContext('[...rotulos.values()].filter(r=>r.ativa)',ambienteEtiquetas);
      check(visiveis.length===etiquetas(CENAS[i].id).length && visiveis.every((r)=>r.label.style.transform.startsWith('translate3d(')), 'cada passo mostra rótulos posicionados fora da origem');
    }
    if(largura===390) check(vm.runInContext('[...rotulos.values()].every(r=>!r.ativa)',ambienteEtiquetas), 'celular não desenha etiquetas flutuantes');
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
function secaoTeste(id){
  const el=elemento(),pagina=elemento();
  el.id=id;el.firstElementChild=pagina;
  pagina.getBoundingClientRect=()=>{
    if(bloquearLayout)throw Error('medição na rolagem');
    return {height:pagina.altura??960,top:0};
  };
  el.querySelectorAll=pagina.querySelectorAll=()=>pagina.textos??[];
  return el;
}
const footerTeste=secaoTeste('rodape');
const documentoTeste={
  documentElement:elemento(),querySelector(){return footerTeste;},
  createElement:elemento,
  getElementById(id){const el=elemento();el.id=id;el.addEventListener=()=>{};el.setAttribute=()=>{};return el;},
  querySelectorAll(){if(bloquearLayout)throw Error('layout dentro do quadro');return [];},fonts:{ready:{then(fn){fn();}}},
};
const secoesTeste=CENAS.map(c=>secaoTeste(c.id));
// Usa o valor parcial observado no iframe e atrasa a liberação das fontes.
const eventos={},salvos=new Map([['openchord.rolagem:/artefato/presentation.html','2665']]);
let fontesProntas,restauracoes=0;
documentoTeste.fonts.ready.then=fn=>{fontesProntas=fn;};
const contextoQuadro={
  THREE,cfg,objetos:objetosTeste,nomes,pivo:raizTeste,camera:camTeste,cena:new THREE.Scene(),
  OpenChordMontagem:require('./montagem.js'),document:documentoTeste,secoesCenas:secoesTeste,innerWidth:1440,innerHeight:960,scrollY:0,
  ResizeObserver:class{observe(){}},addEventListener(tipo,fn){eventos[tipo]=fn;},
  history:{scrollRestoration:'auto'},
  sessionStorage:{getItem:k=>salvos.get(k)??null,setItem:(k,v)=>salvos.set(k,v)},
  scrollTo({top,behavior}){
    restauracoes++;
    check(!bloquearLayout && behavior==='instant','restauração ou compensação apenas ao medir');
    contextoQuadro.scrollY=top;
  },
  getComputedStyle(){return {display:contextoQuadro.largura<700?'flex':'none'};},
  devicePixelRatio:1,window:{},location:{pathname:'/artefato/presentation.html',search:'?perf=1'},URLSearchParams,console,
  // O render é simulado: carga de CPU externa não deve alterar o teste de DPR.
  performance:{now:()=>0,getEntriesByType:()=>[{type:'reload'}]},
  pressionados:new Map(),anguloEncoder:0,joyX:0,joyY:0,direcaoOrbita:null,ajustandoOrbita:false,orbita:{target:new THREE.Vector3()},
  grosseiro:{matches:false},movimentoReduzido:{matches:false},canvas:{style:{},setAttribute(){},removeAttribute(){}},sombra:{material:{},scale:{setScalar(){}}},pendente:false,animacaoExplosao:null,eUsuario:0,
  sombraJoy:{visible:false},solicitar(){},redimensionar(){},atualizarExplosao(){},atualizarPivos(){},iniciarTelaSilenciosa(){},
  renderer:{info:{render:{calls:35}},shadowMap:{},setSize(){},setPixelRatio(){},compile(){},setScissorTest(){},clear(){},setScissor(){},render(){rendersTeste++;}},
};
contextoQuadro.canvas.getBoundingClientRect=()=>({width:contextoQuadro.largura??1440,height:contextoQuadro.altura??960});
vm.createContext(contextoQuadro);
vm.runInContext(modelo.split('</head>')[0].match(/<script>(.*?)<\/script>/s)[1],contextoQuadro);
check(contextoQuadro.history.scrollRestoration==='manual' && Number(documentoTeste.documentElement.dataset.retorno)===2665,
  'o head marca a posição antes do primeiro conteúdo visível');
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function tocarVisivel('),tocarFonte.indexOf('const dica')),contextoQuadro);
vm.runInContext(tocarFonte.slice(tocarFonte.indexOf('function projetar('),tocarFonte.indexOf('function legenda(')),contextoQuadro);
vm.runInContext(fonteSite.slice(fonteSite.indexOf('const camadaEtiquetas'),fonteSite.indexOf('const PETG')),contextoQuadro);
contextoQuadro.scrollY=2199;
contextoQuadro.devicePixelRatio=1.25;
contextoQuadro.movimentoReduzido.matches=true;
vm.runInContext(animacaoFonte,contextoQuadro);
vm.runInContext('desenhar(0)',contextoQuadro);
eventos.pageshow();
vm.runInContext('desenhar(1)',contextoQuadro);
check(contextoQuadro.history.scrollRestoration==='manual' && !restauracoes && !contextoQuadro.window.__perf.frames,
  'reload aguarda pageshow e fontes sem mostrar a posição parcial');
fontesProntas();
vm.runInContext('desenhar(2)',contextoQuadro);
check(contextoQuadro.window.__perf.primeiroY===2665 && vm.runInContext("yQuadro===2665 && estadoAnimado.id==='som'",contextoQuadro)
  && contextoQuadro.history.scrollRestoration==='manual' && !documentoTeste.documentElement.dataset.retorno,
  'primeiro quadro recupera som sem reativar a restauração nativa');
bloquearLayout=true;
for(let i=0;i<12;i++){contextoQuadro.scrollY=i*220;vm.runInContext(`desenhar(${16+i*16})`,contextoQuadro);}
eventos.pagehide();
check(restauracoes===1 && salvos.get('openchord.rolagem:/artefato/presentation.html')==='2420',
  'restauração única, pagehide salva a posição atual do iframe');
check(rendersTeste===15,'quadros de rolagem executados sem leitura de layout');
check(contextoQuadro.window.__perf.frames===13 && Number.isFinite(contextoQuadro.window.__perf.p95Ms),'medidor perf expõe média e p95');
// Trocar a escala do framebuffer depois do render apagaria o último quadro.
const operacoes=[];
contextoQuadro.devicePixelRatio=2;
contextoQuadro.renderer.setPixelRatio=v=>operacoes.push(v);
contextoQuadro.renderer.render=()=>operacoes.push('render');
vm.runInContext('desenhar(220);ajustarDpr(20);desenhar(236)',contextoQuadro);
check(operacoes.join() === '1.5,render,1,render','DPR adaptativo aplicado antes de desenhar');
let rodaTeste,cancelamentos=0,giros=0;
vm.runInNewContext(tocarFonte.slice(tocarFonte.indexOf('let roda ='),tocarFonte.indexOf("canvas.addEventListener('touchstart'")),{
  canvas:{addEventListener(tipo,fn){rodaTeste=fn;}},atingir:()=>({t:'enc'}),turn(){giros++;},
});
const eventoRoda={deltaY:40,preventDefault(){cancelamentos++;}};
rodaTeste(eventoRoda);
rodaTeste({...eventoRoda,ctrlKey:true,shiftKey:true});
check(cancelamentos===0 && giros===0,'roda normal e zoom passam pelo encoder');
rodaTeste({...eventoRoda,shiftKey:true});
check(cancelamentos===1 && giros===1,'Shift com roda gira o encoder');
// Uma mudança acima da janela preserva o ponto da transição. Notificações
// repetidas com as mesmas dimensões não podem escrever scroll novamente.
bloquearLayout=false;
contextoQuadro.scrollY=2400;
const medirNovamente=vm.runInContext('()=>{medir=true;desenhar(260);return estadoAnimado.posicao;}',contextoQuadro);
contextoQuadro.movimentoReduzido.matches=false;
const posicaoAntes=medirNovamente(), ajustesAntes=restauracoes;
secoesTeste[1].firstElementChild.altura=1260;
check(medirNovamente()===posicaoAntes && contextoQuadro.scrollY===2700,'compensa +300 px acima da transição');
for(let i=0;i<60;i++)medirNovamente();
check(restauracoes===ajustesAntes+1 && contextoQuadro.scrollY===2700,'sem deriva com medidas estáveis');
contextoQuadro.altura=640;
for(const s of secoesTeste)s.firstElementChild.altura=640;
check(medirNovamente()===posicaoAntes && contextoQuadro.scrollY===1600,'resize preserva a transição');
let focos=0;
const alvo={closest:()=>({parentElement:{scrollIntoView(){focos++;}}}),matches:()=>false};
eventos.focusin({target:alvo});
check(!focos,'foco sem indicação de teclado não rola a página');
alvo.matches=()=>true;
eventos.focusin({target:alvo});
check(focos===1,'foco visível alcança a página inativa');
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
// Exercita o quadro real com tamanhos CSS sintéticos. O teste só muda o
// scroll nativo, inclusive nos saltos, reversões e restaurações após resize.
contextoQuadro.console={info(){}};
const M=require('./montagem.js');
let quadrosContinuos=0,colisoes=0,etiquetasVistas=0,paresPatamar=0;
function texto(i,left,top,width,height,tagName='P'){
  const el=elemento();
  el.tagName=tagName;
  el.getBoundingClientRect=()=>{
    if(bloquearLayout)throw Error('texto medido na rolagem');
    return {left,right:left+width,top,bottom:top+height,width,height};
  };
  secoesTeste[i].firstElementChild.textos.push(el);
}
for(const [w,h] of [[390,844],[473,465],[768,1024],[1024,640],[1280,600],[1280,720],[1440,900],[1920,1080]]) {
  const alturas=[h,...Array(5).fill(h*(w<700?1.24:1.05)),h];
  const limite=alturas.reduce((a,b)=>a+b)-h+120;
  const inicios=alturas.map((v,i)=>alturas.slice(0,i).reduce((a,b)=>a+b,0));
  for(const [i,el] of secoesTeste.entries())Object.assign(el.firstElementChild,{altura:alturas[i],textos:[]});
  footerTeste.firstElementChild.altura=120;
  texto(0,0,0,w,h*.09,'NAV');
  texto(0,w*.025,h*.72,w*.46,h*.1);
  texto(0,w*.025,h*.88,w*.55,h*.045);
  if(w<700)texto(0,w*.05,h*.56,w*.9,72);
  for(let i=1;i<6;i++)texto(i,w*.06,h*(w<700?.53:.4),w<700?w*.88:Math.min(360,w*.32),h*(w<700?.64:.23));
  texto(6,w*.03,h*.84,w*.94,h*.13);
  Object.assign(contextoQuadro,{largura:w,altura:h,innerWidth:w+15,innerHeight:h,devicePixelRatio:2});
  bloquearLayout=false;vm.runInContext('medirLayout()',contextoQuadro);bloquearLayout=true;
  const amostrar=vm.runInContext(`agora=>{
    desenhar(agora);
    return {y:yQuadro,p:estadoAnimado.posicao,alfa:estadoAnimado.rotulos,
      geometria:JSON.stringify([estadoAnimado.azimute,estadoAnimado.elevacao,
        camera.position.toArray(),camera.quaternion.toArray(),camera.projectionMatrix.toArray(),
        entradas.map(e=>e.o.grupo.matrixWorld.toArray())]),
      paginas:layoutSecoes.filter(s=>s.alfa>0),textos:layoutTextos.filter(t=>t.visivel),
      anotacoes:anotacoesQuadro,labels:anotacoesQuadro.filter(r=>r.alfa>0)};
  }`,contextoQuadro);
  if(w===1024 && h===640){
    contextoQuadro.movimentoReduzido.matches=false;
    const hero=y=>{contextoQuadro.scrollY=y;return amostrar(++quadrosContinuos*16);};
    // Posições de .callout-speaker e .callout-encoder em site.css.
    const chamadas=vm.runInContext("chamadas.filter(r=>['speaker','encoder'].includes(r.id))",contextoQuadro);
    for(const r of chamadas)r.medida={left:w*.117,top:h*(r.id==='speaker'?.264:.419),width:70,height:20};
    hero(32);
    check(chamadas.length===2 && chamadas.every(r=>Number(r.el.style.opacity)>0),
      'speaker e encoder presentes no hero em 1024 × 640');
    const dentro=hero(321);
    check(dentro.paginas[0]?.el.id==='por-dentro' && chamadas.every(r=>Number(r.el.style.opacity)===0),
      'speaker e encoder com opacidade zero na entrada de Inside');
    hero(96);
    check(chamadas.every(r=>Number(r.el.style.opacity)===0),'etiquetas saem antes do fim do texto do hero');
  }
  const descida=Array.from({length:301},(_,i)=>limite*i/300);
  for(const reduzir of [false,true]){
    contextoQuadro.movimentoReduzido.matches=reduzir;
    const pontos=[inicios[3],0,limite,...inicios,...descida,...descida.slice().reverse().filter((v,i)=>i%7===0)];
    let anterior=null;
    for(const y of pontos){
      contextoQuadro.scrollY=y;
      const q=amostrar(++quadrosContinuos*16);
      check(Math.abs(q.y-y)<.01 && q.paginas.length<=1,'uma só posição e no máximo um capítulo por quadro');
      const indice=inicios.filter(v=>v<=y+h/2).length-1;
      check(Math.abs(q.p-indice)<=.50001 && (!reduzir || q.p===indice),'progresso acompanha o centro da janela sem atraso');
      if(!reduzir){
        const fronteira=inicios.findIndex((v,i)=>i && v>y+h*.2);
        const esperado=fronteira<0?6:fronteira-1+Math.max(0,(y+h*.8-inicios[fronteira])/(h*.6));
        check(Math.abs(q.p-esperado)<1e-6,'pose exata sem histórico, inclusive na inversão');
      }
      if(inicios.includes(y))check(q.p===inicios.indexOf(y)&&q.paginas.length===1,'âncora abre a cena certa');
      const angulo=vm.runInContext('estadoAnimado.azimute',contextoQuadro);
      if(reduzir)check(angulo===CENAS[indice].azimute,'movimento reduzido usa cortes entre poses');
      check(Number.isFinite(angulo),'órbita contínua finita');

      const b=vm.runInContext('caixaCamera.clone()',contextoQuadro),rect={left:Infinity,right:-Infinity,top:Infinity,bottom:-Infinity};
      for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
        const v=new THREE.Vector3(x,y,z).project(camTeste);
        rect.left=Math.min(rect.left,(v.x+1)*w/2);rect.right=Math.max(rect.right,(v.x+1)*w/2);
        rect.top=Math.min(rect.top,(1-v.y)*h/2);rect.bottom=Math.max(rect.bottom,(1-v.y)*h/2);
      }
      // Limita velocidade normalizada pelo scroll: saltos de âncora são nativos.
      if(!reduzir && anterior && Math.abs(q.y-anterior.y)>0 && Math.abs(q.y-anterior.y)<h/20){
        const passo=Math.abs(q.y-anterior.y)/h;
        check((Math.abs(rect.left-anterior.rect.left)+Math.abs(rect.top-anterior.rect.top))/Math.abs(q.y-anterior.y)<6,'sem pico de deslocamento da caixa entre quadros próximos');
        paresPatamar++;
      }
      anterior={y:q.y,p:q.p,rect,geometria:q.geometria};
      if(!Object.values(rect).every(Number.isFinite)||rect.left<7.99||rect.right>w-7.99||rect.top<7.99||rect.bottom>h-7.99)colisoes++;
      const area=vm.runInContext('({...areaQuadro})',contextoQuadro);
      const mx=(area.right-area.left)*.065,my=(area.bottom-area.top)*.065;
      check(rect.left>=area.left+mx-.01 && rect.right<=area.right-mx+.01 && rect.top>=area.top+my-.01 && rect.bottom<=area.bottom-my+.01,'todas as peças dentro de areaQuadro com margem');
      for(const t of q.textos)if(M.cruzaRetangulo(rect,t))colisoes++;
      // Verifica a opacidade escrita no DOM mesmo quando visibility já a esconde.
      const pagina=q.paginas[0]?.el.id;
      check(q.anotacoes.every(r=>Number(r.el.style.opacity)===0 ||
        (r.ativa && r.el.dataset.cena===pagina && Number(r.el.style.opacity)===r.alfa)),
        'a opacidade só pode ser positiva na página que exibe o texto');
      etiquetasVistas+=q.labels.length;
      for(const [i,r] of q.labels.entries()){
        check(q.alfa===r.alfa && Number.isInteger(q.p),'rótulos só aparecem com câmera estável');
        if(M.cruzaRetangulo(rect,r.caixa))colisoes++;
        for(const t of q.textos)if(M.cruzaRetangulo(r.caixa,t)||M.fioCruza(r.linha,r.trechos,t))colisoes++;
        for(const o of q.labels.slice(0,i)){
          if(M.cruzaRetangulo(r.caixa,o.caixa)||M.fioCruza(r.linha,r.trechos,o.caixa)||M.fioCruza(o.linha,o.trechos,r.caixa))colisoes++;
          for(let k=0;k<o.trechos*4;k+=4)if(M.fioCruza(r.linha,r.trechos,{left:Math.min(o.linha[k],o.linha[k+2]),right:Math.max(o.linha[k],o.linha[k+2]),top:Math.min(o.linha[k+1],o.linha[k+3]),bottom:Math.max(o.linha[k+1],o.linha[k+3])},2))colisoes++;
        }
      }
    }
  }
}
let velocidadeMax=0,variacaoMax=0;
contextoQuadro.movimentoReduzido.matches=false;
for(const centro of vm.runInContext('layoutSecoes.slice(1,6).map(s=>s.absoluto-.2*janela.h)',contextoQuadro)){
  let anterior=null,velhaVelocidade=null;
  for(let delta=-8;delta<=8;delta++){
    contextoQuadro.scrollY=centro+delta;vm.runInContext('desenhar(999998)',contextoQuadro);
    const rect=vm.runInContext('[retanguloAparelho.left,retanguloAparelho.top]',contextoQuadro);
    if(anterior){const v=rect.map((x,i)=>x-anterior[i]);velocidadeMax=Math.max(velocidadeMax,Math.abs(v[0])+Math.abs(v[1]));
      if(velhaVelocidade)variacaoMax=Math.max(variacaoMax,Math.abs(v[0]-velhaVelocidade[0])+Math.abs(v[1]-velhaVelocidade[1]));velhaVelocidade=v;}
    anterior=rect;
  }
}
check(velocidadeMax<6 && variacaoMax<2,'caixa contínua sem picos de velocidade ou aceleração nas fronteiras');
console.log(`continuidade: máximo ${velocidadeMax.toFixed(3)} px/px, variação ${variacaoMax.toFixed(3)} px/px²`);
// Verifica o raio resolvido pelo renderizador real dos dois lados de cada capítulo.
contextoQuadro.movimentoReduzido.matches=false;
const fronteirasCamera=vm.runInContext('layoutSecoes.slice(1,6).map(s=>s.absoluto)',contextoQuadro);
for(const y of fronteirasCamera){
  const raios=[];
  for(const delta of [-.01,.01]){
    contextoQuadro.scrollY=y+delta;
    vm.runInContext('desenhar(999999)',contextoQuadro);
    raios.push(vm.runInContext('camera.position.distanceTo(centroCamera)',contextoQuadro));
  }
  check(Math.abs(raios[1]-raios[0])<.1,'distância da câmera sem salto nos limites dos capítulos');
}
check(paresPatamar>0,'regressão exercita deslocamentos próximos durante a rolagem');
console.log(`patamares: ${paresPatamar} pares de quadros próximos sem saltos`);
console.log(`rolagem contínua: ${quadrosContinuos} quadros, ${etiquetasVistas} etiquetas, ${colisoes} colisões (DOM sintético, sem GPU)`);
check(etiquetasVistas>0 && colisoes===0,'aparelho, fios, rótulos e texto separados');
check(typeof contextoQuadro.window.__layout==='function','perf fornece diagnóstico de layout sob demanda');

console.log(`montagem: ${n} verificações, ${falhas} falhas`);
process.exit(falhas ? 1 : 0);
