import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from repair_login import activate, configured_manager, fix_lock_label, set_sddm_theme
from restore_config import restore_manifest


class LoginRepairTests(unittest.TestCase):
    def test_next_boot_manager_takes_precedence(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            link = root / "display-manager.service"
            for name in ("plasmalogin.service", "sddm.service"):
                unit = root / name
                unit.touch()
                link.unlink(missing_ok=True)
                link.symlink_to(unit)
                with patch("repair_login.subprocess.run") as systemctl:
                    self.assertEqual(name, configured_manager(link))
                    systemctl.assert_not_called()

    def test_light_palette_does_not_affect_switch_user(self):
        source = ROOT / "plasma/shells/io.gitgud.wackyideas.desktop/contents/lockscreen/AuthUI.qml"
        content = source.read_text()
        self.assertEqual(fix_lock_label(content), content)
        old = content.replace('                        label.color: "white"\n', "", 1)
        self.assertEqual(fix_lock_label(old), content)

    def test_config_precedence_and_preservation(self):
        original = "# existing\n[General]\nDisplayServer=wayland\n[Theme]\nCurrent=breeze\nCursorSize=32\n[Autologin]\nUser=\n"
        fixed = set_sddm_theme(original)
        self.assertIn("Current=sddm-theme-mod\n", fixed)
        self.assertIn("ThemeDir=/usr/share/sddm/themes\n", fixed)
        self.assertIn("# existing\n[General]\nDisplayServer=wayland\n", fixed)
        self.assertIn("CursorSize=32\n", fixed)
        self.assertIn("[Autologin]\nUser=\n", fixed)
        self.assertEqual(set_sddm_theme(fixed), fixed)
        self.assertIn("[Theme]\nCurrent=sddm-theme-mod\n", set_sddm_theme(""))

    def test_duplicate_theme_keys_are_overridden(self):
        original = "[Theme]\nCurrent=one\n[General]\nNumlock=on\n[Theme]\nCurrent=two"
        fixed = set_sddm_theme(original)
        self.assertEqual(fixed.count("Current=sddm-theme-mod"), 2)
        self.assertNotIn("Current=one", fixed)
        self.assertNotIn("Current=two", fixed)

    def test_rollback_and_repeat(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            config = root / "sddm.conf"
            manifest = root / "rollback/system.json"
            other = root / "other.conf"
            original = b"[Theme]\nCurrent=breeze\n[General]\nDisplayServer=wayland\n"
            config.write_bytes(original)
            activate(config, manifest, [config, other])
            self.assertIn(b"Current=sddm-theme-mod", config.read_bytes())
            self.assertEqual(0o600, manifest.stat().st_mode & 0o777)
            state = manifest.read_bytes()
            activate(config, manifest, [config, other])
            self.assertEqual(state, manifest.read_bytes())
            self.assertEqual((2, 0), restore_manifest(manifest, [root]))
            self.assertEqual(original, config.read_bytes())

    def test_absent_config_removed_on_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            config = root / "sddm.conf"
            manifest = root / "rollback/system.json"
            activate(config, manifest, [config])
            self.assertTrue(config.exists())
            self.assertEqual((1, 0), restore_manifest(manifest, [root]))
            self.assertFalse(config.exists())

    def test_conflict_not_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            config = root / "sddm.conf"
            manifest = root / "rollback/system.json"
            activate(config, manifest, [config])
            config.write_text("[Theme]\nCurrent=custom\n")
            with self.assertRaises(ValueError):
                activate(config, manifest, [config])
            self.assertEqual("[Theme]\nCurrent=custom\n", config.read_text())

    def test_unknown_qml_is_not_replaced(self):
        with self.assertRaises(ValueError):
            fix_lock_label("Item {}")
