const canvas = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const cena = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 1, 5000);
camera.up.set(0, 0, 1);
cena.add(new THREE.HemisphereLight(0xffead3, 0x51463e, 2));
const principal = new THREE.DirectionalLight(0xfff0df, 3);
principal.position.set(80, -130, 280);
cena.add(principal);
const contra = new THREE.DirectionalLight(0xffc4a0, 1.8);
contra.position.set(-160, 180, 190);
cena.add(contra);
const aparelho = new THREE.Group();
cena.add(aparelho);
const { PASSOS, explodir, linhaDoTempo } = OpenChordMontagem;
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
    const material = new THREE.MeshStandardMaterial({ color: cor, roughness: .62, metalness: .05, opacity: malha.a, transparent: malha.a < 1, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geometria, material);
    mesh.userData = { nome: objeto.nome, corCAD: cor.clone(), corNome: malha.c };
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
gradiente.addColorStop(0, 'rgba(0,0,0,0.65)');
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
let anterior = null;
let giro = 0;
function solicitar() {
  if (!pendente) { pendente = true; requestAnimationFrame(desenhar); }
}
function desenhar(agora) {
  pendente = false;
  const largura = innerWidth, altura = innerHeight;
  const celular = largura < 700;
  const retangulo = montagem.getBoundingClientRect();
  const p = limitar(-retangulo.top / (retangulo.height - altura));
  const introducao = retangulo.top > 0;
  const girar = introducao && !movimentoReduzido.matches && !document.hidden;
  if (girar && anterior !== null) giro += Math.min(agora - anterior, 50) * .00008;
  anterior = girar ? agora : null;
  pivo.rotation.z = introducao ? giro * limitar(retangulo.top / altura) : 0;
  atualizarExplosao(agora);
  orbita.enabled = tocarVisivel() && !grosseiro.matches;
  canvas.style.pointerEvents = tocarVisivel() ? 'auto' : 'none';
  const tempos = linhaDoTempo(p, nomes.length, 3);
  nomes.forEach((nome, i) => {
    const { grupo, deslocamento } = objetos.get(nome);
    grupo.position.fromArray(deslocamento).multiplyScalar(OpenChordMontagem.explosao(tempos[i], eUsuario));
    grupo.position.z -= curso(nome);
  });
  atualizarPivos();
  pivo.updateMatrixWorld(true);
  const caixa = new THREE.Box3().setFromObject(pivo);
  const centro = caixa.getCenter(new THREE.Vector3());
  const angulo = THREE.MathUtils.lerp(58, 20 + 38 * eUsuario, p) * Math.PI / 180;
  const direcao = new THREE.Vector3(.45 * Math.sin(angulo), -.893 * Math.sin(angulo), Math.cos(angulo)).normalize();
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
    distancia = Math.max(distancia, v.z + Math.abs(v.x) / (tangente * camera.aspect * (celular ? .90 : .55)), v.z + Math.abs(v.y) / (tangente * (celular ? .42 : .82)));
  }
  camera.position.copy(centro).addScaledVector(direcao, distancia * 1.08);
  camera.updateProjectionMatrix();
  // Desloca o centro óptico sem inclinar o modelo em direção ao texto.
  camera.projectionMatrix.elements[8] = celular ? 0 : -.40;
  camera.projectionMatrix.elements[9] = celular ? -.48 : 0;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  ajustandoOrbita = true;
  orbita.target.copy(centro);
  orbita.update();
  ajustandoOrbita = false;
  renderer.render(cena, camera);
  if (girar || animacaoExplosao) solicitar();
}
function redimensionar() {
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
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
