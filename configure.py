#!/usr/bin/env python3
"""Configurador: estado, arranque, tema, tamaño, posición, colores y estilo."""
import pathlib

import settings
import status as service
from themes import THEMES
from overlay import Overlay, app_for_overlay
from preview import SAMPLES
from title import Place
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QSpinBox, QWidget)

NAMES = {"stanton": "Stanton", "nyx": "Nyx", "pyro": "Pyro"}

app = app_for_overlay()
app.setQuitOnLastWindowClosed(True)
data = settings.load()
overlay = Overlay()
window = QWidget()
window.setWindowTitle("Arrival Titles")
window.setMinimumWidth(460)
form = QFormLayout(window)

connection, where = QLabel(), QLabel()
where.setTextFormat(Qt.PlainText)  # el texto viene del juego
where.setWordWrap(True)
replay, restart = QPushButton("Relanzar título"), QPushButton("Reiniciar")
last_place = None


def with_game():
    """¿Está puesto el arranque junto a Star Citizen?"""
    return (pathlib.Path.home() / ".config/systemd/user/graphical-session.target.wants/arrival-titles-watch.service").exists()


autostart = QCheckBox("Iniciar con Star Citizen (se cierra al salir del juego)", checked=with_game())


def set_autostart(on):
    autostart.setEnabled(False)
    process = QProcess(window)

    def done(code, _):
        autostart.setEnabled(True)
        autostart.setChecked(with_game())
        status.setText("Cambiado." if code == 0 else "No se pudo: ¿has ejecutado install.sh?")

    process.finished.connect(done)
    process.start(str(pathlib.Path(__file__).resolve().parent / "autostart.sh"), ["on" if on else "off"])


autostart.clicked.connect(set_autostart)


def refresh():
    global last_place
    data = service.read()
    state = data.get("state")
    if state == "rejected":
        connection.setText("🔴 Passphrase rechazada: ejecuta install.sh")
    elif not data["running"]:
        connection.setText("⚪ Esperando a que abras Star Citizen" if with_game() else "⚪ Detenido")
    elif state == "connected":
        connection.setText("🟢 Conectado al juego")
    else:
        connection.setText("🟡 Esperando al juego")
    try:
        last_place = Place(**data["place"])
        where.setText(f"{last_place.name}  ·  {last_place.context}  ({data['at']})")
    except (KeyError, TypeError):
        last_place = None
        where.setText("Aún sin ubicación")
    replay.setEnabled(last_place is not None and last_place.system in settings.DEFAULTS["colors"])


def restart_service():
    restart.setEnabled(False)
    process = QProcess(window)

    def done(code, _):
        restart.setEnabled(True)
        status.setText("Reiniciado." if code == 0 else "No se pudo reiniciar: ¿has ejecutado install.sh?")
        refresh()

    process.finished.connect(done)
    process.start("systemctl", ["--user", "try-restart" if with_game() else "restart", "arrival-titles.service"])


replay.clicked.connect(lambda: overlay.show_place(last_place, current()))
restart.clicked.connect(restart_service)
row = QHBoxLayout()
row.addWidget(replay)
row.addWidget(restart)
form.addRow("Estado", connection)
form.addRow("Último lugar", where)
form.addRow(row)
form.addRow("Arranque", autostart)

def slider(key, label, maximum):
    bar = QSlider(Qt.Horizontal, minimum=50, maximum=maximum, value=data[key])
    value = QLabel(f"{data[key]} %", minimumWidth=50)
    bar.valueChanged.connect(lambda v: value.setText(f"{v} %"))
    row = QHBoxLayout()
    row.addWidget(bar)
    row.addWidget(value)
    form.addRow(label, row)
    return bar


theme = QComboBox()
for key, look in THEMES.items():
    theme.addItem(look["label"], key)
theme.setCurrentIndex(theme.findData(data["theme"]))
form.addRow("Tema", theme)

size = slider("size", "Tamaño general", 200)
title_size = slider("title_size", "Tamaño del título", 250)
subtitle_size = slider("subtitle_size", "Tamaño del subtítulo", 250)

screen = QComboBox()
screen.addItem("Principal", "")
for s in app.screens():
    screen.addItem(f"{s.name()}  ({s.size().width()}×{s.size().height()})", s.name())
screen.setCurrentIndex(max(0, screen.findData(data["screen"])))
form.addRow("Monitor", screen)


def choices(key, labels):
    box = QComboBox()
    for value, label in labels:
        box.addItem(label, value)
    box.setCurrentIndex(box.findData(data[key]))
    return box


