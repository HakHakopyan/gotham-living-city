"""Negative tests of the central dependency contract using the actual checkout."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from verify_components import ROOT, blob_id, read_file, resolve

class ComponentTests(unittest.TestCase):
    def setUp(self):
        self.lock=json.loads((ROOT/"components.lock.json").read_text())

    def test_actual_lock(self):
        result=resolve(ROOT,self.lock)
        self.assertEqual({c["id"] for c in result["components"]}, {c["id"] for c in self.lock["components"]})
        order=[c["id"] for c in result["components"]]
        for c in result["components"]:
            for dep in c["dependencies"]:
                self.assertLess(order.index(dep),order.index(c["id"]))

    def test_version_mismatch(self):
        bad=copy.deepcopy(self.lock)
        bad["components"][0]["version"]="9.0.0"
        with self.assertRaisesRegex(ValueError,"Incompatible dependency"):
            resolve(ROOT,bad)

    def test_cycle(self):
        bad=copy.deepcopy(self.lock)
        bad["components"][0]["dependencies"]={"core":"0.1.0"}
        with self.assertRaisesRegex(ValueError,"Dependency cycle"):
            resolve(ROOT,bad)

    def test_duplicate_owner(self):
        bad=copy.deepcopy(self.lock)
        bad["components"][1]["files"].update(bad["components"][0]["files"])
        with self.assertRaisesRegex(ValueError,"Duplicate/invalid file"):
            resolve(ROOT,bad)

    def test_changed_bytes(self):
        bad=copy.deepcopy(self.lock)
        c=bad["components"][0]
        c["files"][next(iter(c["files"]))]="0"*40
        with self.assertRaisesRegex(ValueError,"changed without a lock update"):
            resolve(ROOT,bad)

    def test_missing_owner(self):
        bad=copy.deepcopy(self.lock)
        c=bad["components"][0]
        del c["files"][next(iter(c["files"]))]
        with self.assertRaisesRegex(ValueError,"Unowned or unexpected"):
            resolve(ROOT,bad)

    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for path in ("../outside","/etc/passwd","tools/../source"):
                with self.assertRaises(ValueError): read_file(root,path)
            self.assertEqual(blob_id(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

if __name__=="__main__":
    unittest.main()
