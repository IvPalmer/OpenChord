// Apenas layout e navegação: áudio e entradas continuam nos controles existentes.
(() => {
  const $=s=>document.querySelector(s),raiz=document.documentElement,power=$('#power');
  let ativo=false,y=0,altura='',foco=null,fullscreen=false;
  const entrada=document.createElement('button');entrada.id='tela-cheia';entrada.type='button';
  const icone=sair=>`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="${sair?'M3 8h5V3m8 0v5h5M3 16h5v5m8 0v-5h5':'M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5'}"/></svg>`;
  const atualizarIcone=()=>{entrada.innerHTML=icone(ativo);entrada.setAttribute('aria-label',ativo?'Sair da tela cheia':'Tela cheia');};
  document.querySelector('.device-wrap').append(entrada);atualizarIcone();
  const avisar=()=>{if(parent!==window)parent.postMessage({tipo:'openchord.palco',ativo},'*');};
  const ajustar=()=>dispatchEvent(new Event('resize'));
  function sair(voltar=true){
    if(!ativo)return;ativo=false;atualizarIcone();raiz.classList.remove('sim-palco');document.body.style.minHeight=altura;
    dispatchEvent(new Event('blur'));avisar();ajustar();scrollTo({top:y,behavior:'instant'});foco?.focus({preventScroll:true});
    if(fullscreen&&document.fullscreenElement)document.exitFullscreen?.().catch(()=>{});fullscreen=false;
    if(voltar&&history.state?.simPalco)history.back();
  }
  entrada.addEventListener('click',()=>{
    if(ativo){sair();return;}y=scrollY;altura=document.body.style.minHeight;foco=document.activeElement;
    document.body.style.minHeight=raiz.scrollHeight+'px';history.pushState({...history.state,simPalco:true},'');
    ativo=true;atualizarIcone();raiz.classList.add('sim-palco');avisar();if(!power.classList.contains('on'))power.click();
    try{raiz.requestFullscreen?.()?.then(()=>{if(ativo)fullscreen=true;else document.exitFullscreen?.().catch(()=>{});}).catch(()=>{});}catch(_){/* Iframe sem permissão: layout fixo permanece. */}
    ajustar();$('#device').setAttribute('tabindex','-1');$('#device').focus({preventScroll:true});
  });
  addEventListener('keydown',e=>{if(ativo&&e.key==='Escape'){e.preventDefault();sair();}});
  addEventListener('popstate',()=>sair(false));
  document.addEventListener('fullscreenchange',()=>{if(ativo&&fullscreen&&!document.fullscreenElement)sair();});
  // Diagnóstico de gesto real; não escreve nem substitui mensagens do firmware.
  if(new URLSearchParams(location.search).get('perf')==='1'){
    let ultimaTecla=null;
    $('#keys').addEventListener('pointerdown',e=>{const k=e.target.closest('.key');if(k)ultimaTecla=[...$('#keys').children].indexOf(k);},true);
    window.__simPalco=()=>({ativo,ultimaTecla});
  }
})();
