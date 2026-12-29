"""Dibujo y animación del título.

Adaptado a Qt desde Companion/TitleArt.cs de sc-cinematic-location-titles
(© 2026 BTTN Holdings LLC, Apache 2.0). Modificado: reescrito en Python.
"""
import math, pathlib, random
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from themes import THEMES
from PySide6.QtGui import QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen

INK = QColor(252, 250, 247)
ACCENTS = {"stanton": QColor(111, 240, 181), "nyx": QColor(109, 220, 255), "pyro": QColor(255, 183, 72)}
SHADOW = QColor(3, 5, 10, 155)
EDGE = QColor(5, 8, 16, 184)


@dataclass(frozen=True)
class Place:
    name: str
    context: str
    system: str  # stanton | nyx | pyro


def load_fonts():
    """Barlow incluida; hace falta una QApplication creada."""
    for f in (pathlib.Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _line(text, size, gap, weight, family="Barlow"):
    """Letras sueltas con espaciado ancho, para poder animarlas una a una."""
    font = QFont(family)
    font.setPixelSize(size)
    font.setWeight(QFont.Weight(weight))
    font.setVariableAxis(QFont.Tag("wght"), weight)
    metrics = QFontMetricsF(font)
    letters, whole, x = [], QPainterPath(), 0.0
    whole.setFillRule(Qt.WindingFill)
    for char in text:
        path = QPainterPath()
        path.setFillRule(Qt.WindingFill)
        path.addText(x, 0, font, char)
        if not path.isEmpty():
            letters.append(path)
            whole.addPath(path)
        x += metrics.horizontalAdvance(char) + gap
    return letters, whole


def _pen(color, width):
    return QPen(QBrush(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


class Title:
    def __init__(self, place, effects=True, shadow=True, align="center", accent=None,
                 title_size=100, subtitle_size=100, theme="original"):
        look = THEMES[theme]
        self.theme, self.ink = theme, QColor(look["ink"])
        self.style = (look["effect"] or place.system) if effects else "simple"
        self.accent = QColor(accent) if accent else ACCENTS[place.system]
        self.shadow, self.align = shadow, align
        long = len(place.name) >= 18
        self.title_factor, self.context_factor = title_size / 100, subtitle_size / 100
        gap, context_gap = look["gaps"]
        self.letters, self.title = _line(place.name.upper(), 100, gap or (18 if long else 30),
                                         look["weights"][0], look["font"])
        _, self.context = _line(place.context.upper(), 39 if long else 29, context_gap,
                                look["weights"][1], look["font"])
        self.duration = 4.0 if self.style == "simple" else 6.2
        self._cache = {}

    def _draw(self, p, path, ink, edge=EDGE):
        if self.shadow:
            p.strokePath(path.translated(0, 2.7), _pen(SHADOW, 4.5))
            p.fillPath(path.translated(0, 2.7), SHADOW)
        p.strokePath(path, _pen(edge, 3.2))
        p.fillPath(path, ink)

    def _sprite(self, scale, ghost=None):
        """El título ya dibujado (o un fantasma de color): recortarlo cuesta mucho menos."""
        key = (round(scale, 4), ghost)
        if key not in self._cache:
            area = self.title.boundingRect().adjusted(-8, -8, 8, 10)
            image = QImage(math.ceil(area.width() * scale), math.ceil(area.height() * scale),
                           QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            p = QPainter(image)
            p.setRenderHint(QPainter.Antialiasing)
            p.scale(scale, scale)
            p.translate(-area.topLeft())
            if ghost:
                p.fillPath(self.title, QColor(*ghost))
            else:
                self._draw(p, self.title, self.ink)
            p.end()
            self._cache[key] = area, image
        return self._cache[key]

    def paint(self, p: QPainter, w, h, t):
        p.setRenderHint(QPainter.Antialiasing)
        b, c = self.title.boundingRect(), self.context.boundingRect()
        # Cada línea tiene su escala y su tope de ancho: una no encoge a la otra.
        base = min(h / 430, w * 0.87 / max(1.0, b.width(), c.width()))
        title_scale = min(base * self.title_factor, w * 0.87 / max(1.0, b.width()))
        context_scale = min(base * self.context_factor, w * 0.87 / max(1.0, c.width()))
        has_context = not self.context.isEmpty()
        if self.style == "simple":
            fade = min(1.0, max(0.0, min(t, self.duration - t) / 0.2))
        else:
            fade = _ease((self.duration - t) / 1.25)

        def start(rect):
            return -rect.x() - rect.width() * {"left": 0, "center": 0.5, "right": 1}[self.align]

        p.save()
        p.translate(w * {"left": 0.065, "center": 0.5, "right": 0.935}[self.align], h / 2 - (28 * base if has_context else 0))
        p.setOpacity(fade)
        p.save()
        if self.style == "recede":  # llega grande y se va alejando
            zoom = 1 + 0.35 * (1 - _ease(t / 1.6)) - 0.05 * t / self.duration
            p.scale(title_scale * zoom, title_scale * zoom)
            p.setOpacity(fade * _ease(t / 0.8))
        elif self.style == "stamp":  # cae como un sello
            zoom = 1 + 0.28 * (1 - min(1.0, t / 0.32)) ** 2
            p.scale(title_scale * zoom, title_scale * zoom)
            p.setOpacity(fade * min(1.0, t / 0.2))
        else:
            p.scale(title_scale, title_scale)
        p.translate(start(b), -b.y() - b.height() / 2)
        if self.style == "stanton":
            self._stagger(p, t, fade)
        elif self.style == "pyro":
            self._glitch(p, b, t, fade)
        elif self.style == "sand":
            self._sand(p, t, fade)
        elif self.style == "console":
            p.setClipRect(QRectF(b.left() - 10, b.top() - 10, (b.width() + 20) * _ease((t - 0.35) / 0.9),
                                 b.height() + 24), Qt.IntersectClip)
            self._draw(p, self.title, self.ink)
        elif self.style == "stamp":
            self._draw(p, self.title, self.ink)
            if 0.2 < t < 0.9:  # destello del golpe
                p.setOpacity(fade * (1 - _ease((t - 0.2) / 0.7)))
                p.fillPath(self.title, self.accent)
        elif self.style == "nyx" and t < 2.2:
            self._eclipse(p, b, t, fade)
        else:
            self._draw(p, self.title, self.ink)
        p.restore()
        if has_context:
            p.setOpacity(fade * (1 if self.style == "simple" else _ease((t - 0.52) / 1.02)))
            p.translate(0, b.height() / 2 * title_scale + 37 * base)
            p.scale(context_scale, context_scale)
            p.translate(start(c), -c.y())
            self._draw(p, self.context, self.accent)
        p.restore()
        if self.theme in ("desert", "fleet", "crusade"):
            self._ornament(p, w, h, base, b, c, title_scale, context_scale, t, fade)

    def _stagger(self, p, t, fade):
        for i, letter in enumerate(self.letters):
            a = _ease((t - 1.05 * i / len(self.letters)) / 0.86)
            moved = letter.translated(0, (1 - a) * 6)
            if a < 1:
                p.setOpacity(fade * a * 0.36 * (1 - a))
                p.strokePath(moved, _pen(self.accent, 13))
            p.setOpacity(fade * a)
            self._draw(p, moved, self.ink)
            if a < 1:
                p.setOpacity(fade * a * (1 - a * a))
                p.strokePath(moved, _pen(self.accent, 5))

    def _sand(self, p, t, fade):
        """Las letras se juntan desde el viento, cada una a su ritmo."""
        rng = random.Random(7)
        for letter in self.letters:
            a = _ease((t - rng.random() * 0.9) / 1.5)
            p.setOpacity(fade * a)
            self._draw(p, letter.translated((1 - a) * rng.uniform(40, 150), (1 - a) * rng.uniform(-30, 30)),
                       self.ink)

    def _ornament(self, p, w, h, base, b, c, title_scale, context_scale, t, fade):
        """Líneas propias del tema, encima y debajo del texto."""
        grow = 1.0 if self.style == "simple" else _ease((t - 0.2) / 1.2)
        middle = h / 2 - 28 * base
        half = b.height() / 2 * title_scale
        below = middle + half + 37 * base + c.height() * context_scale
        width = max(b.width() * title_scale, c.width() * context_scale)
        anchor = w * {"left": 0.065, "center": 0.5, "right": 0.935}[self.align]
        left = anchor - width * {"left": 0, "center": 0.5, "right": 1}[self.align]
        p.save()
        p.setOpacity(fade)
        p.setPen(Qt.NoPen)
        p.setBrush(self.accent)
        line = width * grow
        x = left + (width - line) / 2
        if self.theme == "desert":  # una línea fina entre el nombre y el lugar
            p.drawRect(QRectF(x, middle + half + 17 * base, line, max(1.0, 1.6 * base)))
        elif self.theme == "fleet":  # barras redondeadas de consola
            tall, x = 12 * base, left
            for y, parts in ((middle - half - 26 * base, ((0, 0.16), (0.17, 0.72), (0.73, 1))),
                             (below + 18 * base, ((0, 0.55), (0.56, 0.68), (0.69, 1)))):
                for i, (start, end) in enumerate(parts):
                    shown = min(end, grow) - start
                    if shown > 0:
                        p.setBrush(self.accent if i != 1 else self.ink)
                        p.drawRoundedRect(QRectF(x + width * start, y, width * shown, tall), tall / 2, tall / 2)
        else:  # filetes con un rombo en el centro
            for y in (middle - half - 24 * base, below + 24 * base):
                p.drawRect(QRectF(x, y, line, max(1.0, 2.2 * base)))
                p.save()
                p.translate(left + width / 2, y + 1.1 * base)
                p.rotate(45)
                p.drawRect(QRectF(-8 * base, -8 * base, 16 * base, 16 * base))
                p.restore()
        p.restore()

    def _eclipse(self, p, b, t, fade):
        end = b.left() - 120 + (b.width() + 240) * _ease(t / 2.2)
        p.setOpacity(fade * 0.26 * _ease(t / 0.55))
        self._draw(p, self.title, self.accent)
        p.setOpacity(fade)

        def reveal(color):
            g = QLinearGradient(end - 85, 0, end + 27, 0)
            g.setColorAt(0, color)
            g.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            return QBrush(g)

        p.strokePath(self.title, _pen(reveal(EDGE), 3.2))
        p.fillPath(self.title, reveal(self.ink))
        shine = QLinearGradient(end - 115, 0, end + 29, 0)
        clear = QColor(self.accent)
        clear.setAlpha(0)
        for stop, color in ((0, clear), (0.4, self.accent),
                            (0.68, QColor(255, 255, 255)), (1, QColor(255, 255, 255, 0))):
            shine.setColorAt(stop, color)
        shine.setSpread(QLinearGradient.PadSpread)
        p.fillPath(self.title, QBrush(shine))

    def _glitch(self, p, b, t, fade):
        power = 1 - _ease((t - 0.2) / 0.85)
        scale = p.transform().m11()

        def blit(dx, ghost=None):
            area, image = self._sprite(scale, ghost)
            p.drawImage(QRectF(area.x() + dx, area.y(), image.width() / scale, image.height() / scale), image)

        def slice_(top, height, shift, ghosts=0.0):
            p.save()
            p.setClipRect(QRectF(b.x() - 60, top, b.width() + 120, height), Qt.IntersectClip)
            p.translate(shift, 0)
            if ghosts:
                blit(-ghosts, (255, 211, 91, 128))
                blit(ghosts, (255, 133, 26, 128))
            blit(0)
            p.restore()

        if power > 0:  # entrada: bandas que saltan
            rng = random.Random(int(t * 19))
            p.setOpacity(fade * (0.42 + 0.58 * _ease(t / 0.52)))
            y = b.top() - 5
            while y < b.bottom() + 5:
                height = rng.randrange(4, 23)
                slice_(y, height, 0.5 * power * rng.randrange(-33, 34), power * 6)
                y += height
        else:  # reposo: un tirón breve de una banda estrecha
            beat = (t - 1.05) / 0.83
            index, pulse = int(beat), (beat - int(beat)) / 0.23
            if pulse >= 1:
                self._draw(p, self.title, self.ink)
            else:
                top = b.top() + b.height() * (0.15 + 0.7 * ((index * 37 + 13) % 100) / 100)
                shift = (1.4 if index % 2 == 0 else -1.4) * math.sin(math.pi * pulse)
                slice_(b.top() - 8, top - b.top() + 8, 0)
                slice_(top, 2, shift)
                slice_(top + 2, b.bottom() + 6 - top, 0)
        p.save()  # líneas de barrido, solo dentro de las letras
        p.setOpacity(fade)
        p.setClipPath(self.title, Qt.IntersectClip)
        stripe = self.accent.darker(125)
        stripe.setAlpha(29)
        y = b.top() + 0.45 * math.sin(t * 3.7)
        while y < b.bottom():
            p.fillRect(QRectF(b.left(), y, b.width(), 1.65), stripe)
            y += 7
        p.restore()
