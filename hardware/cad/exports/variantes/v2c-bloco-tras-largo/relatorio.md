Como a v2a, com a fileira de trás da largura do bloco (1,5 / 1 / 1,5 passo): o bloco vira um retângulo. As teclas largas 2 e 6 levam estabilizador de arame; os parafusos do quadro saem de baixo delas; o encoder perde o header em ângulo reto.

# Variante v2c-bloco-tras-largo

Externo: 127.0 × 110.5 × 30.5 mm (sem capas/joystick acima da tampa)
Cavidade: 123.0 × 106.5 × 26.5 mm; fiação: solda

Ponto mais alto (controle acima da tampa): 46.5 mm do fundo externo

## Teclas em bloco: vão, guia e regra da gaveta

- **Capas:** 19,72 × 27,34 (na fileira de trás: 29,88 × 19,72 × 29,88 de largura), passo 20,32 (base: 18,3 × 24 na frente e 18,3 × 15 atrás); topo 3,0 (frente) e 2,0 (trás) acima da tampa; borda de cima com raio 0,6; laterais do chapéu em cone de 4°; cantos com raio 1,5.
- **Vão:** 0,6 entre capas vizinhas (0,3 por lado), nas duas direções, e o mesmo entre o bloco e a borda do poço. Pelo vão aparece o topo do quadro, 0,1 abaixo da tampa e impresso em PETG preto: o contorno de cada tecla e do bloco lê como uma linha escura, sem faixa da cor da tampa.
- **Guia:** saia de 1,2 numa janela do quadro com folga 0,20 por lado. Sem divisórias, a tampa não guia mais; o quadro sobe pelo poço (ressalto) até 28,4, 0,1 abaixo do topo da tampa, e a placa desce 1,0: altura guiada L = 8,35 (base: 7,45, com a janela da tampa). Os septos de 1,2 entre janelas ficam sob os chapéus (o chapéu passa 0,5 da saia).
- **Inclinação máxima na folga:** θ = 2c/L = 0,048 rad (2,7°).
- **Excursão lateral na base do chapéu** (0,6 acima do topo da guia): c + θ·0,6 = 0,23 por capa; duas vizinhas inclinadas uma para a outra (dedo no vão): 0,46 < 0,6, sobram 0,14. O giro em Z soma 0,01 no canto. Vale também entre as fileiras (mesma guia).
- **Por que o cone:** com laterais retas o ponto mais largo seria o alto da parte reta do chapéu da frente (2,5 acima da guia): 0,32 por capa, 0,64 juntas, 0,04 além do vão: as capas se tocariam. Com 4° (> 2,7°) a lateral recua mais do que a inclinação avança.
- **Vão mínimo que a guia pede:** 2c(1 + 2·0,6/L) = 0,46 com c = 0,20. O 0,6 aguenta folga real até 0,26 por lado (inclinação 3,6°, ainda abaixo do cone). Com 0,25: 0,57 (sobram 0,03); com 0,30: 0,69, as capas se tocam. Medir a folga no teste impresso antes das 7.
- **Regra da gaveta** (μ = 0,3, estimado): e_max = L/(2μ) = 13,9 (base 12,4). Meio da borda da frente ou de trás: 13,7 (passa; base 12,0); meio da lateral: 9,9; canto: 23,5 (base 21,1), na mesma razão da base (1,69 × 1,70). No canto a capa inclina na folga, o dente de trás apoia sob o quadro e ela empurra o êmbolo como alavanca, como na base: confirmar no teste impresso.
- **Retenção:** o chapéu é mais largo que a janela, então a capa não passa por baixo como a da base. Cada uma tem 2 linguetas de 5,0 (frente e trás, fendas de 6,0) com dente de 0,6 e rampa: entra por cima com o quadro já preso, prende 0,4 sob o quadro e fica 0,3 abaixo dele em repouso. Para entrar a lingueta flexiona 0,4–0,6: 2–3 % de deformação (PETG). As linguetas de trás da fileira da frente e as da frente da de trás ficam desencontradas (10,16), então não se cruzam sob o septo.
- **Altura:** base do chapéu 0,5 acima da tampa; no fundo do curso (0,45) fica 0,15 acima do quadro. Saia 1,50 acima da placa com 0,25 de curso.
- **Chaves:** x 9,86, 30,18, 50,50, 70,82 (frente) e 20,02, 40,34, 60,66 (trás); y 13,67 e 41,61. Entre as fileiras 27,94 (11 furos) e 10,16 (4 furos): todas nos furos da placa. (Na base as fileiras ficam a 22,0, 8,66 furos: fora da grade.)
- **Folgas da placa 1,0 mais baixa:** saia da 6 a 0,90 da RJ45 em repouso e 0,45 no fundo; pontas dos terminais a 0,90 da exclusão da LiPo inchada (13).
- **Funções não apertadas.** Cada uma é guiada pela própria janela da tampa (tecla impressa com aba sob a tampa); num poço só elas perderiam a guia e pediriam um segundo quadro sobre 3 módulos separados, para ganhar 2,35 de largura por tecla (15,35 em vez de 13 no passo atual de 15,95). São botões de função de cores diferentes, alinhados com o OLED: ficam como estão.

