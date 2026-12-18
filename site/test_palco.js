const assert=require('node:assert/strict'),P=require('./palco.js');
let n=0;
for(const [w,h] of [[390,844],[844,390],[360,640],[640,360],[768,1024]]){
  const area={left:0,top:0,right:w,bottom:h},c=[-78,-60,-2,74,62,45];
  const e=P.enquadrar(c,area,w,h),fw=area.right-area.left,fh=area.bottom-area.top;
  const largura=(e.x1-e.x0)*w/2,altura=(e.y1-e.y0)*h/2;
  assert.ok(largura<=fw*.96 && altura<=fh*.96);n++;
  assert.ok(Math.max(largura/w,altura/h)>=.92);n++;
  assert.equal(e.retrato,h>w);n++;
  // O eixo +X vai para cima em retrato: o joystick, à esquerda, fica embaixo.
  const [x,y]=P.eixos(0,-20,{x:0,y:-20},{x:-20,y:0});assert.ok(Math.abs(x-1)<1e-9&&Math.abs(y)<1e-9);n++;
}
// Deslizar entre teclas: no NOTA a nova antes (legato), nos outros modos a velha antes.
for(const [legato,ordem] of [[true,['+3','-2']],[false,['-2','+3']]]){const log=[];P.deslizar(2,3,legato,(i,v)=>log.push((v?'+':'-')+i));assert.deepEqual(log,ordem);n++;}
const tocar=require('node:fs').readFileSync(require('node:path').join(__dirname,'tocar.js'),'utf8');
assert.ok(tocar.includes("OpenChordPalco.deslizar(de, alvo.i, d[38] === 1"));n++;
console.log(`palco: ${n} verificações de enquadramento e eixos, 0 falhas`);
