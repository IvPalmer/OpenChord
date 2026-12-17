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
const sala = new THREE.Mesh(new THREE.BoxGeometry(12, 12, 12), new THREE.MeshBasicMaterial({ color: 0x686868, side: THREE.BackSide }));
estudio.add(sala);
for (const [x, y, z, w, h] of [[-4, 0, 3, 2, 3], [4, 1, 2, 1.5, 3], [0, 4, 4, 3, 1.5], [0, -3, 5, 3, 2]]) {
  const painel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 2, 2), side: THREE.DoubleSide }));
  painel.position.set(x, y, z); painel.lookAt(0, 0, 0); estudio.add(painel);
}
const pmrem = new THREE.PMREMGenerator(renderer);
const ambiente = pmrem.fromScene(estudio, .04);
cena.environment = ambiente.texture; cena.environmentIntensity = .65; pmrem.dispose();
estudio.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
cena.add(new THREE.HemisphereLight(0xffffff, 0xbfc2c8, .12));
const principal = new THREE.DirectionalLight(0xffffff, 3.2);
principal.position.set(-140, -180, 300); principal.castShadow = true;
const resolucao = matchMedia('(pointer: coarse)').matches ? 1024 : 2048;
principal.shadow.mapSize.set(resolucao, resolucao);
Object.assign(principal.shadow.camera, { left: -220, right: 220, top: 220, bottom: -220, near: 1, far: 700 });
principal.shadow.bias = -.0004; principal.shadow.normalBias = .15;
cena.add(principal);
const chao = new THREE.Mesh(new THREE.PlaneGeometry(2000, 2000), new THREE.ShadowMaterial({ opacity: .2 }));
chao.position.z = -3.2; chao.receiveShadow = true; cena.add(chao);
function acabamento(c, nome) {
  if (c === 'metal') return { metalness: .85, roughness: .43 };
  if (c === 'metal_dark') return { metalness: .8, roughness: .55 };
  if (c === 'gold') return { metalness: 1, roughness: .25 };
  if (nome === 'knob_encoder' && c !== 'metal') return { roughness: .58, clearcoat: .12 };
  if (c.startsWith('pcb_')) return { roughness: .3, clearcoat: .5 };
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
    const material = new THREE.MeshPhysicalMaterial({ color: cor, ...acabamento(malha.c, objeto.nome), opacity: malha.a, transparent: malha.a < 1, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geometria, material);
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.userData = { nome: objeto.nome, corCAD: cor.clone(), corEscolhida: cor.clone(), alfaCAD: malha.a, corNome: malha.c };
    grupo.add(mesh);
  }
  if (objeto.nome === 'ky023') detalharJoystick(grupo);
  if (objeto.nome === 'knob_encoder') marcarKnob(grupo, objeto.caixa);
  const passo = PASSOS.findIndex((p) => p.pecas.includes(objeto.nome));
  objetos.set(objeto.nome, { grupo, deslocamento: explodir(objeto, passo) });
  aparelho.add(grupo);
}
function detalhe(grupo, geometria, cor, nome, rugosidade = .68) {
  const corBase = new THREE.Color(cor);
  geometria = geometria.index ? geometria.toNonIndexed() : geometria;
  geometria.setAttribute('normal', new THREE.BufferAttribute(OpenChordGeometria.normais(geometria.attributes.position.array), 3));
  const material = new THREE.MeshPhysicalMaterial({ color: corBase, roughness: rugosidade, clearcoat: .12 });
  const mesh = new THREE.Mesh(geometria, material);
  mesh.userData = { nome, corCAD: corBase.clone(), corEscolhida: corBase.clone(), alfaCAD: 1, corNome: 'detalhe' };
  mesh.castShadow = mesh.receiveShadow = true; grupo.add(mesh); return mesh;
}
function detalharJoystick(grupo) {
  const c = grupo.userData.capa, h = c.topo - c.base, r = c.raio;
  // Perfil de polegar contido na saia e no topo do envelope original.
  const perfil = [[0, 0], [.82, 0], [.97, .05], [1, .13], [.96, .23], [.66, .25], [.59, .40], [.59, .78], [.66, .91], [.66, 1], [.57, 1], [.43, .90], [0, .84]].map(([x, y]) => new THREE.Vector2(x * r, y * h));
  const geo = new THREE.LatheGeometry(perfil, 48); geo.rotateX(Math.PI / 2);
  const mesh = detalhe(grupo, geo, '#20211f', 'ky023'); mesh.position.set(c.x, c.y, c.base);
  for (let i = 0; i < 28; i++) {
    const a = i * Math.PI * 2 / 28;
    const relevo = detalhe(grupo, new THREE.SphereGeometry(.18, 5, 3), '#292a27', 'ky023');
    relevo.position.set(c.x + r * .60 * Math.cos(a), c.y + r * .60 * Math.sin(a), c.topo - .22);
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
const sombraCanvas = document.createElement('canvas');
sombraCanvas.width = sombraCanvas.height = 128;
const contexto = sombraCanvas.getContext('2d');
const gradiente = contexto.createRadialGradient(64, 64, 0, 64, 64, 64);
gradiente.addColorStop(0, 'rgba(0,0,0,0.32)');
gradiente.addColorStop(.35, 'rgba(0,0,0,0.14)');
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
        mesh.material.color.lerp(new THREE.Color(cinza, cinza, cinza), (1 - foco) / .7 * .5);
      }
    });
  }
  atualizarPivos();
  pivo.updateMatrixWorld(true);
  const caixaDaCena = (indice) => {
    const foco = OpenChordMontagem.CENAS[indice].pecas;
    if (!foco.length) return new THREE.Box3().setFromObject(pivo);
    const b = new THREE.Box3();
    foco.forEach((nome) => b.union(new THREE.Box3().setFromObject(objetos.get(nome).grupo)));
    return b;
  };
  const caixa = caixaDaCena(estado.indice), proxima = caixaDaCena(estado.indice + 1);
  caixa.min.lerp(proxima.min, estado.mistura); caixa.max.lerp(proxima.max, estado.mistura);
  const centro = caixa.getCenter(new THREE.Vector3());
  const elevacao = (estado.elevacao + (final ? -47 * eUsuario : 0)) * Math.PI / 180;
  const azimute = (estado.azimute + (final ? 28 * eUsuario : 0)) * Math.PI / 180;
  const direcao = new THREE.Vector3(Math.sin(azimute) * Math.cos(elevacao), -Math.cos(azimute) * Math.cos(elevacao), Math.sin(elevacao));
  if (tocarVisivel() && direcaoOrbita) direcao.copy(direcaoOrbita);
  camera.position.copy(centro).add(direcao);
  camera.lookAt(centro);
  camera.aspect = largura / altura;
  const tangente = Math.tan(camera.fov * Math.PI / 360);
  const inversa = camera.quaternion.clone().invert();
  const pontos = [];
  for (const x of [caixa.min.x, caixa.max.x]) for (const y of [caixa.min.y, caixa.max.y]) for (const z of [caixa.min.z, caixa.max.z]) {
    pontos.push(new THREE.Vector3(x, y, z).sub(centro).applyQuaternion(inversa).toArray());
  }
  const larguraTexto = document.querySelector('.capitulo h2').getBoundingClientRect().right + 24;
  const fracaoLivre = celular ? 1 : Math.max(.25, (largura - larguraTexto) / largura);
  const daCena = (indice) => {
    const id = OpenChordMontagem.CENAS[indice].id;
    const abertura = id === 'inicio' || id === 'tocar';
    return { ajuste: OpenChordMontagem.enquadrar(pontos, tangente, camera.aspect,
      abertura ? (celular ? .94 : .62) : fracaoLivre * .55,
      abertura ? Infinity : (celular ? .55 : .85) * .55),
    x: celular ? 0 : abertura ? .18 : larguraTexto / largura,
    y: id === 'tocar' ? .20 : id === 'inicio' ? .25 : celular ? .30 : 0 };
  };
  const a = daCena(estado.indice), b = daCena(estado.indice + 1), u = estado.mistura;
  const distancia = THREE.MathUtils.lerp(a.ajuste.distancia, b.ajuste.distancia, u);
  camera.position.copy(centro).addScaledVector(direcao, distancia);
  camera.updateProjectionMatrix();
  const xs = pontos.map(([x, , z]) => x / ((distancia - z) * tangente * camera.aspect));
  const ys = pontos.map(([, y, z]) => y / ((distancia - z) * tangente));
  camera.projectionMatrix.elements[8] = (Math.min(...xs) + Math.max(...xs)) / 2 - THREE.MathUtils.lerp(a.x, b.x, u);
  camera.projectionMatrix.elements[9] = (Math.min(...ys) + Math.max(...ys)) / 2 - THREE.MathUtils.lerp(a.y, b.y, u);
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
  const pequeno = innerWidth < 700;
  const selecionadas = OpenChordMontagem.etiquetas(estado.id, pequeno);
  const textos = [...document.querySelectorAll('.capitulo h2, .capitulo p')].map((e) => e.getBoundingClientRect()).filter((r) => r.bottom > 0 && r.top < innerHeight);
  const sobrepoe = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
  const direitaTexto = Math.max(0, ...textos.map((r) => r.right));
  const x = pequeno ? innerWidth - 148 : Math.max(direitaTexto + 20, innerWidth - 184);
  const topo = innerHeight * (pequeno ? .06 : .10);
  let y = topo;
  const lista = [...rotulos].sort((a, b) => projetar(a[0]).y - projetar(b[0]).y);
  const fundo = innerHeight * (pequeno ? .56 : .9);
  const ocupadas = [];
  let faltam = lista.filter(([nome]) => selecionadas.includes(nome)).length;
  for (const [nome, r] of lista) {
    r.el.hidden = true; r.linha.style.display = 'none';
    if (!selecionadas.includes(nome)) continue;
    const ponto = projetar(nome);
    if (ponto.x < 0 || ponto.x > innerWidth || ponto.y < 0 || ponto.y > innerHeight) continue;
    const alturaRotulo = pequeno ? 40 : 48;
    const desejado = Math.min(ponto.y - 10, fundo - faltam * alturaRotulo);
    y = Math.max(y, topo, desejado); faltam--;
    r.el.hidden = false; r.el.style.left = x + 'px'; r.el.style.top = y + 'px';
    const caixa = r.el.getBoundingClientRect();
    // O retângulo inteiro da linha também fica fora da coluna de leitura.
    const linha = { left: Math.min(x, ponto.x), right: Math.max(x, ponto.x), top: Math.min(y + 8, ponto.y), bottom: Math.max(y + 8, ponto.y) };
    if (caixa.bottom > fundo || textos.some((t) => sobrepoe(caixa, t) || sobrepoe(linha, t)) || ocupadas.some((t) => sobrepoe(caixa, t))) {
      r.el.hidden = true; continue;
    }
    ocupadas.push(caixa); y = caixa.bottom + (pequeno ? 10 : 14);
    r.linha.style.display = '';
    for (const [k, v] of Object.entries({ x1: x, y1: caixa.top + 8, x2: ponto.x, y2: ponto.y })) r.linha.setAttribute(k, v);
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
