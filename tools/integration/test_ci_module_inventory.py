import json
import unittest
from verify_components import ROOT

class ModuleCoverageTests(unittest.TestCase):
    def test_inventory(self):
        data=json.loads((ROOT/"docs/examples/ci-module-inventory.json").read_text())
        rows=data["entries"]
        ids={r["id"] for r in rows}
        self.assertEqual(len(ids),len(rows))
        lock=json.loads((ROOT/data["production_lock"]).read_text())
        self.assertEqual({r["id"] for r in rows if r["status"]=="production_snapshot"},{c["id"] for c in lock["components"]})
        for r in rows:
            if "owner" in r:
                self.assertIn(r["owner"],ids)
            if "workflow" in r:
                self.assertTrue((ROOT/".github/workflows"/r["workflow"]).is_file())
            if "source" in r:
                self.assertTrue((ROOT/r["source"]).is_file())
        self.assertTrue({"weather","world_definition","runtime_component_sdk","lighting","central_integration","component_packages"} <= ids)
