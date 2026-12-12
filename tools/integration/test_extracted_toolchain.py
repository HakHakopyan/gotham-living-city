import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from extracted_toolchain import actual, expected, safe_name

class ExtractedToolchainTests(unittest.TestCase):
    def test_inventory_and_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / "test.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("tool", b"original")
            tree = root / "tree"
            tree.mkdir()
            (tree / "tool").write_bytes(b"original")
            self.assertEqual(expected(archive), actual(tree))
            (tree / "tool").write_bytes(b"modified")
            self.assertNotEqual(expected(archive), actual(tree))
            (tree / "extra").write_bytes(b"x")
            self.assertNotEqual(expected(archive), actual(tree))
    def test_path_rejection(self):
        for p in ("../escape", "/absolute", "a/../../b", "a\\b"):
            with self.assertRaises(ValueError):
                safe_name(p)
