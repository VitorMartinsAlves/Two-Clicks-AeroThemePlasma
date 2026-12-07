import importlib.util
import io
import pathlib
import tarfile
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "validate_prebuilt",
    pathlib.Path(__file__).resolve().parents[1] / "scripts/validate_prebuilt.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PrebuiltPayloadTests(unittest.TestCase):
    def check_entries(self, entries):
        with tempfile.TemporaryDirectory() as directory:
            archive = pathlib.Path(directory) / "payload.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                for name, link, mode in entries:
                    info = tarfile.TarInfo(name)
                    info.mode = mode
                    if link is None:
                        info.size = 1
                        tar.addfile(info, io.BytesIO(b"x"))
                    else:
                        info.type = tarfile.SYMTYPE
                        info.linkname = link
                        tar.addfile(info)
            return MODULE.validate(archive)

    def test_valid(self):
        self.assertEqual(
            self.check_entries([
                ("usr/lib/libPlasma.so.6", None, 0o644),
                ("usr/lib/libPlasma.so", "libPlasma.so.6", 0o777),
                ("etc/xdg/aerothemeplasma/kwinrc", None, 0o644),
            ]),
            ["/etc/xdg/aerothemeplasma/kwinrc",
             "/usr/lib/libPlasma.so", "/usr/lib/libPlasma.so.6"],
        )

    def test_upstream_workspace_and_polkit(self):
        entries = [
            ("usr/share/fontconfig/conf.avail/95-segoeui-hinting.conf", None, 0o644),
            ("etc/fonts/conf.d/95-segoeui-hinting.conf",
             "../../../usr/share/fontconfig/conf.avail/95-segoeui-hinting.conf", 0o777),
            ("etc/xdg/autostart/uac-polkit-agent.desktop", None, 0o644),
            ("etc/systemd/user/plasma-polkit-agent.service.d/uac-polkit-agent.conf", None, 0o644),
        ]
        self.assertEqual(self.check_entries(entries), sorted("/" + e[0] for e in entries))

    def test_reject_unrelated_etc_entries(self):
        for path in (
            "etc/fonts/conf.d/99-unrelated.conf",
            "etc/xdg/autostart/unrelated.desktop",
            "etc/systemd/user/plasma-polkit-agent.service.d/unrelated.conf",
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.check_entries([(path, None, 0o644)])

    def test_reject_unsafe_paths(self):
        for name in ("/usr/bin/x", "usr/../etc/passwd", "etc/passwd", "home/user/x"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.check_entries([(name, None, 0o644)])

    def test_reject_escape_symlink(self):
        with self.assertRaises(ValueError):
            self.check_entries([("usr/lib/x", "../../../etc/passwd", 0o777)])

    def test_reject_symlink_parent(self):
        with self.assertRaises(ValueError):
            self.check_entries([
                ("usr/lib/dir", "/usr/share/dir", 0o777),
                ("usr/lib/dir/x", None, 0o644),
            ])

    def test_reject_duplicate_and_setuid(self):
        with self.assertRaises(ValueError):
            self.check_entries([("usr/bin/x", None, 0o4755)])
        with self.assertRaises(ValueError):
            self.check_entries([("usr/bin/x", None, 0o755)] * 2)


if __name__ == "__main__":
    unittest.main()
