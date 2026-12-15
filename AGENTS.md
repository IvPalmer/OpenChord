# HiChord: reconstrução própria

Laboratório aberto pelo Palmer em 2026-12-15: ele quer construir a própria versão do HiChord, o
sintetizador de bolso da Pocket Audio que toca acordes. Responda em português.

- Comece por `index.md`, onde está a pesquisa já feita (especificações do original e clones
  públicos). Não refaça a pesquisa: parta dela e atualize o arquivo quando algo mudar.
- **Decisão pendente:** a plataforma ainda não foi escolhida. As opções e a recomendação estão em
  `docs/plans/2026-12-15-plataforma.md`. Não comece a implementar antes de ele decidir.
- O HiChord serve de referência para o modelo de interação, não de especificação a copiar.
  "HiChord" é marca da Pocket Audio: se o projeto for publicado, ele precisa de outro nome, e não
  se copiam a arte, os presets nem o firmware do original.
- Não copie código dos clones sem licença (LoChord, PiChord) nem do GPL (BRKCHRD, para não prender
  o projeto à GPL). O do brickchord (MIT) só com o texto completo da licença MIT junto do código.
  Detalhes em `docs/research/2026-12-15-clones.md`.
- Clones de terceiros (`refs/`), toolchains e builds ficam fora do git. Instale toolchains em
  ambiente isolado e nada globalmente sem ele concordar.
- Compras de componentes são decisão dele: liste com links e preços, mas não compre.
- Versionamento: repo privado `IvPalmer/hichord` (este diretório), por branch + PR. Pesquisa em
  `docs/research/`, planos em `docs/plans/`, mapa em `index.md`.
