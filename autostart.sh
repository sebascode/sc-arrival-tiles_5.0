#!/usr/bin/env bash
# on: arranca y se cierra con Star Citizen. off: corre desde que inicias sesión.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
UNITS=~/.config/systemd/user
[ -f $UNITS/arrival-titles.service ] || { echo "Ejecuta antes ./install.sh"; exit 1; }
case "${1:-}" in
on)
  cat > $UNITS/arrival-titles-watch.service <<UNIT
[Unit]
Description=Arrival Titles: esperar a Star Citizen
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart="$PWD/watch.sh"
Restart=on-failure

[Install]
WantedBy=graphical-session.target
UNIT
  systemctl --user daemon-reload
  systemctl --user disable arrival-titles.service
  systemctl --user enable arrival-titles-watch.service
  systemctl --user restart arrival-titles-watch.service ;;
off)
  systemctl --user disable --now arrival-titles-watch.service
  systemctl --user enable arrival-titles.service
  systemctl --user restart arrival-titles.service ;;
*) echo "Uso: $0 on|off"; exit 2 ;;
esac
