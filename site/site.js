const canvas = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.setClearColor('#ece3d3', 0);
renderer.shadowMap.enabled = false;
const cena = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 1, 5000);
camera.up.set(0, 1, 0);
// Ambiente próprio: paredes claras e painéis que se refletem no acabamento.
const estudio = new THREE.Scene();
const sala = new THREE.Mesh(new THREE.BoxGeometry(12, 12, 12), new THREE.MeshBasicMaterial({ color: 0x686868, side: THREE.BackSide }));
estudio.add(sala);
for (const [x, y, z, w, h] of [[-4, 0, 3, 2, 3], [4, 1, 2, 1.5, 3], [0, 4, 4, 3, 1.5], [0, -3, 5, 3, 2]]) {
  const painel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 2, 2), side: THREE.DoubleSide }));
  painel.position.set(x, y, z); painel.lookAt(0, 0, 0); estudio.add(painel);
}
const pmrem = new THREE.PMREMGenerator(renderer);
const ambiente = pmrem.fromScene(estudio, .04);
cena.environment = ambiente.texture; cena.environmentIntensity = .45; pmrem.dispose();
estudio.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
cena.add(new THREE.HemisphereLight(0xffffff, 0xbfc2c8, .25));
const principal = new THREE.DirectionalLight(0xffffff, 2.1);
// +Y é o alto da tela nas vistas tocáveis: a sombra cai para baixo.
principal.position.set(0, 100, 420);
principal.target.position.set(0, 0, 25); cena.add(principal.target);
const preenchimento = new THREE.DirectionalLight(0xfff8eb, .65); preenchimento.position.set(0, -40, 400); cena.add(preenchimento);
const recorte = new THREE.DirectionalLight(0xffffff, .8); recorte.position.set(0, 180, 240); cena.add(recorte);
cena.add(principal);
function acabamento(c, nome) {
  if (nome === 'parafusos_tampa') return { metalness: .65, roughness: .62, envMapIntensity: .25, clearcoat: 0 };
  if (/^tecla_/.test(nome) && c === 'plastic_black') return { roughness: .4, metalness: 0, clearcoat: 0, specularIntensity: .25, envMapIntensity: .3 };
  if (/^tecla_/.test(nome) && c === 'plastic_white') return { roughness: .72, metalness: 0, clearcoat: 0, specularIntensity: .12, envMapIntensity: .2, emissive: '#fff2d8', emissiveIntensity: .12 };
  if (nome === 'tampa') return { roughness: .62, clearcoat: 0, specularIntensity: .15, ior: 1.3, envMapIntensity: .25, emissiveIntensity: .18 };
  if (c === 'metal') return { metalness: .85, roughness: .43 };
  if (c === 'metal_dark') return { metalness: .8, roughness: .55 };
  if (c === 'gold') return { metalness: 1, roughness: .25 };
  if (nome === 'knob_encoder' && c !== 'metal') return { roughness: .58, clearcoat: .12 };
  if (c.startsWith('pcb_')) return { roughness: .3, clearcoat: .5 };
  if (c === 'glass' || c === 'screen') return { roughness: .12, clearcoat: .65 };
  if (/^tecla_/.test(nome) && /^plastic_(white|black)$/.test(c)) return { roughness: .32, clearcoat: .3 };
  if (/^(case|case_top|fn_)/.test(c)) return { roughness: .55, clearcoat: .08, ior: 1.38 };
  return { roughness: .55, metalness: .05 };
}
const aparelho = new THREE.Group();
cena.add(aparelho);
const { PASSOS, explodir } = OpenChordMontagem;
const nomes = PASSOS.flatMap((p) => p.pecas);
const objetos = new Map();
const chamadasMalhas={antes:0,depois:0};
const binario = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer;
for (const objeto of cfg.objetos) {
  const grupo = new THREE.Group();
  for (const malha of objeto.malhas) {
    const inteiros = new Int16Array(binario(malha.p));
    const posicoes = Float32Array.from(inteiros, (v) => v / cfg.escala);
    const indices = malha.i32 ? new Uint32Array(binario(malha.i)) : new Uint16Array(binario(malha.i));
    let geometria = new THREE.BufferGeometry();
    geometria.setAttribute('position', new THREE.BufferAttribute(posicoes, 3));
    geometria.setIndex(new THREE.BufferAttribute(indices, 1));
    geometria = geometria.toNonIndexed();
    if (objeto.nome === 'ky023' && malha.c === 'plastic_black') {
      const pontos = geometria.attributes.position.array, capa = OpenChordGeometria.capa(pontos), restantes = [];
      for (let i = 0; i < pontos.length; i += 9) {
        if ([2, 5, 8].every((k) => pontos[i + k] >= capa.base - .001)) continue;
        restantes.push(...pontos.slice(i, i + 9));
      }
      geometria.dispose(); geometria = new THREE.BufferGeometry();
      geometria.setAttribute('position', new THREE.Float32BufferAttribute(restantes, 3));
      grupo.userData.capa = capa;
    }
    geometria.setAttribute('normal', new THREE.BufferAttribute(OpenChordGeometria.normais(geometria.attributes.position.array), 3));
    const cor = new THREE.Color().setRGB(...malha.cor, THREE.SRGBColorSpace);
    const corVisual = objeto.nome === 'parafusos_tampa' ? new THREE.Color('#393a38')
      : /^tecla_/.test(objeto.nome) ? new THREE.Color(malha.c === 'plastic_black' ? '#121211' : '#fff2d8') : cor.clone();
    const material = new THREE.MeshPhysicalMaterial({ color: corVisual, ...acabamento(malha.c, objeto.nome), opacity: malha.a, transparent: malha.a < 1, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geometria, material);
    mesh.forceSinglePass = true;
    mesh.userData = { nome: objeto.nome, corCAD: cor.clone(), corApresentacao: corVisual.clone(), corEscolhida: corVisual.clone(), alfaCAD: malha.a, corNome: malha.c };
    grupo.add(mesh);
  }
  if (objeto.nome === 'ky023') detalharJoystick(grupo);
  if (objeto.nome === 'knob_encoder') marcarKnob(grupo, objeto.caixa);
  chamadasMalhas.antes+=grupo.children.length;
  fundirEstaticas(grupo);
  chamadasMalhas.depois+=grupo.children.length;
  const passo = PASSOS.findIndex((p) => p.pecas.includes(objeto.nome));
  objetos.set(objeto.nome, { dados: objeto, grupo, deslocamento: explodir(objeto, passo) });
  aparelho.add(grupo);
}
function fundirEstaticas(grupo) {
  const lotes=new Map();
  for(const mesh of [...grupo.children]){
    if(!mesh.isMesh)continue;
    const m=mesh.material,key=mesh.userData.corNome+'|'+JSON.stringify(m.toJSON())+'|'+Object.keys(mesh.geometry.attributes).join(',');
    // UUID não descreve acabamento; materiais idênticos podem compartilhar a mesma chamada.
    const chave=key.replace(/"uuid":"[^"]+",?/g,'');
    if(!lotes.has(chave))lotes.set(chave,[]);lotes.get(chave).push(mesh);
  }
  for(const lista of lotes.values()){
    if(lista.length<2)continue;
    const geometrias=[];let total=0;
    for(const mesh of lista){mesh.updateMatrix();const g=(mesh.geometry.index?mesh.geometry.toNonIndexed():mesh.geometry.clone()).applyMatrix4(mesh.matrix);geometrias.push(g);total+=g.attributes.position.count;}
    const geo=new THREE.BufferGeometry();
    for(const nome of Object.keys(geometrias[0].attributes)){
      const tamanho=geometrias[0].attributes[nome].itemSize,dados=new Float32Array(total*tamanho);let offset=0;
      for(const g of geometrias){dados.set(g.attributes[nome].array,offset);offset+=g.attributes[nome].array.length;}
      geo.setAttribute(nome,new THREE.BufferAttribute(dados,tamanho));
    }
    const primeiro=lista[0];primeiro.geometry.dispose();primeiro.geometry=geo;primeiro.position.set(0,0,0);primeiro.rotation.set(0,0,0);primeiro.scale.set(1,1,1);
    for(const mesh of lista.slice(1)){grupo.remove(mesh);mesh.geometry.dispose();mesh.material.dispose();}
    for(const g of geometrias)g.dispose();
  }
}
function detalhe(grupo, geometria, cor, nome, rugosidade = .68) {
  const corBase = new THREE.Color(cor);
  geometria = geometria.index ? geometria.toNonIndexed() : geometria;
  geometria.setAttribute('normal', new THREE.BufferAttribute(OpenChordGeometria.normais(geometria.attributes.position.array), 3));
  const material = new THREE.MeshPhysicalMaterial({ color: corBase, roughness: rugosidade, clearcoat: .12 });
  const mesh = new THREE.Mesh(geometria, material);
  mesh.userData = { nome, corCAD: corBase.clone(), corEscolhida: corBase.clone(), alfaCAD: 1, corNome: 'detalhe' };
  mesh.forceSinglePass = true; grupo.add(mesh); return mesh;
}
function detalharJoystick(grupo) {
  const c = grupo.userData.capa, h = c.topo - c.base, r = c.raio;
  // Perfil de polegar contido na saia e no topo do envelope original.
  const perfil = [[0, .15], [.89, .15], [.89, 0], [.98, 0], [1, .03], [1, .11], [.95, .22], [.82, .34], [.63, .46], [.53, .55], [.53, .62], [.62, .72], [.74, .79], [.74, .93], [.70, .98], [.62, 1], [0, .96]].map(([x, y]) => new THREE.Vector2(x * r, y * h));
  const geo = new THREE.LatheGeometry(perfil, 48); geo.rotateX(Math.PI / 2);
  const mesh = detalhe(grupo, geo, '#20211f', 'ky023'); mesh.position.set(c.x, c.y, c.base);
  for (let i = 0; i < 28; i++) {
    const a = i * Math.PI * 2 / 28;
    const relevo = detalhe(grupo, new THREE.SphereGeometry(.18, 5, 3), '#292a27', 'ky023');
    relevo.position.set(c.x + r * .68 * Math.cos(a), c.y + r * .68 * Math.sin(a), c.topo - .35);
  }
}
function marcarKnob(grupo, caixa) {
  const centroX = (caixa[0] + caixa[3]) / 2, centroY = (caixa[1] + caixa[4]) / 2;
  const marca = detalhe(grupo, new THREE.BoxGeometry(.55, 4, .05), '#ffeed4', 'knob_encoder');
  marca.position.set(centroX, centroY + 2.5, caixa[5] - .50);
}
// O pivô central mantém a rotação da introdução dentro do enquadramento.
const pivo = new THREE.Group();
cena.remove(aparelho);
pivo.add(aparelho);
cena.add(pivo);
aparelho.position.set(-cfg.externo[0] / 2, -cfg.externo[1] / 2, 0);
// O 3D não projeta sombras: pela folga entre a capa e o furo da tampa o interior aparecia iluminado.
// Um anel escuro logo abaixo da tampa faz o papel da sombra, só com a caixa fechada.
const sombraJoy = (() => {
  const c = objetos.get('ky023').grupo.userData.capa, tampa = objetos.get('tampa').grupo;
  let topo = -Infinity, furo = Infinity;
  tampa.traverse((m) => {
    const p = m.geometry?.attributes.position?.array;
    for (let i = 0; p && i < p.length; i += 3) topo = Math.max(topo, p[i + 2]);
  });
  tampa.traverse((m) => {
    const p = m.geometry?.attributes.position?.array;
    for (let i = 0; p && i < p.length; i += 3) if (p[i + 2] > topo - .01) furo = Math.min(furo, Math.hypot(p[i] - c.x, p[i + 1] - c.y));
  });
  const anel = new THREE.Mesh(new THREE.RingGeometry(c.raio + .1, furo + 1, 64), new THREE.MeshBasicMaterial({ color: '#141413' }));
  anel.position.set(c.x, c.y, topo - 2.1); anel.visible = false; aparelho.add(anel);
  return anel;
})();
// A silhueta é projetada uma vez; não há passe de sombra durante a animação.
const sombraCanvas = document.createElement('canvas'); sombraCanvas.width=sombraCanvas.height=256;
const contexto=sombraCanvas.getContext('2d'); contexto.fillStyle='#000';
for(const o of cfg.objetos){
  if(o.nome!=='casco' && o.nome!=='tampa')continue;
  for(const m of o.malhas){
    const p=new Int16Array(binario(m.p)),idx=m.i32?new Uint32Array(binario(m.i)):new Uint16Array(binario(m.i));
    for(let i=0;i<idx.length;i+=3){contexto.beginPath();for(let k=0;k<3;k++){const j=idx[i+k]*3,x=28+p[j]/cfg.escala/cfg.externo[0]*200,y=28+p[j+1]/cfg.escala/cfg.externo[1]*200;if(k===0)contexto.moveTo(x,y);else contexto.lineTo(x,y);}contexto.closePath();contexto.fill();}
  }
}
const sombraSuave=document.createElement('canvas');sombraSuave.width=sombraSuave.height=256;
const ctxSombra=sombraSuave.getContext('2d');ctxSombra.filter='blur(13px)';ctxSombra.globalAlpha=.24;ctxSombra.drawImage(sombraCanvas,0,0);
const sombra=new THREE.Mesh(new THREE.PlaneGeometry(cfg.externo[0]*1.28,cfg.externo[1]*1.28),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(sombraSuave),transparent:true,depthWrite:false,opacity:1}));
sombra.position.z=-3;sombra.renderOrder=-1;cena.add(sombra);

