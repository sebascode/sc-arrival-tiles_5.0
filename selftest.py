"""Autoprueba del ejecutable: dibuja, guarda una credencial de prueba y habla con un servidor falso."""
import os, sys, traceback
from concurrent import futures


def check(report):
    import app  # carga el cliente gRPC generado
    import grpc
    from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc
    from PySide6.QtGui import QImage, QPainter
    import backend
    from overlay import Overlay, app_for_overlay
    from places import ArrivalTracker
    from preview import SAMPLES
    from themes import THEMES
    from title import Title

    class Fake(api_pb2_grpc.GameTelemetryServiceServicer):
        def TelemetryStream(self, request, context):
            frame = api_pb2.TelemetryStreamResponse()
            for name in ("Stanton System", "Crusader", "Orison"):
                frame.actor.state.location.hierarchy.add(id=name, display_name=name)
            yield frame

    server = grpc.server(futures.ThreadPoolExecutor(2))
    api_pb2_grpc.add_GameTelemetryServiceServicer_to_server(Fake(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
        frame = next(iter(api_pb2_grpc.GameTelemetryServiceStub(channel).TelemetryStream(
            api_pb2.TelemetryStreamRequest())))
    server.stop(0)
    place = ArrivalTracker().read(frame.actor.state.location.hierarchy, 0)
    assert place.name == "Orison", place
    report.append("telemetría: ok")

    app_for_overlay()
    for theme in THEMES:
        image = QImage(1280, 400, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        Title(SAMPLES["pyro"], theme=theme).paint(painter, 1280, 400, 3)
        painter.end()
        assert any(image.pixelColor(x, y).alpha() for x in range(0, 1280, 4) for y in range(0, 400, 4)), theme
    overlay = Overlay()
    overlay.show_place(SAMPLES["nyx"], __import__("settings").load())
    report.append("dibujo y ventana: ok")

    if sys.platform == "win32":
        target = "arrival-titles/selftest"
        assert backend.save_passphrase("abc-ñ", target) and backend.passphrase(target) == "abc-ñ"
        backend.delete_passphrase(target)
        assert backend.passphrase(target) == ""
        backend.game_running()
        assert backend.is_app_process(os.getpid())
        report.append("credenciales y procesos: ok")


def run(path):
    report, code = [], 0
    try:
        check(report)
    except Exception:
        report.append(traceback.format_exc())
        code = 1
    with open(path, "w", encoding="utf-8") as out:
        out.write("\n".join(report))
    return code
