#!/usr/bin/env bash
# Vigilante ligero: el programa solo corre mientras Star Citizen está abierto.
running=""
while true; do
  if pgrep -x StarCitizen.exe >/dev/null; then now=1; else now=0; fi
  if [ "$now" != "$running" ]; then
    if [ "$now" = 1 ]; then systemctl --user start arrival-titles.service
    else systemctl --user stop arrival-titles.service; fi
    running=$now
  fi
  sleep 10
done
