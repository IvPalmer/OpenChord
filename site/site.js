const canvas = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, matchMedia('(pointer: coarse)').matches ? 1.75 : 2));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const cena = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 1, 5000);
camera.up.set(0, 0, 1);
// Ambiente próprio: paredes claras e painéis que se refletem no acabamento.
const estudio = new THREE.Scene();
const sala = new THREE.Mesh(new THREE.BoxGeometry(12, 12, 12), new THREE.MeshBasicMaterial({ color: 0xe8e8e8, side: THREE.BackSide }));
estudio.add(sala);
for (const [x, y, z, w, h] of [[-4, 0, 3, 3, 5], [4, 1, 2, 2, 4], [0, 4, 4, 5, 2], [0, -3, 5, 4, 3]]) {
  const painel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 5, 5), side: THREE.DoubleSide }));
  painel.position.set(x, y, z); painel.lookAt(0, 0, 0); estudio.add(painel);
}
const pmrem = new THREE.PMREMGenerator(renderer);
const ambiente = pmrem.fromScene(estudio, .04);
cena.environment = ambiente.texture; pmrem.dispose();
estudio.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
cena.add(new THREE.HemisphereLight(0xffffff, 0xbfc2c8, .7));
const principal = new THREE.DirectionalLight(0xffffff, 3);
principal.position.set(-140, -180, 300); principal.castShadow = true;
const resolucao = matchMedia('(pointer: coarse)').matches ? 1024 : 2048;
principal.shadow.mapSize.set(resolucao, resolucao);
Object.assign(principal.shadow.camera, { left: -220, right: 220, top: 220, bottom: -220, near: 1, far: 700 });
principal.shadow.bias = -.0004; principal.shadow.normalBias = .15;
cena.add(principal);
const chao = new THREE.Mesh(new THREE.PlaneGeometry(2000, 2000), new THREE.ShadowMaterial({ opacity: .12 }));
chao.position.z = -3.2; chao.receiveShadow = true; cena.add(chao);
function acabamento(c, nome) {
  if (c === 'metal') return { metalness: 1, roughness: .3 };
  if (c === 'metal_dark') return { metalness: .8, roughness: .55 };
  if (c === 'gold') return { metalness: 1, roughness: .25 };
  if (c.startsWith('pcb_')) return { roughness: .36, clearcoat: .4 };
  if (c === 'glass' || c === 'screen') return { roughness: .12, clearcoat: .65 };
  if (/^tecla_/.test(nome) && /^plastic_(white|black)$/.test(c)) return { roughness: .32, clearcoat: .3 };
  if (/^(case|case_top|fn_)/.test(c)) return { roughness: .45, clearcoat: .25 };
  return { roughness: .55, metalness: .05 };
}
const aparelho = new THREE.Group();
cena.add(aparelho);
const { PASSOS, explodir } = OpenChordMontagem;
const nomes = PASSOS.flatMap((p) => p.pecas);
const objetos = new Map();
const binario = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer;
for (const objeto of cfg.objetos) {
  const grupo = new THREE.Group();
  for (const malha of objeto.malhas) {
    const inteiros = new Int16Array(binario(malha.p));
    const posicoes = Float32Array.from(inteiros, (v) => v / cfg.escala);
    const indices = malha.i32 ? new Uint32Array(binario(malha.i)) : new Uint16Array(binario(malha.i));
    const geometria = new THREE.BufferGeometry();
    geometria.setAttribute('position', new THREE.BufferAttribute(posicoes, 3));
    geometria.setIndex(new THREE.BufferAttribute(indices, 1));
    geometria.computeVertexNormals();
    const cor = new THREE.Color().setRGB(...malha.cor, THREE.SRGBColorSpace);
    const material = new THREE.MeshPhysicalMaterial({ color: cor, ...acabamento(malha.c, objeto.nome), opacity: malha.a, transparent: malha.a < 1, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geometria, material);
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.userData = { nome: objeto.nome, corCAD: cor.clone(), corEscolhida: cor.clone(), alfaCAD: malha.a, corNome: malha.c };
    grupo.add(mesh);
  }
  const passo = PASSOS.findIndex((p) => p.pecas.includes(objeto.nome));
  objetos.set(objeto.nome, { grupo, deslocamento: explodir(objeto, passo) });
  aparelho.add(grupo);
}
// O pivô central mantém a rotação da introdução dentro do enquadramento.
const pivo = new THREE.Group();
cena.remove(aparelho);
pivo.add(aparelho);
cena.add(pivo);
aparelho.position.set(-cfg.externo[0] / 2, -cfg.externo[1] / 2, 0);
const sombraCanvas = document.createElement('canvas');
sombraCanvas.width = sombraCanvas.height = 128;
const contexto = sombraCanvas.getContext('2d');
const gradiente = contexto.createRadialGradient(64, 64, 0, 64, 64, 64);
gradiente.addColorStop(0, 'rgba(0,0,0,0.16)');
gradiente.addColorStop(1, 'rgba(0,0,0,0)');
contexto.fillStyle = gradiente;
contexto.fillRect(0, 0, 128, 128);
const sombra = new THREE.Mesh(new THREE.PlaneGeometry(235, 190), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sombraCanvas), transparent: true, depthWrite: false }));
sombra.position.z = -3;
cena.add(sombra);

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
      else mesh.material.color.copy(mesh.userData.corCAD);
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
function desenhar(agora) {
  pendente = false;
  const largura = innerWidth, altura = innerHeight;
  const celular = largura < 700;
  const estado = estadoScroll();
  atualizarExplosao(agora);
  const interativo = tocarVisivel();
  const final = document.getElementById('tocar').getBoundingClientRect().top < altura / 2;
  orbita.enabled = interativo && !grosseiro.matches;
  canvas.style.pointerEvents = interativo ? 'auto' : 'none';
  for (const [nome, { grupo, deslocamento }] of objetos) {
    grupo.position.fromArray(deslocamento).multiplyScalar(Math.max(estado.aberto, final ? eUsuario : 0));
    grupo.position.z -= curso(nome);
    grupo.traverse((mesh) => {
      if (!mesh.isMesh) return;
      const foco = estado.foco[nome], caixa = nome === 'casco' || nome === 'tampa';
      const alfa = mesh.userData.alfaCAD * (caixa ? estado.casco : foco);
      mesh.material.opacity = alfa;
      mesh.material.transparent = alfa < .999;
      mesh.material.depthWrite = alfa >= .999;
      mesh.castShadow = alfa > .5;
      if (mesh.userData.corNome !== 'screen') {
        mesh.material.color.copy(mesh.userData.corEscolhida);
        const cinza = mesh.material.color.r * .2126 + mesh.material.color.g * .7152 + mesh.material.color.b * .0722;
        mesh.material.color.lerp(new THREE.Color(cinza, cinza, cinza), (1 - foco) * .9);
      }
    });
  }
  atualizarPivos();
  pivo.updateMatrixWorld(true);
  const caixa = new THREE.Box3().setFromObject(pivo);
  const centro = caixa.getCenter(new THREE.Vector3());
  const elevacao = (estado.elevacao + (final ? 5 * eUsuario : 0)) * Math.PI / 180;
  const azimute = (estado.azimute + (final ? 28 * eUsuario : 0)) * Math.PI / 180;
  const direcao = new THREE.Vector3(Math.sin(azimute) * Math.cos(elevacao), -Math.cos(azimute) * Math.cos(elevacao), Math.sin(elevacao));
  if (tocarVisivel() && direcaoOrbita) direcao.copy(direcaoOrbita);
  camera.position.copy(centro).add(direcao);
  camera.lookAt(centro);
  camera.aspect = largura / altura;
  const tangente = Math.tan(camera.fov * Math.PI / 360);
  const inversa = camera.quaternion.clone().invert();
  let distancia = 0;
  // Projeta os oito cantos: inclui as camadas explodidas e o aspecto da tela.
  for (const x of [caixa.min.x, caixa.max.x]) for (const y of [caixa.min.y, caixa.max.y]) for (const z of [caixa.min.z, caixa.max.z]) {
    const v = new THREE.Vector3(x, y, z).sub(centro).applyQuaternion(inversa);
    distancia = Math.max(distancia, v.z + Math.abs(v.x) / (tangente * camera.aspect * (celular ? .92 : interativo ? .60 : .50)), v.z + Math.abs(v.y) / (tangente * (final ? .30 : celular ? .36 : .55)));
  }
  camera.position.copy(centro).addScaledVector(direcao, distancia * 1.08);
  camera.updateProjectionMatrix();
  // Desloca o centro óptico sem inclinar o modelo em direção ao texto.
  camera.projectionMatrix.elements[8] = celular || interativo ? 0 : -.34;
  camera.projectionMatrix.elements[9] = final ? -.44 : celular ? -.05 : interativo ? .12 : -.05;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  ajustandoOrbita = true;
  orbita.target.copy(centro);
  orbita.update();
  ajustandoOrbita = false;
  renderer.render(cena, camera);
  atualizarEtiquetas(estado);
  if (animacaoExplosao) solicitar();
}
function redimensionar() {
  renderer.setPixelRatio(Math.min(devicePixelRatio, matchMedia('(pointer: coarse)').matches ? 1.75 : 2));
  renderer.setSize(innerWidth, innerHeight, false);
  solicitar();
}
addEventListener('scroll', solicitar, { passive: true });
addEventListener('resize', redimensionar);
addEventListener('message', (e) => aplicarCores(e.data));
movimentoReduzido.addEventListener('change', solicitar);
document.addEventListener('visibilitychange', solicitar);
try {
  const salvas = JSON.parse(localStorage.getItem('openchord.cores'));
  aplicarCores(salvas, false);
} catch (_) { /* Cores do CAD continuam válidas sem armazenamento. */ }
redimensionar();

