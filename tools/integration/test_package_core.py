import json
import tempfile
import unittest
from pathlib import Path
from package_core import make_manifest, verify

class PackageCoreTests(unittest.TestCase):
    def test_roundtrip_and_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            binary = p / "gotham-sdk"
            binary.write_bytes(b"\x7fELF" + b"x"*100)
            identity = {"version": "fixture"}
            (p / "manifest.json").write_text(json.dumps(make_manifest(p, identity)))
            verify(p, identity)
            with self.assertRaises(ValueError):
                verify(p, {"version": "other"})
            binary.write_bytes(b"\x7fELF" + b"y"*100)
            with self.assertRaises(ValueError):
                verify(p, identity)
            binary.unlink()
            with self.assertRaises(ValueError):
                verify(p, identity)
    def test_extra_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/"extra").touch()
            with self.assertRaises(ValueError):
                verify(p, {})
