// Exercita a função real de layout do simulador, sem navegador ou motor de áudio.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fonte=fs.readFileSync(require('node:path').join(__dirname,'../firmware/web/app.js'),'utf8');
const trecho=fonte.slice(fonte.indexOf('  function fit() {'),fonte.indexOf('  // Dobrar ou desdobrar'));
let n=0;
for(const [w,h] of [[390,844],[844,390],[360,640],[640,360]]){
  const device={style:{}},box={style:{},parentElement:{clientWidth:w}};
  const c={innerWidth:w,innerHeight:h,window:{},document:{documentElement:{classList:{contains:()=>true}}},
    TAMPA:{7:{w:143.78,h:116.91}},MM:4.45,variant:7,info:null,phone:false,touch:true,phoneMQ:{matches:false},
    buildKeys(){},$:s=>s==='#device-fit'?box:s==='#device'?device:{offsetHeight:100}};
  vm.createContext(c);vm.runInContext(trecho+'\nfit()',c);
  const bw=parseFloat(box.style.width),bh=parseFloat(box.style.height);
  assert.ok(bw<=w && bh<=h);n++;
  assert.ok(Math.max(bw/w,bh/h)>=.90);n++;
  assert.equal(c.phone,h>w);n++;
}
console.log(`simulador palco: ${n} verificações da função fit real, 0 falhas`);
