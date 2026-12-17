# Modo palco — issue #44

Branch `claude/44-simulador-mobile`, sobre a direção aprovada do #43.

Entrada pelo hero, comandos finais ou Play da navegação. O palco usa o mesmo
canvas, firmware e mapa multitouch, sem alterar o estado da apresentação.
Vista frontal em +Z, sem órbita nem explosão ou transparência; câmera girada com
+X para cima no retrato, deixando o joystick embaixo. Caixa completa com 4% de
margem por lado limitante. Barra inferior em retrato e lateral em paisagem.
Área livre usa safe-area; visualViewport/resize recalculam sem animação.

`palco.js` contém o enquadramento puro e a inversão dos eixos projetados.
`palco_dom.js` trata áudio, fullscreen opcional, history/popstate, Escape, saída
nativa, estado da barra e restauração da rolagem/foco. A altura do documento é
preservada enquanto main fica oculto. Saída também libera notas mantidas.
O encoder usa ângulos relativos: uma rotação da vista não muda o delta angular;
o joystick usa a base projetada no palco. Fora dele conserva o cálculo anterior.
Múltiplos pointerIds e fontes por tecla continuam independentes.

Build sem CDN: módulos embutidos por build_site.py. O iframe do artefato permite
fullscreen, mas o layout fixo funciona sem essa API ou se ela recusar.

Validação: make test passou, incluindo 20 verificações novas nas cinco resoluções
pedidas; núcleo 1698, alinhamento 171, cores 52, USB 236, atualização 7, sem falhas.
make site e make artefato passaram: montagem 1554701 verificações sem falhas;
OLED/áudio e contratos de empacotamento passaram. Sintaxe JS/Python e diff --check
passaram. Nenhum navegador aberto. A nova etapa mobile do verificador cobre
390×844 e 844×390, site e iframe, entrada, scroll, ocultação, ocupação, toque real
na tecla e restauração (paisagem parte da seção final, com scroll não zero).
Fullscreen, safe-area física, multitouch real e orientação aguardam a execução
no Chrome/aparelho pelo operador. Sem commit ou deploy nesta rodada.
