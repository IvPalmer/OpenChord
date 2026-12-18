// Dedos nas teclas do simulador: executa o criaDedos real do app.js.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fonte=fs.readFileSync(require('node:path').join(__dirname,'../firmware/web/app.js'),'utf8');
const trecho=fonte.slice(fonte.indexOf('  function criaDedos('),fonte.indexOf('  // ------------------------------------------------------------------ fim dos dedos'));
let n=0;
function cria(nota){const c={log:[],nota};vm.createContext(c);vm.runInContext(trecho+'\nvar d=criaDedos((k,v)=>log.push((v?"+":"-")+k),()=>nota)',c);return c;}
// Deslizar de uma tecla para a vizinha solta a primeira e aperta a de baixo do dedo.
let c=cria(false);c.d.down(1,0);c.d.move(1,1);assert.deepEqual(c.log,['+0','-0','+1']);n++;
// No NOTA a nova entra antes (legato).
c=cria(true);c.d.down(1,0);c.d.move(1,1);assert.deepEqual(c.log,['+0','+1','-0']);n++;
// Fora das teclas (ou na mesma) o dedo fica com a última; soltar em qualquer lugar solta.
c=cria(false);c.d.down(1,2);c.d.move(1,-1);c.d.move(1,2);assert.deepEqual(c.log,['+2']);n++;
c.d.up(1);assert.deepEqual(c.log,['+2','-2']);n++;c.d.up(1);assert.equal(c.log.length,2);n++;
// Dois dedos independentes, cada um com a sua tecla.
c=cria(false);c.d.down(1,0);c.d.down(2,4);c.d.move(1,1);c.d.move(2,5);c.d.up(1);
assert.deepEqual(c.log,['+0','+4','-0','+1','-4','+5','-1']);n++;assert.equal(c.d.tecla(2),5);n++;
// Um dedo desliza para a tecla que o outro segura: ela só solta quando o último sair.
c=cria(false);c.d.down(1,0);c.d.down(2,1);c.d.move(1,1);c.d.up(2);assert.deepEqual(c.log,['+0','+1','-0']);n++;
c.d.up(1);assert.deepEqual(c.log.at(-1),'-1');n++;
// Trocar de desenho solta tudo.
c=cria(false);c.d.down(1,0);c.d.down(2,3);c.d.limpa();assert.deepEqual(c.log,['+0','+3','-0','-3']);n++;
// As teclas não capturam o dedo sem segui-lo, e a janela solta o dedo que sai do aparelho.
for(const t of ["addEventListener('pointerup', soltaDedo)","addEventListener('pointercancel', soltaDedo)","addEventListener('pointermove'","dedos.down(e.pointerId, k)"]){assert.ok(fonte.includes(t),t);n++;}
assert.ok(!/hold\(el, \(d\) => \{ el\.classList\.toggle\('down', d\); send\(\{ t: 'key'/.test(fonte));n++;
const css=fs.readFileSync(require('node:path').join(__dirname,'../firmware/web/style.css'),'utf8');
assert.match(css,/\.device-wrap\{user-select:none;-webkit-user-select:none;-webkit-touch-callout:none/);n++;
console.log(`dedos do simulador: ${n} verificações, 0 falhas`);
