import unittest
from types import SimpleNamespace as N

from places import ArrivalTracker


def path(*names):
    return [N(id=n, display_name=n) for n in names]


class Arrivals(unittest.TestCase):
    def test_title_context_and_repeats(self):
        t = ArrivalTracker()
        place = t.read(path("Stanton System", "Crusader", "Orison"), 0)
        self.assertEqual((place.name, place.context, place.system),
                         ("Orison", "Crusader  ·  Stanton", "stanton"))
        self.assertIsNone(t.read(path("Stanton System", "Crusader", "Orison"), 10))

    def test_system_alone_is_not_an_arrival(self):
        t = ArrivalTracker()
        self.assertIsNone(t.read(path("Pyro System"), 0))
        self.assertIsNone(t.read(path("Pyro System", "Pyro"), 0))

    def test_boundary_bounce(self):
        t = ArrivalTracker()
        a, b = path("Nyx", "Delamar"), path("Nyx", "Delamar", "Levski")
        self.assertTrue(t.read(a, 0))
        self.assertEqual(t.read(b, 1).system, "nyx")
        self.assertIsNone(t.read(a, 2))
        self.assertEqual(t.read(a, 8).name, "Delamar")

    def test_station_wins_over_rooms(self):
        place = ArrivalTracker().read(path("Pyro", "Bloom", "Orbituary", "Clinic"), 0)
        self.assertEqual(place.name, "Orbituary")
        self.assertNotEqual(ArrivalTracker().read(path("Pyro", "Supervisor Station 3-40"), 0).name,
                            "Supervisor Station 3-4")


if __name__ == "__main__":
    unittest.main()
