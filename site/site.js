const canvas = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, matchMedia('(pointer: coarse)').matches ? 1.75 : 2));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
// VSM aplica o raio de desfoque; o PCFSoft ignora esse parâmetro.
renderer.shadowMap.type = THREE.VSMShadowMap;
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
cena.environment = ambiente.texture; cena.environmentIntensity = .35; pmrem.dispose();
estudio.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
cena.add(new THREE.HemisphereLight(0xffffff, 0xbfc2c8, .08));
const principal = new THREE.DirectionalLight(0xffffff, 1.8);
// +Y é o alto da tela nas vistas tocáveis: a sombra cai para baixo.
principal.position.set(0, 100, 420); principal.castShadow = true;
principal.target.position.set(0, 0, 25); cena.add(principal.target);
principal.shadow.radius = 4;
principal.shadow.blurSamples = 16;
principal.shadow.intensity = .5;
const resolucao = matchMedia('(pointer: coarse)').matches ? 1024 : 2048;
principal.shadow.mapSize.set(resolucao, resolucao);
Object.assign(principal.shadow.camera, { left: -220, right: 220, top: 220, bottom: -220, near: 1, far: 700 });
principal.shadow.bias = -.0004; principal.shadow.normalBias = .15;
cena.add(principal);
function acabamento(c, nome) {
  if (nome === 'parafusos_tampa') return { metalness: .65, roughness: .62, envMapIntensity: .25, clearcoat: 0 };
  if (/^tecla_/.test(nome) && c === 'plastic_black') return { roughness: 1, metalness: 0, clearcoat: 0, specularIntensity: 0, envMapIntensity: 0 };
  if (/^tecla_/.test(nome) && c === 'plastic_white') return { roughness: .72, metalness: 0, clearcoat: 0, specularIntensity: .12, envMapIntensity: .2, emissive: '#fff2d8', emissiveIntensity: .12 };
  if (nome === 'tampa') return { roughness: .62, clearcoat: 0, specularIntensity: .15, ior: 1.3, envMapIntensity: .25, emissiveIntensity: .35 };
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
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.userData = { nome: objeto.nome, corCAD: cor.clone(), corApresentacao: corVisual.clone(), corEscolhida: corVisual.clone(), alfaCAD: malha.a, corNome: malha.c };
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
        // Preenchimento local acompanha a cor escolhida sem alterar o contrato nem a luz das teclas.
        if (nome === 'tampa') mesh.material.emissive.copy(mesh.material.color).multiply(new THREE.Color(1, .8, .75));
      }
    });
  }
  atualizarPivos();
  pivo.updateMatrixWorld(true);
  const caixaDaCena = (indice) => {
    const foco = OpenChordMontagem.CENAS[indice].pecas;
    if (!foco.length) return new THREE.Box3().setFromObject(objetos.get('tampa').grupo);
    const b = new THREE.Box3();
    foco.forEach((nome) => b.union(new THREE.Box3().setFromObject(objetos.get(nome).grupo)));
    return b;
  };
  const caixa = caixaDaCena(estado.indice), proxima = caixaDaCena(estado.indice + 1);
  caixa.min.lerp(proxima.min, estado.mistura); caixa.max.lerp(proxima.max, estado.mistura);
  if (estado.aberto < .001 && (!final || eUsuario === 0)) caixa.min.z = caixa.max.z;
  const centro = caixa.getCenter(new THREE.Vector3());
  // As peças secundárias continuam visíveis: também precisam caber durante o percurso.
  const emTransicao = estado.aberto > 0 || (final && eUsuario > 0);
  const caixaVisivel = emTransicao ? new THREE.Box3().setFromObject(pivo) : caixa;
  const elevacao = (estado.elevacao + (final ? -47 * eUsuario : 0)) * Math.PI / 180;
  const azimute = (estado.azimute + (final ? 28 * eUsuario : 0)) * Math.PI / 180;
  const direcao = new THREE.Vector3(Math.sin(azimute) * Math.cos(elevacao), -Math.cos(azimute) * Math.cos(elevacao), Math.sin(elevacao));
  if (tocarVisivel() && direcaoOrbita) direcao.copy(direcaoOrbita);
  camera.position.copy(centro).add(direcao);
  camera.lookAt(centro);
  // Atualiza os controles antes do ajuste final, para não alterar a câmera já enquadrada.
  ajustandoOrbita = true; orbita.target.copy(centro); orbita.update(); ajustandoOrbita = false;
  camera.aspect = largura / altura;
  const tangente = Math.tan(camera.fov * Math.PI / 360);
  const inversa = camera.quaternion.clone().invert();
  const pontos = [];
  const limites = caixaVisivel;
  for (const x of [limites.min.x, limites.max.x]) for (const y of [limites.min.y, limites.max.y]) for (const z of [limites.min.z, limites.max.z]) {
    pontos.push(new THREE.Vector3(x, y, z).sub(centro).applyQuaternion(inversa).toArray());
  }
  const textos = [...document.querySelectorAll('.capitulo h2, .capitulo p, .etiquetas-mobile')].map((el) => el.getBoundingClientRect());
  const areaTexto = OpenChordMontagem.areaLivre(largura, altura, textos, celular);
  const area = OpenChordMontagem.reservarEtiquetas(areaTexto, largura, celular, OpenChordMontagem.etiquetasDoEstado(estado).length > 0 && !interativo);
  const restrito = area.left > 0 || area.top > 0 || area.bottom < altura;
  const larguraTexto = document.querySelector('.capitulo h2').getBoundingClientRect().right + 24;
  const fracaoLivre = celular ? 1 : Math.max(.25, (largura - larguraTexto) / largura);
  const daCena = (indice) => {
    const id = OpenChordMontagem.CENAS[indice].id;
    const abertura = id === 'inicio' || id === 'tocar';
    if (restrito) return {
      ajuste: OpenChordMontagem.enquadrar(pontos, tangente, camera.aspect,
        Math.max(1, area.right - area.left) / largura * .75,
        Math.max(1, area.bottom - area.top) / altura * .75),
      x: (area.left + area.right) / largura - 1,
      y: 1 - (area.top + area.bottom) / altura,
    };
    return { ajuste: OpenChordMontagem.enquadrar(pontos, tangente, camera.aspect,
      abertura ? (celular ? .94 : .463) : fracaoLivre * .55,
      abertura ? (celular ? .48 : .562) : (celular ? .55 : .85) * .55),
    x: celular ? 0 : abertura ? .087 : larguraTexto / largura,
    y: id === 'tocar' ? .102 : id === 'inicio' ? (celular ? .34 : .102) : celular ? .30 : 0 };
  };
  const a = daCena(estado.indice), b = daCena(estado.indice + 1), u = estado.mistura;
  const ajusteTransicao = emTransicao || restrito
    ? OpenChordMontagem.enquadrarTransicao(pontos, tangente, camera.aspect, area, largura, altura, {
      distancia: THREE.MathUtils.lerp(a.ajuste.distancia, b.ajuste.distancia, u),
      x: THREE.MathUtils.lerp(a.x, b.x, u), y: THREE.MathUtils.lerp(a.y, b.y, u),
    }) : null;
  const distancia = ajusteTransicao?.distancia ?? THREE.MathUtils.lerp(a.ajuste.distancia, b.ajuste.distancia, u);
  camera.position.copy(centro).addScaledVector(direcao, distancia);
  camera.updateProjectionMatrix();
  const xs = pontos.map(([x, , z]) => x / ((distancia - z) * tangente * camera.aspect));
  const ys = pontos.map(([, y, z]) => y / ((distancia - z) * tangente));
  camera.projectionMatrix.elements[8] = ajusteTransicao?.deslocamentoX ?? (Math.min(...xs) + Math.max(...xs)) / 2 - THREE.MathUtils.lerp(a.x, b.x, u);
  camera.projectionMatrix.elements[9] = ajusteTransicao?.deslocamentoY ?? (Math.min(...ys) + Math.max(...ys)) / 2 - THREE.MathUtils.lerp(a.y, b.y, u);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  camera.updateMatrixWorld(true);
  // Limpa o quadro inteiro antes de recortar, sem deixar restos do scroll anterior.
  renderer.setScissorTest(false);
  renderer.clear();
  renderer.setScissor(area.left, altura - area.bottom, Math.max(0, area.right - area.left), Math.max(0, area.bottom - area.top));
  renderer.setScissorTest(restrito);
  renderer.render(cena, camera);
  renderer.setScissorTest(false);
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
  const secoes = secoesCenas.map((s) => ({ top: s.getBoundingClientRect().top, height: s.offsetHeight }));
  return OpenChordMontagem.interpolar(OpenChordMontagem.posicaoRolagem(secoes, innerHeight));
}
const camadaEtiquetas = document.getElementById('etiquetas');
function anotacao(texto) {
  const el = document.createElement('div'); el.className = 'anotacao'; el.hidden = true; el.style.display = 'none';
  const label = document.createElement('span'); label.textContent = texto; el.appendChild(label);
  const fios = Array.from({ length: 3 }, () => { const f = document.createElement('i'); f.className = 'fio'; el.appendChild(f); return f; });
  const ponto = document.createElement('i'); ponto.className = 'ponto'; el.appendChild(ponto);
  const colchete = document.createElement('i'); colchete.className = 'colchete'; el.appendChild(colchete);
  camadaEtiquetas.appendChild(el); return { el, label, fios, ponto, colchete };
}
function mostrarAnotacao(r, visivel) {
  r.el.hidden = !visivel; r.el.style.display = visivel ? 'block' : 'none';
}
function segmento(el, x, y, xx, yy) {
  Object.assign(el.style, { left: x + 'px', top: y + 'px', width: Math.hypot(xx - x, yy - y) + 'px', transform: `rotate(${Math.atan2(yy - y, xx - x)}rad)` });
}
function ligar(r, p, lado = 'left') {
  const b = r.label.getBoundingClientRect();
  const x = lado === 'right' ? b.left - 8 : lado === 'top' ? (b.left + b.right) / 2 : b.right + 8;
  const y = lado === 'top' ? b.bottom + 6 : (b.top + b.bottom) / 2;
  const cotovelo = lado === 'top' ? x : (x + p.x) / 2;
  segmento(r.fios[0], x, y, cotovelo, y); segmento(r.fios[1], cotovelo, y, cotovelo, p.y); segmento(r.fios[2], cotovelo, p.y, p.x, p.y);
  Object.assign(r.ponto.style, { left: p.x + 'px', top: p.y + 'px' });
}
const rotulos = new Map(Object.entries(OpenChordMontagem.ETIQUETAS).map(([nome, texto]) => [nome, anotacao(texto)]));
const chamadas = [
  ['buttons', 'hold · sound · mode', 'funcao_2', 'top'], ['speaker', 'speaker', 'alto_falante', 'left'], ['encoder', 'encoder', 'knob_encoder', 'left'],
  ['joystick', 'joystick changes\nthe chord', 'ky023', 'left'], ['screen', '128×64 screen', 'oled', 'right'], ['keys', 'seven chord\nkeys, I to VII', 'tecla_7', 'right'],
].map(([id, texto, nome, lado]) => ({ ...anotacao(texto), id, nome, lado }));
chamadas.forEach((r) => r.label.classList.add('callout-' + r.id));
const listasMobile = new Map();
for (const cena of OpenChordMontagem.CENAS.slice(1, -1)) {
  const ul = document.createElement('ul'); ul.className = 'etiquetas-mobile'; ul.style.visibility = 'hidden';
  for (const nome of OpenChordMontagem.etiquetas(cena.id, true)) {
    const li = document.createElement('li'); li.textContent = OpenChordMontagem.ETIQUETAS[nome]; ul.appendChild(li);
  }
  document.getElementById(cena.id).prepend(ul); listasMobile.set(cena.id, ul);
}
function atualizarEtiquetas(estado) {
  const pequeno = innerWidth < 700, jogando = tocarVisivel();
  chamadas.forEach((r) => {
    mostrarAnotacao(r, jogando && !pequeno); if (r.el.hidden) return;
    const p = projetar(r.nome); ligar(r, p, r.lado);
    r.colchete.style.display = 'none';
    if (r.id === 'buttons' || r.id === 'keys') {
      const a = projetar(r.id === 'buttons' ? 'funcao_1' : 'tecla_6'), b = projetar(r.id === 'buttons' ? 'funcao_3' : 'tecla_7');
      const s = r.colchete.style; s.display = 'block';
      if (r.id === 'buttons') Object.assign(s, { left: a.x + 'px', top: (Math.min(a.y, b.y) - 45 * innerHeight / 1024) + 'px', width: (b.x - a.x) + 'px', height: '16px', borderWidth: '1px 1px 0' });
      else {
        const caixa = new THREE.Box3();
        for (let i = 1; i <= 7; i++) caixa.union(new THREE.Box3().setFromObject(objetos.get(`tecla_${i}`).grupo));
        const topo = new THREE.Vector3(caixa.max.x, caixa.max.y, caixa.max.z).project(camera);
        const fundo = new THREE.Vector3(caixa.max.x, caixa.min.y, caixa.max.z).project(camera);
        Object.assign(s, { left: ((topo.x + 1) * innerWidth / 2 + 12) + 'px', top: ((1 - topo.y) * innerHeight / 2) + 'px', width: '18px', height: Math.max(1, (topo.y - fundo.y) * innerHeight / 2) + 'px', borderWidth: '1px 1px 1px 0' });
      }
    }
  });
  const nomes = OpenChordMontagem.etiquetasDoEstado(estado, pequeno);
  for (const [id, ul] of listasMobile) ul.style.visibility = id === estado.id && nomes.length && !jogando ? 'visible' : 'hidden';
  let y = innerHeight * .12;
  // Primeiro oculta todos; só projeta os rótulos ativos deste quadro.
  for (const r of rotulos.values()) mostrarAnotacao(r, false);
  const lista = [...rotulos].filter(([nome]) => nomes.includes(nome)).sort((a, b) => projetar(a[0]).y - projetar(b[0]).y);
  let faltam = nomes.length;
  for (const [nome, r] of lista) {
    mostrarAnotacao(r, !pequeno && !jogando && nomes.includes(nome)); if (r.el.hidden) continue;
    const p = projetar(nome), x = innerWidth - (innerWidth < 1000 ? 164 : 210);
    y = Math.max(y, Math.min(p.y, innerHeight * (pequeno ? .55 : .9) - faltam * 48)); faltam--;
    Object.assign(r.label.style, { left: x + 'px', top: y + 'px' }); y += r.label.offsetHeight + 18;
    ligar(r, p, 'right'); r.colchete.style.display = 'none';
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
  e.currentTarget.setAttribute('aria-expanded', !painel.hidden); sincronizarCampos(); solicitar();
});
document.getElementById('cores-padrao').addEventListener('click', () => { aplicarCores({ tipo: 'openchord.cores', padrao: true }); sincronizarCampos(); });
