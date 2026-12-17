#!/usr/bin/env python3
"""Atualiza o firmware do OpenChord pela USB-C da caixa (issue #7).

A placa aparece como uma serial CDC ("OpenChord serial"); os logs passam por ela e, quando esta
ferramenta fala, os quadros do protocolo de firmware/usb/update.h. A imagem vai para a partição OTA
que não está rodando; depois do REBOOT a placa liga na nova, e ela só se marca válida quando o áudio
e a entrada sobem (senão o bootloader volta à anterior).

Roda com o Python do ESP-IDF, que já tem o pyserial (nada a instalar):
    make update PORT=/dev/cu.usbmodemXXXX
    <python do IDF> firmware/tools/openchord_update.py --port /dev/cu.usbmodemXXXX build/esp32p4/openchord.bin

A primeira gravação (a tabela de partições mudou com a issue #7) e a recuperação de uma placa que não
liga continuam pela USB-C "Type-C UART" da DEV-KIT (CH343P), com make flash.

Testes sem placa (make test): --selftest confere os quadros contra os mesmos valores de referência
do teste em C++ e, com --exec, faz atualizações inteiras contra o aparelho de mentira
(build/tests/ota_device), com respostas perdidas, logs no meio e um hash errado.
"""
import argparse
import hashlib
import os
import random
import select
import struct
import subprocess
import sys
import tempfile
import time
import zlib

SYNC = b"\xa5\x5a"
HEADER, TRAILER = 6, 4
MAX_CHUNK = 2048
MAX_PAYLOAD = 4 + MAX_CHUNK
PROTO_VERSION = 1

HELLO, BEGIN, DATA, END, ABORT, REBOOT, REPLY = 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x80
STATUS = ["ok", "fora de hora", "tamanho", "deslocamento", "flash", "hash", "comando desconhecido",
          "dados curtos"]
ST_OK, ST_OFFSET = 0, 3
STATES = ["parado", "recebendo", "pronta para reiniciar"]


class UpdateError(Exception):
    pass


def frame(ftype, seq, payload=b""):
    body = struct.pack("<BBH", ftype, seq & 0xFF, len(payload)) + payload
    return SYNC + body + struct.pack("<I", zlib.crc32(body) & 0xFFFFFFFF)


class Parser:
    """Junta bytes em quadros, como o FrameParser da placa: pula texto de log e CRC errado."""

    def __init__(self):
        self.buf = bytearray()
        self.text = bytearray()  # o que não era quadro (os logs), para mostrar com -v

    def feed(self, data):
        self.buf += data
        out = []
        while True:
            i = self.buf.find(SYNC)
            if i < 0:
                keep = 1 if self.buf.endswith(SYNC[:1]) else 0
                self.text += self.buf[: len(self.buf) - keep]
                del self.buf[: len(self.buf) - keep]
                break
            self.text += self.buf[:i]
            del self.buf[:i]
            if len(self.buf) < HEADER:
                break
            ftype, seq, plen = struct.unpack_from("<BBH", self.buf, 2)
            if plen > MAX_PAYLOAD:
                self.text += self.buf[:1]
                del self.buf[:1]
                continue
            total = HEADER + plen + TRAILER
            if len(self.buf) < total:
                break
            body = bytes(self.buf[2:HEADER + plen])
            (crc,) = struct.unpack_from("<I", self.buf, HEADER + plen)
            if zlib.crc32(body) & 0xFFFFFFFF != crc:
                self.text += self.buf[:1]
                del self.buf[:1]
                continue
            out.append((ftype, seq, body[4:]))
            del self.buf[:total]
        return out


class SerialLink:
    def __init__(self, port):
        import serial  # só aqui: o --selftest roda sem o pyserial

        self.s = serial.Serial(port, 115200, timeout=0.05)
        self.s.reset_input_buffer()

    def write(self, data):
        self.s.write(data)
        self.s.flush()

    def read(self, timeout):
        self.s.timeout = timeout
        first = self.s.read(1)
        return first + self.s.read(self.s.in_waiting) if first else b""

    def close(self):
        self.s.close()


