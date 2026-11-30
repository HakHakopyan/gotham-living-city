"""The retired geometry generator is represented by immutable CI evidence."""
import json
import re
import unittest
from pathlib import Path
class ArchitectureBaselineTests(unittest.TestCase):
    def test_baseline_contract(self):
        b=json.loads(Path(__file__).with_name("old_01.baseline.json").read_text())
        self.assertEqual((b["schema"],b["mesh_schema"],b["units"]),(1,2,"cm"))
        self.assertEqual(b["asset"],"old_01")
        self.assertEqual(b["faces"],20128)
        self.assertEqual(len(set(b["material_groups"])),7)
        self.assertTrue(re.fullmatch(r"[0-9a-f]{64}",b["mesh_sha256"]))
        self.assertEqual((b["legacy_comparison"]["missing"],b["legacy_comparison"]["extra"]),(0,0))
if __name__=="__main__":
    unittest.main()
