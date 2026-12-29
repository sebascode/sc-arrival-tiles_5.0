"""Ajustes en config.json, en la carpeta de configuración del sistema."""
import json

import backend
from themes import SYSTEM_COLORS, THEMES

PATH = backend.config_dir() / "config.json"
POSITIONS = ("lower", "top", "center", "bottom", "left", "right")
ALIGNMENTS = ("auto", "left", "center", "right")
DEFAULTS = {"auto_update": True, "theme": "original", "size": 100, "title_size": 100, "subtitle_size": 100, "screen": "", "position": "lower", "x": 0, "y": 0, "align": "auto", "effects": True, "shadow": True,
            "colors": dict(SYSTEM_COLORS)}


def load():
    """Lo que falte o no valga se queda con el valor por defecto."""
    result = {**DEFAULTS, "colors": dict(DEFAULTS["colors"])}
    try:
        data = json.loads(PATH.read_text())
        if data.get("left") is True:  # ajuste antiguo
            result["align"] = "left"
        for key in ("auto_update", "theme", "screen", "position", "x", "y", "align", "effects", "shadow", "size", "title_size", "subtitle_size"):
            if type(data.get(key)) is type(DEFAULTS[key]):
                result[key] = data[key]
        for system, color in data.get("colors", {}).items():
            if system in result["colors"] and isinstance(color, str) and len(color) == 7 and color[0] == "#":
                int(color[1:], 16)
                result["colors"][system] = color
    except (OSError, ValueError, AttributeError):
        pass
    result["size"] = min(200, max(50, result["size"]))
    for key in ("title_size", "subtitle_size"):
        result[key] = min(250, max(50, result[key]))
    for key, valid in (("theme", tuple(THEMES)), ("position", POSITIONS), ("align", ALIGNMENTS)):
        if result[key] not in valid:
            result[key] = DEFAULTS[key]
    return result


def save(data):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2))
    temp.replace(PATH)
