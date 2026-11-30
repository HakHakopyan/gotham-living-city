"""Compare current mesh with the pinned, legacy-equivalent GRAC baseline.
Intentional geometry changes require explicit baseline review/versioning.
"""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def compare(path):
    raw=Path(path).read_bytes()
    mesh=json.loads(raw)
    baseline=json.loads((ROOT/"tools/blender/old_01.baseline.json").read_text())
    actual=hashlib.sha256(raw).hexdigest()
    faces=len(mesh["faces"])
    groups=sorted({f["slot"] for f in mesh["faces"]})
    ok=(mesh["schema"]==baseline["mesh_schema"] and faces==baseline["faces"] and groups==baseline["material_groups"] and actual==baseline["mesh_sha256"])
    return {"schema":2,"scope":"pinned_geometry_regression","baseline_run":baseline["run"],"faces":faces,"mesh_sha256":actual,"expected_sha256":baseline["mesh_sha256"],"equivalent":ok}
if __name__=="__main__":
    result=compare(sys.argv[1])
    print(json.dumps(result,sort_keys=True))
    if not result["equivalent"]:raise SystemExit(1)
