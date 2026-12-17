# Issue #31 — explosão limpa e foco lateral

Branch: `claude/31-explosao-limpa`. Alteração restrita ao site.

A explosão usa envelopes CAD, com fallback para a caixa local, e folga de 12 mm.
Sem giro e com o casco parado. PASSOS orienta as camadas; precedências verticais
entre caixas têm prioridade quando o envelope agregado cruza níveis (especialmente
`porcas_fundo`). Palmer verificou a pilha de Inside no Chrome em 1440×900 e pediu
que ela fosse mantida.

O enquadramento aproximado do foco foi rejeitado na inspeção visual: ocultava a
peça e cortava o modelo no scissor. Agora a câmera centra e enquadra a caixa de
TODAS as peças, com margem de 10% por lado, usando os ângulos próprios das cenas.
Inside mantém suas poses e direção. O diagnóstico `__layout()` expõe `area` e a
projeção integral do aparelho; o verificador exige margem mínima de 9%.

Nas quatro cenas de foco, as peças selecionadas deslizam em X positivo (direita
projetada nas direções atuais), sem giro ou alteração de Z. O destino usa os
extremos das caixas das peças superiores na direção horizontal da câmera, mais
folga de 24 mm. Obstáculos no mesmo andar limitam o curso antes do contato;
nesses casos a retirada pode ser parcial. Todas as peças selecionadas são opacas
no centro da cena; as restantes conservam o esmaecimento existente.

O relógio único interpola os destinos. Ao fechar, primeiro recolhe o foco,
depois fecha em Z; o retorno percorre exatamente o mesmo caminho. Sem alterações
na roda, fontes externas de runtime, hardware, firmware/core ou firmware/web.

Validação em 2026-12-17:

- `make test`: núcleo 1698, alinhamento 171, cores 52, USB 236 e atualização 7;
  zero falhas.
- `make site`: 1502122 verificações de montagem, zero falhas; áudio e OLED passaram.
- Explosão: 34 peças não-casco, 561 pares, 1001 amostras por sentido,
  1123122 comparações sem aumento de volume de interseção.
- Focos: mais 337161 comparações de pares em 601 posições de cena, incluindo
  transições e fechamento, sem aumento de interseção.
- 5667 quadros de rolagem sintética em oito tamanhos (incluindo 1440×900), com
  movimento normal e reduzido: todas as peças dentro de areaQuadro com margem,
  1871 etiquetas exibidas, zero colisões de layout.
- Menor ângulo entre câmeras: 16,67 graus. `git diff --check` passou.
- Sem navegador/GPU neste sandbox. A nova composição ainda requer inspeção visual.

Registro remoto pendente: GitHub inacessível nesta sessão. Commit local bloqueado
pelo sandbox: não permite criar `index.lock` no diretório Git compartilhado do
worktree (`Operation not permitted`). Arquivos alterados, sem commit, merge ou
deploy. Sincronizar com a issue #31 e PR quando houver acesso.

## Rodada seguinte — órbita contínua (2026-12-17)

Palmer confirmou pilha e deslize no Chrome e informou que commitou a rodada
anterior. Nesta rodada pediu explicitamente que não fosse feito commit.

O percurso substitui as direções alternadas: azimutes internos 0, 35, 70, 105 e
140 graus; elevações 55, 40, 30, 28 e 38 graus. Hero continua perpendicular;
o fechamento retorna à vista tocável. Interpolação Hermite monotônica mantém
tangentes contínuas entre os pontos. O mesmo scroll nativo agora fornece a
posição contínua da câmera inclusive durante os patamares de texto. Não há
relógio temporal nem alteração da roda. Movimento reduzido usa poses inteiras.

A base horizontal da câmera gira no plano XY. O foco desliza nessa direção, com
curso calculado pelas caixas e limitado pela menor distância a obstáculos no
mesmo andar. Esse limite conservador vale para qualquer direção e evita saltos
na passagem por tangências; pode limitar a retirada de componentes próximos.
Mantidos o retorno do foco antes de fechar e o enquadramento de todas as peças.

