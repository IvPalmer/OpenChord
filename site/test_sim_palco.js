// Executa o layout real, com as mesmas medidas e estilos aplicados ao dispositivo.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fonte=fs.readFileSync(require('node:path').join(__dirname,'../firmware/web/app.js'),'utf8');
const trecho=fonte.slice(fonte.indexOf('  function fit() {'),fonte.indexOf('  // Dobrar ou desdobrar'));
const tampas=vm.runInNewContext(fonte.slice(fonte.indexOf('  const TAMPA ='),fonte.indexOf('  for (const T of Object.values(TAMPA))'))+'\nTAMPA');
let n=0;
for(const [w,h] of [[320,640],[390,844],[360,640],[844,390],[1440,900]])for(const teclas of [7,14]){
  const device={style:{setProperty(k,v){this[k]=v;}}},box={style:{},parentElement:{clientWidth:w}},keyEls=Array.from({length:teclas},()=>({style:{}}));
  const c={innerWidth:w,innerHeight:h,window:{},getComputedStyle:()=>({paddingLeft:'8',paddingRight:'8',paddingTop:'8',paddingBottom:'8'}),
    TAMPA:tampas,MM:4.45,variant:teclas,info:null,phone:h>w,touch:true,phoneMQ:{matches:false},keyEls,
    buildKeys(){throw Error('Resize não deve reconstruir teclas mantidas');},$:s=>s==='#device-fit'?box:device};
  vm.createContext(c);vm.runInContext(trecho+'\nfit()',c);
  const bw=parseFloat(box.style.width),bh=parseFloat(box.style.height);
  assert.ok(bw<=w && bh<=h);n++;
  if(h>w){assert.ok(parseFloat(device.style['--funcao-altura'])*bw/400>=44-1e-6);n++;assert.ok(bw/w>=.94 && bh/h>=.85);n++;
    for(const [i,k] of keyEls.entries()){
      assert.ok(parseFloat(k.style.left)+parseFloat(k.style.width)<=384.001);n++;
      assert.ok(parseFloat(k.style.top)+parseFloat(k.style.height)<=parseFloat(device.style.height)*.54-8+.001);n++;
      if(i%7%2===0){assert.ok(parseFloat(k.style.height)*bw/400/h >= (teclas===7?.30:.145));n++;}
    }
  }else{assert.ok(teclas===7?bh/h>=.90:Math.max(bh/h,bw/w)>=.94);n++;}
}
console.log(`simulador vertical: ${n} verificações, 0 falhas`);
