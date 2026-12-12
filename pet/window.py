"""Janela GTK: liga entrada -> lógica -> estética."""
import cairo
from gi.repository import Gdk, GLib, Gtk

from .inputs import InputReader
from .layout import HEAD_C, KB_H, KB_W, KB_X, KB_Y, MOUSE_HOME, H, W
from .logic import BTN_LEFT, BTN_RIGHT, PetState
from .render import Renderer

FRAME_MS = 16


class PetWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Godot Pet")
        self.state = PetState()
        self.renderer = Renderer()
        self.reader = InputReader(self.state)

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_resizable(False)
        self.set_default_size(W, H)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)  # transparência por pixel

        self.area = Gtk.DrawingArea()
        self.area.connect("draw", lambda _w, cr: self.renderer.draw(cr, self.state))
        self.add(self.area)

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.KEY_PRESS_MASK | Gdk.EventMask.KEY_RELEASE_MASK)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("key-press-event", lambda _w, e: self._on_gtk_key(e, True))
        self.connect("key-release-event", lambda _w, e: self._on_gtk_key(e, False))
        self.connect("realize", self._on_realize)
        self.connect("destroy", Gtk.main_quit)
        self._build_menu()

        self.pointer = Gdk.Display.get_default().get_default_seat().get_pointer()
        self.last_ptr = None
        self.last_time = GLib.get_monotonic_time()
        GLib.timeout_add(FRAME_MS, self._tick)
        self._place_bottom_right()

    def _place_bottom_right(self):
        disp = Gdk.Display.get_default()
        mon = disp.get_primary_monitor() or disp.get_monitor(0)
        wa = mon.get_workarea()
        self.move(wa.x + max(0, wa.width - W - 40), wa.y + max(0, wa.height - H - 20))

    def _on_realize(self, _w):
        # Fora do mascote/teclado/mouse, os cliques atravessam a janela.
        hx, hy = int(HEAD_C[0]), int(HEAD_C[1])
        rects = [
            cairo.RectangleInt(hx - 125, hy - 140, 250, int(KB_Y) - (hy - 140)),
            cairo.RectangleInt(int(KB_X), int(KB_Y), int(KB_W), int(KB_H) + 8),
            cairo.RectangleInt(380, int(MOUSE_HOME[1]) - 45, 88, 90),
        ]
        self.input_shape_combine_region(cairo.Region(rects))

    def _build_menu(self):
        self.menu = Gtk.Menu()
        top = Gtk.CheckMenuItem(label="Sempre no topo")
        top.set_active(True)
        top.connect("toggled", lambda it: self.set_keep_above(it.get_active()))
        quit_item = Gtk.MenuItem(label="Sair")
        quit_item.connect("activate", lambda _it: Gtk.main_quit())
        for it in (top, Gtk.SeparatorMenuItem(), quit_item):
            self.menu.append(it)
        self.menu.show_all()

    # ---- entrada local (quando não há acesso a /dev/input) ----
    @staticmethod
    def _btn_code(button):
        return {1: BTN_LEFT, 3: BTN_RIGHT}.get(button)

    def _on_press(self, _w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return False
        if e.button == 1:
            self.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time)
        elif e.button == 3:
            self.menu.popup_at_pointer(e)
        code = self._btn_code(e.button)
        if not self.reader.ok and code:
            self.state.on_button(code, True)
        return True

    def _on_release(self, _w, e):
        code = self._btn_code(e.button)
        if not self.reader.ok and code:
            self.state.on_button(code, False)
        return True

    def _on_gtk_key(self, e, down):
        if self.reader.ok:
            return False
        if down and e.keyval == Gdk.KEY_q and e.state & Gdk.ModifierType.CONTROL_MASK:
            Gtk.main_quit()
        self.state.on_key(e.hardware_keycode - 8, down)  # X11: keycode = evdev + 8
        return True

    def _poll_pointer(self):
        _, x, y = self.pointer.get_position()
        if self.last_ptr is not None:
            dx, dy = x - self.last_ptr[0], y - self.last_ptr[1]
            if (dx or dy) and abs(dx) + abs(dy) < 400:
                self.state.on_move(dx, dy)
        self.last_ptr = (x, y)

    # ---- loop ----
    def _tick(self):
        now = GLib.get_monotonic_time()
        dt = min((now - self.last_time) / 1e6, 0.1)
        self.last_time = now
        self._poll_pointer()
        self.state.input_status = self.reader.status
        self.state.update(dt)
        self.area.queue_draw()
        return True
