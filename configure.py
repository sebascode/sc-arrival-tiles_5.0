#!/usr/bin/env python3
"""Configurador: tamaño, monitor, colores y estilo."""
import settings
from overlay import Overlay, app_for_overlay
from preview import SAMPLES
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QWidget)

NAMES = {"stanton": "Stanton", "nyx": "Nyx", "pyro": "Pyro"}

app = app_for_overlay()
app.setQuitOnLastWindowClosed(True)
data = settings.load()
overlay = Overlay()
window = QWidget()
window.setWindowTitle("Arrival Titles")
window.setMinimumWidth(460)
form = QFormLayout(window)

size = QSlider(Qt.Horizontal, minimum=50, maximum=200, value=data["size"])
size_label = QLabel(f"{data['size']} %")
size.valueChanged.connect(lambda v: size_label.setText(f"{v} %"))
row = QHBoxLayout()
row.addWidget(size)
row.addWidget(size_label)
form.addRow("Tamaño máximo", row)

screen = QComboBox()
screen.addItem("Principal", "")
for s in app.screens():
    screen.addItem(f"{s.name()}  ({s.size().width()}×{s.size().height()})", s.name())
screen.setCurrentIndex(max(0, screen.findData(data["screen"])))
form.addRow("Monitor", screen)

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
    return {"size": size.value(), "screen": screen.currentData(), "left": left.isChecked(),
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

left = QCheckBox("Alinear a la izquierda", checked=data["left"])
effects = QCheckBox("Efectos por sistema", checked=data["effects"])
shadow = QCheckBox("Sombra", checked=data["shadow"])
for box in (left, effects, shadow):
    form.addRow("", box)


def restore():
    colors.update(settings.DEFAULTS["colors"])
    for system in NAMES:
        paint_swatch(system)
    size.setValue(settings.DEFAULTS["size"])
    screen.setCurrentIndex(0)
    left.setChecked(False)
    effects.setChecked(True)
    shadow.setChecked(True)


status = QLabel()


def store():
    try:
        settings.save(current())
        status.setText("Guardado. Se usa desde la próxima llegada.")
    except OSError as e:
        status.setText(f"No se pudo guardar: {e.strerror}")


row = QHBoxLayout()
for text, action in (("Valores originales", restore), ("Guardar", store)):
    button = QPushButton(text)
    button.clicked.connect(action)
    row.addWidget(button)
form.addRow(row)
form.addRow(status)
window.show()
app.exec()
