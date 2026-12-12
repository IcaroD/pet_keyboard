"""Acesso ao teclado e mouse globais via /dev/input.

Só lê eventos e repassa para um "sink" com os métodos:
    on_key(code, down), on_button(code, down), on_move(dx, dy, from_global)
Nada é gravado. Precisa que o usuário esteja no grupo `input`.
"""
import os
import struct

from gi.repository import GLib

EV_FMT = "llHHi"
EV_SIZE = struct.calcsize(EV_FMT)
EV_KEY, EV_REL, EV_ABS = 1, 2, 3
BTN_TOUCH = 330
BTN_FIRST, BTN_LAST = 272, 276  # botões do mouse
TOUCHPAD_SCALE = 0.4
MOUSE_SCALE = 0.6


def scan_devices():
    """Caminhos /dev/input/eventN de teclados e mouses."""
    try:
        with open("/proc/bus/input/devices") as f:
            text = f.read()
    except OSError:
        return []
    paths = []
    for block in text.strip().split("\n\n"):
        handlers = []
        for ln in block.splitlines():
            if ln.startswith("H: Handlers="):
                handlers = ln[len("H: Handlers="):].split()
        if "kbd" in handlers or any(h.startswith("mouse") for h in handlers):
            paths += ["/dev/input/" + h for h in handlers if h.startswith("event")]
    return paths


class InputReader:
    """Abre os dispositivos e entrega os eventos no loop do GLib."""

    def __init__(self, sink):
        self.sink = sink
        self.fds = {}       # path -> fd
        self.abs_last = {}  # fd -> [x, y] do touchpad
        self.status = ""    # "ok", "noperm" ou "nodev"
        self.rescan()
        GLib.timeout_add_seconds(2, self.rescan)  # pega teclado/mouse plugados depois

    @property
    def ok(self):
        return bool(self.fds)

    def rescan(self):
        denied = 0
        for path in scan_devices():
            if path in self.fds:
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except PermissionError:
                denied += 1
                continue
            except OSError:
                continue
            self.fds[path] = fd
            GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT,
                              GLib.IO_IN | GLib.IO_ERR | GLib.IO_HUP, self._read)
        self.status = "ok" if self.fds else ("noperm" if denied else "nodev")
        return True

    def _close(self, fd):
        for p, f in list(self.fds.items()):
            if f == fd:
                del self.fds[p]
        self.abs_last.pop(fd, None)
        try:
            os.close(fd)
        except OSError:
            pass

    def _read(self, fd, cond):
        if cond & (GLib.IO_ERR | GLib.IO_HUP):
            self._close(fd)
            return False
        try:
            data = os.read(fd, EV_SIZE * 64)
        except BlockingIOError:
            return True
        except OSError:  # dispositivo removido
            self._close(fd)
            return False
        mx = my = 0.0
        for i in range(0, len(data) - EV_SIZE + 1, EV_SIZE):
            _, _, typ, code, val = struct.unpack_from(EV_FMT, data, i)
            if typ == EV_KEY:
                if code == BTN_TOUCH and val == 0:
                    self.abs_last.pop(fd, None)
                elif val in (0, 1):  # ignora repetição (2)
                    if BTN_FIRST <= code <= BTN_LAST:
                        self.sink.on_button(code, val == 1)
                    elif code < 256:
                        self.sink.on_key(code, val == 1)
            elif typ == EV_REL:
                if code == 0:
                    mx += val
                elif code == 1:
                    my += val
            elif typ == EV_ABS and code in (0, 1):  # touchpad
                last = self.abs_last.setdefault(fd, [None, None])
                if last[code] is not None:
                    d = (val - last[code]) * TOUCHPAD_SCALE
                    if code == 0:
                        mx += d
                    else:
                        my += d
                last[code] = val
        if mx or my:
            self.sink.on_move(mx * MOUSE_SCALE, my * MOUSE_SCALE, True)
        return True
