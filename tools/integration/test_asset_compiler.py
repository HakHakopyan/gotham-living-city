import json
import shutil
import subprocess
import tempfile
from unittest.mock import patch
import unittest
from pathlib import Path
from asset_compiler import checked_journal, expected_outputs, install, check_producer, sha, seal, consume, verify_handoff

def fixture():
    tasks={"preflight":[],"materials":["assets/pbr_downloaded/provenance.json"],
           "lab_blender":["assets/generated/material_lab/lab.glb"],
           "hero_blender":["assets/generated/old_01.glb"],"art_validate":["assets/generated/validation.json"],
           "art_package":["build/artwork/source-commit.txt"]}
    p={"stage":"S01","asset":"old_01","mode":"art","tasks":[{"id":k,"outputs":v} for k,v in tasks.items()]}
    j={"mode":"art","asset":"old_01","state":"TECHNICAL_PASS",
       "tasks":{k:{"status":"PASS","outputs":{f:"a"*64 for f in v}} for k,v in tasks.items()}}
    return p,j

class AssetCompilerTests(unittest.TestCase):
    def test_exact_inventory(self):
        p,j=fixture()
        self.assertEqual(len(checked_journal(p,j)),5)
        j["tasks"]["hero_blender"]["outputs"]["assets/generated/extra.glb"]="a"*64
        with self.assertRaises(ValueError): checked_journal(p,j)
        p,j=fixture()
        j["tasks"]["art_validate"]["outputs"]={}
        with self.assertRaises(ValueError): checked_journal(p,j)

    def test_parallel_and_duplicate(self):
        p,j=fixture()
        p["tasks"][2]["parallel_group"]="blender_art"
        with self.assertRaises(ValueError): expected_outputs(p)
        p,j=fixture()
        p["tasks"][2]["outputs"].append("assets/generated/old_01.glb")
        with self.assertRaises(ValueError): expected_outputs(p)

    def test_provenance(self):
        p={"repository":"HakHakopyan/gotham-living-city","ref":"refs/heads/feature/component-integration",
           "event":"workflow_dispatch","checkout":"a"*40,"run":"12","attempt":"1"}
        check_producer(p,"a"*40)
        with self.assertRaises(ValueError): check_producer(p,"b"*40)
        p["ref"]="refs/heads/prod"
        with self.assertRaises(ValueError): check_producer(p,"a"*40)

    def test_rollback_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"root"; stage=Path(d)/"stage"
            root.mkdir(); (stage/"assets/generated").mkdir(parents=True)
            (stage/"assets/generated/a").write_bytes(b"a")
            (stage/"assets/generated/b").write_bytes(b"b")
            a,b="assets/generated/a","assets/generated/b"
            with self.assertRaises(ValueError): install(root,stage,{a:sha(b"a"),b:"f"*64})
            self.assertFalse((root/a).exists())
            install(root,stage,{a:sha(b"a"),b:sha(b"b")})
            with self.assertRaises(ValueError): install(root,stage,{a:sha(b"a")})
            self.assertEqual((root/a).read_bytes(),b"a")

    def test_symlink_parent(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"root"; stage=Path(d)/"stage"; external=Path(d)/"external"
            root.mkdir();external.mkdir();(root/"assets").symlink_to(external,target_is_directory=True)
            (stage/"assets/generated").mkdir(parents=True)
            (stage/"assets/generated/a").write_bytes(b"a")
            with self.assertRaises(ValueError): install(root,stage,{"assets/generated/a":sha(b"a")})
            self.assertEqual(list(external.iterdir()),[])

    def test_seal_consume_exact_checkout_and_handoff(self):
        from package_artwork import create
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); root=base/"repo"; root.mkdir()
            def git(*args):
                return subprocess.check_output(["git",*args],cwd=root,text=True).strip()
            git("init","-q")
            git("config","user.email","fixture@example.invalid")
            git("config","user.name","Fixture")
            (root/"source.txt").write_text("source")
            git("add","source.txt");git("commit","-qm","fixture")
            head=git("rev-parse","HEAD")
            p,j=fixture()
            for task in j["tasks"].values():
                for path in task["outputs"]:
                    data=(head+"\n").encode() if path.endswith("source-commit.txt") else path.encode()
                    dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
                    task["outputs"][path]=sha(data)
            journal=root/"build/pipeline/old_01-art.json"
            journal.parent.mkdir(parents=True);journal.write_text(json.dumps(j))
            folder=base/"bundle";receipt=base/"receipt.json"
            env={"GITHUB_REPOSITORY":"HakHakopyan/gotham-living-city","GITHUB_REF":"refs/heads/feature/component-integration",
                 "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_SHA":head,"GITHUB_RUN_ID":"12","GITHUB_RUN_ATTEMPT":"1"}
            create(root,folder)
            with patch.dict("os.environ",env):
                seal(root,folder,p)
            shutil.rmtree(root/"assets");shutil.rmtree(root/"build")
            (root/"source.txt").write_text("dirty")
            with self.assertRaises(subprocess.CalledProcessError):
                consume(root,folder,p,"sha256:"+"a"*64,receipt)
            (root/"source.txt").write_text("source")
            report=consume(root,folder,p,"sha256:"+"a"*64,receipt)
            self.assertEqual(report["status"],"REUSED_VERIFIED")
            self.assertEqual(report["blender_tasks_rebuilt"],0)
            self.assertFalse(journal.exists())
            self.assertEqual(verify_handoff(root,p,receipt),report)
            (root/"assets/generated/old_01.glb").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                verify_handoff(root,p,receipt)

    def test_benchmark_provenance(self):
        p={"repository":"HakHakopyan/gotham-living-city","ref":"refs/heads/feature/component-integration",
           "event":"push","checkout":"a"*40,"run":"12","attempt":"1",
           "benchmark_caller":"HakHakopyan/gotham-living-city/.github/workflows/component-packages.yml@refs/heads/feature/component-integration"}
        check_producer(p,"a"*40)
        p["benchmark_caller"]="other"
        with self.assertRaises(ValueError): check_producer(p,"a"*40)
