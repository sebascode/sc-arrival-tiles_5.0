"""Ajustes en ~/.config/arrival-titles/config.json."""
import json, os, pathlib

PATH = pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config") / "arrival-titles" / "config.json"
DEFAULTS = {"size": 100, "screen": "", "left": False, "effects": True, "shadow": True,
            "colors": {"stanton": "#6ff0b5", "nyx": "#6ddcff", "pyro": "#ffb748"}}


def load():
    """Lo que falte o no valga se queda con el valor por defecto."""
    result = {**DEFAULTS, "colors": dict(DEFAULTS["colors"])}
    try:
        data = json.loads(PATH.read_text())
        for key in ("screen", "left", "effects", "shadow", "size"):
            if type(data.get(key)) is type(DEFAULTS[key]):
                result[key] = data[key]
        for system, color in data.get("colors", {}).items():
            if system in result["colors"] and isinstance(color, str) and len(color) == 7 and color[0] == "#":
                int(color[1:], 16)
                result["colors"][system] = color
    except (OSError, ValueError, AttributeError):
        pass
    result["size"] = min(200, max(50, result["size"]))
    return result


def save(data):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2))
    temp.replace(PATH)
