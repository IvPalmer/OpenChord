// O palco preserva os parâmetros e a rolagem da apresentação.
const palco={ativo:false,y:0,foco:null,fullscreen:false,
  area(){const b=document.getElementById('palco-livre').getBoundingClientRect();return {left:b.left,right:b.right,top:b.top,bottom:b.bottom};},
  sair(voltar=true){
    if(!this.ativo)return;
    this.ativo=false;if(parent!==window)parent.postMessage({tipo:'openchord.palco',ativo:false},'*');document.body.style.minHeight=this.altura;document.documentElement.classList.remove('palco');
    dispatchEvent(new Event('blur'));
    if(this.fullscreen && document.fullscreenElement)document.exitFullscreen?.().catch(()=>{}).finally(()=>{if(!this.ativo){scrollTo({top:this.y,behavior:'instant'});retorno=this.y;medir=true;solicitar();}});
    this.fullscreen=false;
    Object.assign(janela,this.janela);scrollTo({top:this.y,behavior:'instant'});retorno=this.y;medir=true;solicitar();this.foco?.focus({preventScroll:true});
    // No artefato a moldura devolve a altura do iframe depois desta saída; o primeiro resize reaplica a posição salva em vez de remapeá-la.
    const y=this.y,reaplicar=()=>{if(!this.ativo){retorno=y;medir=true;solicitar();}};
    addEventListener('resize',reaplicar);setTimeout(()=>removeEventListener('resize',reaplicar),800);
    if(voltar && history.state?.openchordPalco)history.back();
  },
  entrar(botao){
    if(this.ativo)return;
    this.y=scrollY;this.janela={...janela};this.foco=botao;this.altura=document.body.style.minHeight;document.body.style.minHeight=document.documentElement.scrollHeight+'px';
    // Cancela qualquer alvo de inércia antes de bloquear a página.
    dispatchEvent(new Event('pointerdown'));
    history.pushState({...history.state,openchordPalco:true},'');
    this.ativo=true;if(parent!==window)parent.postMessage({tipo:'openchord.palco',ativo:true},'*');document.documentElement.classList.add('palco');powerOn();
    try{document.documentElement.requestFullscreen?.()?.then(()=>{if(this.ativo)this.fullscreen=true;else document.exitFullscreen?.().catch(()=>{});}).catch(()=>{});}catch(_){/* Layout fixo também funciona sem Fullscreen API. */}
    medir=true;solicitar();canvas.focus({preventScroll:true});
  }
};
for(const b of document.querySelectorAll('[data-palco]'))b.addEventListener('click',e=>{e.preventDefault();palco.entrar(b);});
document.getElementById('palco-sair').addEventListener('click',()=>palco.sair());
document.getElementById('palco-som').addEventListener('click',()=>document.getElementById('power').click());
addEventListener('popstate',()=>palco.sair(false));
addEventListener('keydown',e=>{if(e.key==='Escape'&&palco.ativo){e.preventDefault();palco.sair();}});
document.addEventListener('fullscreenchange',()=>{if(palco.ativo && palco.fullscreen && !document.fullscreenElement)palco.sair();});
const sincronizarPalco=()=>{
  document.getElementById('palco-estado').textContent=[document.getElementById('acorde').textContent,document.getElementById('modo').textContent].filter(Boolean).join(' · ');
  const origem=document.getElementById('power'),b=document.getElementById('palco-som');b.textContent='♫';b.setAttribute('aria-label',origem.textContent);b.title=origem.textContent;b.setAttribute('aria-pressed',String(origem.classList.contains('on')));
};
new MutationObserver(sincronizarPalco).observe(document.getElementById('tocar'),{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['aria-pressed']});
sincronizarPalco();
window.visualViewport?.addEventListener('resize',redimensionar);
if(perfLigado)window.__palco=()=>({ativo:palco.ativo,ultimaTecla:palco.ultimaTecla,...window.__layout(),teclas:Array.from({length:7},(_,i)=>({i,...projetar(`tecla_${i+1}`)})),pressionados:[...pressionados].filter(([,v])=>v.size).map(([k])=>k)});