Validação: make test passou (1698 núcleo, 171 alinhamento, 52 cores, 236 USB,
7 atualização). make site passou: 1548405 verificações de montagem, zero falhas;
áudio e OLED passaram. Órbita de 140 graus em 4000 amostras sem inversão ou parada
interna, tangentes contínuas; 337161 comparações de pares nas cenas, além das
1123122 da explosão. Layout: 5667 quadros, 1978 etiquetas, zero colisões, incluindo
movimento reduzido e margem integral em areaQuadro. O raio resolvido da câmera
foi conferido dos dois lados das cinco fronteiras, sem saltos acima de 0,1 mm
para uma diferença de scroll de 0,02 px. Sem navegador/GPU; inspeção visual pendente.

## Correção dos patamares (2026-12-17)

Palmer aprovou visualmente o giro no Chrome, mas o verificador real detectou
movimento da caixa projetada enquanto `posicao` permanecia constante. Removido
o recálculo da órbita pela rolagem bruta em `comporRolagem`: azimute e elevação
agora vêm exclusivamente de `interpolar(posicao)`, assim como as poses das peças.
Mantidos o percurso monotônico de 140 graus e os cortes de movimento reduzido.
O giro ocorre nas transições e fica parado nos patamares de leitura.

`site/verificar_rolagem.py` não foi alterado. O teste Node reproduz sua condição
(mudança de y, mesma pose interna, deslocamento XY da caixa <= 1 px) e também
exige igualdade exata da caixa, da posição/quaternion/projeção da câmera e das
matrizes de todas as peças. Passaram 3114 pares de quadros de patamar nos oito
tamanhos e nos dois modos de movimento. Removida a antiga asserção que exigia
giro durante os patamares.

`make test` passou: 1698 núcleo, 171 alinhamento, 52 cores, 236 USB e 7 atualização,
zero falhas. `make site` passou: 1558422 verificações, zero falhas; 5667 quadros,
1947 etiquetas, zero colisões de layout. Áudio e OLED passaram. `git diff --check`
passou. Sem navegador nesta rodada; execução do verificador no Chrome pendente.
Sem commit, conforme instrução anterior do operador.

## Polimento após aprovação da direção do PR #43 (2026-12-17)

Palmer mediu Chrome 1440×900 em DPR 1 e 2, sem quadros acima de 33 ms e p95 de
14 ms: a queixa é movimento, não desempenho. Nova orientação substitui a regra
de imobilidade nos patamares. Câmera deriva por toda a seção a partir do mesmo
scrollY nativo; texto conserva a composição existente. Mantido giro monotônico
interno de 140 graus. Verificador e teste Node agora limitam deslocamento por
scroll e variação da velocidade, em vez de exigir imobilidade.

`site/rolagem.js` implementa wheel com alvo acumulado e amortecimento exponencial
(110 ms) aplicado ao próprio documento. Sem dependência/CDN. Shift/zoom/eventos
consumidos são preservados; teclado, pointer/toque, resize, pagehide e rolagens
externas cancelam o alvo. Movimento reduzido mantém o comportamento nativo.
Testes cobrem FPS independente, convergência, cancelamento, encoder, zoom e
restauração/rolagem externa. O mecanismo de reload existente continua coberto.

Cenas de foco enquadram a união das peças selecionadas com 8 mm de contexto.
O diagnóstico `aparelho` representa essa caixa; Inside e vistas fechadas usam a
caixa completa. Renderização sem scissor; máscara CSS em gradiente mantém o
canvas transparente junto ao texto e às etiquetas. Inside ocupa 86% da área,
contra 80% das demais vistas. Folga vertical reduzida de 12 para 10 mm. As duas
placas de áudio têm níveis próprios para permitir deslize superior a 50 mm sem
bloqueio conservador por vizinhas no mesmo andar. Colisões continuam testadas.

Validação final:
- make test: 1698 núcleo, 171 alinhamento, 52 cores, 236 USB, 7 atualização;
  zero falhas.
- make site: 1554701 verificações, zero falhas; OLED/áudio passaram.
- 5667 quadros sintéticos, 2044 etiquetas, zero colisões de layout; 2400 pares
  próximos sem saltos. Amostra fina nas fronteiras: máximo de 0,287 px por pixel
  rolado e variação de 0,004 px/px².
- make artefato: arquivos, abas, recursos locais, apresentação e encerramento
  de áudio passaram.
- Sintaxe do verificador Python e git diff --check passaram.

Sem navegador/GPU nesta rodada. Máscara, zoom e sensação da roda ainda precisam
ser conferidos no Chrome real. Alterações locais sem commit, conforme instrução
anterior; este registro acompanha o trabalho do PR #43.
