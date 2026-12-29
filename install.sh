#!/usr/bin/env bash
# Guarda la passphrase en el llavero y deja el programa como servicio de tu sesión.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ -x .venv/bin/python ] || ./setup.sh
ASK="Passphrase de Game Telemetry (no la de tu cuenta RSI)"
if [ -t 0 ]; then
  read -rsp "$ASK: " phrase; echo
else
  phrase=$(zenity --entry --hide-text --title="Arrival Titles" --text="$ASK")
fi
[ -n "$phrase" ] || { echo "Sin passphrase: no se instala nada."; exit 1; }
printf '%s' "$phrase" | secret-tool store --label="Arrival Titles: telemetría" app arrival-titles
unset phrase
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/arrival-titles.service <<UNIT
[Unit]
Description=Arrival Titles (Star Citizen)
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart="$PWD/.venv/bin/python" -u "$PWD/app.py"
Restart=on-failure
RestartSec=5
RestartPreventExitStatus=78

[Install]
WantedBy=graphical-session.target
UNIT
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/arrival-titles.desktop <<DESKTOP
[Desktop Entry]
Type=Application
Name=Arrival Titles
Comment=Configurar los títulos de llegada
Exec="$PWD/.venv/bin/python" "$PWD/configure.py"
Icon=preferences-desktop
Categories=Game;
DESKTOP
systemctl --user daemon-reload
systemctl --user enable arrival-titles.service
systemctl --user restart arrival-titles.service
echo "En marcha. Registro: journalctl --user -u arrival-titles -f"
