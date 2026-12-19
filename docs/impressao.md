# Impressão na Bambu Lab A1 (PLA)

Projeto pronto: `hardware/cad/exports/impressao/openchord_A1_PLA.3mf` (A1, bico 0,4, Generic PLA a 220 °C, placa PEI
texturizada a 65 °C). Gerado por `hardware/cad/impressao/gerar_3mf.py` a partir dos STL de `exports/base/`. Tudo em PLA:
é o filamento que existe em casa (2026-12-19); o PETG citado no plano não é necessário.

| Placa | Peças | Cor (slot) | Tempo | PLA |
| --- | --- | --- | --- | --- |
| 1 | **Teste**, imprimir primeiro | branco (4) | 1 h 06 | 21 g |
| 2 | Caixa | branco (4) | 2 h 30 | 79 g |
| 3 | Tampa, face para baixo | preto (3) | 1 h 10 | 28 g |
| 4 | 4 capas da frente, 3 botões (HOLD, SOM, MODO) e os 8 suportes: travas da USB-C e carga, do PCM5102, do TDA1308 e da bateria (2), bandeja dos botões, moldura da tela, travessa do alto-falante | branco (4) | 57 min | 23 g |
| 5 | Placa das chaves, 3 capas de trás, knob, 4 espaçadores | preto (3) | 53 min | 17 g |

**Versões anteriores a 2026-12-19 não servem:** a caixa cresceu 3 mm, o knob ficou mais alto (o eixo não é cortado) e entraram os
suportes. Só a placa de teste antiga continua válida.

Tempos e gramas do fatiamento pelo CLI do Bambu Studio 2.9.2. Nada foi impresso ainda.

## Placa de teste

Os pontinhos em relevo dizem a folga: 1, 2 ou 3.

| Peça | Encaixar em | 1 ponto (modelo atual) | 2 pontos | 3 pontos | Parâmetro |
| --- | --- | --- | --- | --- | --- |
| Haste em cruz | chave Redragon | 0,10 | 0,20 | 0,30 | `chave_mx.ENCAIXE_FOLGA` |
| Furo em D | eixo do encoder | 0,10 | 0,15 | 0,20 | `knob.FOLGA_EIXO` |
| Furo quadrado (embaixo) | êmbolo do botão 12×12 | 0,10 | 0,15 | 0,20 | `tecla.FOLGA_ENCAIXE` |
| Recorte da chave | corpo da chave Redragon | 14,0 | 14,1 | 14,2 | recorte em `parts/teclas.py` |

- **Torres e canto da tampa:** porca M2 no rasgo, parafuso M2 × 6. A porca não pode girar nem o plástico trincar. Na torre
  suspensa, tirar o suporte antes.
- **Capas inteiras:** pôr na chave e apertar no canto; não pode inclinar a ponto de prender.

Se alguma folga diferente de 1 ponto ficar melhor, mudar o parâmetro, rodar `build.py` e depois `impressao/gerar_3mf.py`.

## Antes das placas 2 e 3

A caixa e a tampa têm furos para peças cujas medidas ainda não foram conferidas (`docs/medicoes.md`): DEV-KIT, OLED, KY-023,
KY-040 e conectores. Medir com as peças na mão antes de gastar as quase 4 h.

## Ajustes

- **Caixa:** camada 0,20, 3 paredes, 20 % giroide, aba de 5 mm contra empenamento, emenda atrás. Suporte só sob a torre
  suspensa do canto de trás à direita, por um volume que liga o suporte ali; os furos das paredes saem em ponte.
- **Tampa:** 0,20, 4 paredes, 30 %, sem suporte.
- **Capas, botões e knob:** 0,16, sólidos. **Placa das chaves:** 0,13, para dar 1,5 exato (0,2 + 10 × 0,13).
- **Gerador:** no Bambu Studio (conferido no 2.8 e no 2.9) o G-code de início da A1 mora em arquivos citados por `include` no perfil. Sem eles
  o projeto sai com um início genérico, sem calibração e a 205 °C; o gerador recusa gravar nesse caso.
