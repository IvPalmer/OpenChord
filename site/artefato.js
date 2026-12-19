// Uma única página ativa evita dois motores de áudio ou dois renderizadores concorrentes.
const abas = [...document.querySelectorAll('[role="tab"]')];
const painel = document.getElementById('view');
const paginas = { presentation: 'presentation.html', simulator: 'simulator.html', '3d': 'visualizador.html', build: 'manual.html' };
let atual = '', desejada = '', quadro = null, trocando = false;
function coresAtuais() {
  try {
    const c = JSON.parse(localStorage.getItem('openchord.cores'));
    return { tipo: 'openchord.cores', ...(OpenChordCores.validar(c) || { padrao: true }) };
  } catch (_) { return { tipo: 'openchord.cores', padrao: true }; }
}
function sincronizar() { quadro?.contentWindow.postMessage(coresAtuais(), '*'); }
async function trocar() {
  if (trocando) return;
  trocando = true;
  while (atual !== desejada) {
    if (quadro) {
      const velho = quadro;
      await new Promise(resolve => {
        let timer;
        function fim() { clearTimeout(timer); removeEventListener('message', ouvir); resolve(); }
        function ouvir(e) { if (e.source === velho.contentWindow && e.data?.tipo === 'openchord.parado') fim(); }
        addEventListener('message', ouvir);
        // Uma página ainda carregando pode não ter instalado a ponte: remover o frame a encerra.
        timer = setTimeout(fim, 1500);
        velho.contentWindow.postMessage({ tipo: 'openchord.parar' }, '*');
      });
      velho.remove();
    }
    atual = desejada;
    quadro = document.createElement('iframe');
    quadro.title = abas.find(b => b.dataset.page === atual).textContent;
    quadro.src = paginas[atual] + location.search; quadro.allow = 'autoplay; midi; fullscreen'; quadro.allowFullscreen = true;
    quadro.addEventListener('load', sincronizar);
    painel.replaceChildren(quadro);
    painel.setAttribute('aria-labelledby', 'tab-' + atual);
    for (const b of abas) { const ativo = b.dataset.page === atual; b.setAttribute('aria-selected', ativo); b.tabIndex = ativo ? 0 : -1; }
  }
  trocando = false;
}
function lerHash() { desejada = Object.hasOwn(paginas, location.hash.slice(1)) ? location.hash.slice(1) : 'presentation'; trocar(); }
for (const [i,b] of abas.entries()) {
  b.addEventListener('click', () => { location.hash = b.dataset.page; });
  b.addEventListener('keydown', e => {
    const n = e.key === 'Home' ? 0 : e.key === 'End' ? abas.length-1 : e.key === 'ArrowRight' ? (i+1)%abas.length : e.key === 'ArrowLeft' ? (i+abas.length-1)%abas.length : -1;
    if(n < 0) return;
    e.preventDefault(); abas[n].focus(); location.hash = abas[n].dataset.page;
  });
}
addEventListener('hashchange', lerHash);
addEventListener('storage', e => { if(e.key === 'openchord.cores' || e.key === null) sincronizar(); });
addEventListener('message', e => {
  if(e.source !== quadro?.contentWindow) return;
  if(e.data?.tipo==='openchord.palco' && typeof e.data.ativo==='boolean'){
    document.documentElement.classList.toggle('palco-moldura',e.data.ativo);
    if(e.data.ativo){try{document.documentElement.requestFullscreen?.()?.catch(()=>{});}catch(_){/* O app pode recusar fullscreen. */}}
    else if(document.fullscreenElement)document.exitFullscreen?.().catch(()=>{});
    return;
  }
  const c = OpenChordCores.validar(e.data);
  if(!c) return;
  try { if(c.padrao) localStorage.removeItem('openchord.cores'); else localStorage.setItem('openchord.cores', JSON.stringify({tipo:'openchord.cores', ...c})); } catch (_) { /* Sem persistência, a aba continua utilizável. */ }
});
if(!Object.hasOwn(paginas, location.hash.slice(1))) history.replaceState(null, '', '#presentation');
lerHash();

document.addEventListener('fullscreenchange',()=>{
  if(!document.fullscreenElement && document.documentElement.classList.contains('palco-moldura'))quadro?.contentWindow.postMessage({tipo:'openchord.sair-palco'},'*');
});
