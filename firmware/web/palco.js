// Apenas layout e navegação: áudio e entradas continuam nos controles existentes.
(() => {
  const $=s=>document.querySelector(s),raiz=document.documentElement,power=$('#power');
  let ativo=false,y=0,altura='',foco=null,fullscreen=false;
  const entrada=document.createElement('button');entrada.id='tela-cheia';entrada.textContent='Tela cheia';entrada.type='button';$('.top-actions').append(entrada);
  const pilula=document.createElement('div');pilula.id='sim-palco';
  pilula.innerHTML='<button type="button" id="sim-palco-som">Ligar o som</button><button type="button" id="sim-palco-sair" aria-label="Sair da tela cheia">✕</button>';
  document.body.append(pilula);
  const avisar=()=>{if(parent!==window)parent.postMessage({tipo:'openchord.palco',ativo},'*');};
  const ajustar=()=>dispatchEvent(new Event('resize'));
  function sair(voltar=true){
    if(!ativo)return;ativo=false;raiz.classList.remove('sim-palco');document.body.style.minHeight=altura;
    dispatchEvent(new Event('blur'));avisar();ajustar();scrollTo({top:y,behavior:'instant'});foco?.focus({preventScroll:true});
    if(fullscreen&&document.fullscreenElement)document.exitFullscreen?.().catch(()=>{});fullscreen=false;
    if(voltar&&history.state?.simPalco)history.back();
  }
  entrada.addEventListener('click',()=>{
    if(ativo)return;y=scrollY;altura=document.body.style.minHeight;foco=document.activeElement;
    document.body.style.minHeight=raiz.scrollHeight+'px';history.pushState({...history.state,simPalco:true},'');
    ativo=true;raiz.classList.add('sim-palco');avisar();if(!power.classList.contains('on'))power.click();
    try{raiz.requestFullscreen?.()?.then(()=>{if(ativo)fullscreen=true;else document.exitFullscreen?.().catch(()=>{});}).catch(()=>{});}catch(_){/* Iframe sem permissão: layout fixo permanece. */}
    ajustar();$('#device').setAttribute('tabindex','-1');$('#device').focus({preventScroll:true});
  });
  $('#sim-palco-sair').addEventListener('click',()=>sair());$('#sim-palco-som').addEventListener('click',()=>power.click());
  const sincronizar=()=>{$('#sim-palco-som').textContent=power.textContent;};
  new MutationObserver(sincronizar).observe(power,{childList:true,characterData:true,subtree:true});sincronizar();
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
