#!/usr/bin/env python3
"""Prueba 1: ¿responde la telemetría del juego desde Linux? Solo lee.

La passphrase se pide sin mostrarla y no se guarda.
"""
import argparse, getpass, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent / "gen"))
import grpc
from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc

HINTS = {
    grpc.StatusCode.UNAUTHENTICATED: "Passphrase incorrecta.",
    grpc.StatusCode.UNAVAILABLE: "No hay nada escuchando: ¿juego abierto y Game Telemetry en Yes?",
    grpc.StatusCode.UNIMPLEMENTED: "La versión del juego y la del esquema no coinciden.",
    grpc.StatusCode.RESOURCE_EXHAUSTED: "Espera un momento y vuelve a probar.",
}

args = argparse.ArgumentParser(description=__doc__)
args.add_argument("--port", type=int, default=2942)
port = args.parse_args().port
phrase = getpass.getpass("Passphrase de Game Telemetry: ").strip()

with grpc.insecure_channel(f"127.0.0.1:{port}", options=[("grpc.enable_http_proxy", 0)]) as channel:
    stream = api_pb2_grpc.GameTelemetryServiceStub(channel).TelemetryStream(
        api_pb2.TelemetryStreamRequest(), metadata=[("authorization", f"Bearer {phrase}")])
    last = None
    try:
        for count, frame in enumerate(stream):
            if count == 0:
                print("Conectado. Muévete entre lugares; Ctrl+C para salir.")
            path = tuple((n.display_name, n.id) for n in frame.actor.state.location.hierarchy)
            if path and path != last:
                last = path
                print(" > ".join(name or f"[{ident}]" for name, ident in path))
    except grpc.RpcError as e:
        sys.exit(f"{e.code().name}: {HINTS.get(e.code(), e.details())}")
    except KeyboardInterrupt:
        stream.cancel()