const secoesCenas = OpenChordMontagem.CENAS.map((c) => document.getElementById(c.id));
function estadoScroll() {
  const pontos = secoesCenas.map((s) => s.getBoundingClientRect().top + s.offsetHeight / 2);
  const meio = innerHeight / 2;
  let i = 0;
  while (i < pontos.length - 2 && pontos[i + 1] < meio) i++;
  return OpenChordMontagem.interpolar(i + limitar((meio - pontos[i]) / (pontos[i + 1] - pontos[i])));
}
const camadaEtiquetas = document.getElementById('etiquetas');
const svgEtiquetas = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
camadaEtiquetas.appendChild(svgEtiquetas);
const rotulos = new Map();
for (const [nome, texto] of Object.entries(OpenChordMontagem.ETIQUETAS)) {
  const el = document.createElement('span'); el.className = 'etiqueta'; el.textContent = texto;
  const linha = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  linha.setAttribute('stroke', '#a1a1a6'); linha.setAttribute('stroke-width', '.7');
  camadaEtiquetas.appendChild(el); svgEtiquetas.appendChild(linha);
  rotulos.set(nome, { el, linha });
}
function atualizarEtiquetas(estado) {
  const cenaAtual = OpenChordMontagem.CENAS.find((c) => c.id === estado.id);
  const pequeno = innerWidth < 700, meio = pequeno ? innerWidth / 2 : innerWidth * .67;
  const colunas = [[], []];
  for (const [nome, rotulo] of rotulos) {
    const visivel = cenaAtual.pecas.includes(nome);
    rotulo.el.hidden = !visivel; rotulo.linha.style.display = visivel ? '' : 'none';
    if (!visivel) continue;
    const ponto = projetar(nome);
    colunas[ponto.x < meio ? 0 : 1].push({ ...rotulo, ponto });
  }
  for (let lado = 0; lado < 2; lado++) {
    const lista = colunas[lado].sort((a, b) => a.ponto.y - b.ponto.y);
    const passo = pequeno ? 32 : 38, topo = innerHeight * .16;
    const fundo = innerHeight * (pequeno ? .57 : .84);
    const x = lado ? innerWidth - (pequeno ? 110 : 165) : innerWidth * (pequeno ? .015 : .34);
    let ultimo = topo - passo;
    lista.forEach((r, i) => {
      const y = Math.max(ultimo + passo, Math.min(r.ponto.y, fundo - (lista.length - 1 - i) * passo)); ultimo = y;
      r.el.style.left = x + 'px'; r.el.style.top = y + 'px';
      const inicioX = lado ? x : x + (pequeno ? 105 : 150);
      for (const [k, v] of Object.entries({ x1: inicioX, y1: y + 8, x2: r.ponto.x, y2: r.ponto.y })) r.linha.setAttribute(k, v);
    });
  }
}

const PETG = [['Preto', '#1b1b1b'], ['Branco', '#f4f4f2'], ['Cinza', '#8e9194'], ['Vermelho', '#c62a2a'], ['Azul', '#1e5bb8'], ['Amarelo', '#f5c400'], ['Verde', '#2e9b48'], ['Laranja', '#f07a1a']];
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
for (const [alvo, texto] of [['tampa', 'Tampa'], ['laterais', 'Laterais'], ['b0', 'HOLD'], ['b1', 'SOM'], ['b2', 'MODO']]) {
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
  e.currentTarget.setAttribute('aria-expanded', !painel.hidden); sincronizarCampos(); solicitar();
});
document.getElementById('cores-padrao').addEventListener('click', () => { aplicarCores({ tipo: 'openchord.cores', padrao: true }); sincronizarCampos(); });
