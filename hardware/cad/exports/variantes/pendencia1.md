# Pendência 1: texto novo

Substitui o item 1 de "Pendências" em `docs/plans/2026-12-15-modelo-3d.md`. Vai no commit da
variante escolhida. Fonte da pinagem: imagem "Pin Definitions" da página da DEV-KIT, passada pelo
coordenador em 2026-12-16.

---

1. **Energia e GPIOs** (pinagem oficial do header de 40 pinos, imagem "Pin Definitions" da
   página da DEV-KIT):
   - **5 V:** a imagem põe 5 V nos pinos 2 e 4. Antes de ligar o MH-CD42, confirmar com o
     multímetro.
   - **Confirmado pela imagem que estão no header:**
     - IO46: contato do jack nº 1.
     - GPIO20 e GPIO22: um deles vai ao SIG do multiplexador, e o outro fica livre.
     - GPIO24/25: USB1P1, D−/D+ da HW-189.
     - GPIO7/8: SDA/SCL do I²C do codec. O OLED divide esse barramento.
   - **Numeração dos pinos:** a ordem bate com o padrão do Raspberry Pi. Coluna 1 = pinos
     ímpares (1 a 39), coluna 2 = pares (2 a 40). Por essa numeração:
     - IO46 no 36;
     - GPIO20 no 13 e GPIO22 no 12;
     - GPIO24 no 27 e GPIO25 no 28;
     - SDA no 3 e SCL no 5.

     Conferir a serigrafia da placa antes de soldar.
   - **Toque nativo não basta para 7 acordes.** Dos pinos de toque do ESP32-P4, só GPIO2–6
     chegam ao header. O 7 e o 8 são o I²C do codec, e o 9–15 vão ao I²S e ao C6. São 5
     canais para 7 teclas. Por isso, se os acordes forem de toque:
     - entra um MPR121 no mesmo I²C, alimentado em 3V3 (pino 1 ou 17);
     - o MPR121 usa o endereço 0x5A, com ADDR no GND. Conferir que não bate com o codec nem
       com o OLED;
     - o IRQ é opcional: ler por polling também serve;
     - o multiplexador sai, e o divisor da bateria vai direto no GPIO20 ou no 22.

     Com as chaves táteis, fica como está: CD74HC4067 com o SIG no GPIO20 ou no 22.
