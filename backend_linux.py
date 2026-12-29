"""Lo que depende del sistema, en Linux (systemd y llavero)."""
import os, pathlib, subprocess

HERE = pathlib.Path(__file__).resolve().parent
NEEDS_PASSPHRASE_FIELD = False  # la pide install.sh
CAN_UPDATE = False  # en Linux se actualiza con git
RESTART_HINT = "¿has ejecutado install.sh?"
REJECTED_HINT = "ejecuta install.sh con la actual"


def config_dir():
    return pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config") / "arrival-titles"


def runtime_dir():
    return pathlib.Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")


def is_app_process(pid):
    return b"app.py" in pathlib.Path(f"/proc/{pid}/cmdline").read_bytes()


def passphrase():
    return subprocess.run(["secret-tool", "lookup", "app", "arrival-titles"],
                          capture_output=True, text=True).stdout.strip()


def notify(text):
    subprocess.run(["notify-send", "Arrival Titles", text], check=False)


def autostart_enabled():
    """¿Está puesto el arranque junto a Star Citizen?"""
    return (pathlib.Path.home() / ".config/systemd/user/graphical-session.target.wants/arrival-titles-watch.service").exists()


def set_autostart(on):
    return subprocess.run([str(HERE / "autostart.sh"), "on" if on else "off"]).returncode == 0


def restart():
    # con el arranque ligado al juego, reiniciar no debe abrirlo si el juego está cerrado
    action = "try-restart" if autostart_enabled() else "restart"
    return subprocess.run(["systemctl", "--user", action, "arrival-titles.service"]).returncode == 0
