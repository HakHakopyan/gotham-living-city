"""Material source seed contract tests; no network or renderer."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_pbr_assets import MAPS, read_seed, selection_plan, urls

class SourceSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.seed = Path(self.temp.name)
        self.assets = {"brick": "Bricks075B"}
        self.lock = {"brick": {"hashes": {}}}
        source, url = urls("Bricks075B")
        self.record = {"source": source, "download": url, "license": "CC0-1.0",
                       "archive_sha256": "a"*64, "files": {}}
        for role in MAPS:
            name = f"brick_{role}.jpg"
            raw = b"\xff\xd8" + role.encode()
            sha = hashlib.sha256(raw).hexdigest()
            (self.seed / name).write_bytes(raw)
            self.record["files"][name] = sha
            self.lock["brick"]["hashes"][role] = sha
        self.write_provenance()

    def write_provenance(self):
        (self.seed / "provenance.json").write_text(json.dumps({"brick": self.record}))

    def test_exact_seed(self):
        maps, provenance = read_seed(self.seed, self.lock, self.assets)
        self.assertEqual(len(maps), len(MAPS))
        self.assertEqual(provenance, (self.seed / "provenance.json").read_bytes())

    def test_corrupted_map(self):
        (self.seed / "brick_albedo.jpg").write_bytes(b"\xff\xd8changed")
        with self.assertRaisesRegex(ValueError, "Unapproved source texture"):
            read_seed(self.seed, self.lock, self.assets)

    def test_wrong_license(self):
        self.record["license"] = "unknown"
        self.write_provenance()
        with self.assertRaisesRegex(ValueError, "Unapproved seed provenance"):
            read_seed(self.seed, self.lock, self.assets)

    def test_selection_plan_has_locked_provenance(self):
        self.lock["brick"].update({"asset": "Bricks075B", "size": [1024, 512]})
        selected = selection_plan(self.lock, ["brick", "brick"])["selection"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["license"], "CC0-1.0")
        self.assertEqual(selected[0]["dimensions_px"], [1024, 512])
        self.assertEqual(selected[0]["maps"], self.lock["brick"]["hashes"])
        with self.assertRaisesRegex(ValueError, "Unknown material"):
            selection_plan(self.lock, ["missing"])

    def test_missing_map(self):
        (self.seed / "brick_normal_gl.jpg").unlink()
        with self.assertRaisesRegex(ValueError, "Invalid seed file"):
            read_seed(self.seed, self.lock, self.assets)

if __name__ == "__main__":
    unittest.main()
