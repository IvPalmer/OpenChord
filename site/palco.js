// Geometria pura, compartilhada pelo renderizador e pelo teste Node.
const OpenChordPalco=(()=>{
  function enquadrar(c,area,w,h,tan=Math.tan(35*Math.PI/360)){
    const retrato=h>w,pontos=[],centro=[0,1,2].map(i=>(c[i]+c[i+3])/2);
    for(const x of [c[0],c[3]])for(const y of [c[1],c[4]])for(const z of [c[2],c[5]])pontos.push(retrato?[-(y-centro[1]),x-centro[0],z-centro[2]]:[x-centro[0],y-centro[1],z-centro[2]]);
    const M=typeof module==='object'&&module.exports?require('./montagem.js'):OpenChordMontagem;
    const ajuste=M.enquadrar(pontos,tan,w/h,(area.right-area.left)/w*.95,(area.bottom-area.top)/h*.95);
    return {...ajuste,retrato,centro};
  }
  // Inverte a base projetada do aparelho, inclusive com a câmera girada.
  function eixos(dx,dy,ex,ey){const det=ex.x*ey.y-ex.y*ey.x;return Math.abs(det)<1e-8?[0,0]:[(dx*ey.y-dy*ey.x)/det,(dy*ex.x-dx*ex.y)/det];}
  return {enquadrar,eixos};
})();
if(typeof module==='object'&&module.exports)module.exports=OpenChordPalco;
