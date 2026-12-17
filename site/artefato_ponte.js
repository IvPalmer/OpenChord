// Instalada só no pacote: o firmware e o site continuam independentes da navegação externa.
(() => {
  const contextos = new Set();
  let encerrando = false;
  for (const nome of ['AudioContext', 'webkitAudioContext']) {
    if(!window[nome]) continue;
    window[nome] = new Proxy(window[nome], { construct(Classe, args) {
      if(encerrando) throw new Error('This view is closing');
      const ctx = Reflect.construct(Classe, args); contextos.add(ctx); return ctx;
    }});
  }
  // A saída nativa da moldura também devolve o filho ao layout normal.
  addEventListener('message', e=>{
    if(e.source!==parent || e.data?.tipo!=='openchord.sair-palco')return;
    dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));
  });
  addEventListener('message', async e => {
    if(e.source !== parent || e.data?.tipo !== 'openchord.parar') return;
    encerrando = true;
    document.querySelectorAll('audio,video').forEach(el => el.pause());
    await Promise.all([...contextos].map(ctx => ctx.state === 'closed' ? null : ctx.close().catch(() => {})));
    parent.postMessage({tipo:'openchord.parado'}, '*');
  });
})();
