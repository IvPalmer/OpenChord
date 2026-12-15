# O código do site do HiChord: simulador, Companion App e updater

2026-12-15, sessão da issue #1. Este documento resume o JavaScript que os sites do fabricante
servem a qualquer navegador. Nenhum código, arte ou dado do fabricante foi copiado para o repo;
os downloads ficaram no scratchpad da sessão.

- O simulador da home foi analisado por Claude.
- O Companion App e o updater foram analisados por um subagente e conferidos por Claude.
- Nenhum binário de firmware foi baixado.
- Não houve login.

## 1. Simulador da home (`hichord.shop`, seção `#play`)

É um script embutido de ~24 KB, sem framework. Ele toca no navegador, mas **não emula o
firmware**: é uma demonstração em Web Audio, com 3 sons e 3 modos, feita para a página de vendas.
Mesmo assim, deixa explícitas várias decisões de interação.

**Teoria e nomes:**
- **Tons:** são percorridos pelo círculo de quintas (C, G, D, A, E, B, F#, Db, Ab, Eb, Bb, F). O
  aparelho, segundo o manual, percorre os tons cromaticamente.
- **Escala maior:** `[0,2,4,5,7,9,11]`. A fundamental do grau é `(tom + escala[grau]) % 12`.
- **Grafia das notas:** usa o índice de letra (C D E F G A B) para acertar sustenidos e bemóis.
  Em mi maior, o 3º grau sai G♯ e não A♭.
- **Qualidades:** a tabela de intervalos tem 13 entradas (maior, m, dim, aug, sus2, sus4, 6, 7,
  maj7, m7, m7♭5, maj9, m9).
- **Joystick:** a tabela direção × grau é a do modo Default do manual. O explorador de acordes do
  manual traz a mesma tabela, escrita para dó maior.

**Voicing:**
- **Acorde:** posição fundamental e fechada. A fundamental fica entre G3 e F♯4: `60 + raiz`,
  menos uma oitava se passar de 66.
- **Baixo:** a fundamental duas oitavas abaixo, entre G1 e F♯2.
- **Slash:** com dois botões segurados, o primeiro vira o baixo, na mesma faixa de G1 a F♯2, e o
  nome ganha "/X".
- **Estéreo:** cada nota é um par de osciladores desafinados em ±7 cents e panoramizados em ±0,6.
  É o mesmo esquema de "6 pares estéreo" que o manual descreve para o aparelho.

**Troca de acorde ("morph"):**
- Ao mexer o joystick com o botão segurado, o script mantém as notas comuns aos dois acordes.
- Só as notas que saíram são soltas (release de 90 ms), e só as novas disparam.
- O baixo só é redisparado se mudar.

**Sons (Web Audio):**
- **FM EPiano:** portadora e moduladora na mesma frequência, com índice de 2,2·f caindo para
  0,3·f. Um transiente a 14× a frequência dura ~25 ms e imita o "tine".
- **Saw:** dente de serra com passa-baixa de envelope rápido (f·1,5 → f·10 → f·4,5).
- **Sine:** seno com 7% de 2º harmônico.
- **Saída:** reverb por convolução com resposta gerada de ruído filtrado (2,4 s) e compressor
  na saída.

**Modos:**
- **Strum:** 34 ms entre notas.
- **Arp:** uma nota a cada 125 ms (semicolcheias a 120 BPM), subindo e repetindo a fundamental
  uma oitava acima.

**Joystick na tela:**
- **Zona morta com histerese:** sai do centro com raio 0,4 e volta com 0,28.
- **Ângulo:** mantém a direção atual enquanto o desvio for menor que 30°. Fora isso, arredonda
  para o setor de 45° mais próximo.
- **Latch:** ao soltar o ponteiro depois de mover o stick (mouse ou toque), a direção fica travada
  até Esc ou um toque sem arrasto. É coisa da tela; no aparelho o joystick é momentâneo.
- **Teclado:** 1–7 tocam acordes, as setas fazem as 8 direções combinadas, Q/W/E são os três
  menus.

**Tela:** um canvas de 128×64 com fonte bitmap de 5×7 codificada numa string. O manual diz que o
OLED do aparelho tem 64×32, então a tela do simulador não reproduz a resolução real.

**Para nós:** o simulador confirma que a interação toda cabe numa tabela pequena e mostra boas
práticas a copiar como ideia: troca de acorde sem cortar notas comuns, histerese de raio e
ângulo, pares estéreo desafinados. É o modelo do nosso "Fase 0" (ver
`docs/plans/2026-12-15-plataforma.md`).

## 2. Companion App (`app.hichord.shop`)

**Estrutura:**
- É Next.js na Vercel, com backend Supabase. Login por e-mail ou Google; exigem login a biblioteca,
  a conta, a importação e a geração de som por IA (um proxy da ElevenLabs).
- `/create` abre o Studio num iframe (`/studio/index.html`).
- `/explore` lista sons da comunidade.
- `/arena` e `/learn` são páginas de "em breve".

**O Studio é o editor:**
- São 12 scripts em JS puro, sem minificação e comentados, com ~16 mil linhas. O principal é o
  `app.js`, que tem ~9 mil.
- **Não há simulador:** nenhum WASM nem AudioWorklet. É um controle remoto por Web MIDI
  (`requestMIDIAccess({sysex:true})`); todo o DSP roda no aparelho.
- O `sound-preview.js` só faz um esboço aproximado em Web Audio (um acorde de dó) para ouvir antes
  de carregar.
- As tabelas grau → acorde **não estão no app**: o aparelho calcula o acorde e devolve as notas e o
  nome por SysEx. O app só conhece os rótulos dos 5 modos do joystick, que conferem com o manual
  (`app.js`, `joystickModes`).

**Modelo de som visto pelo protocolo:**
- **Vozes:** 12 osciladores = 6 vozes (ROOT, 3RD, 5TH, BASS, EXT1, EXT2) × 2 camadas (L e R).
  Cada oscilador tem motor, fonte, pan, ganho e detune próprios, ajustados por SysEx.
- **Motores:** são 4 no protocolo: ANALOG, FM, SAMPLE e NOISE. O "híbrido" do manual é só a
  mistura de motores entre os osciladores.
- **Sons:** o enum do firmware tem 40 valores, e o app mostra 29.
- **Samples:** a do usuário tem no máximo 65.536 amostras ("~1,36 s a 48 kHz", nos comentários do
  `app.js`).
- **Bateria:** o kit do usuário tem 7 pads, e o beat tem 6 trilhas × 16 passos.

**Protocolo (USB-MIDI):**
- **SysEx:** usa o ID de fabricante `0x7D`, reservado para uso educacional/não comercial, e não um
  ID registrado.
- **Conexão:** o app procura uma porta com "hichord" no nome, manda o handshake CC 127 = 1 e pede o
  estado completo com `F0 7D 02 F7`.
- **Comandos:** há SysEx para oscilador, dump de estado, upload de sample em blocos de 150
  amostras com checksum, padrão de arp, beat, pads do kit, biblioteca de 32 slots, nome do acorde
  e um CC "embrulhado" em SysEx (`0x1C`), usado nas versões novas.
- **CCs:** cerca de 90 cobrem tom, oitava, modo do joystick, som, ADSR, filtro, todos os efeitos
  (com tipo, mix, profundidade e feedback), vocoder, escala (CC 103), voice leading (CC 104),
  inversão, baixo, modo de toque e randomize.
- **Versões:** o aparelho informa uma versão de protocolo separada do nome comercial. A Rev 3.0 é
  o protocolo 2.13.17 (RC72); `LATEST_FW = '2.13.17'` está em `app.js`.
- **Diagnóstico:** um SysEx do randomizador relata o orçamento agregado de CPU (pontos de 48) e de
  SDRAM (unidades de 15), os efeitos ligados e o motor de cada par de vozes. O firmware orça a
  carga, mas o protocolo não mostra o custo de cada voz.

## 3. Updater (`updater.hichord.shop`)

- **Gravação:** WebDFU no navegador. O usuário segura cinza + amarelo + vermelho por 5 s e escolhe
  o dispositivo "Daisy Bootloader" (VID:PID `0483:DF11`). O script grava em `0x90000000 + 0x40000`
  = `0x90040000`, depois dos 256 KiB do bootloader, na flash QSPI de 8 MiB.
- **Validação:** o `firmware-verify.js` descreve o binário como "SRAM-linked Daisy app". A pilha
  começa no topo da DTCM e o código roda nos 512 KiB de AXI SRAM. Antes de gravar, o script confere
  o sufixo DFU, a tabela de vetores, o tamanho e o SHA-256 publicado.
- **Imagens:** os binários publicados (`hichord_3.0_rc72_unified.bin` e versões antigas) têm entre
  1,3 e 3,8 MB, provavelmente com as amostras dos instrumentos. Não foram baixados.
- **Documentação:** não há "developer docs" públicos; `/developer/`, `/docs/` e `/midi/` dão 404.

**Conclusão:** o código público do updater **confirma** que o HiChord roda o bootloader do Daisy
num STM32H750 com QSPI de 8 MiB. O mesmo bootloader roda no Seed, no Seed2 DFM e no Patch SM, então a
placa exata não é conhecida, e não há declaração do fabricante.

## 4. Para o nosso projeto

1. **Dimensionamento provado:** 6 vozes × 2 camadas, efeitos com exclusão mútua e orçamento de
   CPU explícito, em um Daisy com o app rodando da SRAM.
2. **Firmware grande no Daisy:** a flash interna do H750 é pequena, então o caminho é o bootloader
   do Daisy (app na QSPI, executado na SRAM), como o HiChord faz.
3. **App companheiro:** a ideia de Web MIDI + SysEx com dump único de estado e versão de
   protocolo separada é boa. Os opcodes, layouts e nomes devem ser nossos.
4. **Harmonia própria:** o app não expõe a lógica dos acordes, então implementamos a nossa a
   partir do manual (tabelas de intervalos são fatos de teoria musical).
5. **O que não usar:** presets "factory" (`factory-presets.json`), nomes de sons, arte e binários
   do fabricante.
