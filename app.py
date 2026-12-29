#!/usr/bin/env python3
"""Escucha la telemetría del juego y muestra un título al llegar a cada lugar.

La passphrase sale del llavero del sistema (ver install.sh); si no está y hay terminal, se pide.
"""
import argparse, getpass, pathlib, signal, sys, threading, time

sys.path.append(str(pathlib.Path(__file__).parent / "gen"))
import grpc
from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc

import backend
import settings
import status
from overlay import Overlay, app_for_overlay
from places import ArrivalTracker
from PySide6.QtCore import QObject, Signal

BAD_PASSPHRASE = 78  # el servicio no se reinicia con este código


class Bridge(QObject):
    arrived = Signal(object)
    rejected = Signal()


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
                status.write("rejected", last, at)
                bridge.rejected.emit()
                return
            if not waiting:
                waiting = True
                print(f"Esperando al juego ({e.code().name}).", flush=True)
        status.write("waiting", last, at)
        time.sleep(3)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--port", type=int, default=2942)
    a = args.parse_args()

    phrase = backend.passphrase()
    if not phrase and sys.stdin and sys.stdin.isatty():
        phrase = getpass.getpass("Passphrase de Game Telemetry: ").strip()
    if not phrase:
        print("Falta la passphrase.")
        sys.exit(BAD_PASSPHRASE)

    app = app_for_overlay()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    overlay = Overlay()
    bridge = Bridge()
    bridge.arrived.connect(lambda place: overlay.show_place(place, settings.load()))

    def rejected():
        backend.notify(f"Passphrase rechazada: {backend.REJECTED_HINT}.")
        app.exit(BAD_PASSPHRASE)

    bridge.rejected.connect(rejected)
    threading.Thread(target=listen, args=(bridge, phrase, a.port), daemon=True).start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
