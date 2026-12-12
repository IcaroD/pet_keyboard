"""Estética do pet em tkinter (versão Windows). Mesmas cores e medidas de style.py.

O tkinter não tem transparência parcial nem gradiente, então a pelúcia é feita
com cores já misturadas. Cada forma é criada uma vez no Canvas; a cada quadro só
as partes que mexem são movidas.
"""
import math
import random

from .layout import HEAD_C, KB_H, KB_W, KB_X, KB_Y, KEYS
from .style import (BLUE, BODY_DY, BODY_R, EYE_DX, EYE_DY, EYE_R, EYE_WHITE_R, KB_BASE, KB_EDGE,
                    KEY_CREAM, KEY_CREAM_DOWN, KEY_ORANGE, KEY_ORANGE_DOWN, KEY_ORANGE_SIDE,
                    KEY_SIDE, KEY_TEXT, L_SHOULDER, MOUTH_BOXES, MOUSE_LINE, MOUSE_SHELL, MOUSE_TOP, MOUTH_CURL, MOUTH_HALF, MOUTH_STEP,
                    MOUTH_W, MOUTH_Y, NAVY, NOSE, ORANGE_KEYS, PAW_R, PUPIL_R, R_SHOULDER, SLEEVE,
                    SLEEVE_W, STITCH, TEETH, TOOTH_IN, TOOTH_OUT, TOOTH_RAD, TOOTH_W, mix)

TAU = math.tau
FONT_KEY = ("Arial", -8, "bold")
FONT_HINT = ("Arial", -11)


def hx(c):
    """Cor (r, g, b, a) -> '#rrggbb' (o tkinter não usa alfa)."""
    return "#%02x%02x%02x" % tuple(int(max(0.0, min(1.0, v)) * 255 + 0.5) for v in c[:3])


def shade(base, rng, light=0.18, dark=0.12, amount=1.0):
    if rng.random() < 0.5:
        c = mix(base, (1, 1, 1, 1), rng.uniform(0.03, light))
    else:
        c = mix(base, (0, 0, 0, 1), rng.uniform(0.03, dark))
    return mix(base, c, amount)


def rrect_pts(x, y, w, h, r, steps=5):
    """Pontos de um retângulo arredondado (para create_polygon)."""
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def flat(pts):
    return [v for p in pts for v in p]


def in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


class HeadShape:
    """Corpo redondo + dentes de engrenagem, com teste de "ponto dentro"."""

    def __init__(self):
        self.cx, self.cy = HEAD_C[0], HEAD_C[1] + BODY_DY
        self.teeth = []
        for ang in TEETH:
            a = math.radians(ang)
            ca, sa = math.cos(a), math.sin(a)
            local = rrect_pts(TOOTH_IN, -TOOTH_W / 2, TOOTH_OUT - TOOTH_IN, TOOTH_W, TOOTH_RAD)
            self.teeth.append([(self.cx + px * ca - py * sa, self.cy + px * sa + py * ca) for px, py in local])

    def inside(self, x, y):
        if math.hypot(x - self.cx, y - self.cy) <= BODY_R:
            return True
        return any(in_poly(x, y, t) for t in self.teeth)

    def boundary(self, step=2.0):
        """Pontos da borda de fora."""
        cand = []
        n = int(TAU * BODY_R / step)
        cand += [(self.cx + math.cos(TAU * i / n) * BODY_R, self.cy + math.sin(TAU * i / n) * BODY_R)
                 for i in range(n)]
        for t in self.teeth:
            for (x0, y0), (x1, y1) in zip(t, t[1:] + t[:1]):
                k = max(1, int(math.dist((x0, y0), (x1, y1)) / step))
                cand += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(k)]
        return [(x, y) for x, y in cand
                if not all(self.inside(x + dx, y + dy) for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3)))]


