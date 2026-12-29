import pathlib, shutil, tempfile, unittest
from unittest import mock

import updater


class Updates(unittest.TestCase):
    def test_versions(self):
        self.assertTrue(updater.newer("v1.10.0", "1.9.3"))
        self.assertFalse(updater.newer("v1.0.0", "1.0.0"))
        self.assertFalse(updater.newer("latest", "1.0.0"))

    def test_install_replaces_or_keeps(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            for name, text in (("new", "2"), ("app", "1")):
                (root / name / "_internal").mkdir(parents=True)
                (root / name / "_internal" / "lib").write_text(text)
                (root / name / "program.exe").write_text(text)

            def fails(*_):
                raise OSError("disco lleno")

            with mock.patch.object(shutil, "copy2", fails), self.assertRaises(OSError):
                updater.install(root / "new", root / "app", tries=1)
            self.assertEqual((root / "app" / "program.exe").read_text(), "1")
            self.assertEqual((root / "app" / "_internal" / "lib").read_text(), "1")

            updater.install(root / "new", root / "app", tries=1)
            self.assertEqual((root / "app" / "program.exe").read_text(), "2")
            self.assertEqual((root / "app" / "_internal" / "lib").read_text(), "2")
            self.assertEqual(sorted(p.name for p in (root / "app").iterdir()), ["_internal", "program.exe"])


if __name__ == "__main__":
    unittest.main()
