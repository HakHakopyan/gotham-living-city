"""Negative/positive source workspace fixtures, independent of production assets."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from component_workspace import closure, digest, probe, stage_snapshot, verify_snapshot


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "root"
        self.root.mkdir()
        self.workspace = Path(temp.name) / "workspace"
        self.workspace.mkdir()
        self.paths = {"architecture": "tools/blender/architecture.py", "materials": "tools/materials/studio.py",
                      "render": "tools/blender/build.py"}
        self.report = {"components": []}
        for component, rel in self.paths.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {component}\n", encoding="utf-8")
            self.report["components"].append({"id": component,
                "dependencies": {"architecture": "0.1.0"} if component == "render" else {},
                "sha256": {rel: digest(path.read_bytes())}})
        (self.root / "unowned.txt").write_text("not a dependency")

    def test_exact_closure_no_siblings(self):
        result = stage_snapshot(self.root, self.workspace, self.report, "render")
        self.assertEqual(result["components"], ["architecture", "render"])
        self.assertEqual(set(result["sha256"]), {self.paths["architecture"], self.paths["render"]})
        self.assertFalse((self.workspace / self.paths["materials"]).exists())
        self.assertFalse((self.workspace / "unowned.txt").exists())

    def test_unknown_component(self):
        with self.assertRaisesRegex(ValueError, "Unknown component"):
            closure(self.report, "missing")

    def test_tampered_source(self):
        (self.root / self.paths["architecture"]).write_text("modified")
        with self.assertRaisesRegex(ValueError, "Changed source"):
            stage_snapshot(self.root, self.workspace, self.report, "architecture")

    def test_reject_nonempty_workspace(self):
        (self.workspace / "old.txt").write_text("old")
        with self.assertRaisesRegex(ValueError, "fresh empty"):
            stage_snapshot(self.root, self.workspace, self.report, "architecture")

    def test_detect_hidden_write(self):
        result = stage_snapshot(self.root, self.workspace, self.report, "architecture")
        (self.workspace / "unexpected.txt").write_text("generated")
        with self.assertRaisesRegex(ValueError, "Unexpected workspace file"):
            verify_snapshot(self.workspace, result["sha256"])

    def test_detect_modified_or_deleted_input(self):
        result = stage_snapshot(self.root, self.workspace, self.report, "architecture")
        path = self.workspace / self.paths["architecture"]
        path.write_text("tampered")
        with self.assertRaisesRegex(ValueError, "Changed workspace input"):
            verify_snapshot(self.workspace, result["sha256"])
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing workspace files"):
            verify_snapshot(self.workspace, result["sha256"])

    def test_reject_symlink(self):
        result = stage_snapshot(self.root, self.workspace, self.report, "architecture")
        (self.workspace / "escape").symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            verify_snapshot(self.workspace, result["sha256"])

    def test_real_test_process_fails_on_hidden_import(self):
        rel = "tools/blender/test_architecture.py"
        path = self.root / rel
        path.write_text("import unittest\nimport hidden_dependency\nclass Test(unittest.TestCase):\n def test_ok(self): pass\n")
        (path.parent / "hidden_dependency.py").write_text("# intentionally not pinned")
        self.report["components"][0]["sha256"][rel] = digest(path.read_bytes())
        with self.assertRaises(__import__("subprocess").CalledProcessError):
            probe(self.root, self.report, "architecture")

    def test_actual_test_process_succeeds(self):
        rel = "tools/blender/test_architecture.py"
        path = self.root / rel
        path.write_text("import unittest\nimport architecture\nclass Test(unittest.TestCase):\n def test_ok(self): self.assertIsNotNone(architecture)\n")
        self.report["components"][0]["sha256"][rel] = digest(path.read_bytes())
        with patch.dict("os.environ", {"PYTHONPATH": str(path.parent)}):
            result = probe(self.root, self.report, "architecture")
        self.assertEqual(result["status"], "SOURCE_TEST_PASS")


if __name__ == "__main__":
    unittest.main()
