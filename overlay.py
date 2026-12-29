"""Ventana transparente, sin foco y transparente a los clics, por encima del juego."""
import os

os.environ["QT_QPA_PLATFORM"] = "xcb"  # GNOME no tiene layer-shell: va por XWayland

from PySide6.QtCore import QElapsedTimer, Qt, QTimer, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QApplication, QWidget

from title import Title, load_fonts


def app_for_overlay():
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    load_fonts()
    return app


class Overlay(QWidget):
    finished = Signal()

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.X11BypassWindowManagerHint | Qt.WindowTransparentForInput
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._title, self._clock = None, QElapsedTimer()
        self._tick = QTimer(self, interval=16, timeout=self._step)

    def show_place(self, place, options):
        """Coloca la ventana según los ajustes y reproduce el título."""
        screens = QApplication.screens()
        chosen = next((s for s in screens if s.name() == options["screen"]), QApplication.primaryScreen())
        g, factor = chosen.geometry(), options["size"] / 100
        # Al 100 %: 80 % del ancho y 28 % del alto, centrado al 71 % de la pantalla.
        w = min(g.width(), round(g.width() * 0.8 * factor))
        h = round(g.height() * 0.28 * factor)
        y = min(g.y() + round(g.height() * 0.71) - h // 2, g.y() + g.height() - h)
        self.setGeometry(g.x() + (g.width() - w) // 2, y, w, h)
        self.play(Title(place, options["effects"], options["shadow"], options["left"],
                        options["colors"][place.system]))

    def play(self, title):
        self._title = title
        self._clock.restart()
        self._tick.start()
        self.show()
        self.raise_()

    def _step(self):
        if self._clock.elapsed() / 1000 < self._title.duration:
            self.update()
            return
        self._tick.stop()
        self.hide()
        self.finished.emit()

    def paintEvent(self, _):
        if self._title:
            p = QPainter(self)
            self._title.paint(p, self.width(), self.height(), self._clock.elapsed() / 1000)