class TkRenderer:
    def __init__(self, canvas):
        self.c = canvas
        rng = random.Random(7)
        self.bob = 0.0
        self.key_down = {}
        self.mouse_at = None
        self.paw_at = [None, None]
        self._build_head(rng)
        self._build_eyes()
        self._build_keyboard()
        self._build_mouse()
        self._build_arms(rng)
        self._build_hint()

    # ---- construção (uma vez) ----
    def _build_head(self, rng):
        c, shape = self.c, HeadShape()
        blue = hx(BLUE)
        c.create_oval(shape.cx - BODY_R, shape.cy - BODY_R, shape.cx + BODY_R, shape.cy + BODY_R,
                      fill=blue, outline="", tags="head")
        for t in shape.teeth:
            c.create_polygon(flat(t), fill=blue, outline="", tags="head")
        # volume: manchas mais claras em direção ao alto-esquerdo
        for i in range(7):
            r = BODY_R * (0.9 - i * 0.11)
            ox, oy = -BODY_R * 0.03 * i, -BODY_R * 0.045 * i
            col = hx(mix(BLUE, (1, 1, 1, 1), 0.025 * (i + 1)))
            c.create_oval(shape.cx + ox - r, shape.cy + oy - r, shape.cx + ox + r, shape.cy + oy + r,
                          fill=col, outline="", tags="head")
        # fiapos do tecido
        x0, y0 = shape.cx - BODY_R - 25, shape.cy - BODY_R - 25
        for _ in range(900):
            x, y = rng.uniform(x0, x0 + 2 * BODY_R + 50), rng.uniform(y0, y0 + 2 * BODY_R + 50)
            a, ln = rng.uniform(0, TAU), rng.uniform(1.5, 4.0)
            x2, y2 = x + math.cos(a) * ln, y + math.sin(a) * ln
            if shape.inside(x, y) and shape.inside(x2, y2):
                c.create_line(x, y, x2, y2, fill=hx(shade(BLUE, rng, amount=0.4)), tags="head")
        # borda felpuda
        pts = shape.boundary()
        for x, y in rng.sample(pts, min(len(pts), 520)):
            x += rng.uniform(-1.5, 1.5)
            y += rng.uniform(-1.5, 1.5)
            r = rng.uniform(1.6, 3.2)
            c.create_oval(x - r, y - r, x + r, y + r, fill=hx(shade(BLUE, rng)), outline="", tags="head")
        self._build_face()

    def _stitch(self, pts, width):
        sink = hx(mix(BLUE, (0, 0, 0, 1), 0.2))
        for col, dy in ((sink, 1.2), (hx(STITCH), 0)):
            self.c.create_line(flat([(x, y + dy) for x, y in pts]), fill=col, width=width,
                               capstyle="round", joinstyle="round", tags="head")

    def _build_face(self):
        cx, cy = HEAD_C
        x, y, w, h = NOSE
        nx = cx + x + w / 2
        self._stitch([(nx, cy + y + w / 2), (nx, cy + y + h - w / 2)], w)
        y0, y1 = cy + MOUTH_Y, cy + MOUTH_Y + MOUTH_STEP
        L, C = MOUTH_HALF, MOUTH_CURL
        pts = [(cx - L, y0 + C), (cx - L + 12, y0)] if C else [(cx - L, y0)]
        for bx0, bx1 in MOUTH_BOXES:
            pts += [(cx + bx0, y0), (cx + bx0, y1), (cx + bx1, y1), (cx + bx1, y0)]
        pts += [(cx + L - 12, y0), (cx + L, y0 + C)] if C else [(cx + L, y0)]
        self._stitch(pts, MOUTH_W)

    def _build_eyes(self):
        self.eyes = []
        for _ in (-1, 1):
            ring = self.c.create_oval(0, 0, 0, 0, fill=hx(NAVY), outline="")
            white = self.c.create_oval(0, 0, 0, 0, fill=hx(STITCH), outline="")
            pupil = self.c.create_oval(0, 0, 0, 0, fill=hx(NAVY), outline="")
            self.eyes.append((ring, white, pupil))

    def _build_keyboard(self):
        c = self.c
        c.create_polygon(flat(rrect_pts(KB_X, KB_Y, KB_W, KB_H + 6, 9)), fill=hx(KB_EDGE), outline="")
        c.create_polygon(flat(rrect_pts(KB_X + 2, KB_Y + 2, KB_W - 4, KB_H - 4, 7)),
                         fill=hx(KB_BASE), outline="")
        self.key_items = {}
        for k in KEYS:
            orange = k.code in ORANGE_KEYS
            c.create_polygon(flat(rrect_pts(k.x, k.y, k.w, k.h, 4, 3)),
                             fill=hx(KEY_ORANGE_SIDE if orange else KEY_SIDE), outline="")
            top = c.create_polygon(flat(rrect_pts(k.x + 1, k.y, k.w - 2, k.h - 3, 3, 3)),
                                   fill=hx(KEY_ORANGE if orange else KEY_CREAM), outline="")
            text = None
            if k.label:
                text = c.create_text(k.x + k.w / 2, k.y + (k.h - 3) / 2 + 0.5, text=k.label,
                                     font=FONT_KEY, fill=hx(KEY_TEXT))
            self.key_items[k.code] = (top, text, orange)
            self.key_down[k.code] = False

    def _build_mouse(self):
        c = self.c
        sx, sy = 0.85, 1.15

        def oval(x, y, r, col, **kw):
            return c.create_oval(x - r * sx, y - r * sy, x + r * sx, y + r * sy,
                                 fill=hx(col), outline="", tags="mouse", **kw)

        oval(0, 0, 19, MOUSE_SHELL)
        oval(0, -1, 17.5, MOUSE_TOP)
        dim = mix(MOUSE_TOP, (0, 0, 0, 1), 0.13)
        self.click_items = (oval(-7 * sx, -9 * sy, 7, dim, state="hidden"),
                            oval(7 * sx, -9 * sy, 7, dim, state="hidden"))
        c.create_line(0, -18 * sy, 0, -3 * sy, fill=hx(MOUSE_LINE), width=1.5, tags="mouse")
        c.create_line(-16 * sx, -3 * sy, 16 * sx, -3 * sy, fill=hx(MOUSE_LINE), width=1.2, tags="mouse")
        self.mouse_at = (0.0, 0.0)

    def _build_arms(self, rng):
        c = self.c
        self.arms = []
        for i in range(2):
            shoulder = c.create_oval(0, 0, 0, 0, fill=hx(SLEEVE), outline="")
            sleeve = c.create_line(0, 0, 0, 0, fill=hx(SLEEVE), width=SLEEVE_W, capstyle="round")
            fuzz = []
            for _ in range(70):
                t = rng.random()
                off = rng.choice((-1, 1)) * rng.uniform(7, SLEEVE_W / 2 + 1)
                r = rng.uniform(1.4, 2.4)
                item = c.create_oval(0, 0, 0, 0, fill=hx(shade(SLEEVE, rng, 0.08, 0.05)), outline="")
                fuzz.append((t, off, r, item))
            tag = f"paw{i}"
            c.create_oval(-PAW_R, -PAW_R, PAW_R, PAW_R, fill=hx(BLUE), outline="", tags=tag)
            c.create_oval(-PAW_R * 0.7 - 3, -PAW_R * 0.7 - 3, PAW_R * 0.7 - 3, PAW_R * 0.7 - 3,
                          fill=hx(mix(BLUE, (1, 1, 1, 1), 0.06)), outline="", tags=tag)
            for j in range(60):
                a = rng.uniform(0, TAU)
                rr = PAW_R + rng.uniform(-1.5, 1.0)
                x, y, r = math.cos(a) * rr, math.sin(a) * rr, rng.uniform(1.6, 3.0)
                c.create_oval(x - r, y - r, x + r, y + r, fill=hx(shade(BLUE, rng)), outline="", tags=tag)
            self.arms.append((shoulder, sleeve, fuzz, tag))
            self.paw_at[i] = (0.0, 0.0)

    def _build_hint(self):
        self.hint_bg = self.c.create_rectangle(6, 6, 6, 26, fill="#222222", outline="", state="hidden")
        self.hint_tx = self.c.create_text(13, 16, anchor="w", font=FONT_HINT, fill="white",
                                          state="hidden")

    # ---- a cada quadro ----
    def draw(self, s):
        c = self.c
        if abs(s.bob - self.bob) > 0.05:
            c.move("head", 0, s.bob - self.bob)
            self.bob = s.bob
        self._eyes(s)
        self._keys(s)
        mx, my = s.mouse_pos
        c.move("mouse", mx - self.mouse_at[0], my - self.mouse_at[1])
        self.mouse_at = (mx, my)
        c.itemconfigure(self.click_items[0], state="normal" if s.click_l else "hidden")
        c.itemconfigure(self.click_items[1], state="normal" if s.click_r else "hidden")
        hx0, hy0 = HEAD_C[0], HEAD_C[1] + s.bob
        for i, (sh, paw) in enumerate(((L_SHOULDER, s.lpaw), (R_SHOULDER, s.rpaw))):
            self._arm(i, (hx0 + sh[0], hy0 + sh[1]), paw)
        self._hint(s)

    def _eyes(self, s):
        sy = max(1 - s.blink, 0.08)
        px, py = s.pupil
        for side, (ring, white, pupil) in zip((-1, 1), self.eyes):
            x, y = HEAD_C[0] + side * EYE_DX, HEAD_C[1] + EYE_DY + s.bob
            self.c.coords(ring, x - EYE_R, y - EYE_R * sy, x + EYE_R, y + EYE_R * sy)
            self.c.coords(white, x - EYE_WHITE_R, y - EYE_WHITE_R * sy, x + EYE_WHITE_R, y + EYE_WHITE_R * sy)
            cx, cy = x + px, y + py * sy
            self.c.coords(pupil, cx - PUPIL_R, cy - PUPIL_R * sy, cx + PUPIL_R, cy + PUPIL_R * sy)

    def _keys(self, s):
        for code, (top, text, orange) in self.key_items.items():
            down = code in s.pressed
            if down == self.key_down[code]:
                continue
            self.key_down[code] = down
            if orange:
                col = KEY_ORANGE_DOWN if down else KEY_ORANGE
            else:
                col = KEY_CREAM_DOWN if down else KEY_CREAM
            self.c.itemconfigure(top, fill=hx(col))
            dy = 2 if down else -2
            self.c.move(top, 0, dy)
            if text:
                self.c.move(text, 0, dy)

    def _arm(self, i, shoulder, p):
        c = self.c
        shoulder_item, sleeve, fuzz, tag = self.arms[i]
        sx, sy = shoulder
        px, py = p.pos[0], p.pos[1] - p.lift * 8 + p.press * 3
        r = SLEEVE_W / 2
        c.coords(shoulder_item, sx - r, sy - r, sx + r, sy + r)
        c.coords(sleeve, sx, sy, px, py)
        d = math.dist((sx, sy), (px, py)) or 1.0
        nx, ny = -(py - sy) / d, (px - sx) / d
        for t, off, fr, item in fuzz:
            fx, fy = sx + (px - sx) * t + nx * off, sy + (py - sy) * t + ny * off
            c.coords(item, fx - fr, fy - fr, fx + fr, fy + fr)
        ox, oy = self.paw_at[i]
        c.move(tag, px - ox, py - oy)
        self.paw_at[i] = (px, py)

    def _hint(self, s):
        show = s.input_status not in ("", "ok") and s.t <= 20
        state = "normal" if show else "hidden"
        if show == getattr(self, "_hint_shown", None):
            return
        self._hint_shown = show
        self.c.itemconfigure(self.hint_tx, state=state,
                             text="Sem acesso ao teclado global: so reage com a janela em foco")
        self.c.itemconfigure(self.hint_bg, state=state)
        box = self.c.bbox(self.hint_tx)
        if show and box:
            self.c.coords(self.hint_bg, 6, 6, box[2] + 7, 26)
