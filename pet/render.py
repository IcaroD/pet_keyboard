"""Estética do pet: cores, formas e desenho com cairo. Só lê o PetState."""
import math
import random

import cairo

from .layout import HEAD_C, KB_H, KB_W, KB_X, KB_Y, KEYS, H, W  # noqa: F401
from .style import *  # noqa: F401,F403  (cores e medidas ficam em style.py)


# --- Primitivas -------------------------------------------------------------------
def circle(cr, x, y, r, color):
    cr.set_source_rgba(*color)
    cr.arc(x, y, r, 0, TAU)
    cr.fill()


def rrect_path(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def rrect(cr, x, y, w, h, r, color):
    cr.set_source_rgba(*color)
    rrect_path(cr, x, y, w, h, r)
    cr.fill()


def line(cr, x0, y0, x1, y1, width, color):
    cr.set_source_rgba(*color)
    cr.set_line_width(width)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x0, y0)
    cr.line_to(x1, y1)
    cr.stroke()


def head_path(cr):
    """Contorno da cabeça: corpo redondo + dentes arredondados de engrenagem."""
    hx, hy = HEAD_C
    cr.new_sub_path()
    cr.arc(hx, hy + BODY_DY, BODY_R, 0, TAU)
    for ang in TEETH:
        cr.save()
        cr.translate(hx, hy + BODY_DY)
        cr.rotate(math.radians(ang))
        rrect_path(cr, TOOTH_IN, -TOOTH_W / 2, TOOTH_OUT - TOOTH_IN, TOOTH_W, TOOTH_RAD)
        cr.restore()


# --- Pelúcia -----------------------------------------------------------------------
def shade(base, rng, alpha=1.0, light=0.18, dark=0.12):
    """Variação aleatória da cor do tecido (fios mais claros e mais escuros)."""
    if rng.random() < 0.5:
        c = mix(base, (1, 1, 1, 1), rng.uniform(0.03, light))
    else:
        c = mix(base, (0, 0, 0, 1), rng.uniform(0.03, dark))
    return (c[0], c[1], c[2], alpha)


def outline_points(cr, path_fn, n, rng):
    """Pontos aleatórios na borda de fora de uma forma (ignora sobreposições internas)."""
    path_fn(cr)
    segs, total, cur, start = [], 0.0, None, None
    for typ, pts in cr.copy_path_flat():
        if typ == cairo.PATH_MOVE_TO:
            cur = start = pts
        elif typ in (cairo.PATH_LINE_TO, cairo.PATH_CLOSE_PATH):
            nxt = pts if typ == cairo.PATH_LINE_TO else start
            d = math.dist(cur, nxt)
            if d > 0:
                segs.append((total, cur, nxt, d))
                total += d
            cur = nxt
    out = []
    for _ in range(n * 3):
        if len(out) >= n or not segs:
            break
        pos = rng.uniform(0, total)
        for s0, a, b, d in segs:
            if s0 <= pos <= s0 + d:
                t = (pos - s0) / d
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                around = [cr.in_fill(x + dx, y + dy) for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3))]
                if not all(around):  # está na borda de verdade
                    out.append((x, y))
                break
    cr.new_path()
    return out


def fluff(cr, path_fn, base, rng, edge=FLUFF_EDGE, tex=FLUFF_TEX, fuzz=(1.6, 3.2)):
    """Preenche a forma com aspecto de pelúcia: volume, fiapos e borda felpuda."""
    path_fn(cr)
    x0, y0, x1, y1 = cr.fill_extents()
    cr.set_source_rgba(*base)
    cr.fill()
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    cr.save()
    path_fn(cr)
    cr.clip()
    vol = cairo.RadialGradient(cx - w * 0.18, cy - h * 0.25, 0, cx, cy, max(w, h) * 0.68)
    vol.add_color_stop_rgba(0.0, 1, 1, 1, 0.22)
    vol.add_color_stop_rgba(0.55, 1, 1, 1, 0.0)
    vol.add_color_stop_rgba(1.0, 0, 0, 0, 0.30)
    cr.set_source(vol)
    cr.paint()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(tex):  # fiapos do tecido
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        a, ln = rng.uniform(0, TAU), rng.uniform(1.5, 4.0)
        cr.set_source_rgba(*shade(base, rng, 0.35))
        cr.set_line_width(rng.uniform(0.8, 1.6))
        cr.move_to(x, y)
        cr.line_to(x + math.cos(a) * ln, y + math.sin(a) * ln)
        cr.stroke()
    cr.restore()

    for x, y in outline_points(cr, path_fn, edge, rng):  # borda felpuda
        circle(cr, x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5),
               rng.uniform(*fuzz), shade(base, rng))


