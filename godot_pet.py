#!/usr/bin/env python3
"""Godot Pet - o mascote do Godot digita e mexe o mouse junto com você.

Uso:
    python godot_pet.py              abre o pet (Linux: GTK; Windows: tkinter)
    python godot_pet.py --tk         força a versão tkinter (para testar no Linux)
    python godot_pet.py --png x.png  só salva uma imagem do pet (Linux)

O código fica no pacote `pet/`:
    logic/layout/style  compartilhados
    inputs, render, window              versão Linux (GTK + cairo + /dev/input)
    inputs_win, render_tk, window_tk    versão Windows (tkinter + ctypes)
"""
import os
import sys


def run_tk():
    from pet.window_tk import TkPetWindow
    TkPetWindow().run()


def setup_gtk():
    os.environ.setdefault("GDK_BACKEND", "x11")  # no Wayland, "sempre no topo" só via XWayland
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")


def save_png(path):
    setup_gtk()
    import cairo

    from pet.layout import H, W
    from pet.logic import PetState
    from pet.render import Renderer

    state = PetState()
    for code in (17, 30):  # simula W e A pressionadas
        state.on_key(code, True)
    for _ in range(30):
        state.update(1 / 60)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    Renderer().draw(cairo.Context(surf), state, hint=False)
    surf.write_to_png(path)


def run_gtk():
    setup_gtk()
    from gi.repository import Gtk

    from pet.window import PetWindow

    PetWindow().show_all()
    try:
        Gtk.main()
    except KeyboardInterrupt:
        pass


def main():
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "--png":
        save_png(args[1])
    elif sys.platform == "win32" or "--tk" in args:
        run_tk()
    else:
        run_gtk()


if __name__ == "__main__":
    main()
