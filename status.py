"""Estado del programa, para que el configurador pueda leerlo."""
import json, os

import backend

PATH = backend.runtime_dir() / "arrival-titles.json"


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
        data["running"] = backend.is_app_process(int(data["pid"]))
    except (OSError, ValueError, KeyError, TypeError):
        data["running"] = False
    return data
