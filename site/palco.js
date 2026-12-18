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
  // Dedo que desliza de uma tecla para outra: no NOTA a nova entra antes de a velha sair (legato,
  // o lead mono com glide desliza sem redisparar); nos modos de acorde a velha sai antes, para a
  // troca não virar por um instante um acorde com o baixo da outra tecla.
  function deslizar(de,para,legato,muda){if(legato){muda(para,true);muda(de,false);}else{muda(de,false);muda(para,true);}}
  return {enquadrar,eixos,deslizar};
})();
if(typeof module==='object'&&module.exports)module.exports=OpenChordPalco;