let cores = {};
function aplicarCores(mensagem, gravar = true) {
  const validas = OpenChordCores.validar(mensagem);
  if (!validas) return;
  cores = validas.padrao ? {} : { ...cores, ...validas };
  for (const [nome, { grupo }] of objetos) {
    grupo.traverse((mesh) => {
      if (!mesh.isMesh || mesh.userData.corNome === 'screen') return;
      let cor = nome === 'tampa' ? cores.tampa : nome === 'casco' ? cores.laterais : null;
      cfg.botoes.forEach((c, i) => {
        if (nome === `funcao_${i + 1}` && mesh.userData.corNome === c) cor = cores.botoes?.[i];
      });
      if (cor) mesh.material.color.set(cor);
      else mesh.material.color.copy(mesh.userData.corApresentacao ?? mesh.userData.corCAD);
      mesh.userData.corEscolhida.copy(mesh.material.color);
    });
  }
  try {
    if (!gravar) { solicitar(); return; }
    if (validas.padrao) localStorage.removeItem('openchord.cores');
    else localStorage.setItem('openchord.cores', JSON.stringify({ tipo: 'openchord.cores', ...cores }));
  } catch (_) { /* file:// pode bloquear o armazenamento. */ }
  solicitar();
}

const montagem = document.getElementById('montagem');
const movimentoReduzido = matchMedia('(prefers-reduced-motion: reduce)');
const limitar = (v) => Math.max(0, Math.min(1, v));
let pendente = false;
function solicitar() {
  if (!pendente) { pendente = true; requestAnimationFrame(desenhar); }
}
function redimensionar() {
  medir=true;
  dica.hidden=true;
  solicitar();
}
function rolar() { dica.hidden=true; solicitar(); }
addEventListener('scroll', rolar, { passive: true });
addEventListener('resize', redimensionar);
addEventListener('message', (e) => aplicarCores(e.data));
movimentoReduzido.addEventListener('change', solicitar);
document.addEventListener('visibilitychange', solicitar);
try {
  const salvas = JSON.parse(localStorage.getItem('openchord.cores'));
  aplicarCores(salvas, false);
} catch (_) { /* Cores do CAD continuam válidas sem armazenamento. */ }

