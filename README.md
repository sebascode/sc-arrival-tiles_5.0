# arrival-titles

Títulos cinematográficos al llegar a un lugar de Star Citizen, en Linux. **No oficial**: proyecto
independiente, sin respaldo de RSI ni de Cloud Imperium Games. Gratuito, sin anuncios ni patrocinios.

## Dejarlo corriendo

    ./install.sh                     # una vez: pide la passphrase; arranca y se cierra con el juego
    ./autostart.sh off               # o que corra desde que inicias sesión (también en el configurador)
    journalctl --user -u arrival-titles -f
    systemctl --user restart arrival-titles    # tras cambiar el código
    ./uninstall.sh

La passphrase se guarda en el llavero del sistema. Sin instalar: `.venv/bin/python app.py`.

## Configurar

    .venv/bin/python configure.py

Estado de la conexión y último lugar (con botones para relanzar el título y reiniciar el servicio),
tamaño (general, título y subtítulo), monitor, posición (con ajuste X/Y), alineación, color por sistema, efectos y sombra. `install.sh` también lo añade
al menú de aplicaciones.

## Windows

Descarga: [última versión](https://github.com/sebascode/sc-arrival-tiles_5.0/releases/latest). Para publicar
otra, sube una etiqueta `vX.Y.Z`: la acción «Windows» compila, prueba y publica, y los equipos con
Windows se actualizan solos con el juego cerrado. Se publican un MSI por usuario (`installer.wxs`, WiX 5, sin firmar) y un zip.
Se compila con `build_windows.ps1` (Python 3.12); las
instrucciones para quien la usa están en `LEEME-Windows.txt`.

## Temas

Por sistema (el original), Desierto, Flota, Saga y Cruzada, cada uno con sus ajustes. Los cuatro
últimos se inspiran en sagas conocidas, sin usar sus logos, arte ni fuentes; no tienen relación con
sus propietarios. Fuentes en `fonts/`, todas OFL.

## Pruebas

    ./setup.sh
    .venv/bin/python test_telemetry.py   # con el juego abierto y Game Telemetry en Yes
    .venv/bin/python test_overlay.py     # y vuelve al juego (ventana o sin bordes)

En el juego: Options → Comms, FOIP, VR & Head Tracking: Local Services Access = Local Only,
Game Telemetry = Yes. Deja Game Telemetry Actions en Off.

## Créditos y licencias

Basado en la idea y el comportamiento de
[sc-cinematic-location-titles](https://github.com/BTTN-Holdings/sc-cinematic-location-titles)
(BTTN Holdings LLC, Apache 2.0), a su vez inspirado por u/plot12340.
`sdk/` son materiales de Cloud Imperium Games sin cambios, con su propia licencia (`sdk/LICENSE`).
El diseño y las animaciones de `title.py` están adaptados de ese proyecto; `LICENSE-upstream` y
`NOTICE-upstream` son los suyos. La fuente Barlow va en `fonts/` con su licencia (OFL).
