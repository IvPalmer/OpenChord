// Objetos temporários e medidas vivem fora do quadro para evitar coleta durante a rolagem.
const vetorProjecao=new THREE.Vector3(), pontoA={x:0,y:0}, pontoB={x:0,y:0};
const cimaCamera=new THREE.Vector3(0,1,0), centroCamera=new THREE.Vector3(), direcaoCamera=new THREE.Vector3(), auxiliar=new THREE.Vector3(), inversaCamera=new THREE.Quaternion();
const caixaAjuste=new THREE.Box3(), caixaCamera=new THREE.Box3(), caixaTotal=new THREE.Box3();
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
OpenChordMontagem.configurarExplosao(entradas.map(({nome,o})=>({nome,caixa:o.dados?.caixa??[...o.caixaLocal.min.toArray(),...o.caixaLocal.max.toArray()]})));
for(const {o} of entradas)o.deslocamento=OpenChordMontagem.explodir(o.dados);
for(const e of entradas) e.cursoChave=e.chave?`${e.chave.t}:${e.chave.i??''}`:'';
const layoutSecoes=[],layoutTextos=[];
const ordemRotulos=Array.from(rotulos), ordenarRotulos=(a,b)=>a[1].p.y-b[1].p.y;
const etiquetasDesktop=new Map();
for(const c of OpenChordMontagem.CENAS) etiquetasDesktop.set(c.id,OpenChordMontagem.etiquetas(c.id));
const anotacoesQuadro=[...chamadas,...rotulos.values()];
for(const r of anotacoesQuadro)r.caixa={left:0,right:0,top:0,bottom:0};
const textoColisao={left:0,right:0,top:0,bottom:0};
let transparente=false, medir=true, yQuadro=0;
const estadoAnimado=OpenChordMontagem.interpolar(0);
const janela={w:0,h:0,celular:false};
const rodape=document.querySelector('footer');
const elementos=[...secoesCenas,rodape];
const textos='nav,h1,h2,p:not(#ajuda-tocar),.mobile-controls,.etiquetas-mobile,.comandos-tocar,#cores-painel,small';
const areaQuadro={},retanguloAparelho={};
const areaInicio={},areaCapitulo={},areaFim={};
let alturaTotal=0,rodapeQuadro;

let retorno=Number(document.documentElement.dataset.retorno)||0;
let aguardandoFontes=retorno>0;

