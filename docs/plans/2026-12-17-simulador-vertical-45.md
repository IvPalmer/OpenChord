# Issue #45 — simulador vertical redesenhado

Branch claude/45-simulador-vertical, baseada no main com #43 e #44.
Autorizado redesenho de layout em firmware/web; firmware/core, áudio e worklet
permanecem intactos. Sem entrada automática em palco.

A primeira dobra pertence ao aparelho (100dvh, padding máximo entre 8 px e
safe-area). Debug, seletor 7/14, atalhos e abas internas ficam abaixo. Header
removido; power preservado oculto; msg somente para leitor de tela. OLED preta
com indicação pequena até o primeiro framebuffer do firmware.

Vertical: largura lógica 400, altura 400 × proporção disponível H/W, limitada
entre 1,3 e 2,7. Faixas de 24% controles, 22% gestos, 54% teclas. Grade de 8 px.
OLED 2:1 com largura máxima de 58%, limitada também pelo espaço vertical;
funções em uma linha abaixo dela, com altura física mínima de 44 px. Isso
libera o canto superior direito para o ícone. Joystick/encoder têm bases de
mesmo diâmetro (até 160 unidades), sem setas no vertical. Face ferrugem sem
borda creme grossa, cantos de 12 px e teclas/botões de 8 px.

Sete teclas: três escuras em cima, quatro claras embaixo; cada oitava divide a
altura útil em 36% escuras e 64% claras, descontando os vãos. Quatorze: duas
repetições dessa grade. Critério verificado: claras >=30% da altura da viewport
com sete teclas e >=14,5% com quatorze. Teste cobre as duas variantes e usa as
dimensões reais de TAMPA. Redimensionar a mesma orientação só atualiza estilos,
sem reconstruir teclas mantidas. Desenho largo conserva geometria do CAD e
agora preenche a primeira dobra, sem o limite antigo de ampliação.

Ícone SVG de quatro cantos, alvo físico de 44 px, entra e sai do palco e muda
aria-label/desenho. Pílula eliminada. Escape, history/popstate, Fullscreen API
opcional e mensagens para a moldura seguem funcionando. As abas internas
acompanham a vista 3D para permitir voltar ao Synth fora do artefato.

Arquivos:
- firmware/web/index.html: DOM limpo, ferramentas no debug, placeholder OLED.
- firmware/web/app.js: somente geometria, posição/escala e visibilidade do aviso
  da OLED ao desenhar. Nenhuma mensagem ou regra de entrada foi modificada.
- firmware/web/style.css: primeira dobra, faixas, grade, cores e ícone.
- firmware/web/palco.js: troca botão/pílula pelo único ícone reversível.
- site/test_sim_palco.js: função fit real, duas variantes, dados TAMPA reais,
  limites das teclas, preenchimento e alvos das funções.
- site/verificar_rolagem.py: novo DOM, ausência de overflow, quatro resoluções,
  proporções, toque/acorde, ícone e restauração das abas no artefato.
- site/test_montagem.js: relógio determinístico para render simulado. Um teste
  inicial falhou por carga de CPU interferindo no DPR adaptativo; o contrato
  continua testado por ajustarDpr(20), sem depender da duração real do mock.

Validação: make test passou com 188 verificações novas de vertical, 20 de palco,
1698 núcleo, 171 alinhamento, 52 cores, 236 USB e 7 atualização, zero falhas.
make artefato passou, incluindo montagem (1554701 verificações), OLED, áudio e
empacotamento. Sintaxe JS/Python e diff --check passaram. Sem navegador: overflow
real, aparência, toque e orientação serão verificados pelo operador no Chrome.
Builds atualizados; sem commit, merge ou deploy nesta rodada.
