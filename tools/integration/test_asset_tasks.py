import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from asset_tasks import key, verify_package, sha, history_ok, task_identity
from unittest.mock import patch

class AssetTaskTests(unittest.TestCase):
    def test_scoped_key(self):
        a={"task":"hero_blender","inputs":{"a":"x"},"environment":{"blender":"4"}}
        self.assertEqual(key(a),key(dict(reversed(list(a.items())))))
        self.assertNotEqual(key(a),key({**a,"inputs":{"a":"y"}}))
        self.assertNotEqual(key(a),key({**a,"environment":{"blender":"5"}}))

    def test_package_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"pkg";folder.mkdir()
            path="assets/generated/old_01.glb"
            expected={"outputs":[path],"task":"hero_blender"}
            p={"repository":"HakHakopyan/gotham-living-city","ref":"refs/heads/feature/component-integration",
               "event":"workflow_dispatch","checkout":"a"*40,"run":"12","attempt":"1"}
            m={"identity":expected,"key":key(expected),"producer":p,"outputs":{path:sha(b"model")}}
            (folder/"manifest.json").write_text(json.dumps(m))
            with zipfile.ZipFile(folder/"files.zip","w") as z:z.writestr(path,b"model")
            self.assertEqual(verify_package(folder,expected),m)
            with self.assertRaises(ValueError):verify_package(folder,{**expected,"task":"lab_blender"})
            with zipfile.ZipFile(folder/"files.zip","w") as z:z.writestr(path,b"tampered")
            with self.assertRaises(ValueError):verify_package(folder,expected)

    def test_history_unknown_and_known(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"components.lock.json").write_text(json.dumps({"components":[{"files":{"city/a.gd":"x"}}]}))
            with patch("asset_tasks.subprocess.run"),patch("asset_tasks.subprocess.check_output",return_value=b"city/a.gd\0"):
                history_ok(root,"a"*40,"b"*40)
            with patch("asset_tasks.subprocess.run"),patch("asset_tasks.subprocess.check_output",return_value=b"unknown.py\0"):
                with self.assertRaises(ValueError):history_ok(root,"a"*40,"b"*40)

    def test_real_task_identity_excludes_unrelated_runtime_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            paths=["tools/blender/material_adapter.py","tools/blender/build_old_01.py","tools/blender/grac_bridge.py",
                   "world-definition/old_01.assets.json","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go",
                   "assets/generated/material-studio.json","city/a.gd","pipeline.go"]
            for name in paths:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(name)
            (root/"components.lock.json").write_text("{}")
            units=[{"id":"materials.catalog","version":"0.1.0","files":[]},
                   {"id":"materials.studio","version":"0.1.0","files":[paths[0]]},
                   {"id":"architecture.geometry","version":"0.1.0","files":[]},
                   {"id":"render.hero","version":"0.1.0","files":paths[1:3]},
                   {"id":"core.grac","version":"0.1.0","files":paths[4:6]},
                   {"id":"world_definition.compiler","version":"0.1.0","files":[paths[3],paths[6]]}]
            catalog=root/"docs/examples/submodules.lock.json";catalog.parent.mkdir(parents=True)
            catalog.write_text(json.dumps({"units":units}))
            def inputs():
                return {p:sha((root/p).read_bytes()) for p in paths[:8]}
            def report(*args):
                return {"components":[{"sha256":{p:sha((root/p).read_bytes()) for p in paths[:7]+[paths[8]]}}]}
            task={"id":"hero_blender","inputs":paths[:8],"outputs":["assets/generated/old_01.glb"],"dependencies":["materials"]}
            env={"schema":1,"common":{"image":"test"},"blender":{"version":"4"}}
            with patch("asset_tasks.SHARED",("pipeline.go",)),patch("asset_tasks.resolve",side_effect=report):
                before=key(task_identity(root,task,inputs(),env))
                (root/"city/a.gd").write_text("unrelated change")
                self.assertEqual(before,key(task_identity(root,task,inputs(),env)))
                (root/paths[3]).write_text("changed geometry")
                self.assertNotEqual(before,key(task_identity(root,task,inputs(),env)))
                missing=inputs();del missing[paths[0]]
                with self.assertRaises(ValueError):task_identity(root,task,missing,env)
