// Confere o pacote publicado e a troca de motor sem precisar de WebGL.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const pasta = path.resolve(__dirname, '../build/artefato');
const ler = nome => fs.readFileSync(path.join(pasta,nome),'utf8');
for(const nome of ['index.html','presentation.html','simulator.html','visualizador.html','worklet.js','artefato.css','artefato.js','artefato_ponte.js','cores.js','fontes/Sora.woff2','fontes/ZalandoSans.woff2','fontes/OverpassMono.woff2','previa/og.png','previa/icone-32.png','previa/icone-180.png']) assert(fs.statSync(path.join(pasta,nome)).size>0,nome);
const html=ler('index.html');
assert(html.includes('property="og:image" content="https://openchord.grooveops.dev/previa/og.png"'));
for(const id of ['presentation','simulator','3d','build']) assert(html.includes(`id="tab-${id}"`) && html.includes(`data-page="${id}"`));
for(const nome of ['presentation.html','simulator.html','visualizador.html','manual.html','passo-a-passo.html']) assert(ler(nome).includes('<script src="artefato_ponte.js"></script>'));
assert(ler('simulator.html').includes('class="tema-artefato"'));
assert(ler('simulator.html').includes('id="painel-synth"'));
assert(ler('visualizador.html').includes('JSON.stringify({ tipo: "openchord.cores", ...cores })'));
// O site, inclusive seu único rAF, permanece idêntico salvo a ponte de encerramento.
assert.equal(ler('presentation.html').replace('\n<script src="artefato_ponte.js"></script>',''),fs.readFileSync(path.resolve(__dirname,'../build/site/index.html'),'utf8'));
for(const nome of ['index.html','presentation.html','simulator.html','visualizador.html','manual.html','passo-a-passo.html','artefato.css']) {
  for(const m of ler(nome).matchAll(/(?:src|href)="([^"#]+)"|url\(['"]?([^)'"\s]+)/g)) {
    const ref=m[1]||m[2];if(/^(data:|blob:)/.test(ref))continue;
    if(ref.startsWith('#')) { assert(ler(nome).includes(`id="${ref.slice(1)}"`),`${nome}: ${ref}`); continue; }
    // Imports reais são locais; links informativos não carregam recursos externos.
    if(/^https?:/.test(ref)) { assert(!m[0].startsWith('src=')); continue; }
    assert(fs.existsSync(path.join(pasta,ref)),`${nome}: ${ref}`);
  }
}
(async()=>{
  let ouvir, fechados=0,pausados=0,ack=0;
  const parent={postMessage(m){assert.equal(m.tipo,'openchord.parado');assert.equal(fechados,2);ack++;}};
  class AudioContext {constructor(){this.state='running';}async close(){this.state='closed';fechados++;}}
  const janela={AudioContext};
  vm.runInNewContext(ler('artefato_ponte.js'),{window:janela,parent,document:{querySelectorAll:()=>[{pause(){pausados++;}}]},addEventListener:(tipo,fn)=>{ouvir=fn;},Set,Proxy,Reflect,Promise,Error});
  new janela.AudioContext();new janela.AudioContext();
  await ouvir({source:{},data:{tipo:'openchord.parar'}});assert.equal(fechados,0);
  await ouvir({source:parent,data:{tipo:'openchord.parar'}});
  assert.equal(ack,1);assert.equal(pausados,1);assert.throws(()=>new janela.AudioContext());
  console.log('artefato: arquivos, abas, recursos locais, apresentação intacta e encerramento de áudio passaram');
})().catch(e=>{console.error(e);process.exitCode=1;});
