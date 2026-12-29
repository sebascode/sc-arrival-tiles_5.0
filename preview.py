#!/usr/bin/env python3
"""Muestra títulos de ejemplo sobre el juego: stanton, nyx, pyro (o los tres seguidos)."""
import argparse

import settings
from themes import THEMES
from overlay import Overlay, app_for_overlay
from title import Place
from PySide6.QtCore import QTimer

SAMPLES = {
    "stanton": Place("Orison", "Crusader  ·  Stanton", "stanton"),
    "nyx": Place("Levski", "Delamar  ·  Nyx", "nyx"),
    "pyro": Place("Ruin Station", "Terminus  ·  Pyro", "pyro"),
}


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("systems", nargs="*", help="stanton, nyx, pyro (por defecto, los tres)")
    args.add_argument("--wait", type=float, default=5, help="segundos para volver al juego")
    args.add_argument("--theme", choices=list(THEMES), help="por defecto, el guardado")
    a = args.parse_args()
    names = a.systems or list(SAMPLES)
    if unknown := set(names) - set(SAMPLES):
        args.error(f"sistema desconocido: {', '.join(unknown)}")

    app = app_for_overlay()
    overlay, queue, options = Overlay(), [SAMPLES[n] for n in names], settings.load()
    if a.theme:
        options.update(THEMES[a.theme]["defaults"], theme=a.theme)

    def next_title():
        if queue:
            overlay.show_place(queue.pop(0), options)
        else:
            app.quit()

    overlay.finished.connect(lambda: QTimer.singleShot(700, next_title))
    print(f"Vuelve al juego: empieza en {a.wait:g} s.", flush=True)
    QTimer.singleShot(int(a.wait * 1000), next_title)
    app.exec()


if __name__ == "__main__":
    main()
