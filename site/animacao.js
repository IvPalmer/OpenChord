// Objetos temporários e medidas vivem fora do quadro para evitar coleta durante a rolagem.
const vetorProjecao=new THREE.Vector3(), pontoA={x:0,y:0}, pontoB={x:0,y:0};
const centroCamera=new THREE.Vector3(), direcaoCamera=new THREE.Vector3(), auxiliar=new THREE.Vector3(), inversaCamera=new THREE.Quaternion();
const caixaCamera=new THREE.Box3(), caixaTotal=new THREE.Box3(), caixaA=new THREE.Box3(), caixaB=new THREE.Box3();
const rotacaoQuadro=new THREE.Quaternion(),eulerQuadro=new THREE.Euler(),centroRotacionado=new THREE.Vector3();
const tomCinza=new THREE.Color(), tomTampa=new THREE.Color(1,.8,.75);
const cantos=Array.from({length:8},()=>new Float64Array(3));
pivo.updateMatrixWorld(true);
const inversaCache=new THREE.Matrix4();
const entradas=Array.from(objetos,([nome,o],i)=>{
  inversaCache.copy(o.grupo.matrixWorld).invert();
  o.caixaLocal=new THREE.Box3().setFromObject(o.grupo).applyMatrix4(inversaCache);
  const malhas=[];o.grupo.traverse(m=>{if(m.isMesh)malhas.push(m);});
  return {nome,o,i:nomes.indexOf(nome),malhas,pose:{},centro:o.caixaLocal.getCenter(new THREE.Vector3()),box:new THREE.Box3(),chave:OpenChordMontagem.controle(nome),cursoChave:null};
});
for(const e of entradas) e.cursoChave=e.chave?`${e.chave.t}:${e.chave.i??''}`:'';
const layoutSecoes=[],layoutTextos=[];
const ordemRotulos=Array.from(rotulos), ordenarRotulos=(a,b)=>a[1].p.y-b[1].p.y;
const etiquetasDesktop=new Map(),etiquetasCelular=new Map();
for(const c of OpenChordMontagem.CENAS){etiquetasDesktop.set(c.id,OpenChordMontagem.etiquetas(c.id));etiquetasCelular.set(c.id,OpenChordMontagem.etiquetas(c.id,true));}
const anotacoesQuadro=[...chamadas,...rotulos.values()];
for(const r of anotacoesQuadro)r.caixa={left:0,right:0,top:0,bottom:0};
const textoColisao={left:0,right:0,top:0,bottom:0};
let etiquetasAnimando=false;
const semEtiquetas=[];
function nomesEtiquetas(e,pequeno=false){return e.aberto<.5 || (e.indice===5 && e.mistura>0)?semEtiquetas:(pequeno?etiquetasCelular:etiquetasDesktop).get(e.id);}
let layoutPronto=true,scrollSuave=scrollY,scrollAlvo=scrollY,rolando=false,ultimoQuadro=0,transparente=false;
const estadoAnimado=OpenChordMontagem.interpolar(0);
function medirLayout(){
  layoutSecoes.length=0;layoutTextos.length=0;
  for(const el of secoesCenas){const r=el.getBoundingClientRect();layoutSecoes.push({id:el.id,absoluto:r.top+scrollY,top:r.top,height:r.height});}
  for(const el of document.querySelectorAll('.capitulo h2,.capitulo p,#inicio h1,#inicio > p,#inicio nav,.mobile-controls,.etiquetas-mobile,.comandos-tocar,#msg,#cores-painel,footer')){const r=el.getBoundingClientRect();if(r.height)layoutTextos.push({el,lista:el.matches?.('.etiquetas-mobile')||false,secundario:el.matches?.('.mobile-controls,.etiquetas-mobile,.footnote,#acorde-inicio')||false,left:r.left,top:r.top+scrollY,bottom:r.bottom+scrollY,right:r.right});}
  for(const r of [...rotulos.values(),...chamadas]){
    const display=r.el.style.display,visibility=r.el.style.visibility;
    const transform=r.label.style.transform;r.label.style.transform='';
    r.el.style.visibility='hidden';r.el.style.display='block';
    r.medida=r.label.getBoundingClientRect();
    r.el.style.display=display;r.el.style.visibility=visibility;r.label.style.transform=transform;
  }

}
const retanguloAparelho={left:0,top:0,right:0,bottom:0};
const areaQuadro={left:0,top:0,right:0,bottom:0};
function areaAtual(w,h,celular){
  // Corta o maior retângulo restante; usa o scroll nativo, pois é ele que move o DOM.
  const a=areaQuadro;a.left=8;a.right=w-8;a.top=8;a.bottom=h-8;
  for(const r of layoutTextos){
    if(r.secundario)continue;
    const top=r.top-scrollY-8,bottom=r.bottom-scrollY+8,left=r.left-8,right=r.right+8;
    if(bottom<=a.top||top>=a.bottom||right<=a.left||left>=a.right)continue;
    const largura=a.right-a.left,altura=a.bottom-a.top;
    const l=Math.max(0,left-a.left)*altura,rr=Math.max(0,a.right-right)*altura;
    const t=Math.max(0,top-a.top)*largura,bb=Math.max(0,a.bottom-bottom)*largura;
    const maior=Math.max(l,rr,t,bb);
    if(maior===l)a.right=Math.max(a.left+1,left);
    else if(maior===rr)a.left=Math.min(a.right-1,right);
    else if(maior===t)a.bottom=Math.max(a.top+1,top);
    else a.top=Math.min(a.bottom-1,bottom);
  }
  if(!celular && nomesEtiquetas(estadoAnimado).length && !tocarVisivel())a.right=Math.max(a.left+16,a.right-(w<1000?180:230));
}
function caixaCena(indice,destino){
  destino.makeEmpty();const pecas=OpenChordMontagem.CENAS[indice].pecas;
  for(const e of entradas)if(pecas.length?pecas.includes(e.nome):e.nome==='tampa')destino.union(e.box);
}
const limites={x0:0,x1:0,y0:0,y1:0};
function projetarLimites(d,tan,aspecto){
  limites.x0=limites.y0=Infinity;limites.x1=limites.y1=-Infinity;
  for(const p of cantos){const x=p[0]/((d-p[2])*tan*aspecto),y=p[1]/((d-p[2])*tan);limites.x0=Math.min(limites.x0,x);limites.x1=Math.max(limites.x1,x);limites.y0=Math.min(limites.y0,y);limites.y1=Math.max(limites.y1,y);}
}
let renderPronto=false,dprAtual=Math.min(devicePixelRatio,1.5),quadrosLeves=0,ultimoGap=0;
const perfLigado=new URLSearchParams(location.search).get('perf')==='1';
const tempos=new Float64Array(240),gaps=new Float64Array(240),ordenados=new Float64Array(240);
const desempenho={frames:0,meanMs:0,p95Ms:0,maxMs:0,gapP50:0,gapP95:0,gapMax:0,gapAbove33:0,drawCalls:0,dpr:dprAtual,meshCallsBeforeMerge:typeof chamadasMalhas==='undefined'?0:chamadasMalhas.antes+1,meshCallsAfterMerge:typeof chamadasMalhas==='undefined'?0:chamadasMalhas.depois+1};if(perfLigado)window.__perf=desempenho;
function registrarQuadro(inicio,agora){
  if(!perfLigado)return;
  const gap=ultimoGap?agora-ultimoGap:0;ultimoGap=agora;
  if(gap>33)desempenho.gapAbove33++;desempenho.gapMax=Math.max(desempenho.gapMax,gap);
  const i=desempenho.frames%240;tempos[i]=performance.now()-inicio;gaps[i]=gap;desempenho.frames++;
  const n=Math.min(desempenho.frames,240);let soma=0;
  for(let j=0;j<240;j++){ordenados[j]=j<n?tempos[j]:Infinity;if(j<n)soma+=tempos[j];}
  ordenados.sort();desempenho.meanMs=soma/n;desempenho.p95Ms=ordenados[Math.ceil(n*.95)-1];desempenho.maxMs=Math.max(desempenho.maxMs,ordenados[n-1]);
  for(let j=0;j<240;j++)ordenados[j]=j<n?gaps[j]:Infinity;
  ordenados.sort();desempenho.gapP50=ordenados[Math.floor((n-1)*.5)];desempenho.gapP95=ordenados[Math.ceil(n*.95)-1];
  desempenho.drawCalls=renderer.info.render.calls;desempenho.dpr=dprAtual;
  if(desempenho.frames%120===0)console.info('OpenChord perf',desempenho);
}
function ajustarDpr(ms){
  if(ms>16&&dprAtual>1){dprAtual=1;renderer.setPixelRatio(dprAtual);quadrosLeves=0;}
  else if(ms<10&&++quadrosLeves>180&&dprAtual===1){dprAtual=Math.min(devicePixelRatio,1.5);renderer.setPixelRatio(dprAtual);quadrosLeves=0;}
  else if(ms>=10)quadrosLeves=0;
}
async function aquecerRender(){
  canvas.style.visibility='hidden';canvas.setAttribute('aria-busy','true');
  const meshes=[],estados=[];cena.traverse(m=>{if(m.isMesh){meshes.push(m);estados.push({opacidade:m.material.opacity,transparente:m.material.transparent,depth:m.material.depthWrite,frustum:m.frustumCulled});m.frustumCulled=false;}});
  const cam=camera.clone();cam.position.set(0,0,700);cam.up.set(0,1,0);cam.lookAt(0,0,60);cam.updateMatrixWorld(true);
  renderer.setSize(64,64,false);renderer.setScissorTest(false);
  const poses=Array.from(objetos.values(),o=>({o,position:o.grupo.position.clone(),quaternion:o.grupo.quaternion.clone()}));
  try{
    // O framebuffer padrão mantém o mesmo tone mapping e espaço de cor do uso real.
    for(const transparente of [false,true]){
      for(const {o} of poses)if(transparente)o.grupo.position.fromArray(o.deslocamento);
      cena.updateMatrixWorld(true);
      for(const m of meshes){m.material.transparent=transparente;m.material.opacity=transparente?.3:1;m.material.depthWrite=!transparente;m.forceSinglePass=true;}
      if(renderer.compileAsync)await renderer.compileAsync(cena,cam);else renderer.compile(cena,cam);
      renderer.render(cena,cam);
    }
  }finally{
    for(const e of poses){e.o.grupo.position.copy(e.position);e.o.grupo.quaternion.copy(e.quaternion);}
    for(let i=0;i<meshes.length;i++){const m=meshes[i],e=estados[i];m.material.opacity=e.opacidade;m.material.transparent=e.transparente;m.material.depthWrite=e.depth;m.frustumCulled=e.frustum;}
    renderer.setSize(innerWidth,innerHeight,false);canvas.style.visibility='';canvas.removeAttribute('aria-busy');renderPronto=true;solicitar();
  }
}
function desenhar(agora){
  const inicio=performance.now();pendente=false;if(!renderPronto)return;
  const w=innerWidth,h=innerHeight,celular=w<700,dt=ultimoQuadro?Math.min(64,agora-ultimoQuadro):16;ultimoQuadro=agora;
  scrollSuave=movimentoReduzido.matches?scrollAlvo:scrollSuave+(scrollAlvo-scrollSuave)*(1-Math.exp(-dt/120));
  if(Math.abs(scrollSuave-scrollAlvo)<.15)scrollSuave=scrollAlvo;
  for(const s of layoutSecoes)s.top=s.absoluto-scrollSuave;
  let posicao=OpenChordMontagem.posicaoRolagem(layoutSecoes,h);
  const fimHero=layoutSecoes[0].absoluto+layoutSecoes[0].height;
  if(posicao<2){
    const d=(scrollSuave-fimHero)/h;
    const fim=(layoutSecoes[2].absoluto+layoutSecoes[2].height/2-h/2-fimHero)/h;
    posicao=d<=.5?Math.max(0,Math.min(1,(d-.25)/.25)):1+Math.min(1,(d-.5)/(fim-.5));
  }
  OpenChordMontagem.interpolar(posicao,estadoAnimado);
  const e=estadoAnimado;atualizarExplosao(agora);
  const interativo=tocarVisivel(),final=layoutSecoes[6].top<h/2;
  orbita.enabled=interativo&&!grosseiro.matches;canvas.style.pointerEvents=interativo?'auto':'none';
  for(const item of entradas){
    const {o,nome,i}=item;
    const progresso=Math.max(e.aberto,final?eUsuario:0);
    OpenChordMontagem.posePeca(progresso,nome,e.indice===5,item.pose);
    const pose=item.pose;
    const curso=pressionados.get(item.cursoChave)?.size?(item.chave.t==='key'?1.5:item.chave.t==='fn'?1:0):0;
    eulerQuadro.set(pose.rx,pose.ry,pose.rz);rotacaoQuadro.setFromEuler(eulerQuadro);
    centroRotacionado.copy(item.centro).applyQuaternion(rotacaoQuadro);
    o.grupo.quaternion.copy(rotacaoQuadro);
    o.grupo.position.set(pose.x+item.centro.x-centroRotacionado.x,pose.y+item.centro.y-centroRotacionado.y,pose.z-curso+item.centro.z-centroRotacionado.z);
    for(const mesh of item.malhas){
      const foco=e.foco[nome],casco=nome==='casco'||nome==='tampa';
      const alfa=mesh.userData.alfaCAD*(casco?(transparente&&final?.18:e.casco):foco);
      mesh.material.opacity=alfa;mesh.material.transparent=alfa<.999;mesh.material.depthWrite=alfa>=.999;mesh.renderOrder=10+item.i;
      if(mesh.userData.corNome!=='screen'){
        const cor=mesh.material.color.copy(mesh.userData.corEscolhida),cinza=cor.r*.2126+cor.g*.7152+cor.b*.0722;
        tomCinza.setRGB(cinza,cinza,cinza);cor.lerp(tomCinza,(1-foco)/.7*.5);
        if(nome==='tampa')mesh.material.emissive.copy(cor).multiply(tomTampa);
      }
    }
  }
  atualizarPivos();pivo.updateMatrixWorld(true);caixaTotal.makeEmpty();
  for(const item of entradas){item.box.copy(item.o.caixaLocal).applyMatrix4(item.o.grupo.matrixWorld);caixaTotal.union(item.box);}
  caixaCena(e.indice,caixaA);caixaCena(e.indice+1,caixaB);caixaCamera.copy(caixaA);caixaCamera.min.lerp(caixaB.min,e.mistura);caixaCamera.max.lerp(caixaB.max,e.mistura);caixaCamera.getCenter(centroCamera);
  const aberto=e.aberto>0||(final&&eUsuario>0);if(!aberto)centroCamera.z=caixaCamera.max.z;
  const el=(e.elevacao+(final?-47*eUsuario:0))*Math.PI/180,az=(e.azimute+(final?18*eUsuario:0))*Math.PI/180;
  direcaoCamera.set(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el));if(interativo&&direcaoOrbita&&final)direcaoCamera.copy(direcaoOrbita);
  camera.position.copy(centroCamera).add(direcaoCamera);camera.lookAt(centroCamera);camera.aspect=w/h;
  inversaCamera.copy(camera.quaternion).invert();const b=caixaTotal;
  let k=0,maxZ=-Infinity;
  for(let ix=0;ix<2;ix++)for(let iy=0;iy<2;iy++)for(let iz=0;iz<2;iz++){
    auxiliar.set(ix?b.max.x:b.min.x,iy?b.max.y:b.min.y,iz?b.max.z:b.min.z).sub(centroCamera).applyQuaternion(inversaCamera);
    const p=cantos[k++];p[0]=auxiliar.x;p[1]=auxiliar.y;p[2]=auxiliar.z;maxZ=Math.max(maxZ,p[2]);
  }
  areaAtual(w,h,celular);const a=areaQuadro,restrito=a.left>0||a.top>0||a.bottom<h||a.right<w;
  const fracaoX=aberto||restrito?(a.right-a.left)/w*.75:celular?.94:.463,fracaoY=aberto||restrito?(a.bottom-a.top)/h*.75:celular?.48:.562;
  const tan=Math.tan(camera.fov*Math.PI/360);let min=maxZ+1,max=min+1;
  while(true){projetarLimites(max,tan,w/h);if(limites.x1-limites.x0<=2*fracaoX&&limites.y1-limites.y0<=2*fracaoY)break;max*=2;}
  for(let i=0;i<28;i++){const d=(min+max)/2;projetarLimites(d,tan,w/h);if(limites.x1-limites.x0<=2*fracaoX&&limites.y1-limites.y0<=2*fracaoY)max=d;else min=d;}
  projetarLimites(max,tan,w/h);camera.position.copy(centroCamera).addScaledVector(direcaoCamera,max);camera.updateProjectionMatrix();
  camera.projectionMatrix.elements[8]=(limites.x0+limites.x1)/2-(aberto||restrito?(a.left+a.right)/w-1:celular?0:.087);
  camera.projectionMatrix.elements[9]=(limites.y0+limites.y1)/2-(aberto||restrito?1-(a.top+a.bottom)/h:final?.102:celular?.34:.102);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();camera.updateMatrixWorld(true);
  ajustandoOrbita=true;orbita.target.copy(centroCamera);ajustandoOrbita=false;
  sombra.material.opacity=1-e.aberto*.55;sombra.scale.setScalar(1+e.aberto*.15);
  renderer.setScissorTest(false);renderer.clear();renderer.setScissor(a.left,h-a.bottom,Math.max(0,a.right-a.left),Math.max(0,a.bottom-a.top));renderer.setScissorTest(restrito);renderer.render(cena,camera);renderer.setScissorTest(false);
  atualizarEtiquetas(e);
  // Textos secundários cedem lugar ao aparelho; os principais já limitaram a câmera.
  projetarLimites(max,tan,w/h);
  const px0=(limites.x0-camera.projectionMatrix.elements[8]+1)*w/2;
  const px1=(limites.x1-camera.projectionMatrix.elements[8]+1)*w/2;
  const py0=(1-limites.y1+camera.projectionMatrix.elements[9])*h/2;
  const py1=(1-limites.y0+camera.projectionMatrix.elements[9])*h/2;
  retanguloAparelho.left=px0;retanguloAparelho.right=px1;retanguloAparelho.top=py0;retanguloAparelho.bottom=py1;
  for(const r of layoutTextos)if(r.secundario){const colide=px0<r.right+8&&px1>r.left-8&&py0<r.bottom-scrollY+8&&py1>r.top-scrollY-8;if(colide)r.el.style.visibility='hidden';else if(!r.lista)r.el.style.visibility='';}
  etiquetasAnimando=false;
  for(let i=0;i<anotacoesQuadro.length;i++){
    const r=anotacoesQuadro[i],b=r.medida;if(r.el.hidden||!b){r.alfa=0;continue;}
    const c=r.caixa;c.left=b.left+r.lx;c.top=b.top+r.ly;c.right=c.left+b.width;c.bottom=c.top+b.height;
    let conflito=OpenChordMontagem.cruzaRetangulo(c,retanguloAparelho),perto=false;
    if(typeof dica!=='undefined'&&!dica.hidden)conflito ||= OpenChordMontagem.cruzaRetangulo(c,caixaDica)||OpenChordMontagem.fioCruza(r.linha,r.trechos,caixaDica);
    for(const t of layoutTextos){
      if(t.el.style.visibility==='hidden')continue;
      const q=textoColisao;q.left=t.left;q.right=t.right;q.top=t.top-scrollY;q.bottom=t.bottom-scrollY;
      if(q.bottom<=0||q.top>=h)continue;
      conflito ||= OpenChordMontagem.cruzaRetangulo(c,q)||OpenChordMontagem.fioCruza(r.linha,r.trechos,q);
      perto ||= OpenChordMontagem.cruzaRetangulo(c,q,40)||OpenChordMontagem.fioCruza(r.linha,r.trechos,q,40);
    }
    for(let j=0;j<i;j++){
      const o=anotacoesQuadro[j];if(o.el.hidden||o.alfa<=.05)continue;
      conflito ||= OpenChordMontagem.cruzaRetangulo(c,o.caixa)||OpenChordMontagem.fioCruza(r.linha,r.trechos,o.caixa)||OpenChordMontagem.fioCruza(o.linha,o.trechos,c);
      for(let k=0;k<o.trechos*4;k+=4){const q=textoColisao;q.left=Math.min(o.linha[k],o.linha[k+2]);q.right=Math.max(o.linha[k],o.linha[k+2]);q.top=Math.min(o.linha[k+1],o.linha[k+3]);q.bottom=Math.max(o.linha[k+1],o.linha[k+3]);conflito ||= OpenChordMontagem.fioCruza(r.linha,r.trechos,q,2);}
    }
    const alvo=perto||conflito?0:1;
    // Antecipar o fade evita atravessar texto; saltos de scroll exigem ocultação imediata.
    r.alfa=conflito||movimentoReduzido.matches?alvo:r.alfa+(alvo-r.alfa)*Math.min(1,dt/100);
    if(Math.abs(r.alfa-alvo)<.01)r.alfa=alvo;else etiquetasAnimando=true;
    r.el.style.opacity=r.alfa;
    r.el.style.visibility=r.alfa>.05?'visible':'hidden';
    if(!r.alfa)mostrarAnotacao(r,false);
  }
  registrarQuadro(inicio,agora);
  ajustarDpr(performance.now()-inicio);
  if(etiquetasAnimando||animacaoExplosao||scrollSuave!==scrollAlvo)solicitar();else ultimoGap=0;
}
document.getElementById('transparent').addEventListener('click',e=>{transparente=!transparente;e.currentTarget.setAttribute('aria-pressed',transparente);solicitar();});
redimensionar();document.fonts.ready.then(()=>{medirLayout();solicitar();});

