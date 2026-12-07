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
