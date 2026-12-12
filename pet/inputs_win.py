"""Acesso ao teclado e mouse globais no Windows (sem instalar nada: só ctypes).

Consulta o estado das teclas e do cursor a cada quadro e repassa as mudanças
para o mesmo "sink" do Linux: on_key(code, down), on_button(code, down),
on_move(dx, dy, from_global). Os códigos de tecla são convertidos para evdev,
então a lógica e o layout são os mesmos nas duas plataformas. Nada é gravado.
"""
import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]

# Virtual-Key do Windows -> código evdev (o mesmo usado em layout.py)
VK_TO_EVDEV = {
    0x08: 14, 0x09: 15, 0x0D: 28, 0x14: 58, 0x1B: 1, 0x20: 57,        # Backspace Tab Enter Caps Esc Espaço
    0x25: 105, 0x26: 103, 0x27: 106, 0x28: 108, 0x2E: 111,            # setas, Delete
    0x5B: 125, 0x5C: 126, 0x5D: 127,                                  # Win, Win direito, Menu
    0xA0: 42, 0xA1: 54, 0xA2: 29, 0xA3: 97, 0xA4: 56, 0xA5: 100,      # Shift/Ctrl/Alt esq. e dir.
    0xBA: 39, 0xBB: 13, 0xBC: 51, 0xBD: 12, 0xBE: 52, 0xBF: 53,       # ; = , - . /
    0xC0: 41, 0xDB: 26, 0xDC: 43, 0xDD: 27, 0xDE: 40,                 # ` [ \ ] '
    0xC1: 89, 0xE2: 86,                                               # teclas extras do ABNT2
    0x30: 11, **{0x31 + i: 2 + i for i in range(9)},                  # 0..9
}
VK_TO_EVDEV.update({ord(ch): code for ch, code in zip(
    "QWERTYUIOPASDFGHJKLZXCVBNM",
    [16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 30, 31, 32, 33, 34, 35, 36, 37, 38,
     44, 45, 46, 47, 48, 49, 50])})

VK_BUTTONS = {0x01: 272, 0x02: 273}  # botão esquerdo e direito do mouse


def _down(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


class WinInput:
    """Chame poll() a cada quadro."""

    status = "ok"
    ok = True

    def __init__(self, sink):
        self.sink = sink
        self.keys = {vk: _down(vk) for vk in VK_TO_EVDEV}
        self.buttons = {vk: _down(vk) for vk in VK_BUTTONS}
        self.last_pos = self._cursor()

    @staticmethod
    def _cursor():
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return (pt.x, pt.y)

    def poll(self):
        for vk, code in VK_TO_EVDEV.items():
            d = _down(vk)
            if d != self.keys[vk]:
                self.keys[vk] = d
                self.sink.on_key(code, d)
        for vk, code in VK_BUTTONS.items():
            d = _down(vk)
            if d != self.buttons[vk]:
                self.buttons[vk] = d
                self.sink.on_button(code, d)
        pos = self._cursor()
        dx, dy = pos[0] - self.last_pos[0], pos[1] - self.last_pos[1]
        self.last_pos = pos
        if (dx or dy) and abs(dx) + abs(dy) < 400:
            self.sink.on_move(dx, dy, True)