iniciarTelaSilenciosa();
aquecerRender().catch(e=>{document.getElementById('msg').textContent='Graphics warm-up failed: '+e.message;});

// Diagnóstico sob demanda: as leituras DOM ficam fora do rAF.
if(perfLigado)window.__layout=()=>{
  const visible=el=>{
    if(!el.getClientRects().length)return false;
    let alfa=1;for(let n=el;n&&n.nodeType===1;n=n.parentElement){const s=getComputedStyle(n);alfa*=Number(s.opacity);if(s.display==='none'||s.visibility==='hidden'||alfa<=.05)return false;}
    return true;
  };
  const rectangle=el=>{const b=el.getBoundingClientRect();return {x:b.left,y:b.top,w:b.width,h:b.height};};
  // linha contém segmentos independentes: [x1,y1,x2,y2], incluindo os colchetes.
  const etiquetas=anotacoesQuadro.filter(r=>!r.el.hidden&&visible(r.label)).map(r=>({texto:r.label.textContent,...rectangle(r.label),linha:Array.from(r.linha.subarray(0,r.trechos*4))})).filter(r=>r.x+r.w>0&&r.x<innerWidth&&r.y+r.h>0&&r.y<innerHeight);
  const textos=Array.from(document.querySelectorAll('h1,h2,h3,p,nav,.mobile-controls,.etiquetas-mobile,#dica-controle,.comandos-tocar,footer small,#cores-painel')).filter(el=>visible(el)&&el.textContent.trim()).map(el=>({texto:el.textContent.trim(),...rectangle(el)})).filter(r=>r.w>0&&r.h>0&&r.y+r.h>0&&r.y<innerHeight&&r.x+r.w>0&&r.x<innerWidth);
  const b=retanguloAparelho;
  return {aparelho:{x:b.left,y:b.top,w:b.right-b.left,h:b.bottom-b.top},etiquetas,textos};
};
