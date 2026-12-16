"""Pinagem: o header de 40 pinos da DEV-KIT e a ligação de cada módulo a ele.

`HEADER`: a imagem "Pin Definitions" da página da DEV-KIT. Coluna 1 = pinos ímpares (1 a 39), coluna 2 = pares
(2 a 40), a numeração do Raspberry Pi; conferir a serigrafia da placa antes de soldar.

`LIGACAO`: proposta do firmware (PR #6, `firmware/esp32p4/main/board_pins.h`, commit a06dbb4), com a troca dos
GPIO24–27 da issue #7: a HW-189 passa ao USB OTG Full-Speed (GPIO26 D−, GPIO27 D+ por padrão no P4; os GPIO24/25
são do USB Serial/JTAG), e o DIN da PCM5102 e o TX do MIDI vão para os GPIO24/25. Cada linha traz o pino que o
firmware dá; `conferir()` refaz a conta pelo `HEADER` e devolve o que não bate.
"""

from __future__ import annotations

COLUNA_1 = ("3V3", "GPIO7", "GPIO8", "GPIO23", "GND", "GPIO21", "GPIO20", "GPIO6", "3V3", "GPIO3", "GPIO2", "GPIO0", "GND",
            "GPIO24", "GPIO33", "GPIO26", "GPIO48", "GPIO53", "GPIO47", "GND")
COLUNA_2 = ("5V", "5V", "GND", "GPIO37", "GPIO38", "GPIO22", "GND", "GPIO5", "GPIO4", "GND", "GPIO1", "GPIO36", "GPIO32",
            "GPIO25", "GND", "GPIO54", "GND", "GPIO46", "GPIO27", "GPIO45")
HEADER = {**{2 * i + 1: n for i, n in enumerate(COLUNA_1)}, **{2 * i + 2: n for i, n in enumerate(COLUNA_2)}}

# (módulo, sinal, sinal do header, pinos segundo o firmware, nota)
LIGACAO = [
    ("CD74HC4067", "S0, S1, S2, S3", ("GPIO0", "GPIO1", "GPIO36", "GPIO2"), (23, 22, 24, 21), "GPIO36 é de strapping: só saída"),
    ("CD74HC4067", "SIG", ("GPIO20",), (13,), "ADC; C0–C6 teclas, C9 bateria, C15 clique do joystick"),
    ("KY-023", "VRx, VRy", ("GPIO21", "GPIO22"), (11, 12), "ADC; o clique (SW) vai ao C15 do multiplexador"),
    ("KY-040", "CLK, DT, SW", ("GPIO47", "GPIO48", "GPIO23"), (37, 33, 7), ""),
    ("Funções", "cinza, amarela, vermelha", ("GPIO3", "GPIO4", "GPIO5"), (19, 18, 16), "pull-up de 10 kΩ no módulo"),
    ("GY-PCM5102", "BCK, LCK, DIN", ("GPIO32", "GPIO33", "GPIO24"), (26, 29, 27), "DIN no GPIO24 (issue #7)"),
    ("PJ-324 nº 2 (MIDI)", "TX", ("GPIO25",), (28,), "pelo 10 Ω na ponta; 33 Ω do 3V3 no anel; GPIO25 (issue #7)"),
    ("PJ-324 nº 1", "contato de chave", ("GPIO46",), (36,), "pull-up de 10 kΩ na placa perfurada"),
    ("OLED + codec", "SDA, SCL", ("GPIO7", "GPIO8"), (3, 5), "I²C do codec da placa"),
    ("HW-189", "D−, D+", ("GPIO26", "GPIO27"), (31, 38), "USB OTG Full-Speed (issue #7); os GPIO24/25 são do USB Serial/JTAG"),
    ("MH-CD42 (pela gangorra)", "OUT", ("5V",), (2, 4), "conferir com multímetro antes de ligar"),
    ("todos", "GND", ("GND",), (6, 9, 14, 20, 25, 30, 34, 39), ""),
    ("KY-023, KY-040, funções, OLED, multiplexador, placa perfurada", "VCC", ("3V3",), (1, 17),
     "3V3, não 5 V: os pull-ups ficam no VCC de cada módulo e os GPIOs do P4 não toleram 5 V (OLED: o SH1106 aceita "
     "VDD1 de 1,65 a 3,5 V e VDD2 de 3,0 a 4,2 V; conferir na bancada)"),
]


def pinos(sinal: str) -> tuple[int, ...]:
    return tuple(sorted(p for p, n in HEADER.items() if n == sinal))


def conferir() -> list[str]:
    """Pinos da proposta do firmware que não batem com o `HEADER`."""
    out = []
    for mod, sinal, nomes, fw, _ in LIGACAO:
        conta = tuple(p for n in nomes for p in pinos(n)) if len(nomes) == 1 else tuple(pinos(n)[0] for n in nomes)
        if conta != fw:
            out.append(f"pinagem {mod} {sinal}: firmware {fw}, Pin Definitions {conta}")
    return out


def tabela() -> list[str]:
    lin = ["| Módulo | Sinal | No header | Pino | Nota |", "| --- | --- | --- | --- | --- |"]
    for mod, sinal, nomes, fw, nota in LIGACAO:
        lin.append(f"| {mod} | {sinal} | {', '.join(nomes)} | {', '.join(map(str, fw))} | {nota} |")
    return lin
