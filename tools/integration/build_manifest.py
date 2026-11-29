"""Produce a traceable central integration build manifest after APK checks."""
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from verify_components import ROOT,resolve

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def build(apk):
    resolved=json.loads((ROOT/"build/components-resolved.json").read_text())
    actual=resolve(ROOT,json.loads((ROOT/"components.lock.json").read_text()))
    actual["lock_sha256"]=sha(ROOT/"components.lock.json")
    assert resolved==actual,"Resolved component evidence changed"
    art=json.loads((ROOT/"build/artwork/components-resolved.json").read_text())
    assert art==resolved,"Artwork and engine component sets differ"
    version=re.search(r'^version/name="([^"]+)"$',(ROOT/"export_presets.cfg").read_text(),re.M)[1]
    expected=f"gotham-v{version}-build{os.environ['GITHUB_RUN_NUMBER']}-r{os.environ['GITHUB_RUN_ATTEMPT']}.apk"
    assert apk.name==expected and apk.is_file(),"Unexpected APK name"
    with zipfile.ZipFile(apk) as z:
        assert z.testzip() is None
        assert "AndroidManifest.xml" in z.namelist()
    checks=(ROOT/"build/SHA256SUMS.txt").read_text().split()
    assert checks==[sha(apk),apk.name],"APK checksum report mismatch"
    assert (ROOT/"build/artwork/source-commit.txt").read_text().strip()==os.environ["GITHUB_SHA"]
    expected_tasks={"art":{"preflight","materials","lab_blender","hero_blender","art_validate","art_package"},"engine":{"handoff","engine_import","engine_tests","lab_godot","lab_compare","hero_godot","hero_compare"}}
    for mode,tasks in expected_tasks.items():
        journal=json.loads((ROOT/f"build/pipeline/old_01-{mode}.json").read_text())
        assert journal["mode"]==mode and journal["asset"]=="old_01"
        assert journal["state"]=="TECHNICAL_PASS" and journal["review"]=="AWAITING_VISUAL_AND_REPEAT_VALIDATION"
        assert set(journal["tasks"])==tasks and all(t["status"]=="PASS" for t in journal["tasks"].values())
    geometry=json.loads((ROOT/"assets/generated/validation.json").read_text())
    evidence=["assets/generated/old_01.glb","assets/generated/manifest.json","assets/generated/material-studio.json","assets/generated/material_lab/lab.glb","assets/pbr_downloaded/provenance.json","build/artwork/components-resolved.json","build/pipeline/old_01-art.json","build/pipeline/old_01-engine.json","build/visual-review/visual-metrics.json","build/visual-review/contact-sheet.png","build/visual-review/layer-metrics.json","build/visual-review/layer-contact-sheet.png","build/godot-review/metadata.json","build/material-lab-review/material-lab-metrics.json","build/badging.txt","build/manifest-tree.txt"]
    report={"schema":1,"product_version":version,"source_sha":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],"run_number":os.environ["GITHUB_RUN_NUMBER"],"attempt":os.environ["GITHUB_RUN_ATTEMPT"],"resolved_components":resolved,"geometry":geometry,"evidence_sha256":{p:sha(ROOT/p) for p in evidence},"apk":{"filename":apk.name,"sha256":sha(apk),"bytes":apk.stat().st_size},"status":"TECHNICAL_BUILD","art_review":"REWORK_OR_AWAITING_REVIEW","device_acceptance":"NOT_RUN","note":"Internal integrated APK; not an approved wallpaper release."}
    (ROOT/"build/integration-manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(f"Central integration manifest: {apk.name}, {report['apk']['sha256']}")
if __name__=="__main__":
    build(Path(sys.argv[1]).resolve())
