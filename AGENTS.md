# HiChord: reconstrução própria

Laboratório aberto pelo Palmer em 2026-12-15: ele quer construir a própria versão do HiChord, o
sintetizador de bolso da Pocket Audio que toca acordes. Responda em português.

- Comece por `index.md`, onde está a pesquisa já feita (especificações do original e clones
  públicos). Não refaça a pesquisa: parta dela e atualize o arquivo quando algo mudar.
- **Plataforma decidida (2026-12-16):** ESP32-P4, na placa Waveshare ESP32-P4-Module-DEV-KIT,
  que o Palmer comprou. A comparação que levou a isso está em
  `docs/plans/2026-12-15-plataforma.md`. O firmware (núcleo portátil, simulador web e camada
  ESP-IDF) está em `firmware/` e é descrito em `docs/plans/2026-12-16-firmware.md`.
- O HiChord serve de referência para o modelo de interação, não de especificação a copiar.
  "HiChord" é marca da Pocket Audio. O nome do projeto é **OpenChord** (decidido em 2026-12-16); não
  se copiam a arte, os presets nem o firmware do original.
- Não copie código dos clones sem licença (LoChord, PiChord) nem do GPL (BRKCHRD, para não prender
  o projeto à GPL). O do brickchord (MIT) só com o texto completo da licença MIT junto do código.
  Detalhes em `docs/research/2026-12-15-clones.md`.
- Clones de terceiros (`refs/`), toolchains e builds ficam fora do git. Instale toolchains em
  ambiente isolado e nada globalmente sem ele concordar.
- O CAD roda com `build/venv312/bin/python` neste Mac; o `build/venv` daqui não tem o CadQuery completo.
- Compras de componentes são decisão dele: liste com links e preços, mas não compre.
- Versionamento: repo público desde 2026-12-20 `IvPalmer/OpenChord` (este diretório; chamava `IvPalmer/hichord` até 2026-12-16, e o GitHub redireciona o nome antigo), por branch + PR. Pesquisa em
  `docs/research/`, planos em `docs/plans/`, mapa em `index.md`.
- **Licenças (2026-12-20, decisão do Palmer):** `hardware/` e `site/manual/` em CC BY-SA 4.0; o resto em MIT.
  Código ou arte de terceiros só entra se a licença dele permitir, com o aviso junto.
