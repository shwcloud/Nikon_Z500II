"""Offline checks using generated data only."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from z502_m2_settings import create


class SettingsTests(unittest.TestCase):
    def test_reference_layout(self):
        with tempfile.TemporaryDirectory() as folder:
            image, digest = create(Path(folder))
            data = image.read_bytes()
            self.assertEqual(len(data), 40370176)
            self.assertEqual(data.count(b"ENDM"), 10)
            self.assertEqual(data[0x96bd20], 1)
            self.assertEqual(data.count(0), len(data) - 41)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            self.assertEqual(digest, "7175a25b700036bcb42b5829ece00967976e3c6cf47d4c6b1050aa6f39b62907")

    def test_existing_file_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "settings-only.bin"
            image.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                create(Path(folder))
            self.assertEqual(image.read_bytes(), b"existing")
