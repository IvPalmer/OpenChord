// A posição real do documento é o único relógio do texto e do 3D.
const OpenChordRolagem = (() => {
  const amortecer=(atual,alvo,dt)=>alvo+(atual-alvo)*Math.exp(-dt/110);
  function iniciar(janela,reduzir){
    let alvo=janela.scrollY,ultimo=0,raf=0,escrito=alvo;
    const parar=()=>{if(raf)janela.cancelAnimationFrame(raf);raf=0;ultimo=0;alvo=janela.scrollY;};
    function quadro(t){
      const dt=ultimo?t-ultimo:16;ultimo=t;
      alvo=Math.max(0,Math.min(alvo,janela.document.documentElement.scrollHeight-janela.innerHeight));
      const y=amortecer(janela.scrollY,alvo,dt);
      escrito=Math.abs(alvo-y)<.5?alvo:y;
      janela.scrollTo({top:escrito,behavior:'instant'});
      // O navegador arredonda scrollY conforme o DPR.
      escrito=janela.scrollY;
      if(Math.abs(alvo-escrito)>.5)raf=janela.requestAnimationFrame(quadro);else {raf=0;ultimo=0;}
    }
    janela.addEventListener('wheel',e=>{
      if(janela.document.documentElement.classList?.contains('palco') || reduzir.matches || e.defaultPrevented || e.shiftKey || e.ctrlKey || e.metaKey || !e.deltaY)return;
      if(e.target?.closest?.('input,textarea,select,[contenteditable]'))return;
      e.preventDefault();
      if(!raf)alvo=janela.scrollY;
      alvo+=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?janela.innerHeight:1);
      alvo=Math.max(0,Math.min(alvo,janela.document.documentElement.scrollHeight-janela.innerHeight));
      if(!raf)raf=janela.requestAnimationFrame(quadro);
    },{passive:false});
    for(const tipo of ['keydown','pointerdown','touchstart','pagehide','resize'])janela.addEventListener(tipo,parar,{passive:true});
    janela.addEventListener('scroll',()=>{if(raf && Math.abs(janela.scrollY-escrito)>1)parar();},{passive:true});
    reduzir.addEventListener('change',parar);
    return parar;
  }
  return {amortecer,iniciar};
})();
if(typeof module==='object' && module.exports)module.exports=OpenChordRolagem;
