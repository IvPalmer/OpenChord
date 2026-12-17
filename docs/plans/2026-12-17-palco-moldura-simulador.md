# PR #44 — tela inteira dentro da moldura do artefato

O operador autorizou mudanças mínimas de layout em firmware/web nesta rodada.
Nenhum código em firmware/core, áudio, worklet ou hardware/cad foi alterado.
A coluna externa do app Claude permanece fora do documento controlado.

## Mudanças em firmware/web, por linha

- app.js:652 reconhece a classe sim-palco; 653 usa 96% da largura apenas nesse modo;
  654 usa 96% da altura visível sem descontar header; 660 força vertical em retrato
  e horizontal em paisagem; 662 remove os limites de escala de desktop apenas no
  palco. Linhas 651, 655-659, 661 e 663-665 conservam o cálculo/aplicação existente.
- build_page.py:18 embute palco.js no HTML autossuficiente.
- index.html:198 executa esse módulo depois do app e das abas existentes.
- style.css:224 documenta o bloco; 225 esconde a pílula fora do modo; 226 bloqueia
  rolagem/overscroll/seleção/callout; 227 oculta os elementos auxiliares; 228 fixa
  e centraliza o painel; 229 remove a caixa intermediária; 230 reserva os gestos
  ao dispositivo; 231 desenha a pílula translúcida; 232 garante alvos de 44 px;
  233 coloca a pílula no topo em paisagem; 234 a torna estreita/vertical nesse caso.
- palco.js:1-4 delimitam o módulo e seu estado local; 5 cria o botão Tela cheia;
  6-8 criam a pílula; 9 comunica somente com parent quando existe iframe;
  10 pede o reenquadramento pela rotina existente; 11-16 restauram classe,
  altura, entradas, rolagem/foco, fullscreen e history na saída; 17-23 tratam o
  gesto de entrada, preservam posição, ligam áudio pelo botão existente e tentam
  fullscreen sem depender dele; 24 liga os dois botões; 25-26 refletem o estado
  de áudio; 27-29 ligam Escape, voltar e saída nativa; 30-35 adicionam somente o
  diagnóstico de toque sob ?perf=1; 36 fecha o módulo.

O encoder já calcula o centro com getBoundingClientRect e usa diferença de
ângulos. O joystick já usa o retângulo escalado, inclusive seu raio. Nenhuma
mudança nas mensagens de entrada foi necessária; multitoque existente mantido.

## Moldura e Presentation

A Presentation avisa openchord.palco na entrada e saída. A moldura aceita apenas
mensagens do contentWindow atual, esconde suas abas e fixa o iframe à viewport
inteira. Tenta fullscreen no próprio documento com fallback silencioso. A ponte
repassa Escape se a moldura sair de fullscreen nativo. A Presentation usa 95% do
lado limitante, preserva a rotação em retrato e troca a barra por pílula com som,
saída e acorde quando cabe. Em paisagem omite o acorde para liberar o canto.

build_page.py gera build/sim/index.html com o módulo embutido. build_artefato.py
já copia esse HTML para simulator.html e injeta a ponte/tema; não exigiu mudança.
As duas entradas permanecem explícitas, sem modo automático.

## Evidência e pendências

make test passou: palco 20; fit real do simulador 12; núcleo 1698; alinhamento
171; cores 52; USB 236; atualização 7. Zero falhas. make site e make artefato
passaram: montagem 1554701 verificações; OLED, áudio e empacotamento passaram.
Sintaxe JS/Python e diff --check passaram. Nenhum navegador foi aberto.

O verificador passa a recusar a Fullscreen API intencionalmente nas etapas de
palco: verifica abas ocultas e iframe integral, >=92% na Presentation e >=90%
no simulador em 390x844 e 844x390. O toque mantido espera o acorde real no DOM
de depuração, além do diagnóstico de tecla. Essas etapas Chrome aguardam o
operador. Sem commit, merge ou deploy nesta rodada.

## Diff integral de firmware/web

