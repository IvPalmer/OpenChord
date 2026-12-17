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