position = choices("position", [("lower", "Tercio inferior"), ("top", "Arriba"), ("center", "Centro"),
                                ("bottom", "Abajo"), ("left", "Izquierda"), ("right", "Derecha")])
align = choices("align", [("auto", "Según la posición"), ("left", "Izquierda"), ("center", "Centrado"),
                          ("right", "Derecha")])
offset_x = QSpinBox(minimum=-5000, maximum=5000, singleStep=100, value=data["x"], suffix=" px")
offset_y = QSpinBox(minimum=-3000, maximum=3000, singleStep=100, value=data["y"], suffix=" px")
row = QHBoxLayout()
for label, box in (("X →", offset_x), ("Y ↓", offset_y)):
    row.addWidget(QLabel(label))
    row.addWidget(box, 1)
form.addRow("Posición", position)
form.addRow("Ajuste fino", row)
form.addRow("Alineación", align)

colors = dict(data["colors"])
swatches = {}


def paint_swatch(system):
    ink = "#000000" if QColor(colors[system]).lightness() > 128 else "#ffffff"
    swatches[system].setText(colors[system])
    swatches[system].setStyleSheet(f"background: {colors[system]}; color: {ink}; padding: 6px;")


def pick(system):
    chosen = QColorDialog.getColor(QColor(colors[system]), window, f"Color de {NAMES[system]}")
    if chosen.isValid():
        colors[system] = chosen.name()
        paint_swatch(system)


def current():
    return {"theme": theme.currentData(), "size": size.value(), "title_size": title_size.value(), "subtitle_size": subtitle_size.value(), "screen": screen.currentData(), "position": position.currentData(),
            "x": offset_x.value(), "y": offset_y.value(), "align": align.currentData(),
            "effects": effects.isChecked(), "shadow": shadow.isChecked(), "colors": dict(colors)}


for system, label in NAMES.items():
    swatches[system] = QPushButton()
    swatches[system].clicked.connect(lambda _, s=system: pick(s))
    paint_swatch(system)
    test = QPushButton("Probar")
    test.clicked.connect(lambda _, s=system: overlay.show_place(SAMPLES[s], current()))
    row = QHBoxLayout()
    row.addWidget(swatches[system], 1)
    row.addWidget(test)
    form.addRow(f"Color {label}", row)

effects = QCheckBox("Animaciones", checked=data["effects"])
shadow = QCheckBox("Sombra", checked=data["shadow"])
for box in (effects, shadow):
    form.addRow("", box)


def apply_theme(*_):
    """Cada tema viene con sus ajustes; el monitor se respeta."""
    look = THEMES[theme.currentData()]["defaults"]
    colors.update(look["colors"])
    for system in NAMES:
        paint_swatch(system)
    for key, bar in (("size", size), ("title_size", title_size), ("subtitle_size", subtitle_size)):
        bar.setValue(look[key])
    position.setCurrentIndex(position.findData(look["position"]))
    align.setCurrentIndex(align.findData(look["align"]))
    offset_x.setValue(look["x"])
    offset_y.setValue(look["y"])
    debounce.start()


def restore():
    """Vuelve a los ajustes de fábrica del tema elegido."""
    apply_theme()
    screen.setCurrentIndex(0)
    effects.setChecked(True)
    shadow.setChecked(True)


theme.activated.connect(apply_theme)
status = QLabel()


def store():
    try:
        settings.save(current())
        status.setText("Guardado. Se usa desde la próxima llegada.")
    except OSError as e:
        status.setText(f"No se pudo guardar: {e.strerror}")


def show_live():
    """Al mover algo: se ve al momento, quieto (sin efectos) y sin guardar."""
    place = last_place if last_place and last_place.system in NAMES else SAMPLES["nyx"]
    overlay.show_place(place, {**current(), "effects": False})
    status.setText("Sin guardar: las llegadas usan los ajustes anteriores.")


debounce = QTimer(window, singleShot=True, interval=150, timeout=show_live)
for signal in (size.valueChanged, title_size.valueChanged, subtitle_size.valueChanged, offset_x.valueChanged, offset_y.valueChanged, position.currentIndexChanged,
               align.currentIndexChanged, screen.currentIndexChanged):
    signal.connect(lambda _: debounce.start())

row = QHBoxLayout()
for text, action in (("Valores del tema", restore), ("Guardar", store)):
    button = QPushButton(text)
    button.clicked.connect(action)
    row.addWidget(button)
form.addRow(row)
form.addRow(status)
timer = QTimer(window, interval=1000, timeout=refresh)
timer.start()
refresh()
window.show()
app.exec()
