"""Test user wallpaper handling with a fake home and Plasma command."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "scripts/install_wallpaper.sh"
SESSION = ROOT / "scripts/atp-aero-wallpaper-session"
NAME = "windows-7-official-3840x2160-13944.webp"

class WallpaperTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "home"
        (self.home / "Downloads").mkdir(parents=True)
        self.source = self.home / "Downloads" / NAME
        # The importer checks WebP headers; no actual image decoding is needed here.
        self.source.write_bytes(b"RIFF\x04\x00\x00\x00WEBP")
        self.data = root / "data"
        self.state = root / "state"
        self.state.mkdir()
        fake_bin = root / "bin"
        fake_bin.mkdir()
        fake = fake_bin / "plasma-apply-wallpaperimage"
        fake.write_text('#!/bin/sh\nprintf "%s\\n" "$1" >> "$XDG_STATE_HOME/applied"\n')
        fake.chmod(0o755)
        self.env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.data),
                        XDG_STATE_HOME=str(self.state), PATH=f"{fake_bin}:{os.environ['PATH']}",
                        CUR_DIR=str(ROOT), ATP_CI_BUILD="0", PLASMA_DEFAULT_SHELL="")
        self.env.pop("ATP_WALLPAPER", None)

    def install(self, check=True):
        return subprocess.run(["bash", "-euc",
            'log() { :; }; warn() { :; }; die() { echo "$*" >&2; exit 1; }; '
            'source "$1"; resolve_wallpaper_source; install_wallpaper_user', "bash", str(INSTALL)],
            env=self.env, check=check, capture_output=True)

    def session(self, shell):
        subprocess.run(["bash", str(SESSION)], check=True,
                       env=dict(self.env, PLASMA_DEFAULT_SHELL=shell))

    def test_local_import_and_session_isolation(self):
        self.install()
        dest = self.data / "wallpapers/AeroThemePlasmaWallpaper/contents/images/2048x1152.webp"
        self.assertEqual(dest.read_bytes(), self.source.read_bytes())
        self.session("org.kde.plasma.desktop")
        applied = self.state / "applied"
        self.assertFalse(applied.exists())
        self.session("io.gitgud.wackyideas.desktop")
        self.session("io.gitgud.wackyideas.desktop")
        self.assertEqual(applied.read_text().splitlines(), [str(dest)])

    def test_invalid_image_is_rejected(self):
        self.source.write_bytes(b"invalid image")
        self.assertNotEqual(self.install(check=False).returncode, 0)
        self.assertFalse(self.data.exists())

    def test_installed_image_is_preserved_when_source_is_absent(self):
        self.install()
        self.source.unlink()
        self.install()
        dest = self.data / "wallpapers/AeroThemePlasmaWallpaper/contents/images/2048x1152.webp"
        self.assertTrue(dest.is_file())

    def test_global_theme_declares_wallpaper(self):
        defaults = ROOT / "plasma/look-and-feel/authui7/contents/defaults"
        self.assertIn("[Wallpaper]\nImage=AeroThemePlasmaWallpaper", defaults.read_text())

if __name__ == "__main__":
    unittest.main()