function medirLayout(){
  medir=false;
  if(typeof palco!=='undefined' && palco.ativo){
    const b=canvas.getBoundingClientRect();Object.assign(janela,{w:b.width,h:b.height,celular:b.height>b.width});
    renderer.setSize(b.width,b.height,false);Object.assign(areaQuadro,palco.area());return;
  }
  const hAntes=janela.h, totalAntes=alturaTotal, anteriores=layoutSecoes.slice(), rodapeAntes=rodapeQuadro;
  const y=scrollY;
  // Coordenadas CSS da própria janela, sem a barra de rolagem nem o DPR do framebuffer.
  const {width:w,height:h}=canvas.getBoundingClientRect();
  const celular=getComputedStyle(listasMobile.values().next().value).display!=='none';
  Object.assign(janela,{w,h,celular});
  layoutSecoes.length=layoutTextos.length=0;
  alturaTotal=0;
  const margem=8;
  Object.assign(areaInicio,{left:margem,right:w-margem,top:margem,bottom:h-margem});
  Object.assign(areaFim,areaInicio);
  Object.assign(areaCapitulo,areaInicio);
  if(!celular)areaCapitulo.right-=w<1000?180:230;

  // Todas as leituras precedem as escritas. Subtrair a origem do pai cancela
  // inclusive a translação do quadro anterior em uma restauração ou resize.
  for(const el of elementos){
    const pagina=el.firstElementChild, b=pagina.getBoundingClientRect();
    const s={el,pagina,absoluto:alturaTotal,height:b.height};
    alturaTotal+=b.height;
    if(el!==rodape)layoutSecoes.push(s);
    else rodapeQuadro=s;
    for(const filho of pagina.querySelectorAll(textos)){
      const r=filho.getBoundingClientRect();
      if(!r.height || !r.width)continue;
      const topo=r.top-b.top;
      layoutTextos.push({el:filho,s,left:r.left,right:r.right,topo,altura:r.height});
      if(el.id==='inicio'){
        if(filho.tagName==='NAV')areaInicio.top=r.bottom-b.top+margem;
        else areaInicio.bottom=Math.min(areaInicio.bottom,topo-margem);
      }else if(el.id==='tocar'){
        areaFim.bottom=Math.min(areaFim.bottom,topo-margem);
      }else if(el!==rodape && !celular){
        areaCapitulo.left=Math.max(areaCapitulo.left,r.right+margem);
      }
    }
  }
  if(celular)areaCapitulo.bottom=h*.45;
  for(const r of anotacoesQuadro){
    const b=r.label.getBoundingClientRect();
    r.medida={left:b.left-r.lx,top:b.top-r.ly,width:b.width,height:b.height};
  }
  let mudou=hAntes!==h;
  for(const [i,s] of [...layoutSecoes,rodapeQuadro].entries()){
    if(s.height===(anteriores[i]??rodapeAntes)?.height)continue;
    mudou=true;
    s.el.style.setProperty('--altura',s.height+'px');
  }
  document.documentElement.classList.add('sincronizado');
  renderer.setSize(w,h,false);
  if(mudou && hAntes && h && !retorno){
    // Ao crescer, a janela pode ter cortado o fim do documento antigo.
    const origem=h>hAntes && yQuadro>totalAntes-h && Math.abs(y-(totalAntes-h))<1 ? yQuadro : y;
    const destino=OpenChordMontagem.remapearRolagem(origem,anteriores,hAntes,totalAntes,layoutSecoes,h,alturaTotal);
    if(Math.abs(destino-y)>.5)scrollTo({top:destino,behavior:'instant'});
  }
}
function exibirPagina(s,corte){
  const estilo=s.pagina.style;
  // O texto continua disponível à leitura assistida.
  s.pagina.toggleAttribute('data-inativa',s.alfa===0);
  estilo.opacity=s.alfa;
  estilo.transform='translate3d(0,'+s.deslocamento+'px,0)';
  // Textos maiores que a faixa disponível passam por baixo da borda da faixa.
  s.corte=corte;
  estilo.clipPath=corte?'inset('+(corte-s.deslocamento)+'px 0 0)':'';
}
function comporQuadro(y,h,celular){
  yQuadro=Math.max(0,Math.min(y,Math.max(0,alturaTotal-h)));
  const e=OpenChordMontagem.comporRolagem(layoutSecoes,yQuadro,h,movimentoReduzido.matches,estadoAnimado);
  const ultima=layoutSecoes[layoutSecoes.length-1];
  const a=areaQuadro,base=e.posicao<1?areaInicio:areaFim;
  const t=e.coluna*e.coluna*(3-2*e.coluna);
  a.left=base.left+(areaCapitulo.left-base.left)*t;
  a.right=base.right+(areaCapitulo.right-base.right)*t;
  a.top=base.top+(areaCapitulo.top-base.top)*t;
  const fundo=Math.max(h*.28,areaFim.bottom+ultima.deslocamento);
  const inferior=base===areaInicio?base.bottom:fundo;
  a.bottom=inferior+(areaCapitulo.bottom-inferior)*t;
  for(const s of layoutSecoes){
    const corte=s===ultima?h*.28+8:celular && s!==layoutSecoes[0]?areaCapitulo.bottom+8:0;
    exibirPagina(s,corte);
  }
  rodapeQuadro.deslocamento=rodapeQuadro.absoluto-yQuadro;
  rodapeQuadro.alfa=ultima.alfa;
  exibirPagina(rodapeQuadro,h*.28+8);
  for(const r of layoutTextos){
    const topo=r.topo+r.s.deslocamento;
    r.top=Math.max(topo,r.s.corte);
    r.bottom=topo+r.altura;
    r.visivel=r.s.alfa>0 && r.bottom>r.top && r.top<h;
  }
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
  if(!desempenho.frames)desempenho.primeiroY=yQuadro;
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
let dprBaixo=false;
function ajustarDpr(ms){
  if(ms>16 && dprAtual>1)dprBaixo=true;
  quadrosLeves=ms<10?quadrosLeves+1:0;
  if(quadrosLeves>180)dprBaixo=false;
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
    renderPronto=true;redimensionar();
  }
}
function desenhar(agora){
  const inicio=performance.now();pendente=false;
  if(!renderPronto || aguardandoFontes)return;
  if(medir)medirLayout();
  const {w,h,celular}=janela;
  if(w<32 || h<64)return;
  if(retorno){
    // As alturas já estão no DOM. O próprio navegador limita e arredonda a
    // posição ao aplicar o scroll. O primeiro desenho usa o valor efetivo.
    scrollTo({top:retorno,behavior:'instant'});
    retorno=0;
    delete document.documentElement.dataset.retorno;
  }
  const y=scrollY;
  // setPixelRatio recria o framebuffer. Só trocar antes de redesenhá-lo.
  const dpr=Math.min(devicePixelRatio,dprBaixo?1:1.5);
  if(dpr!==dprAtual){dprAtual=dpr;renderer.setPixelRatio(dpr);}
  const emPalco=typeof palco!=='undefined' && palco.ativo;
  if(!emPalco)comporQuadro(y,h,celular);
  const e=emPalco?OpenChordMontagem.interpolar(6):estadoAnimado;
  if(!emPalco)atualizarExplosao(agora);
  const interativo=tocarVisivel();
  const fechamento=e.indice===layoutSecoes.length-2?e.mistura:0;
  const aberturaManual=emPalco?0:eUsuario*fechamento;
  const progresso=e.aberto+aberturaManual;
  orbita.enabled=!emPalco&&interativo&&!grosseiro.matches;canvas.style.pointerEvents=interativo?'auto':'none';
  for(const item of entradas){
    const {o,nome}=item;
    OpenChordMontagem.poseCena(e,nome,item.pose);
    if(aberturaManual)OpenChordMontagem.posePeca(progresso,nome,true,item.pose);
    const pose=item.pose;
    const curso=pressionados.get(item.cursoChave)?.size?(item.chave.t==='key'?1.5:item.chave.t==='fn'?1:0):0;
    eulerQuadro.set(pose.rx,pose.ry,pose.rz);rotacaoQuadro.setFromEuler(eulerQuadro);
    centroRotacionado.copy(item.centro).applyQuaternion(rotacaoQuadro);
    o.grupo.quaternion.copy(rotacaoQuadro);
    o.grupo.position.set(pose.x+item.centro.x-centroRotacionado.x,pose.y+item.centro.y-centroRotacionado.y,pose.z-curso+item.centro.z-centroRotacionado.z);
    for(const mesh of item.malhas){
      const foco=e.foco[nome],casco=nome==='casco'||nome==='tampa';
      const alfa=emPalco?mesh.userData.alfaCAD:mesh.userData.alfaCAD*(casco ? (transparente && fechamento>0 ? .18 : e.casco) : foco);
      mesh.material.opacity=alfa;mesh.material.transparent=alfa<.999;mesh.material.depthWrite=alfa>=.999;mesh.renderOrder=10+item.i;
      if(mesh.userData.corNome!=='screen'){
        const cor=mesh.material.color.copy(mesh.userData.corEscolhida),cinza=cor.r*.2126+cor.g*.7152+cor.b*.0722;
        tomCinza.setRGB(cinza,cinza,cinza);cor.lerp(tomCinza,(1-foco)/.7*.5);
        if(nome==='tampa')mesh.material.emissive.copy(cor).multiply(tomTampa);
      }
    }
  }
  const fechada=n=>{const g=objetos.get(n).grupo;return g.position.lengthSq()<1e-4&&Math.abs(g.quaternion.w)>.99999;};
  sombraJoy.visible=fechada('tampa')&&fechada('ky023')&&objetos.get('tampa').grupo.children.every(m=>!m.material||m.material.opacity>=.999);
  atualizarPivos();pivo.updateMatrixWorld(true);caixaTotal.makeEmpty();
  for(const item of entradas){item.box.copy(item.o.caixaLocal).applyMatrix4(item.o.grupo.matrixWorld);caixaTotal.union(item.box);}
  const caixaFoco=indice=>{const c=OpenChordMontagem.CENAS[indice];caixaCamera.makeEmpty();
    if(indice<2 || indice>5)caixaCamera.copy(caixaTotal);
    else {for(const item of entradas)if(c.pecas.includes(item.nome))caixaCamera.union(item.box);caixaCamera.expandByScalar(8);}
  };
  caixaFoco(e.indice);caixaCamera.getCenter(centroCamera);
  caixaAjuste.copy(caixaCamera);caixaFoco(e.indice+1);
  caixaCamera.min.lerp(caixaAjuste.min,1-e.mistura);caixaCamera.max.lerp(caixaAjuste.max,1-e.mistura);
  caixaCamera.getCenter(centroCamera);
  if(!emPalco)centroCamera.z+=(caixaCamera.max.z-centroCamera.z)*(1-progresso);
  const el=(e.elevacao-47*aberturaManual)*Math.PI/180,az=(e.azimute+18*aberturaManual)*Math.PI/180;
  direcaoCamera.set(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el));if(!emPalco && direcaoOrbita && fechamento)direcaoCamera.lerp(direcaoOrbita,fechamento).normalize();
  // Base da tela acompanha a órbita; no fechamento retorna à orientação tocável.
  camera.up.set(-Math.sin(az)*Math.sin(el),Math.cos(az)*Math.sin(el),Math.cos(el));
  if(e.indice===0)camera.up.lerp(cimaCamera,1-e.aberto).normalize();
  if(fechamento>.5)camera.up.lerp(cimaCamera,(fechamento-.5)*2).normalize();
  if(emPalco){direcaoCamera.set(0,0,1);camera.up.set(h>w?1:0,h>w?0:1,0);}
  camera.position.copy(centroCamera).add(direcaoCamera);camera.lookAt(centroCamera);camera.aspect=w/h;
  inversaCamera.copy(camera.quaternion).invert();const b=caixaCamera;
  let k=0,maxZ=-Infinity;
  for(let ix=0;ix<2;ix++)for(let iy=0;iy<2;iy++)for(let iz=0;iz<2;iz++){
    auxiliar.set(ix?b.max.x:b.min.x,iy?b.max.y:b.min.y,iz?b.max.z:b.min.z).sub(centroCamera).applyQuaternion(inversaCamera);
    const p=cantos[k++];p[0]=auxiliar.x;p[1]=auxiliar.y;p[2]=auxiliar.z;maxZ=Math.max(maxZ,p[2]);
  }
  const a=areaQuadro;
  const dentro=(e.indice===1?1-e.mistura:0)+(e.indice+1===1?e.mistura:0);
  const ocupacao=.8+.06*dentro;
  const fracaoX=Math.max(1,a.right-a.left)/w*ocupacao,fracaoY=Math.max(1,a.bottom-a.top)/h*ocupacao;
  const tan=Math.tan(camera.fov*Math.PI/360);let min=maxZ+1,max=min+1;
  while(max<1e7){projetarLimites(max,tan,w/h);if(limites.x1-limites.x0<=2*fracaoX&&limites.y1-limites.y0<=2*fracaoY)break;max*=2;}
  for(let i=0;i<28;i++){const d=(min+max)/2;projetarLimites(d,tan,w/h);if(limites.x1-limites.x0<=2*fracaoX&&limites.y1-limites.y0<=2*fracaoY)max=d;else min=d;}
  if(emPalco){const b=caixaCamera;max=OpenChordPalco.enquadrar([...b.min.toArray(),...b.max.toArray()],areaQuadro,w,h,tan).distancia;}
  projetarLimites(max,tan,w/h);camera.position.copy(centroCamera).addScaledVector(direcaoCamera,max);camera.far=Math.max(5000,max+1000);camera.updateProjectionMatrix();
  camera.projectionMatrix.elements[8]=(limites.x0+limites.x1)/2-((a.left+a.right)/w-1);
  camera.projectionMatrix.elements[9]=(limites.y0+limites.y1)/2-(1-(a.top+a.bottom)/h);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();camera.updateMatrixWorld(true);
  ajustandoOrbita=true;orbita.target.copy(centroCamera);ajustandoOrbita=false;
  sombra.material.opacity=1-e.aberto*.55;sombra.scale.setScalar(1+e.aberto*.15);
  renderer.setScissorTest(false);renderer.clear();renderer.render(cena,camera);
  // O canvas inteiro recebe uma máscara contínua; nenhum recorte retangular.
  // No celular a faixa cabe na margem que o enquadramento deixa, sem apagar a peça em foco.
  const faixa=Math.min(96,(a.bottom-a.top)*(1-ocupacao)/2);
  canvas.style.maskImage=celular?`linear-gradient(to bottom,transparent ${a.top}px,black ${a.top+faixa}px,black ${a.bottom-faixa}px,transparent ${a.bottom}px)`:`linear-gradient(to right,transparent ${a.left}px,black ${a.left+Math.min(220,(a.right-a.left)*.22)}px,black ${a.right-64}px,transparent ${a.right}px)`;
  canvas.style.visibility='';canvas.removeAttribute('aria-busy');
  if(!emPalco)atualizarEtiquetas(e);
  const px0=(limites.x0-camera.projectionMatrix.elements[8]+1)*w/2;
  const px1=(limites.x1-camera.projectionMatrix.elements[8]+1)*w/2;
  const py0=(1-limites.y1+camera.projectionMatrix.elements[9])*h/2;
  const py1=(1-limites.y0+camera.projectionMatrix.elements[9])*h/2;
  retanguloAparelho.left=px0;retanguloAparelho.right=px1;retanguloAparelho.top=py0;retanguloAparelho.bottom=py1;
  for(let i=0;!emPalco && i<anotacoesQuadro.length;i++){
    const r=anotacoesQuadro[i],b=r.medida;if(!r.ativa||!b){r.alfa=0;continue;}
    const c=r.caixa;c.left=b.left+r.lx;c.top=b.top+r.ly;c.right=c.left+b.width;c.bottom=c.top+b.height;
    let conflito=c.left<0||c.right>w||c.top<0||c.bottom>h||OpenChordMontagem.cruzaRetangulo(c,retanguloAparelho);
    if(typeof dica!=='undefined'&&!dica.hidden)conflito ||= OpenChordMontagem.cruzaRetangulo(c,caixaDica)||OpenChordMontagem.fioCruza(r.linha,r.trechos,caixaDica);
    for(const t of layoutTextos){
      if(t.visivel)conflito ||= OpenChordMontagem.cruzaRetangulo(c,t)||OpenChordMontagem.fioCruza(r.linha,r.trechos,t);
    }
    for(let j=0;j<i;j++){
      const o=anotacoesQuadro[j];if(!o.alfa)continue;
      conflito ||= OpenChordMontagem.cruzaRetangulo(c,o.caixa)||OpenChordMontagem.fioCruza(r.linha,r.trechos,o.caixa)||OpenChordMontagem.fioCruza(o.linha,o.trechos,c);
      for(let k=0;k<o.trechos*4;k+=4){const q=textoColisao;q.left=Math.min(o.linha[k],o.linha[k+2]);q.right=Math.max(o.linha[k],o.linha[k+2]);q.top=Math.min(o.linha[k+1],o.linha[k+3]);q.bottom=Math.max(o.linha[k+1],o.linha[k+3]);conflito ||= OpenChordMontagem.fioCruza(r.linha,r.trechos,q,2);}
    }
    r.alfa=conflito?0:e.rotulos;
    r.el.style.opacity=r.alfa;
    r.el.style.visibility=r.alfa?'visible':'hidden';
  }
  registrarQuadro(inicio,agora);
  ajustarDpr(performance.now()-inicio);
  if(animacaoExplosao)solicitar();
  if(perfLigado && !emPalco)window.__verificarQuadro?.();
}
document.getElementById('transparent').addEventListener('click',e=>{transparente=!transparente;e.currentTarget.setAttribute('aria-pressed',transparente);solicitar();});
const observador=new ResizeObserver(redimensionar);
for(const el of elementos){
  observador.observe(el.firstElementChild);
  for(const filho of el.querySelectorAll(textos))observador.observe(filho);
}
observador.observe(canvas);
addEventListener('pageshow',()=>{
  document.fonts.ready.then(()=>{
    aguardandoFontes=false;
    redimensionar();
  });
});
// O foco de teclado em links ou controles fixos não rola o documento sozinho.
addEventListener('focusin',evento=>{
  const pagina=evento.target.closest('.pagina[data-inativa]');
  if(pagina && evento.target.matches(':focus-visible'))pagina.parentElement.scrollIntoView({behavior:'instant'});
});

