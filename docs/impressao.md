# Impressão na Bambu Lab A1 (PLA)

Projeto pronto: `hardware/cad/exports/impressao/openchord_A1_PLA.3mf` (A1, bico 0,4, Generic PLA a 220 °C, placa PEI
texturizada a 65 °C). Gerado por `hardware/cad/impressao/gerar_3mf.py` a partir dos STL de `exports/base/`. Tudo em PLA:
é o filamento que existe em casa (2026-12-19); o PETG citado no plano não é necessário.

| Placa | Peças | Cor (slot) | Tempo | PLA |
| --- | --- | --- | --- | --- |
| 1 | **Teste**: encaixes testados em 2027-01-01; falta o parafuso M2 | branco (4) | 1 h 10 | 23 g |
| 2 | Caixa | branco (4) | 2 h 30 | 81 g |
| 3 | Tampa, face para baixo | preto (3) | 1 h 10 | 29 g |
| 4 | 4 capas da frente, 3 botões (HOLD, SOM, MODO) e os 8 suportes: travas da USB-C e carga, do PCM5102, do TDA1308 e da bateria (2), bandeja dos botões, moldura da tela, travessa do alto-falante | branco (4) | 56 min | 23 g |
| 5 | Placa das chaves, 3 capas de trás, knob | preto (3) | 1 h 15 | 24 g |

**Use só o projeto atual:** em 2026-12-28 a caixa e a tampa trocaram os encaixes de porca por furos-piloto, em que o
parafuso M2 entra direto, e a placa das chaves passou a ser uma peça só, com os espaçadores, a canaleta dos fios e os
berços dos resistores. Em 2027-01-01 entraram as medidas do paquímetro e as folgas da placa de teste. Versões anteriores não
servem.

Tempos e gramas do fatiamento pelo CLI do Bambu Studio 2.9.2. Os encaixes da placa 1 já foram impressos
e testados; o teste do parafuso M2 ainda não tem resultado, e as placas 2 a 5 não foram impressas.

## Placa de teste

Os pontinhos em relevo dizem a folga: 1, 2 ou 3. Em negrito, a escolhida em 2027-01-01, que é a do modelo atual; a conta
da trava e das capas está em `docs/medicoes.md`.

| Peça | Encaixar em | 1 ponto | 2 pontos | 3 pontos | Parâmetro |
| --- | --- | --- | --- | --- | --- |
| Haste em cruz | chave Redragon | 0,10 | **0,20** | 0,30 | `chave_mx.ENCAIXE_FOLGA` |
| Furo em D | eixo do encoder | 0,10 | 0,15 | **0,20** | `knob.FOLGA_EIXO` |
| Furo quadrado (embaixo) | êmbolo do botão 12×12 | 0,10 | 0,15 | **0,20** | `tecla.FOLGA_ENCAIXE` |
| Recorte da chave | corpo da chave Redragon | 14,0 | 14,1 | **14,2** | `chave_mx.RECORTE` |

- **Parafuso M2:** três torrezinhas iguais às da caixa, com furo de 1,7 (1 ponto), 1,8 (2 pontos, o do modelo) e 1,9
  (3 pontos). Entre reto e devagar, só até encostar. Escolha o furo em que ele firma sem espanar nem trincar; se não for o
  de 2 pontos, mude `m2.PILOTO`.
- **Torres e canto da tampa:** junte o canto da tampa às duas torres, com M2 × 8 na comum e M2 × 6 na suspensa. Nesta, tire
  o suporte antes.
- **Capas inteiras:** pôr na chave e apertar no canto; não pode inclinar a ponto de prender.

O recorte de 14,2 foi uma escolha incerta. **Imprima a placa 5 antes da 4:** com a placa das chaves e as capas de trás dá para
ver se a chave trava (puxar a capa para cima) e se duas capas vizinhas raspam ao torcer, antes de gastar as quatro da frente.
Se algo não servir, mudar o parâmetro, rodar `build.py` e depois `impressao/gerar_3mf.py`.

## Knobs de teste

O knob da placa 5, com 0,20 por lado, ficou frouxo no eixo, embora a peça de 3 pontos tenha entrado justa. No modelo e no
caminho do bico os dois furos são iguais (6,4 × 4,9). O que muda é a mesa: o furo da peça de teste encosta nela, e a primeira
camada, espremida, deve fechar a boca; o do knob começa 1 mm acima. É a causa provável, não medida. A cor do PLA também
mudou (teste branco, knob preto).

`exports/impressao/knob_teste_A1_PLA.3mf` (gerado por `impressao/knob_teste.py`) traz dois knobs completos em PLA preto,
com os ajustes do atual: 31 min com o preparo, 3,4 g. Os rasgos na borda de baixo dizem a folga: **1 rasgo = 0,10** e
**2 rasgos = 0,15**. `knob.FOLGA_EIXO` continua em 0,20 até a escolha.

## Antes das placas 2 e 3

As três medidas que faltavam do KY-023 chegaram em 2027-01-01 e não mudaram a caixa nem a tampa. Falta o teste do parafuso M2
e, para a tampa, conferir até onde a capa do joystick vai inclinada (`docs/medicoes.md`, "Medidas feitas").

A caixa e a tampa têm furos para peças cujas medidas ainda não foram conferidas (`docs/medicoes.md`): DEV-KIT, OLED, KY-023,
KY-040 e conectores. Medir com as peças na mão antes de gastar as quase 4 h.
O joystick é o mais importante: a [issue #59](https://github.com/IvPalmer/OpenChord/issues/59) pode mudar a caixa e a tampa.

## Ajustes

- **Caixa:** camada 0,20, 3 paredes, 20 % giroide, aba de 5 mm contra empenamento, emenda atrás. Suporte só sob a torre
  suspensa do canto de trás à direita, por um volume que liga o suporte ali; os furos das paredes saem em ponte.
- **Tampa:** 0,20, 4 paredes, 30 %, sem suporte.
- **Capas, botões e knob:** 0,16, sólidos. **Placa das chaves:** 0,13, para dar 1,5 exato (0,2 + 10 × 0,13).
- **Gerador:** no Bambu Studio (conferido no 2.8 e no 2.9) o G-code de início da A1 mora em arquivos citados por `include` no perfil. Sem eles
  o projeto sai com um início genérico, sem calibração e a 205 °C; o gerador recusa gravar nesse caso.
