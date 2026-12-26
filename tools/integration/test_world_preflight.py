import hashlib
import tempfile
import unittest
from pathlib import Path
from world_preflight import EVIDENCE, REF, compose, gate, inputs, review, sha, verify, write


class WorldPreflightTests(unittest.TestCase):
    def test_exact_world_placement_and_no_duplicate_geometry(self):
        node = {"id": "fixture.box", "version": "1.0.0"}
        kit = {"schema": 2, "units": "cm", "nodes": [node]}
        layout = {"schema": 1, "units": "m", "nodes": [], "roots": ["fixture.box@1.0.0"], "entities": [
            {"id": "a", "asset": "fixture.box@1.0.0", "position": [2.5, 0.12, -3], "quarter_turns": 1},
            {"id": "b", "asset": "fixture.box@1.0.0", "position": [9, 0, 3], "quarter_turns": 2}]}
        result = compose(kit, layout)
        self.assertEqual(result["roots"], [REF])
        self.assertEqual(len(result["nodes"]), 2)
        parts = result["nodes"][-1]["parts"]
        self.assertEqual(parts[0]["transform"], {"translation_cm": [250, 300, 12], "quarter_turns": 1})
        self.assertEqual(parts[1]["transform"], {"translation_cm": [900, -300, 0], "quarter_turns": 2})
        layout["entities"][1]["id"] = "a"
        with self.assertRaisesRegex(ValueError, "entity id"):
            compose(kit, layout)

    def test_review_is_bound_to_source_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ("kit.json", "layout.json", "style.json", "references.json")
            for rel in (*names, "sdk/go.mod", "sdk/core.go", "tools/integration/world_preflight.py"):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            out = root / "out"
            out.mkdir()
            for name in EVIDENCE:
                (out / name).write_text(name)
            hashes = {n: sha(out / n) for n in EVIDENCE}
            manifest = {"schema": 1, "scope": "placed_definition_geometry_only", "input_hashes": inputs(root, names), "evidence": hashes,
                        "mesh_sha256": hashes["mesh.json"], "entities": 2, "release_authorized": False}
            write(out / "preflight.json", manifest)
            receipt = root / "receipt.json"
            baseline = {n: hashlib.sha1(b"blob 7\0fixture").hexdigest() for n in inputs(root, names)}
            self.assertEqual(gate(root, names, receipt, baseline), "BOOTSTRAP_UNREVIEWED")
            (root / names[1]).write_text("changed layout")
            with self.assertRaisesRegex(ValueError, "missing for changed"):
                gate(root, names, receipt, baseline)
            (root / names[1]).write_text("fixture")
            notes = "Two separate masses are visible from above; rear and front geometry inspected."
            review(root, names, out, receipt, "rework", notes)
            with self.assertRaisesRegex(ValueError, "not ready"):
                verify(root, names, receipt, out)
            review(root, names, out, receipt, "ready", notes)
            verify(root, names, receipt, out)
            self.assertEqual(gate(root, names, receipt, baseline), "READY")
            (out / "clay_top.png").write_text("tampered")
            with self.assertRaisesRegex(ValueError, "evidence changed"):
                verify(root, names, receipt, out)
            (root / names[1]).write_text("changed layout")
            with self.assertRaisesRegex(ValueError, "stale preview"):
                verify(root, names, receipt)
            (root / names[1]).write_text("fixture")
            (root / "sdk/core.go").write_text("changed compiler")
            with self.assertRaisesRegex(ValueError, "stale preview"):
                verify(root, names, receipt)


if __name__ == "__main__":
    unittest.main()
