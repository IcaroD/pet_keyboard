"""Geometria compartilhada entre a lógica e a estética."""

W, H = 470, 385

HEAD_C = (222.0, 160.0)

KB_X, KB_Y, KB_PAD = 56.0, 248.0, 8.0
U, ROW_H = 20.0, 19.0  # largura de uma tecla, altura de uma fileira
KB_W, KB_H = 15 * U + 2 * KB_PAD, 5 * ROW_H + 2 * KB_PAD
KB_MID_X = KB_X + KB_W / 2

MOUSE_HOME = (418.0, 302.0)
L_PAW_REST = (122.0, 284.0)


def _chars(s, codes):
    return [(c, k, 1.0) for c, k in zip(s, codes)]


# (rótulo, código evdev, largura em unidades) - teclado 60% ABNT/US simplificado
ROWS = [
    [("`", 41, 1.0)] + _chars("1234567890-=", range(2, 14)) + [("", 14, 2.0)],
    [("", 15, 1.5)] + _chars("QWERTYUIOP[]", range(16, 28)) + [("\\", 43, 1.5)],
    [("", 58, 1.75)] + _chars("ASDFGHJKL;'", range(30, 41)) + [("", 28, 2.25)],
    [("", 42, 2.25)] + _chars("ZXCVBNM,./", range(44, 54)) + [("", 54, 2.75)],
    [("", 29, 1.25), ("", 125, 1.25), ("", 56, 1.25), ("", 57, 6.25),
     ("", 100, 1.25), ("", 126, 1.25), ("", 127, 1.25), ("", 97, 1.25)],
]

# Teclas que não existem no layout 60% -> tecla visível usada no lugar
ALIASES = {1: 41, 111: 14, 103: 53, 105: 100, 108: 127, 106: 97,  # Esc, Del, setas
           86: 42, 89: 53}  # teclas extras do ABNT2: \\| perto do Z e /? perto do Shift


class Key:
    def __init__(self, label, code, x, y, w, h):
        self.label, self.code = label, code
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def center(self):
        return (self.x + self.w / 2, self.y + self.h / 2)


def build_keys():
    keys = []
    y = KB_Y + KB_PAD
    for row in ROWS:
        x = KB_X + KB_PAD
        for label, code, units in row:
            w = units * U
            keys.append(Key(label, code, x + 1, y + 1, w - 2, ROW_H - 2))
            x += w
        y += ROW_H
    return keys


KEYS = build_keys()
KEY_BY_CODE = {k.code: k for k in KEYS}


def key_for(code):
    """Tecla visível para um código evdev (desconhecidos caem numa tecla qualquer)."""
    code = ALIASES.get(code, code)
    return KEY_BY_CODE.get(code) or KEYS[code % len(KEYS)]
