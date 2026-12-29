"""Temas: tipografía, colores, animación y los ajustes con los que vienen.

Los inspirados en sagas usan nombres propios y fuentes libres: sin logos, arte ni fuentes oficiales.
"""
SYSTEM_COLORS = {"stanton": "#6ff0b5", "nyx": "#6ddcff", "pyro": "#ffb748"}


def _theme(label, font="Barlow", weights=(500, 600), gaps=(None, 10), ink="#fcfaf7", effect=None,
           color=None, position="lower", align="auto", size=100, title=100, subtitle=100):
    return {"label": label, "font": font, "weights": weights, "gaps": gaps, "ink": ink, "effect": effect,
            "defaults": {"position": position, "align": align, "size": size, "title_size": title,
                         "subtitle_size": subtitle, "x": 0, "y": 0,
                         "colors": dict.fromkeys(SYSTEM_COLORS, color) if color else dict(SYSTEM_COLORS)}}


THEMES = {
    "original": _theme("Por sistema (Stanton, Nyx, Pyro)"),
    "desert": _theme("Desierto · inspirado en Dune", "Jura", (300, 500), (52, 22), "#f0e2c6", "sand",
                     "#d99a5b", "center", subtitle=110),
    "fleet": _theme("Flota · inspirado en Star Trek", "Antonio", (500, 400), (8, 8), "#ffd9b0", "console",
                    "#c99bd6", "left", title=115, subtitle=130),
    "saga": _theme("Saga · inspirado en Star Wars", "Jost", (800, 600), (12, 14), "#ffd92e", "recede",
                   "#9fd8ff", "center", size=110, subtitle=120),
    "crusade": _theme("Cruzada · inspirado en Warhammer 40k", "Cinzel", (800, 600), (10, 8), "#e9dcbc",
                      "stamp", "#d9433d", "top", subtitle=120),
}
