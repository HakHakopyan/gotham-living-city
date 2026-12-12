"""Verify the exact prior-run reference before reusing material samples."""
import hashlib
import json
from pathlib import Path
from validate_lab import validate_asset

ROOT=Path(__file__).resolve().parents[2]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if __name__=="__main__":
    lock=json.loads((ROOT/"tools/materials/lighting_reference.lock.json").read_text())
    assert lock["schema"]==2
    m=validate_asset()
    assert m["glb_sha256"]==lock["lab_glb_sha256"]
    assert m["catalog_sha256"]==lock["catalog_sha256"]
    assert m["spec_sha256"]==lock["spec_sha256"]
    base=ROOT/"build/artwork/material-lab"
    assert sha(base/"metadata.json")==lock["reference_metadata_sha256"]
    for profile in ("neutral","warm","night"):
        assert sha(base/(profile+".png"))==lock[profile+"_png_sha256"]
    report=ROOT/"build/material-lab-review/material-lab-metrics.json"
    assert sha(report)==lock["material_metrics_sha256"]
    evidence=json.loads((base/"metadata.json").read_text())
    for k in ("glb_sha256","catalog_sha256","spec_sha256","material_studio_sha256","spec","samples"):
        assert evidence[k]==m[k],k
    for profile in ("neutral","warm","night"):
        assert json.loads(report.read_text())["modes"][profile]["blender_sha256"]==lock[profile+"_png_sha256"]
    print("Exact locked material reference verified; no Blender or APK rebuild needed")
