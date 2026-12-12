"""Estado e animação do pet. Não sabe nada de cores, cairo ou GTK."""
import math
import random

from .layout import HEAD_C, KB_MID_X, L_PAW_REST, MOUSE_HOME, key_for

BTN_LEFT, BTN_RIGHT = 272, 273

PAW_HOLD = 0.2        # quanto tempo a pata fica na tecla (s)
PAW_SPEED = 30.0      # quão rápido a pata segue o alvo
MOUSE_RANGE = (26.0, 14.0)
MOUSE_GAIN = 0.06
MOUSE_RETURN = 1.5    # quão rápido o mouse volta ao centro
BLINK_TIME = 0.16
PUPIL_MAX = 8.0


def _lerp(a, b, t):
    return a + (b - a) * t


class Paw:
    def __init__(self, pos):
        self.pos = pos
        self.target = pos
        self.hold = 0.0
        self.press = 0.0  # 0 = solta, 1 = apertando

    @property
    def lift(self):
        """0..1: quanto a pata está no ar indo até o alvo."""
        return max(0.0, min(1.0, math.dist(self.pos, self.target) / 30))


class PetState:
    def __init__(self):
        self.t = 0.0
        self.pressed = set()   # códigos evdev das teclas visíveis apertadas
        self.mouse_off = [0.0, 0.0]
        self.lpaw = Paw(L_PAW_REST)
        self.rpaw = Paw(self.mouse_rest)
        self.bob = 0.0         # balanço da cabeça
        self.click_l = self.click_r = False
        self.blink = 0.0       # 0 = olho aberto, 1 = fechado
        self.pupil = [0.0, 0.0]
        self.input_status = ""
        self._last_mouse_t = self._last_key_t = self._global_mouse_t = -100.0
        self._last_key_pos = HEAD_C
        self._blink_in, self._blink_t = 3.0, 0.0

    @property
    def mouse_pos(self):
        return (MOUSE_HOME[0] + self.mouse_off[0], MOUSE_HOME[1] + self.mouse_off[1])

    @property
    def mouse_rest(self):
        x, y = self.mouse_pos
        return (x + 2, y - 6)

    # ---- entradas (mesma interface que inputs.InputReader espera) ----
    def on_key(self, code, down):
        k = key_for(code)
        if not down:
            self.pressed.discard(k.code)
            return
        self.pressed.add(k.code)
        cx, cy = k.center
        mouse_busy = (self.t - self._last_mouse_t) < 0.35
        paw = self.lpaw if cx < KB_MID_X or mouse_busy else self.rpaw
        paw.target = (cx, cy - 3)
        paw.hold = PAW_HOLD
        self.bob = 3.0
        self._last_key_t = self.t
        self._last_key_pos = (cx, cy)

    def on_button(self, code, down):
        if code == BTN_LEFT:
            self.click_l = down
        elif code == BTN_RIGHT:
            self.click_r = down
        else:
            return
        self._last_mouse_t = self.t
        self.rpaw.hold = 0.0

    def on_move(self, dx, dy, from_global=False):
        if from_global:
            self._global_mouse_t = self.t
        elif self.t - self._global_mouse_t < 1.0:
            return  # a fonte global tem prioridade
        if abs(dx) + abs(dy) < 0.5:
            return
        rx, ry = MOUSE_RANGE
        self.mouse_off[0] = max(-rx, min(rx, self.mouse_off[0] + dx * MOUSE_GAIN))
        self.mouse_off[1] = max(-ry, min(ry, self.mouse_off[1] + dy * MOUSE_GAIN))
        self._last_mouse_t = self.t
        self.rpaw.hold = 0.0

    # ---- animação ----
    def update(self, dt):
        self.t += dt
        decay = math.exp(-MOUSE_RETURN * dt)
        self.mouse_off = [self.mouse_off[0] * decay, self.mouse_off[1] * decay]
        self._update_paws(dt)
        self.bob *= math.exp(-12 * dt)
        self._update_blink(dt)
        self._update_look(dt)

    def _update_paws(self, dt):
        self.lpaw.hold -= dt
        self.rpaw.hold -= dt
        if self.lpaw.hold <= 0:
            self.lpaw.target = L_PAW_REST
        if self.rpaw.hold <= 0:
            self.rpaw.target = self.mouse_rest
        k = 1 - math.exp(-PAW_SPEED * dt)
        for p in (self.lpaw, self.rpaw):
            p.pos = (_lerp(p.pos[0], p.target[0], k), _lerp(p.pos[1], p.target[1], k))

        def on_key(p):
            return p.hold > 0 and math.dist(p.pos, p.target) < 4

        goals = ((self.lpaw, on_key(self.lpaw)),
                 (self.rpaw, on_key(self.rpaw) or self.click_l or self.click_r))
        step = dt * 14
        for p, pressing in goals:
            goal = 1.0 if pressing else 0.0
            p.press = goal if abs(goal - p.press) <= step else p.press + math.copysign(step, goal - p.press)

    def _update_blink(self, dt):
        self._blink_in -= dt
        if self._blink_in <= 0:
            self._blink_in = random.uniform(2.5, 6.0)
            self._blink_t = BLINK_TIME
        if self._blink_t > 0:
            self._blink_t -= dt
            self.blink = math.sin(math.pi * max(0.0, min(1.0, 1 - self._blink_t / BLINK_TIME)))
        else:
            self.blink = 0.0

    def _update_look(self, dt):
        if self.t - self._last_mouse_t < 0.6:
            look = self.mouse_pos
        elif self.t - self._last_key_t < 1.2:
            look = self._last_key_pos
        else:  # olhar à toa
            look = (HEAD_C[0] + math.sin(self.t * 0.4) * 60, HEAD_C[1] + 50 + math.cos(self.t * 0.3) * 25)
        wx, wy = (look[0] - HEAD_C[0]) * 0.06, (look[1] - HEAD_C[1] + 6) * 0.06
        n = math.hypot(wx, wy)
        if n > PUPIL_MAX:
            wx, wy = wx * PUPIL_MAX / n, wy * PUPIL_MAX / n
        k = 1 - math.exp(-10 * dt)
        self.pupil = [_lerp(self.pupil[0], wx, k), _lerp(self.pupil[1], wy, k)]
