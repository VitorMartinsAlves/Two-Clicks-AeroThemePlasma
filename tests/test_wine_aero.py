"""Offline tests; never touch a real Wine prefix."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("wine_aero", Path(__file__).resolve().parents[1] / "scripts/wine_aero.py")
aero = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aero)

class FakeWine:
    def __init__(self):
        self.values = {}
    def get(self, key, name):
        return self.values.get((key, name))
    def set(self, key, name, value):
        if value is None:
            self.values.pop((key, name), None)
        else:
            self.values[key, name] = value

class WineAeroTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.prefix = Path(self.temp.name) / "prefix with spaces"
        self.windows = self.prefix / "drive_c/windows"
        self.windows.mkdir(parents=True)
        self.path = Path(self.temp.name) / "snapshot.json"
        self.state = {"prefix": str(self.prefix), "values": [], "files": {}}
        self.wine = FakeWine()
        self.args = SimpleNamespace(theme=None, font_dir=None, font_family="Noto Sans",
                                    color_name="NormalColor", size_name="NormalSize")

    def apply(self):
        with patch.dict(os.environ, {"ATP_WINE_THEME": "", "ATP_WINE_FONT_DIR": ""}):
            aero.apply(self.args, self.prefix, self.wine, self.state, self.path)

    def test_logfont(self):
        data = bytes.fromhex(aero.logfont("Segoe UI"))
        self.assertEqual(len(data), 92)
        self.assertEqual(struct.unpack("<i", data[:4])[0], -12)
        self.assertEqual(data[26], 5)
        self.assertEqual(data[28:].decode("utf-16le").rstrip("\0"), "Segoe UI")

    def test_apply_existing_theme_and_restore(self):
        theme = self.windows / "resources/themes/VistaVG Ultimate/VistaVG Ultimate.msstyles"
        theme.parent.mkdir(parents=True)
        theme.write_bytes(b"existing")
        self.wine.values[aero.THEME, "ThemeActive"] = ["REG_SZ", "0"]
        self.wine.values[aero.THEME, "Unrelated"] = ["REG_SZ", "preserve"]
        original = dict(self.wine.values)
        self.apply()
        self.assertEqual(self.wine.get(aero.THEME, "ThemeActive"), ["REG_SZ", "1"])
        self.assertIn("VistaVG Ultimate", self.wine.get(aero.THEME, "DllName")[1])
        before = self.path.read_bytes()
        self.apply()
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(aero.restore(self.prefix, self.wine, self.state, self.path), 0)
        self.assertEqual(self.wine.values, original)
        self.assertTrue(theme.exists())
        self.assertFalse(self.path.exists())

    def test_preserve_later_changes(self):
        self.apply()
        self.wine.values[aero.COLORS, "Window"] = ["REG_SZ", "0 0 0"]
        self.assertEqual(aero.restore(self.prefix, self.wine, self.state, self.path), 1)
        self.assertEqual(self.wine.get(aero.COLORS, "Window"), ["REG_SZ", "0 0 0"])
        self.assertTrue(self.path.exists())
        self.assertEqual(len(json.loads(self.path.read_text())["values"]), 1)

    def test_local_theme_and_font_files(self):
        theme = Path(self.temp.name) / "theme.msstyles"
        theme.write_bytes(b"local theme")
        source = Path(self.temp.name) / "fonts"
        source.mkdir()
        (source / "segoeui.ttf").write_bytes(b"local font")
        self.args.theme = str(theme)
        self.args.font_dir = str(source)
        self.args.font_family = None
        self.apply()
        copied = self.windows / "resources/themes/ATP-user/custom.msstyles"
        self.assertEqual(copied.read_bytes(), theme.read_bytes())
        self.assertTrue((self.windows / "Fonts/segoeui.ttf").exists())
        self.assertEqual(self.wine.get(aero.SUBSTITUTES, "MS Shell Dlg"), ["REG_SZ", "Segoe UI"])
        self.assertEqual(aero.restore(self.prefix, self.wine, self.state, self.path), 0)
        self.assertFalse(copied.exists())
        self.assertFalse((self.windows / "Fonts/segoeui.ttf").exists())
        self.assertTrue(theme.exists())

    def test_refuse_overwrite_user_theme(self):
        theme = Path(self.temp.name) / "theme.msstyles"
        theme.write_bytes(b"local")
        self.args.theme = str(theme)
        dest = self.windows / "resources/themes/ATP-user/custom.msstyles"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"other")
        with self.assertRaises(RuntimeError):
            self.apply()
        self.assertEqual(dest.read_bytes(), b"other")
        self.assertEqual(self.wine.values, {})

    def test_registry_parser(self):
        wine = aero.Wine(self.prefix, "wine")
        with patch.object(wine, "run", return_value=SimpleNamespace(returncode=0, stdout="\n    CaptionFont    REG_BINARY    AABBCC\n")):
            self.assertEqual(wine.get(aero.METRICS, "CaptionFont"), ["REG_BINARY", "aabbcc"])

if __name__ == "__main__":
    unittest.main()