# --- Renderizador ------------------------------------------------------------------
class Renderer:
    def __init__(self):
        rng = random.Random(7)
        self.head_surf = self._render_head(rng)  # partes estáticas: desenha uma vez
        self.paw_surf = self._render_paw(rng)
        # fiapos da manga: (posição ao longo do braço, distância do centro, raio, cor)
        self.sleeve_fuzz = [(rng.random(), rng.choice((-1, 1)) * rng.uniform(7, SLEEVE_W / 2 + 1),
                             rng.uniform(1.4, 2.4), shade(SLEEVE, rng, 0.9, light=0.08, dark=0.05))
                            for _ in range(70)]

    def _render_head(self, rng):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        cr = cairo.Context(surf)
        fluff(cr, head_path, BLUE, rng)
        self._nose(cr)
        self._mouth(cr)
        return surf

    def _render_paw(self, rng):
        size = int(PAW_R * 2 + 16)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        cr = cairo.Context(surf)
        c = size / 2

        def paw_path(cr):
            cr.new_sub_path()
            cr.arc(c, c, PAW_R, 0, TAU)

        fluff(cr, paw_path, BLUE, rng, edge=60, tex=90, fuzz=(1.6, 3.0))
        return surf

    @staticmethod
    def _stitch(cr, shape, width):
        """Linha bordada. `shape` é uma lista de pontos ou uma função que desenha o caminho."""
        def path(cr):
            if callable(shape):
                shape(cr)
            else:
                for i, (x, y) in enumerate(shape):
                    (cr.move_to if i == 0 else cr.line_to)(x, y)

        cr.set_line_width(width)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.save()
        cr.translate(0, 1.2)  # leve afundado do bordado
        path(cr)
        cr.set_source_rgba(0, 0, 0, 0.2)
        cr.stroke()
        cr.restore()
        path(cr)
        cr.set_source_rgba(*STITCH)
        cr.stroke()

    def _nose(self, cr):
        hx, hy = HEAD_C
        x, y, w, h = NOSE
        cx = hx + x + w / 2
        self._stitch(cr, [(cx, hy + y + w / 2), (cx, hy + y + h - w / 2)], w)

    def _mouth(self, cr):
        """Boca  _   _   _  com dois degraus para baixo.
                  |_| |_|                                                  """
        hx, hy = HEAD_C
        y0, y1 = hy + MOUTH_Y, hy + MOUTH_Y + MOUTH_STEP
        L, C = MOUTH_HALF, MOUTH_CURL

        def path(cr):
            if C:
                cr.move_to(hx - L, y0 + C)
                cr.curve_to(hx - L + 4, y0 + 2, hx - L + 10, y0, hx - L + 20, y0)
            else:
                cr.move_to(hx - L, y0)
            for bx0, bx1 in MOUTH_BOXES:
                cr.line_to(hx + bx0, y0)
                cr.line_to(hx + bx0, y1)
                cr.line_to(hx + bx1, y1)
                cr.line_to(hx + bx1, y0)
            if C:
                cr.line_to(hx + L - 20, y0)
                cr.curve_to(hx + L - 10, y0, hx + L - 4, y0 + 2, hx + L, y0 + C)
            else:
                cr.line_to(hx + L, y0)

        self._stitch(cr, path, MOUTH_W)

    def draw(self, cr, s, hint=True):
        """Desenha o PetState `s` no contexto cairo `cr`."""
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        cr.set_source_surface(self.head_surf, 0, s.bob)
        cr.paint()
        for side in (-1, 1):
            self._eye(cr, s, HEAD_C[0] + side * EYE_DX, HEAD_C[1] + EYE_DY + s.bob)
        self._keyboard(cr, s)
        self._mouse(cr, s)
        hx, hy = HEAD_C[0], HEAD_C[1] + s.bob
        self._arm(cr, (hx + L_SHOULDER[0], hy + L_SHOULDER[1]), s.lpaw)
        self._arm(cr, (hx + R_SHOULDER[0], hy + R_SHOULDER[1]), s.rpaw)
        if hint:
            self._hint(cr, s)

    def _eye(self, cr, s, x, y):
        cr.save()
        cr.translate(x, y)
        cr.scale(1, max(1 - s.blink, 0.08))
        circle(cr, 0, 0, EYE_R, NAVY)          # contorno bordado
        circle(cr, 0, 0, EYE_WHITE_R, STITCH)
        px, py = s.pupil
        circle(cr, px, py, PUPIL_R, NAVY)
        cr.restore()

    def _keyboard(self, cr, s):
        rrect(cr, KB_X, KB_Y, KB_W, KB_H + 6, 9, KB_EDGE)
        rrect(cr, KB_X + 2, KB_Y + 2, KB_W - 4, KB_H - 4, 7, KB_BASE)
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(8)
        for k in KEYS:
            down = k.code in s.pressed
            if k.code in ORANGE_KEYS:
                side, top = KEY_ORANGE_SIDE, (KEY_ORANGE_DOWN if down else KEY_ORANGE)
            else:
                side, top = KEY_SIDE, (KEY_CREAM_DOWN if down else KEY_CREAM)
            rrect(cr, k.x, k.y, k.w, k.h, 4, side)
            tx, ty, tw, th = k.x + 1, k.y + (2 if down else 0), k.w - 2, k.h - 3
            rrect(cr, tx, ty, tw, th, 3, top)
            if k.label:
                ext = cr.text_extents(k.label)
                cr.set_source_rgba(*KEY_TEXT)
                cr.move_to(tx + (tw - ext.width) / 2 - ext.x_bearing, ty + 10.5)
                cr.show_text(k.label)

    def _mouse(self, cr, s):
        x, y = s.mouse_pos
        cr.save()
        cr.translate(x + 2, y + 5)
        cr.scale(0.85, 1.15)
        circle(cr, 0, 0, 19, (0, 0, 0, 0.25))
        cr.restore()
        cr.save()
        cr.translate(x, y)
        cr.scale(0.85, 1.15)
        circle(cr, 0, 0, 19, MOUSE_SHELL)
        circle(cr, 0, -1, 17.5, MOUSE_TOP)
        if s.click_l:
            circle(cr, -7, -9, 7, (0, 0, 0, 0.13))
        if s.click_r:
            circle(cr, 7, -9, 7, (0, 0, 0, 0.13))
        line(cr, 0, -18, 0, -3, 1.5, MOUSE_LINE)
        line(cr, -16, -3, 16, -3, 1.2, MOUSE_LINE)
        cr.restore()

    def _arm(self, cr, shoulder, p):
        px, py = p.pos[0], p.pos[1] - p.lift * 8 + p.press * 3
        sx, sy = shoulder
        circle(cr, sx, sy, SLEEVE_W / 2, SLEEVE)
        line(cr, sx, sy, px, py, SLEEVE_W, SLEEVE)
        d = math.dist((sx, sy), (px, py)) or 1.0
        nx, ny = -(py - sy) / d, (px - sx) / d  # perpendicular ao braço
        for t, off, r, c in self.sleeve_fuzz:  # manga de tecido felpudo
            circle(cr, sx + (px - sx) * t + nx * off, sy + (py - sy) * t + ny * off, r, c)
        cr.save()
        cr.translate(px, py)
        cr.scale(1 + 0.1 * p.press, 1 - 0.12 * p.press)  # amassa ao apertar
        circle(cr, 0, 3, PAW_R, (0, 0, 0, 0.2))
        half = self.paw_surf.get_width() / 2
        cr.set_source_surface(self.paw_surf, -half, -half)
        cr.paint()
        cr.restore()

    def _hint(self, cr, s):
        if s.input_status in ("", "ok") or s.t > 20:
            return
        msg = {"noperm": "Sem acesso a /dev/input: so reage com a janela em foco (veja README)",
               "nodev": "Nenhum teclado/mouse encontrado em /dev/input"}.get(s.input_status, "")
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(11)
        ext = cr.text_extents(msg)
        rrect(cr, 6, 6, ext.x_advance + 14, 20, 6, (0, 0, 0, 0.7))
        cr.set_source_rgba(*WHITE)
        cr.move_to(13, 20)
        cr.show_text(msg)