```diff
diff --git a/firmware/web/app.js b/firmware/web/app.js
index 2a0ed21..b34a141 100644
--- a/firmware/web/app.js
+++ b/firmware/web/app.js
@@ -649,16 +649,17 @@
   let phone = phoneMQ.matches;
   function fit() {
     const box = $('#device-fit');
-    const W = box.parentElement.clientWidth;
-    const H = (window.visualViewport ? visualViewport.height : innerHeight) - $('.top').offsetHeight - 16;
+    const palco = document.documentElement.classList.contains('sim-palco');
+    const W = palco ? innerWidth * .96 : box.parentElement.clientWidth;
+    const H = (window.visualViewport ? visualViewport.height : innerHeight) * (palco ? .96 : 1) - (palco ? 0 : $('.top').offsetHeight + 16);
     const T = TAMPA[info ? info.keymap.length : variant], ww = T.w * MM, wh = T.h * MM;
     const sTall = Math.min(W / 400, H / 760), sWide = Math.min(W / ww, H / wh);
     // Toque: o desenho que deixa os controles maiores na tela de agora (celular em pé ou deitado,
     // dobrável fechado ou aberto). Mouse: o largo, salvo em janela estreita em pé.
     const was = phone;
-    phone = touch ? sTall > sWide : phoneMQ.matches;
+    phone = palco ? innerHeight > innerWidth : touch ? sTall > sWide : phoneMQ.matches;
     if (phone !== was) buildKeys();
-    const s = Math.max(0.3, Math.min(phone ? sTall : sWide, touch ? 1.6 : 1.5));
+    const s = palco ? (phone ? sTall : sWide) : Math.max(0.3, Math.min(phone ? sTall : sWide, touch ? 1.6 : 1.5));
     $('#device').style.transform = `scale(${s})`;
     box.style.width = (phone ? 400 : ww) * s + 'px';
     box.style.height = (phone ? 760 : wh) * s + 'px';
diff --git a/firmware/web/build_page.py b/firmware/web/build_page.py
index fdd378b..9da0da8 100644
--- a/firmware/web/build_page.py
+++ b/firmware/web/build_page.py
@@ -15,6 +15,7 @@ parts = {
     "/*CSS*/": (web / "style.css").read_text(encoding="utf-8"),
     "/*CORES*/": (web / "cores.js").read_text(encoding="utf-8"),
     "/*AUDIO*/": (web / "audio.js").read_text(encoding="utf-8"),
+    "/*PALCO*/": (web / "palco.js").read_text(encoding="utf-8"),
     "/*APP*/": (web / "app.js").read_text(encoding="utf-8"),
     "__WASM__": base64.b64encode(wasm.read_bytes()).decode("ascii"),
     "__WORKLET__": json.dumps((web / "worklet.js").read_text(encoding="utf-8")),
diff --git a/firmware/web/index.html b/firmware/web/index.html
index ab9f40e..0e3c171 100644
--- a/firmware/web/index.html
+++ b/firmware/web/index.html
@@ -195,5 +195,6 @@
   mostrar(location.hash.slice(1));
 }
 </script>
+<script>/*PALCO*/</script>
 </body>
 </html>
diff --git a/firmware/web/style.css b/firmware/web/style.css
index 29ee0d6..f0bfdbc 100644
--- a/firmware/web/style.css
+++ b/firmware/web/style.css
@@ -220,3 +220,15 @@ main { display: grid; grid-template-columns: minmax(660px, 1fr) minmax(360px, 46
 #jack-fone { cursor: pointer; }
 #jack-fone.plugado { background: #c2c6cc; }
 .parafuso { position: absolute; width: 10px; height: 10px; border-radius: 50%; background: radial-gradient(circle at 40% 35%, #f4f5f7, #b5bac2); }
+
+/* Tela cheia de layout, mesmo quando o app recusa a Fullscreen API. */
+#sim-palco{display:none}
+html.sim-palco,html.sim-palco body{overflow:hidden;overscroll-behavior:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
+.sim-palco .top,.sim-palco .abas,.sim-palco #msg,.sim-palco #debug,.sim-palco #atalhos,.sim-palco #painel-3d,.sim-palco .dica{display:none!important}
+.sim-palco #painel-synth{position:fixed;inset:0;display:flex!important;align-items:center;justify-content:center;padding:0;gap:0;touch-action:none}
+.sim-palco .device-wrap{display:contents}
+.sim-palco #device{touch-action:none}
+.sim-palco #sim-palco{display:flex;position:fixed;z-index:30;right:max(8px,env(safe-area-inset-right,0px));bottom:max(8px,env(safe-area-inset-bottom,0px));border-radius:24px;padding:0 4px;background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(8px)}
+#sim-palco button{min-width:44px;min-height:44px;border:0;background:none;color:var(--text);font:inherit;font-size:12px}
+@media(orientation:landscape){.sim-palco #sim-palco{top:max(8px,env(safe-area-inset-top,0px));bottom:auto}}
+@media(orientation:landscape){.sim-palco #sim-palco{flex-direction:column;padding:0;width:44px}.sim-palco #sim-palco button{width:44px;padding:2px;font-size:10px;overflow-wrap:anywhere}}

diff --git a/firmware/web/palco.js b/firmware/web/palco.js
new file mode 100644
--- /dev/null
+++ b/firmware/web/palco.js
@@ -0,0 +1,36 @@
+// Apenas layout e navegação: áudio e entradas continuam nos controles existentes.
+(() => {
+  const $=s=>document.querySelector(s),raiz=document.documentElement,power=$('#power');
+  let ativo=false,y=0,altura='',foco=null,fullscreen=false;
+  const entrada=document.createElement('button');entrada.id='tela-cheia';entrada.textContent='Tela cheia';entrada.type='button';$('.top-actions').append(entrada);
+  const pilula=document.createElement('div');pilula.id='sim-palco';
+  pilula.innerHTML='<button type="button" id="sim-palco-som">Ligar o som</button><button type="button" id="sim-palco-sair" aria-label="Sair da tela cheia">✕</button>';
+  document.body.append(pilula);
+  const avisar=()=>{if(parent!==window)parent.postMessage({tipo:'openchord.palco',ativo},'*');};
+  const ajustar=()=>dispatchEvent(new Event('resize'));
+  function sair(voltar=true){
+    if(!ativo)return;ativo=false;raiz.classList.remove('sim-palco');document.body.style.minHeight=altura;
+    dispatchEvent(new Event('blur'));avisar();ajustar();scrollTo({top:y,behavior:'instant'});foco?.focus({preventScroll:true});
+    if(fullscreen&&document.fullscreenElement)document.exitFullscreen?.().catch(()=>{});fullscreen=false;
+    if(voltar&&history.state?.simPalco)history.back();
+  }
+  entrada.addEventListener('click',()=>{
+    if(ativo)return;y=scrollY;altura=document.body.style.minHeight;foco=document.activeElement;
+    document.body.style.minHeight=raiz.scrollHeight+'px';history.pushState({...history.state,simPalco:true},'');
+    ativo=true;raiz.classList.add('sim-palco');avisar();if(!power.classList.contains('on'))power.click();
+    try{raiz.requestFullscreen?.()?.then(()=>{if(ativo)fullscreen=true;else document.exitFullscreen?.().catch(()=>{});}).catch(()=>{});}catch(_){/* Iframe sem permissão: layout fixo permanece. */}
+    ajustar();$('#device').setAttribute('tabindex','-1');$('#device').focus({preventScroll:true});
+  });
+  $('#sim-palco-sair').addEventListener('click',()=>sair());$('#sim-palco-som').addEventListener('click',()=>power.click());
+  const sincronizar=()=>{$('#sim-palco-som').textContent=power.textContent;};
+  new MutationObserver(sincronizar).observe(power,{childList:true,characterData:true,subtree:true});sincronizar();
+  addEventListener('keydown',e=>{if(ativo&&e.key==='Escape'){e.preventDefault();sair();}});
+  addEventListener('popstate',()=>sair(false));
+  document.addEventListener('fullscreenchange',()=>{if(ativo&&fullscreen&&!document.fullscreenElement)sair();});
+  // Diagnóstico de gesto real; não escreve nem substitui mensagens do firmware.
+  if(new URLSearchParams(location.search).get('perf')==='1'){
+    let ultimaTecla=null;
+    $('#keys').addEventListener('pointerdown',e=>{const k=e.target.closest('.key');if(k)ultimaTecla=[...$('#keys').children].indexOf(k);},true);
+    window.__simPalco=()=>({ativo,ultimaTecla});
+  }
+})();
```
