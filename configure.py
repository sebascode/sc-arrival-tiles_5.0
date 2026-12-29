#!/usr/bin/env python3
"""Configurador: estado, arranque, tema, tamaño, posición, colores y estilo."""
import backend
import settings
import updater
import status as service
from themes import THEMES
from overlay import Overlay, app_for_overlay
from preview import SAMPLES
from title import Place
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QFormLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QSlider, QSpinBox, QWidget)

NAMES = {"stanton": "Stanton", "nyx": "Nyx", "pyro": "Pyro"}

def main():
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


    autostart = QCheckBox("Iniciar con Star Citizen (se cierra al salir del juego)", checked=backend.autostart_enabled())


    def set_autostart(on):
        ok = backend.set_autostart(on)
        autostart.setChecked(backend.autostart_enabled())
        status.setText("Cambiado." if ok else f"No se pudo: {backend.RESTART_HINT}")


    autostart.clicked.connect(set_autostart)


    def refresh():
        nonlocal last_place
        data = service.read()
        state = data.get("state")
        if state == "rejected":
            connection.setText(f"🔴 Passphrase rechazada: {backend.REJECTED_HINT}")
        elif not data["running"]:
            connection.setText("⚪ Esperando a que abras Star Citizen" if backend.autostart_enabled() else "⚪ Detenido")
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
        ok = backend.restart()
        status.setText("Reiniciado." if ok else f"No se pudo reiniciar: {backend.RESTART_HINT}")
        refresh()


    replay.clicked.connect(lambda: overlay.show_place(last_place, current()))
    restart.clicked.connect(restart_service)
    row = QHBoxLayout()
    row.addWidget(replay)
    row.addWidget(restart)
    form.addRow("Estado", connection)
    form.addRow("Último lugar", where)
    form.addRow(row)
    form.addRow("Arranque", autostart)

    auto_update = QCheckBox("Actualizar automáticamente (con el juego cerrado)", checked=data["auto_update"])
    if backend.CAN_UPDATE:
        update_button = QPushButton("Buscar actualizaciones")
        form.addRow("Versión", QLabel(updater.VERSION))
        form.addRow("", auto_update)
        form.addRow("", update_button)

        def save_auto_update(on):
            settings.save({**settings.load(), "auto_update": on})

        def check_updates():
            status.setText("Buscando…")
            app.processEvents()
            try:
                found = updater.check(asset=updater.MSI if backend.installed_by_msi() else updater.ZIP)
                if not found:
                    status.setText("Tienes la última versión.")
                elif QMessageBox.question(window, "Arrival Titles",
                                          f"Hay una versión nueva ({found[0]}). ¿Instalarla?") == QMessageBox.Yes:
                    status.setText("Descargando…")
                    app.processEvents()
                    backend.update(found)
                    app.quit()
                else:
                    status.setText("")
            except Exception as e:  # sin red, o GitHub no responde
                status.setText(f"No se pudo actualizar: {e}")

        auto_update.clicked.connect(save_auto_update)
        update_button.clicked.connect(check_updates)

    if backend.NEEDS_PASSPHRASE_FIELD:
        secret = QLineEdit(echoMode=QLineEdit.Password)
        secret.setPlaceholderText("Guardada" if backend.passphrase() else "La de Game Telemetry, no la de tu cuenta")
        connect_button = QPushButton("Guardar y conectar")

        def connect_game():
            value = secret.text().strip()
            if not value:
                status.setText("Escribe la passphrase de Game Telemetry.")
                return
            if not backend.save_passphrase(value):
                status.setText("No se pudo guardar la passphrase.")
                return
            secret.clear()
            secret.setPlaceholderText("Guardada")
            backend.stop("run")
            set_autostart(autostart.isChecked())

        if not backend.passphrase():
            autostart.setChecked(True)  # la primera vez, ligado al juego
        connect_button.clicked.connect(connect_game)
        secret.returnPressed.connect(connect_game)
        row = QHBoxLayout()
        row.addWidget(secret, 1)
        row.addWidget(connect_button)
        form.addRow("Passphrase", row)

        def remove():
            if QMessageBox.question(window, "Arrival Titles", "¿Quitar del inicio y borrar la passphrase?") == QMessageBox.Yes:
                backend.uninstall()
                autostart.setChecked(False)
                secret.setPlaceholderText("La de Game Telemetry, no la de tu cuenta")
                status.setText("Quitado. Ya puedes borrar la carpeta.")

        remove_button = QPushButton("Desinstalar")
        remove_button.clicked.connect(remove)
        if not backend.installed_by_msi():  # con MSI se desinstala desde Windows
            form.addRow("", remove_button)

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
        return {"auto_update": auto_update.isChecked(), "theme": theme.currentData(), "size": size.value(), "title_size": title_size.value(), "subtitle_size": subtitle_size.value(), "screen": screen.currentData(), "position": position.currentData(),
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


if __name__ == "__main__":
    main()
