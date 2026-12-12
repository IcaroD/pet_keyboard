"""Estilo compartilhado: cores e medidas do mascote.

Usado pelas duas versões do desenho: render.py (Linux, cairo) e render_tk.py (Windows, tkinter).
Mude aqui para alterar o visual nas duas.
"""
import math

TAU = math.tau


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mix(c1, c2, t):
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


# --- Paleta ------------------------------------------------------------------
BLUE = hexc("4a8dd6")       # azul de pelúcia
NAVY = hexc("101a30")       # bordado dos olhos
SLEEVE = hexc("171a24")     # tecido escuro dos braços
STITCH = hexc("e9eef5")     # linha clara do bordado (nariz e boca)
WHITE = hexc("ffffff")
KEY_CREAM, KEY_CREAM_DOWN, KEY_SIDE = hexc("ebe7dc"), hexc("d3cdbd"), hexc("b3ae9f")
KEY_ORANGE, KEY_ORANGE_DOWN, KEY_ORANGE_SIDE = hexc("eb9a2f"), hexc("c97c1c"), hexc("a8650f")
KEY_TEXT = (0.25, 0.25, 0.28, 1)
KB_BASE, KB_EDGE = hexc("2a2c33"), hexc("17181d")
MOUSE_SHELL, MOUSE_TOP, MOUSE_LINE = hexc("cfcfc8"), hexc("f7f7f3"), hexc("2a2a2a")

ORANGE_KEYS = {17, 30, 31, 32, 28}  # W A S D Enter

# --- Forma do mascote (pelúcia do Godot) -------------------------------------------
# Inspirada no logo do Godot (Andrea Calabró, CC BY 4.0). Medidas relativas a HEAD_C.
BODY_DY, BODY_R = -4, 100                  # corpo redondo
TEETH = [-158, -122, -90, -58, -22]        # "dentes" macios da engrenagem (graus)
TOOTH_W, TOOTH_IN, TOOTH_OUT, TOOTH_RAD = 42, 70, 120, 18
EYE_DX, EYE_DY = 52, -6
EYE_R, EYE_WHITE_R, PUPIL_R = 28, 24.5, 15
NOSE = (-4, 0, 8, 30)                    # pílula bordada: x, y, largura, altura
MOUTH_W = 3.5
MOUTH_Y, MOUTH_STEP = 40, 15               # altura da linha e profundidade dos degraus
MOUTH_HALF = 86                            # meia largura da boca
MOUTH_CURL = 0                             # >0 faz as pontas curvarem para baixo
MOUTH_BOXES = [(-56, -16), (16, 56)]       # degraus para baixo:  _   _   _
                                           #                       |_| |_|
L_SHOULDER, R_SHOULDER = (-80.0, 68.0), (80.0, 68.0)
SLEEVE_W = 20
PAW_R = 17

# Pelúcia: quantidade de fiapos/pontos
FLUFF_EDGE, FLUFF_TEX = 520, 900
