import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.set_version import set_version


class TestVersion(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "plugin.yaml"
        self.original = "manifest_version: 1\nversion: 0.0.0\n"
        self.path.write_text(self.original)

    def test_version_update(self):
        set_version("1.12.3", self.path.parent)
        self.assertEqual(
            self.path.read_text(), self.original.replace("0.0.0", "1.12.3")
        )

    def test_bad_version_rejected_before_writing(self):
        for bad in ("1", "v1.0.0", "1.0.0-rc.1", "01.2.3", "1.2.3\n"):
            with self.assertRaises(ValueError):
                set_version(bad, self.path.parent)
            self.assertEqual(self.path.read_text(), self.original)

    def test_bad_manifest_rejected_before_writing(self):
        for bad in ("", self.original * 2, "version: invalid\n"):
            self.path.write_text(bad)
            with self.assertRaises(ValueError):
                set_version("1.0.0", self.path.parent)
            self.assertEqual(self.path.read_text(), bad)