const secoesCenas = OpenChordMontagem.CENAS.map((c) => document.getElementById(c.id));
function estadoScroll() { return estadoAnimado; }
const camadaEtiquetas = document.getElementById('etiquetas');
function anotacao(texto) {
  const el = document.createElement('div'); el.className = 'anotacao'; el.style.visibility = 'hidden'; el.style.opacity = '0';
  const label = document.createElement('span'); label.textContent = texto; el.appendChild(label);
  const fios = Array.from({ length: 3 }, () => { const f = document.createElement('i'); f.className = 'fio'; el.appendChild(f); return f; });
  const ponto = document.createElement('i'); ponto.className = 'ponto'; el.appendChild(ponto);
  const colchete = document.createElement('i'); colchete.className = 'colchete'; el.appendChild(colchete);
  camadaEtiquetas.appendChild(el); return { el, label, fios, ponto, colchete, p: {x:0,y:0}, lx:0, ly:0, medida:null, linha:new Float64Array(24), trechos:0, alfa:0 };
}
function mostrarAnotacao(r, cena) {
  r.ativa=Boolean(cena);
  if(r.ativa){
    if(r.el.dataset.cena!==cena)r.el.dataset.cena=cena;
  }else{
    r.alfa=0;
    r.el.style.opacity='0';
    r.el.style.visibility='hidden';
  }
}
function segmento(el, x, y, xx, yy) {
  el.style.transform = `translate3d(${x}px,${y}px,0) rotate(${Math.atan2(yy-y,xx-x)}rad) scaleX(${Math.hypot(xx-x,yy-y)})`;
}
function ligar(r, p, lado = 'left') {
  const b = r.medida;
  const left = b.left + r.lx, top = b.top + r.ly;
  const x = lado === 'right' ? left-8 : lado === 'top' ? left+b.width/2 : left+b.width+8;
  const y = lado === 'top' ? top+b.height+6 : top+b.height/2;
  r.trechos=3;
  r.linha.set([x,y,lado === 'top' ? x : (x+p.x)/2,y,lado === 'top' ? x : (x+p.x)/2,y,lado === 'top' ? x : (x+p.x)/2,p.y,lado === 'top' ? x : (x+p.x)/2,p.y,p.x,p.y]);
  const cotovelo = lado === 'top' ? x : (x+p.x)/2;
  segmento(r.fios[0],x,y,cotovelo,y); segmento(r.fios[1],cotovelo,y,cotovelo,p.y); segmento(r.fios[2],cotovelo,p.y,p.x,p.y);
  r.ponto.style.transform = `translate3d(${p.x}px,${p.y}px,0) translate(-50%,-50%)`;
}
const rotulos = new Map(Object.entries(OpenChordMontagem.ETIQUETAS).map(([nome, texto]) => [nome, anotacao(texto)]));
const chamadas = [
  ['buttons', 'hold · sound · mode', 'funcao_2', 'top'], ['speaker', 'speaker', 'alto_falante', 'left'], ['encoder', 'encoder', 'knob_encoder', 'left'],
  ['joystick', 'joystick changes\nthe chord', 'ky023', 'left'], ['screen', '128×64 screen', 'oled', 'right'], ['keys', 'seven chord\nkeys, I to VII', 'tecla_7', 'right'],
].map(([id, texto, nome, lado]) => ({ ...anotacao(texto), id, nome, lado }));
chamadas.forEach((r) => r.label.classList.add('callout-' + r.id));
const listasMobile = new Map();
for (const cena of OpenChordMontagem.CENAS.slice(1, -1)) {
  const ul = document.createElement('ul'); ul.className = 'etiquetas-mobile';
  for (const nome of OpenChordMontagem.etiquetas(cena.id, true)) {
    const li = document.createElement('li'); li.textContent = OpenChordMontagem.ETIQUETAS[nome]; ul.appendChild(li);
  }
  document.getElementById(cena.id).firstElementChild.prepend(ul); listasMobile.set(cena.id, ul);
}
function atualizarEtiquetas(estado) {
  const {w,h,celular:pequeno}=janela, jogando=tocarVisivel();
  for (const r of chamadas) {
    mostrarAnotacao(r,jogando && !pequeno && estado.rotulos>0 && estado.id); if(!r.ativa) continue;
    r.id==='screen'?projetarBorda(r.nome,r.p):projetar(r.nome,0,r.p); ligar(r,r.p,r.lado);
    r.colchete.style.display='none';
    if(r.id==='buttons' || r.id==='keys') {
      projetar(r.id==='buttons'?'funcao_1':'tecla_6',0,pontoA);
      projetar(r.id==='buttons'?'funcao_3':'tecla_7',0,pontoB);
      const s=r.colchete.style;s.display='block';
      s.transform=`translate3d(${r.id==='buttons'?pontoA.x:pontoB.x+38*w/1536}px,${r.id==='buttons'?Math.min(pontoA.y,pontoB.y)-45*h/1024:pontoA.y}px,0)`;
      s.width=r.id==='buttons'?`${pontoB.x-pontoA.x}px`:'18px';s.height=r.id==='buttons'?'16px':`${Math.max(1,pontoB.y-pontoA.y)}px`;
      const bx=r.id==='buttons'?pontoA.x:pontoB.x+38*w/1536,by=r.id==='buttons'?Math.min(pontoA.y,pontoB.y)-45*h/1024:pontoA.y;
      const bw=parseFloat(s.width),bh=parseFloat(s.height);
      r.linha.set(r.id==='buttons'?[bx,by+bh,bx,by,bx,by,bx+bw,by,bx+bw,by,bx+bw,by+bh]:[bx,by,bx+bw,by,bx+bw,by,bx+bw,by+bh,bx+bw,by+bh,bx,by+bh],12);r.trechos=6;
      s.borderWidth=r.id==='buttons'?'1px 1px 0':'1px 1px 1px 0';
    }
  }
  const nomes=etiquetasDesktop.get(estado.id);
  for(const [nome,r] of rotulos) {
    mostrarAnotacao(r,!pequeno && !jogando && estado.rotulos>0 && nomes.includes(nome) && estado.id);
    if(r.ativa)nome==='oled'?projetarBorda(nome,r.p):projetar(nome,0,r.p);
  }
  ordemRotulos.sort(ordenarRotulos);
  let y=h*.08,faltam=nomes.length;
  for(const [nome,r] of ordemRotulos) {
    if(!r.ativa)continue;
    const x=w-(w<1000?164:210);
    y=Math.max(y,Math.min(r.p.y,h*.95-faltam*48));faltam--;
    r.lx=x;r.ly=y;r.label.style.transform=`translate3d(${x}px,${y}px,0)`;y+=r.medida.height+18;
    ligar(r,r.p,'right');r.colchete.style.display='none';
  }
}

