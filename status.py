"""Estado del programa, para que el configurador pueda leerlo."""
import json, os, pathlib

PATH = pathlib.Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "arrival-titles.json"


def write(state, place=None, at=""):
    """state: waiting | connected | rejected. place y at: la última llegada."""
    data = {"pid": os.getpid(), "state": state, "at": at,
            "place": place and {"name": place.name, "context": place.context, "system": place.system}}
    try:
        temp = PATH.with_suffix(".tmp")
        temp.write_text(json.dumps(data))
        temp.replace(PATH)
    except OSError:
        pass


def read():
    """Lo último escrito, con "running" según si ese proceso sigue vivo."""
    data = {}
    try:
        data = dict(json.loads(PATH.read_text()))
        cmdline = pathlib.Path(f"/proc/{int(data['pid'])}/cmdline").read_bytes()
        data["running"] = b"app.py" in cmdline
    except (OSError, ValueError, KeyError, TypeError):
        data["running"] = False
    return data