iniciarTelaSilenciosa();
aquecerRender().catch(e=>{document.getElementById('msg').textContent='Graphics warm-up failed: '+e.message;});

// Diagnóstico sob demanda. Só a sonda de teste mede o DOM a cada desenho.
if(perfLigado)window.__layout=()=>{
  const visible=el=>{
    if(!el.getClientRects().length)return false;
    let alfa=1;for(let n=el;n&&n.nodeType===1;n=n.parentElement){const s=getComputedStyle(n);alfa*=Number(s.opacity);if(s.display==='none'||s.visibility==='hidden'||alfa<=0)return false;}
    return true;
  };
  const rectangle=el=>{
    const b=el.getBoundingClientRect(),pagina=el.closest('.pagina');
    const recorte=pagina && getComputedStyle(pagina).clipPath.match(/^inset\(([-.\d]+)px/);
    const y=recorte?Math.max(b.top,pagina.getBoundingClientRect().top+Number(recorte[1])):b.top;
    return {x:b.left,y,w:b.width,h:b.bottom-y};
  };
  // linha contém segmentos independentes: [x1,y1,x2,y2], incluindo os colchetes.
  const etiquetas=anotacoesQuadro.filter(r=>visible(r.label)).map(r=>({texto:r.label.textContent,...rectangle(r.label),linha:Array.from(r.linha.subarray(0,r.trechos*4))})).filter(r=>r.x+r.w>0&&r.x<innerWidth&&r.y+r.h>0&&r.y<innerHeight);
  const visiveis=Array.from(document.querySelectorAll(textos+',#dica-controle')).filter(el=>visible(el)&&el.textContent.trim()).map(el=>({texto:el.textContent.trim(),...rectangle(el)})).filter(r=>r.w>0&&r.h>0&&r.y+r.h>0&&r.y<innerHeight&&r.x+r.w>0&&r.x<innerWidth);
  const b=retanguloAparelho;
  return {area:{...areaQuadro},aparelho:{x:b.left,y:b.top,w:b.right-b.left,h:b.bottom-b.top},etiquetas,textos:visiveis,
    y:yQuadro,posicao:estadoAnimado.posicao,cena:estadoAnimado.id,largura:janela.w,altura:janela.h};
};