## Teclas largas (2 e 6) e estabilizador

- **Tamanho:** 29,88 × 27,34 (1,5 passo − vão); a 4 fica com 19,72. As chaves da 2 e da 6 ficam onde já estavam (x 20,02 e 60,66), 5,08 para dentro do centro da capa.
- **Sem estabilizador trava:** da chave à lateral de fora são 20,0 (> e_max 13,9); no canto de fora, 33,7 (2,42 × e_max; nas teclas normais 1,69 ×). A lateral só passaria com μ ≤ 0,21.
- **Correção: estabilizador de arame** de aço Ø1,2 em U, por dentro da capa: barra em X a 3,0 acima da placa, presa em 2 presilhas de pressão impressas coladas na placa à frente da chave, e braços de 2,96 cujas pontas entram em furos cegos da parede da frente da capa. Montagem: o arame engata na capa, a capa desce pela janela e a barra entra nas presilhas por cima. As duas pontas descem juntas, então a capa não inclina em X e a regra da gaveta fica só em Y (13,7 < 13,9, também no canto).
- **Conta do arame** (toque de 3,0 N no meio da lateral de fora, estimativa): binário de 2,45 N nas pontas (24,5 entre elas); torção da barra 0,03 + flexão dos braços 0,00 + folgas 0,15 = 0,18 de diferença entre as pontas: inclinação de 0,4°, abaixo dos 2,7° que travam a saia no quadro.
- **Por que não as outras saídas:** chave no centro da capa cabe na 2 (x 14,94 está na grade) mas não na 6, cujo centro cai sobre a RJ45 (o corpo da chave iria até x 104,2 contra a RJ45 a partir de 100,8, e a placa é cortada ali); uma segunda chave em paralelo pede 12,7 entre centros na grade, e a capa só tem 12,3 de espaço útil, além de a da 6 cair de novo sobre a RJ45; pino ou poste guia não segura a inclinação em X (o pino inclina junto no tubo, como a saia).
- **Parafusos do quadro:** os 2 de lado da v2a (x 4 e 76, y 32) cairiam sob a 2 e a 6. Foram para trás do bloco (x 8 e 24, y 58,6: à esquerda do 33 Ω e do OLED) e para a direita do bloco (x 84,5, y 30, sobre a LiPo e antes da RJ45); os 2 da frente ficam. São 5 parafusos M2 em 3 lados do bloco; o quadro também se encaixa no poço (0,15 por lado), então fica firme. A placa ganha abas sob os postes novos.
- **Sob os cantos novos:** o canto de trás à esquerda cobre os pinos em ângulo reto e a fiação do header do encoder (x 30,5–40,5, y 51,7–64,4, z 19,3–22,5): o header sai e os 5 fios são soldados por baixo da PCB, descendo pela aresta (a placa das teclas tem um recorte de 2,5 ali). Joystick (até x 28,5 e y 46,5), torres (cantos da caixa), fileira de funções (y ≥ 75,2) e OLED (x ≥ 78,3, y ≥ 66,1) ficam fora; a aba de trás do quadro (y até 69,6) passa por cima do 33 Ω (sob a placa) e à esquerda do header do OLED; a checagem passa.
- **Profundidades:** ficam 27,34 nas duas fileiras. A da frente não pode passar de 27,8 (regra da gaveta) e as fileiras ficam a 11 furos; uma fileira de trás mais rasa, como no original, só devolveria tampa entre o bloco e a fileira de funções.

