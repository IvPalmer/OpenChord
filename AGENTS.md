# HiChord: reconstrução própria

Laboratório aberto pelo Palmer em 2026-12-15: ele quer construir a própria versão do HiChord, o
sintetizador de bolso da Pocket Audio que toca acordes. Responda em português.

- Comece por `index.md`, onde está a pesquisa já feita (especificações do original e clones
  públicos). Não refaça a pesquisa: parta dela e atualize o arquivo quando algo mudar.
- **Decisão pendente:** a plataforma ainda não foi escolhida. As opções são hardware próprio com
  Daisy Seed, outro MCU (ESP32-P4, RP2040) ou só software (web, TrimUI Brick). Não comece a
  implementar antes de ele decidir.
- O HiChord serve de referência para o modelo de interação, não de especificação a copiar.
  "HiChord" é marca da Pocket Audio: se o projeto for publicado, ele precisa de outro nome, e não
  se copiam a arte, os presets nem o firmware do original.
- Clones de terceiros (`refs/`), toolchains e builds ficam fora do git. Instale toolchains em
  ambiente isolado e nada globalmente sem ele concordar.
- Compras de componentes são decisão dele: liste com links e preços, mas não compre.
- Versionamento: ainda não há. O padrão do lab é versionar em
  `~/Dev/lab/grimoire/lab/<projeto>/` (repo privado `IvPalmer/Grimoire`), por branch + PR.
