#!/usr/bin/env bash
# Quita el servicio y borra la passphrase del llavero.
set -u
systemctl --user disable --now arrival-titles-watch.service arrival-titles.service
rm -f ~/.config/systemd/user/arrival-titles{,-watch}.service
rm -f ~/.local/share/applications/arrival-titles.desktop
systemctl --user daemon-reload
secret-tool clear app arrival-titles