### Acordes em bloco: capas encostadas num poço só da tampa, sem divisórias (v2a, v4a)

Fontes: [projeto] parâmetro de projeto (escolha nossa); [grade] placa perfurada de 2,54: as chaves das duas fileiras caem nos furos; [omron] Omron B3F-4000 (o padrão 12 × 12 de teclas.py): curso 0,25 +0,2/−0,1, máximo 0,45

| Parâmetro | Valor | Fonte | Como | Estado |
| --- | --- | --- | --- | --- |
| `bloco.VAO` | 0.6 mm | projeto | entre capas vizinhas (0,3 por lado) e entre o bloco e a borda do poço; vale com FOLGA_GUIA ≤ 0,26 | **não verificado** |
| `bloco.PROFUNDIDADE` | 27.34 mm | grade | as duas fileiras iguais: D + vão = 27,94 = 11 furos entre as chaves; D/2 fica abaixo do limite da regra da gaveta | ok |
| `bloco.RAIO` | 1.5 mm | projeto | cantos verticais do chapéu (maior que o raio da borda de cima) | ok |
| `bloco.RAIO_TOPO` | 0.6 mm | projeto | borda de cima arredondada; 0,6 em vez de 1,2 deixa a emenda vista de cima mais fina (medida nas vistas); imprime em pé com camadas de 0,12–0,16 | ok |
| `bloco.CONICO` | 4 ° | projeto | laterais do chapéu em cone, mais que a inclinação máxima na guia: o ponto mais largo fica na base | ok |
| `bloco.SEPTO` | 1.2 mm | projeto | parede do quadro entre janelas vizinhas (3 perímetros de 0,4), escondida sob os chapéus | ok |
| `bloco.CHAPEU_BASE` | 0.5 mm | projeto | base do chapéu acima da tampa: o quadro sobe pelo poço até 0,1 abaixo do topo da tampa | ok |
| `bloco.CURSO_MAX` | 0.45 mm | omron | curso máximo da chave (0,25 + 0,2) | **não verificado** |
| `bloco.FOLGA_CURSO` | 0.15 mm | projeto | base do chapéu acima do quadro com a tecla no fundo | ok |
| `bloco.ACIMA_FRENTE` | 3 mm | projeto | topo das teclas da frente acima da tampa (base: 2,5) | ok |
| `bloco.ACIMA_TRAS` | 2 mm | projeto | topo das de trás (base: 1,5): continuam 1 abaixo das da frente | ok |
| `bloco.PLACA_BAIXA` | 1 mm | projeto | placa 1 mais baixa que na base (11,5 abaixo do topo da tampa): a saia da 6 fica 0,45 acima da RJ45 com a tecla no fundo | ok |
| `bloco.QUADRO_BORDA` | 1.5 mm | projeto | borda do quadro nos lados e atrás (a torre da frente à direita e a fiação do encoder limitam) | ok |
| `bloco.ENCAIXE` | 0.15 mm | projeto | folga por lado do ressalto do quadro no poço da tampa | **não verificado** |
| `bloco.LINGUETA` | 5 mm | projeto | largura da lingueta de encaixe (frente e trás de cada capa) | ok |
| `bloco.LINGUETA_H` | 6 mm | projeto | altura das fendas ao lado da lingueta: flexão de 0,4–0,6 com 2–3 % de deformação | ok |
| `bloco.FENDA` | 0.6 mm | projeto | largura das fendas | ok |
| `bloco.DENTE` | 0.6 mm | projeto | quanto o dente passa da saia (0,4 sob o quadro com a capa no centro); rampa de 1 embaixo | **não verificado** |
| `bloco.ESTAB_D` | 1.2 mm | projeto | arame de aço (corda de piano) do estabilizador das teclas largas | **não verificado** |
| `bloco.ESTAB_Z` | 3 mm | projeto | barra do estabilizador 3 acima da placa (presilhas de 4,2 coladas na placa) | ok |

