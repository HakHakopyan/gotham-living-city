import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from validate_unit_contract import reaches, task_depends, step_body, check_check, verify, MODES


class UnitContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.units = {
            "core.grac": {"id": "core.grac", "owner": "core", "version": "0.1.0", "files": ["sdk/cmd/grac/mesh_test.go"], "dependencies": {}, "task": "compile"},
            "core.sdk": {"id": "core.sdk", "owner": "core", "version": "0.1.0", "files": ["sdk/cmd/cli_test.go"], "dependencies": {"core.grac": "0.1.0"}},
        }
        self.owners = {p: uid for uid, u in self.units.items() for p in u["files"]}
        self.plans = {"art": {"compile": {"dependencies": []}, "validate": {"dependencies": ["compile"]}}}
        self.workflow = "sdk-checks.yml"
        self.write(".github/workflows/" + self.workflow,
                   "      - name: Test SDK\n        run: go test -count=1 -race ./...\n      - name: Other\n        run: echo nope\n")
        for path in self.owners:
            self.write(path, "package test\nfunc TestMesh(t *testing.T) {}\n")
        self.check = {"kind": "go-test", "workflow": self.workflow, "step": "Test SDK", "files": ["sdk/cmd/grac/mesh_test.go"]}

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_graph(self):
        self.assertTrue(reaches(self.units, "core.sdk", "core.grac"))
        self.assertFalse(reaches(self.units, "core.grac", "core.sdk"))
        self.assertTrue(task_depends(self.plans["art"], "validate", "compile"))
        self.assertFalse(task_depends(self.plans["art"], "compile", "validate"))

    def test_step_reference(self):
        self.assertIn("go test", step_body("      - name: Test\n        run: go test\n      - name: Other\n        run: false\n", "Test"))
        with self.assertRaises(ValueError):
            step_body("      - name: Test\n        run: true\n      - name: Test\n        run: true\n", "Test")
        with self.assertRaises(ValueError):
            step_body("", "Test")

    def test_real_test_source_and_unrelated_unit(self):
        check_check(self.root, "core.grac", self.check, self.units, self.owners, self.plans, {self.workflow})
        with self.assertRaisesRegex(ValueError, "unowned/unrelated"):
            check_check(self.root, "core.sdk", self.check, self.units, self.owners, self.plans, {self.workflow})
        self.write(self.check["files"][0], "package test\n// no test\n")
        with self.assertRaisesRegex(ValueError, "not covered"):
            check_check(self.root, "core.grac", self.check, self.units, self.owners, self.plans, {self.workflow})

    def test_changed_ci_step(self):
        with self.assertRaisesRegex(ValueError, "missing/ambiguous"):
            check_check(self.root, "core.grac", dict(self.check, step="Missing"), self.units, self.owners, self.plans, {self.workflow})

    def test_missing_unit_verification_fails(self):
        lock = {"components": [{"id": "core", "files": {p: "a"*40 for p in self.owners}}]}
        module_plan = {"units": {
            uid: dict(version=u["version"], dependencies=u["dependencies"], source_pins={p:"a"*40 for p in u["files"]}, **({"task":u["task"]} if "task" in u else {}))
            for uid, u in self.units.items()
        }}
        plans = {m: {"mode": m, "asset": "fixture", "tasks": []} for m in MODES}
        with patch("validate_unit_contract.resolve", return_value={"components": [{}]}):
            result = verify(self.root, module_plan, plans,
                            {"schema": 1, "scope": "production_build_units", "units": {"core.grac": [self.check]}},
                            lock, {"units": list(self.units.values())}, {"full_workflows": [self.workflow]})
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("core.sdk: no declared verification", result["errors"])
        self.assertFalse(result["test_execution_proven"])
