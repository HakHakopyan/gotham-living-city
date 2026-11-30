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

    def test_identity_key_scope(self):
        from package_core import identity_key
        a={"version":"1.0.0","source_sha256":{"sdk/a.go":"x"}}
        b={"source_sha256":{"sdk/a.go":"x"},"version":"1.0.0"}
        self.assertEqual(identity_key(a),identity_key(b))
        b["source_sha256"]["sdk/a.go"]="y"
        self.assertNotEqual(identity_key(a),identity_key(b))

    def test_producer_gate(self):
        from package_core import verify_producer
        p={"checkout":"a"*40,"repository":"HakHakopyan/gotham-living-city",
           "ref":"refs/heads/feature/component-integration","run":"1","attempt":"1",
           "clean_repeat":True}
        verify_producer(p,True)
        p["clean_repeat"]=False
        with self.assertRaises(ValueError):
            verify_producer(p,True)