## Checagem de folgas
- nenhuma interferência ou exclusão violada

## Peças (caixa envolvente na cavidade)
- devkit: x[34.1, 122.5] y[43.2, 100.0] z[0.7, 20.8]
- lipo: x[47.5, 114.5] y[1.5, 41.5] z[-0.0, 12.0]
- ky023: x[1.5, 28.5] y[4.5, 46.5] z[10.5, 42.5]
- usbc_painel: x[0.3, 22.8] y[9.0, 27.0] z[2.0, 6.9]
- tda1308: x[3.0, 23.0] y[28.0, 48.0] z[0.0, 8.6]
- mhcd42: x[29.5, 46.5] y[9.5, 34.5] z[0.0, 4.0]
- pcm5102: x[1.5, 33.1] y[48.5, 67.0] z[0.0, 6.6]
- chave: x[-6.0, 18.5] y[67.8, 84.2] z[2.3, 18.6]
- jack_audio: x[9.0, 20.5] y[93.1, 112.0] z[2.0, 12.0]
- jack_midi: x[21.5, 33.0] y[93.1, 112.0] z[2.0, 12.0]
- ky040: x[4.5, 30.5] y[48.5, 67.5] z[18.4, 44.5]
- funcao_1: x[31.5, 46.5] y[75.2, 100.0] z[18.6, 31.0]
- funcao_2: x[47.4, 62.4] y[75.2, 100.0] z[18.6, 31.0]
- funcao_3: x[63.4, 78.4] y[75.2, 100.0] z[18.6, 31.0]
- oled: x[78.3, 113.8] y[66.1, 99.6] z[15.1, 26.4]
- alto_falante: x[5.0, 25.0] y[68.0, 106.0] z[19.4, 26.2]
- tecla_1: x[32.5, 52.2] y[7.9, 35.4] z[18.8, 31.5]
- tecla_2: x[32.5, 62.4] y[35.8, 63.4] z[18.7, 30.5]
- tecla_3: x[52.8, 72.5] y[7.9, 35.4] z[18.8, 31.5]
- tecla_4: x[63.0, 82.7] y[35.8, 63.4] z[18.8, 30.5]
- tecla_5: x[73.1, 92.9] y[7.9, 35.4] z[18.8, 31.5]
- tecla_6: x[83.3, 113.2] y[35.8, 63.4] z[18.7, 30.5]
- tecla_7: x[93.5, 113.2] y[7.9, 35.4] z[18.8, 31.5]
- quadro_teclas: x[31.3, 119.8] y[2.0, 69.6] z[17.0, 28.4]
- chaves_teclas: x[35.8, 109.9] y[15.7, 55.6] z[13.9, 25.0]
- mux: x[29.3, 46.9] y[2.2, 42.8] z[6.8, 15.4]
- placa_teclas: x[29.0, 119.8] y[2.0, 69.6] z[9.9, 19.6]
- estab_2: x[34.6, 60.3] y[37.0, 41.2] z[17.0, 21.2]
- estab_6: x[85.4, 111.1] y[37.0, 41.2] z[17.0, 21.2]

- Fiação por solda direta nos pinos (cabos.FIACAO='solda'); `build.py --dupont` mostra o que colide com jumpers.
- Alto-falante preso sob a tampa, atrás à esquerda, tocando para cima por uma grade.
- Resistores de 1/4 W deitados sobre a placa das teclas (8 × 10 kΩ dentro das teclas altas; 2× 100 kΩ, 10 Ω e 5,1 kΩ na borda da frente); o 33 Ω 3 W sob a aresta de trás.
- Encoder na coluna da esquerda, com o eixo alinhado ao stick do joystick; funções e OLED numa fileira da largura das teclas.
- Teclas em bloco: capas com 0,6 entre vizinhas num poço só da tampa; o quadro-guia sobe pelo poço e cada capa prende nele por 2 linguetas; parafusos M2 da tampa até porcas sob a placa. Quadro em PETG preto (ou grafite): o vão entre as capas e a borda do poço leem como uma linha escura.
- Encoder sem o header em ângulo reto: os 5 fios saem por baixo da PCB, junto da aresta (a placa das teclas tem um recorte ali).