const PETG = [['Black', '#1b1b1b'], ['White', '#f4f4f2'], ['Gray', '#8e9194'], ['Red', '#c62a2a'], ['Blue', '#1e5bb8'], ['Yellow', '#f5c400'], ['Green', '#2e9b48'], ['Orange', '#f07a1a']];
const camposCor = [];
function corAtual(alvo) {
  const nome = alvo === 'laterais' ? 'casco' : alvo.startsWith('b') ? `funcao_${+alvo[1] + 1}` : 'tampa';
  let cor;
  objetos.get(nome).grupo.traverse((m) => {
    if (m.isMesh && (!alvo.startsWith('b') || m.userData.corNome === cfg.botoes[+alvo[1]])) cor = m.userData.corEscolhida;
  });
  return '#' + cor.getHexString();
}
function escolherCor(alvo, hex) {
  const mensagem = { tipo: 'openchord.cores' };
  if (alvo.startsWith('b')) {
    mensagem.botoes = [0, 1, 2].map((i) => corAtual(`b${i}`)); mensagem.botoes[+alvo[1]] = hex;
  } else mensagem[alvo] = hex;
  aplicarCores(mensagem); sincronizarCampos();
}
function sincronizarCampos() { camposCor.forEach(({ alvo, input }) => { input.value = corAtual(alvo); }); }
for (const [alvo, texto] of [['tampa', 'Lid'], ['laterais', 'Sides'], ['b0', 'HOLD'], ['b1', 'SOUND'], ['b2', 'MODE']]) {
  const linha = document.createElement('div'); linha.className = 'cor-alvo';
  const label = document.createElement('label'); label.textContent = texto; label.htmlFor = `cor-${alvo}`; linha.appendChild(label);
  for (const [nome, hex] of PETG) {
    const b = document.createElement('button'); b.type = 'button'; b.style.background = hex; b.title = `${texto}: ${nome}`; b.setAttribute('aria-label', b.title);
    b.addEventListener('click', () => escolherCor(alvo, hex)); linha.appendChild(b);
  }
  const input = document.createElement('input'); input.type = 'color'; input.id = `cor-${alvo}`; input.value = corAtual(alvo);
  input.addEventListener('input', () => escolherCor(alvo, input.value)); linha.appendChild(input); camposCor.push({ alvo, input });
  document.getElementById('cores-alvos').appendChild(linha);
}
document.getElementById('cores-abrir').addEventListener('click', (e) => {
  const painel = document.getElementById('cores-painel'); painel.hidden = !painel.hidden;
  e.currentTarget.setAttribute('aria-expanded', !painel.hidden); sincronizarCampos(); redimensionar();
});
document.getElementById('cores-padrao').addEventListener('click', () => { aplicarCores({ tipo: 'openchord.cores', padrao: true }); sincronizarCampos(); });

OpenChordRolagem.iniciar(window,movimentoReduzido);
