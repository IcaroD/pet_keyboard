"""Janela tkinter (versão Windows): liga entrada -> lógica -> estética.

No Windows: sem borda, sempre no topo, fundo transparente (cliques no fundo
atravessam a janela) e teclado/mouse globais via inputs_win.
Em outros sistemas abre igual, mas com fundo cinza e reagindo só com foco (útil para testar).
"""
import sys
import time
import tkinter as tk

from .layout import H, W
from .logic import BTN_LEFT, BTN_RIGHT, PetState
from .render_tk import TkRenderer

FRAME_MS = 16
TRANSPARENT = "#ff00ff"  # cor-chave: vira transparente no Windows
IS_WINDOWS = sys.platform == "win32"


class TkPetWindow:
    def __init__(self):
        if IS_WINDOWS:
            try:  # evita borrão e borda rosa em telas com escala (125%, 150%...)
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
        self.root = root = tk.Tk()
        root.title("Godot Pet")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        bg = TRANSPARENT if IS_WINDOWS else "#3a3d46"
        if IS_WINDOWS:
            root.attributes("-transparentcolor", TRANSPARENT)
        self.canvas = tk.Canvas(root, width=W, height=H, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack()

        self.state = PetState()
        self.renderer = TkRenderer(self.canvas)
        self.input = None
        if IS_WINDOWS:
            from .inputs_win import WinInput
            self.input = WinInput(self.state)
            self.state.input_status = "ok"
        else:
            self.state.input_status = "noperm"
            root.bind("<KeyPress>", lambda e: self.state.on_key(e.keycode - 8, True))
            root.bind("<KeyRelease>", lambda e: self.state.on_key(e.keycode - 8, False))
            self.canvas.bind("<ButtonPress-3>", lambda e: self.state.on_button(BTN_RIGHT, True), add="+")
            self.canvas.bind("<ButtonRelease-3>", lambda e: self.state.on_button(BTN_RIGHT, False))
            self.canvas.bind("<ButtonRelease-1>", lambda e: self.state.on_button(BTN_LEFT, False))

        self._build_menu()
        self.canvas.bind("<ButtonPress-1>", self._drag_start)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<ButtonPress-3>", self._menu_popup, add="+")
        self.last_ptr = root.winfo_pointerxy()
        self.last_time = time.perf_counter()

        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{W}x{H}+{max(0, sw - W - 40)}+{max(0, sh - H - 60)}")
        root.after(FRAME_MS, self._tick)

    def _build_menu(self):
        self.topmost = tk.BooleanVar(value=True)
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_checkbutton(label="Sempre no topo", variable=self.topmost,
                                  command=lambda: self.root.attributes("-topmost", self.topmost.get()))
        self.menu.add_separator()
        self.menu.add_command(label="Sair", command=self.root.destroy)

    def _menu_popup(self, e):
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def _drag_start(self, e):
        self.drag_off = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        if not self.input:
            self.state.on_button(BTN_LEFT, True)

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self.drag_off[0]}+{e.y_root - self.drag_off[1]}")

    def _tick(self):
        now = time.perf_counter()
        dt = min(now - self.last_time, 0.1)
        self.last_time = now
        if self.input:
            self.input.poll()
        else:
            x, y = self.root.winfo_pointerxy()
            dx, dy = x - self.last_ptr[0], y - self.last_ptr[1]
            if (dx or dy) and abs(dx) + abs(dy) < 400:
                self.state.on_move(dx, dy)
            self.last_ptr = (x, y)
        self.state.update(dt)
        self.renderer.draw(self.state)
        self.root.after(FRAME_MS, self._tick)

    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass
