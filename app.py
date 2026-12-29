#!/usr/bin/env python3
"""Escucha la telemetría del juego y muestra un título al llegar a cada lugar.

La passphrase sale del llavero del sistema (ver install.sh); si no está y hay terminal, se pide.
"""
import argparse, getpass, pathlib, signal, subprocess, sys, threading, time

sys.path.insert(0, str(pathlib.Path(__file__).parent / "gen"))
import grpc
from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc

import settings
import status
from overlay import Overlay, app_for_overlay
from places import ArrivalTracker
from PySide6.QtCore import QObject, Signal

BAD_PASSPHRASE = 78  # el servicio no se reinicia con este código


def keyring_passphrase():
    found = subprocess.run(["secret-tool", "lookup", "app", "arrival-titles"],
                           capture_output=True, text=True)
    return found.stdout.strip()


def notify(text):
    subprocess.run(["notify-send", "Arrival Titles", text], check=False)


class Bridge(QObject):
    arrived = Signal(object)
    failed = Signal()


def listen(bridge, phrase, port):
    waiting, last, at = False, None, ""
    status.write("waiting")
    while True:
        tracker, connected = ArrivalTracker(), False
        try:
            with grpc.insecure_channel(f"127.0.0.1:{port}", options=[("grpc.enable_http_proxy", 0)]) as channel:
                stream = api_pb2_grpc.GameTelemetryServiceStub(channel).TelemetryStream(
                    api_pb2.TelemetryStreamRequest(), metadata=[("authorization", f"Bearer {phrase}")])
                for frame in stream:
                    if not connected:
                        connected, waiting = True, False
                        print("Conectado al juego.", flush=True)
                        status.write("connected", last, at)
                    if place := tracker.read(frame.actor.state.location.hierarchy, time.monotonic()):
                        print(f"{place.name}  |  {place.context}", flush=True)
                        last, at = place, time.strftime("%H:%M:%S")
                        status.write("connected", last, at)
                        bridge.arrived.emit(place)
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.UNAUTHENTICATED:
                print("Passphrase rechazada.", flush=True)
                notify("Passphrase rechazada. Vuelve a ejecutar install.sh con la actual.")
                status.write("rejected", last, at)
                bridge.failed.emit()
                return
            if not waiting:
                waiting = True
                print(f"Esperando al juego ({e.code().name}).", flush=True)
        status.write("waiting", last, at)
        time.sleep(3)


args = argparse.ArgumentParser(description=__doc__)
args.add_argument("--port", type=int, default=2942)
a = args.parse_args()

phrase = keyring_passphrase()
if not phrase and sys.stdin.isatty():
    phrase = getpass.getpass("Passphrase de Game Telemetry: ").strip()
if not phrase:
    print("Falta la passphrase: ejecuta install.sh.")
    sys.exit(BAD_PASSPHRASE)

app = app_for_overlay()
signal.signal(signal.SIGINT, signal.SIG_DFL)
overlay = Overlay()
bridge = Bridge()
bridge.arrived.connect(lambda place: overlay.show_place(place, settings.load()))
bridge.failed.connect(lambda: app.exit(BAD_PASSPHRASE))
threading.Thread(target=listen, args=(bridge, phrase, a.port), daemon=True).start()
sys.exit(app.exec())
