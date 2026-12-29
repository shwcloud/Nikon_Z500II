"""Phase 26 parser checks and regressions using generated data."""
from pathlib import Path
import tempfile
import unittest

from phase26_compare import difference, pair, properties


class Phase26(unittest.TestCase):
    def test_corrupt_control_rejected_even_when_equal(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "wrong"
            f.write_bytes(b"bad archive")
            with self.assertRaisesRegex(ValueError, "ZR hash mismatch"):
                pair(f, f)

    def test_node_matching(self):
        a = properties([b"/ {", b"memory@A {", b"reg = <1>;", b"no-map;", b"};", b"};"])
        b = properties([b"/ {", b"memory@B {", b"reg = <2>;", b"status = \"okay\";", b"};", b"};"])
        self.assertEqual(difference(a, b), (1, ["/memory@*/[name]", "/memory@*/reg"],
                                            ["/memory@*/no-map"], ["/memory@*/status"]))

    def test_ambiguous_node_or_partial_tree(self):
        for doc in ([b"/ {", b"memory@1 {", b"};", b"memory@2 {", b"};", b"};"],
                    [b"/ {", b"reg = <1>;"], [b"/ {", b"no-map;", b"no-map;", b"};"]):
            with self.assertRaises(ValueError):
                properties(doc)
