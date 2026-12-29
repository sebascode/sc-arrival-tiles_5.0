"""De la ubicación de la telemetría a un título.

Adaptado de Companion/Locations.cs de sc-cinematic-location-titles
(© 2026 BTTN Holdings LLC, Apache 2.0). Modificado: reescrito en Python y reducido.
"""
import re

from title import Place

# El número de estación va acotado: 3-40 y 3-41 son otros sitios.
ORBITUARY = re.compile(r"(?<![a-z0-9])orbitur?ary(?![a-z0-9])", re.I)
SUPERVISOR = re.compile(r"(?<![a-z0-9])(?:pyam[\W_]*sup(?:visr|ervisor)|supervisor[\W_]+station)[\W_]*0?3[\W_]*0?4(?![a-z0-9])", re.I)


def _station(node):
    for text in (node.display_name, node.id):
        if SUPERVISOR.search(text):
            return "supervisor"
        if ORBITUARY.search(text):
            return "orbituary"


def _system_name(text):
    return re.sub(r"\s+system$", "", text.strip(), flags=re.I).casefold()


def _repeats_system(node, root):
    if root.id.strip() and node.id.strip().casefold() == root.id.strip().casefold():
        return True
    name = _system_name(node.display_name)
    return bool(name) and name == _system_name(root.display_name)


class ArrivalTracker:
    """Devuelve un Place cuando se llega a un lugar nuevo; si no, None."""

    def __init__(self):
        self.last, self.recent = None, {}

    def read(self, path, now):
        """path: la jerarquía, de fuera hacia dentro. El sistema solo da contexto."""
        if len(path) < 2:
            return None
        root, index, station = path[0], None, None
        for i in range(1, len(path)):
            if _repeats_system(path[i], root):
                continue
            station = _station(path[i])
            if station or path[i].display_name.strip():
                index = i
            if station:
                break
        if index is None:
            return None
        leaf = path[index]
        name = leaf.display_name.strip()
        key = (leaf.id.strip() or "name:" + (station or name)).casefold()
        if key == self.last or now - self.recent.get(key, -60) < 6:  # rebotes en un límite
            return None
        self.last, self.recent[key] = key, now

        if station == "orbituary":
            return Place("Orbituary", "Bloom  ·  Pyro", "pyro")
        if station == "supervisor":
            return Place("Supervisor Station 3-4", "Pyrotechnic Amalgamated  ·  Pyro", "pyro")
        context = next(([n.display_name.strip()] for n in reversed(path[1:index])
                        if n.display_name.strip() and n.display_name.strip().casefold() != name.casefold()
                        and not _repeats_system(n, root)), [])
        system = re.sub(r"\s+system$", "", root.display_name.strip(), flags=re.I)
        if system:
            context.append(system)
        text = f"{root.id} {system}".casefold()
        kind = "pyro" if "pyro" in text else "nyx" if "nyx" in text else "stanton"
        return Place(name, "  ·  ".join(context), kind)