class ExecLink:
    """O aparelho de mentira (build/tests/ota_device) pela entrada e saída padrão."""

    def __init__(self, cmd):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def write(self, data):
        self.p.stdin.write(data)
        self.p.stdin.flush()

    def read(self, timeout):
        r, _, _ = select.select([self.p.stdout], [], [], timeout)
        return os.read(self.p.stdout.fileno(), 65536) if r else b""

    def close(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        return self.p.wait(timeout=10)


class Client:
    def __init__(self, link, verbose=False, timeout_scale=1.0):
        self.link = link
        self.scale = timeout_scale  # o --selftest encurta as esperas
        self.parser = Parser()
        self.seq = 0
        self.verbose = verbose
        self.retries = 0

    def request(self, ftype, payload=b"", timeout=2.0, tries=4):
        """Manda e espera a resposta com o mesmo seq; sem resposta, repete o mesmo quadro."""
        self.seq = (self.seq + 1) & 0xFF
        data = frame(ftype, self.seq, payload)
        for attempt in range(tries):
            if attempt:
                self.retries += 1
            self.link.write(data)
            deadline = time.monotonic() + timeout * self.scale
            while time.monotonic() < deadline:
                for rtype, rseq, body in self.parser.feed(self.link.read(0.05)):
                    if rtype == (ftype | REPLY) and rseq == self.seq:
                        return body
                if self.verbose and self.parser.text:
                    sys.stderr.write(self.parser.text.decode("utf-8", "replace"))
                self.parser.text.clear()
        raise UpdateError(f"sem resposta ao comando 0x{ftype:02x} depois de {tries} tentativas")

    @staticmethod
    def status(body):
        st = body[0] if body else 0xFF
        value = struct.unpack_from("<I", body, 1)[0] if len(body) >= 5 else 0
        return st, value

    def hello(self):
        body = self.request(HELLO)
        if len(body) < 10 or body[0] != ST_OK:
            raise UpdateError("resposta estranha ao HELLO")
        proto, state, pending = body[1], body[2], body[3]
        chunk, slot = struct.unpack_from("<HI", body, 4)
        version = body[10:].decode("ascii", "replace")
        if proto != PROTO_VERSION:
            raise UpdateError(f"protocolo {proto} na placa, esta ferramenta fala o {PROTO_VERSION}")
        return {"state": state, "pending": bool(pending), "chunk": chunk or MAX_CHUNK, "slot": slot,
                "version": version}

    def update(self, image, sha=None, reboot=True, progress=True):
        info = self.hello()
        print(f"placa: {info['version']}, {STATES[info['state']] if info['state'] < 3 else info['state']}"
              f"{', imagem ainda pendente de confirmação' if info['pending'] else ''}; partição de "
              f"{info['slot'] // 1024} KB")
        if len(image) > info["slot"]:
            raise UpdateError(f"imagem de {len(image)} bytes não cabe na partição de {info['slot']}")
        sha = sha or hashlib.sha256(image).digest()
        st, value = self.status(self.request(BEGIN, struct.pack("<I", len(image)) + sha, timeout=10))
        if st != ST_OK:
            raise UpdateError(f"BEGIN recusado: {STATUS[st] if st < len(STATUS) else st} ({value})")
        chunk = min(info["chunk"], MAX_CHUNK)
        off, t0, shown = 0, time.monotonic(), -1
        while off < len(image):
            piece = image[off:off + chunk]
            st, value = self.status(self.request(DATA, struct.pack("<I", off) + piece, timeout=5))
            if st == ST_OK or st == ST_OFFSET:
                off = value  # a placa diz de onde continuar (repetido ou fora de ordem)
            else:
                raise UpdateError(f"DATA em {off} recusado: {STATUS[st] if st < len(STATUS) else st}")
            pct = off * 100 // len(image)
            if progress and pct // 10 != shown:
                shown = pct // 10
                print(f"  {pct:3d}%  {off // 1024} KB", flush=True)
        st, value = self.status(self.request(END, timeout=30))
        if st != ST_OK:
            raise UpdateError(f"END recusado: {STATUS[st] if st < len(STATUS) else st} ({value})")
        dt = time.monotonic() - t0
        print(f"imagem aceita: {len(image)} bytes em {dt:.1f} s, SHA-256 {sha.hex()[:16]}…"
              f"{f', {self.retries} repetições' if self.retries else ''}")
        if reboot:
            self.request(REBOOT)
            print("reiniciando na imagem nova; ela se confirma quando o áudio e a entrada sobem")


def check_image(image, force):
    if not image or image[0] != 0xE9:
        if not force:
            raise UpdateError("não parece uma imagem do ESP-IDF (o primeiro byte não é 0xE9); "
                              "use o openchord.bin do build, não o .elf")


def selftest(exec_path):
    failures = 0

    def check(cond, what):
        nonlocal failures
        if not cond:
            failures += 1
            print(f"  FALHOU: {what}")

    # Os mesmos quadros de referência de firmware/tests/test_usb.cpp (test_frames).
    check(frame(HELLO, 7).hex() == "a55a01070000fcaeb79c", "quadro HELLO de referência")
    check(frame(DATA, 0x42, bytes([1, 2, 3, 4, 5])).hex() == "a55a034205000102030405b5ac2d67",
          "quadro DATA de referência")
    p = Parser()
    bad = bytearray(frame(DATA, 2, b"\x01\x02\x03"))
    bad[7] ^= 0x10
    stream = b"log \xc2\xa5Z\r\n" + bytes(bad) + frame(END, 3) + b"fim"
    got = []
    for i in range(0, len(stream), 3):
        got += p.feed(stream[i:i + 3])
    check([(t, s) for t, s, _ in got] == [(END, 3)], "parser pula log e CRC errado")
    count = 3
    if exec_path:
        rnd = random.Random(7)
        image = bytes([0xE9]) + bytes(rnd.getrandbits(8) for _ in range(300 * 1024 + 77))
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "recebida.bin")
            # Boa, com uma resposta perdida a cada 13 (o host repete) e logs misturados.
            for extra in ([], ["--lose", "13"], ["--log"]):
                link = ExecLink([exec_path, out] + extra)
                c = Client(link, timeout_scale=0.05)
                try:
                    c.update(image, progress=False)
                    ok = True
                except UpdateError as e:
                    print(f"  {e}")
                    ok = False
                code = link.close()
                with open(out, "rb") as f:
                    same = f.read() == image
                check(ok and code == 0 and same, f"atualização inteira {' '.join(extra) or 'limpa'}")
                if extra == ["--lose", "13"]:
                    check(c.retries > 0, "repetiu as respostas perdidas")
                count += 1
                os.remove(out)
            # Hash errado: a placa recusa no END e nada é gravado.
            link = ExecLink([exec_path, out])
            c = Client(link, timeout_scale=0.05)
            try:
                c.update(image, sha=hashlib.sha256(image + b"x").digest(), reboot=False, progress=False)
                refused = False
            except UpdateError as e:
                refused = "hash" in str(e)
            code = link.close()
            check(refused and code != 0 and not os.path.exists(out), "hash errado recusado")
            count += 1
    print(f"ferramenta de atualização: {count} verificações, {failures} falhas")
    return 1 if failures else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("image", nargs="?", help="build/esp32p4/openchord.bin")
    ap.add_argument("--port", help="a serial da USB-C da caixa (ex.: /dev/cu.usbmodem1101, COM5)")
    ap.add_argument("--exec", dest="exec_path", help="aparelho de mentira dos testes (build/tests/ota_device)")
    ap.add_argument("--no-reboot", action="store_true", help="grava e marca, mas não reinicia")
    ap.add_argument("--force", action="store_true", help="manda mesmo sem o 0xE9 do começo da imagem")
    ap.add_argument("-v", "--verbose", action="store_true", help="mostra os logs da placa no meio")
    ap.add_argument("--selftest", action="store_true", help="testes sem placa (make test)")
    a = ap.parse_args()
    if a.selftest:
        return selftest(a.exec_path)
    if not a.image or not (a.port or a.exec_path):
        ap.error("informe a imagem e --port")
    with open(a.image, "rb") as f:
        image = f.read()
    try:
        check_image(image, a.force)
        link = SerialLink(a.port) if a.port else ExecLink([a.exec_path, a.image + ".recebida"])
        try:
            Client(link, a.verbose).update(image, reboot=not a.no_reboot)
        finally:
            link.close()
    except (UpdateError, OSError) as e:  # o SerialException do pyserial é um OSError
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
