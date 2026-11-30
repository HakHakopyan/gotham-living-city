"""Diagnostic comparison only: compare Go raw mesh to untouched legacy recipe."""
import collections
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools/blender"))
from old_01_geometry import build_geometry
SLOTS={"Masonry":"masonry","Stone":"stone","Roof":"roof","Metal":"metal","WarmWindows":"warm_windows","CoolWindows":"cool_windows","UnlitWindows":"unlit_windows"}
def face_key(slot,coords):
    p=[tuple(round(v*1000000) for v in x) for x in coords]
    return slot,min(tuple(p[i:]+p[:i]) for i in range(len(p)))
def compare(mesh):
    old=collections.Counter()
    for slot,(verts,faces) in build_geometry().items():
        for f in faces:old[face_key(SLOTS[slot],[verts[i] for i in f])]+=1
    new=collections.Counter()
    if mesh.get("schema")!=2:raise ValueError("expected centimetre Mesh IR v2")
    vs=[[x/100 for x in v] for v in mesh["vertices_cm"]]
    for f in mesh["faces"]:new[face_key(f["slot"],[vs[i] for i in f["indices"]])]+=1
    missing=sum((old-new).values());extra=sum((new-old).values())
    return {"schema":1,"scope":"raw_geometry_diagnostic","legacy_faces":sum(old.values()),"go_faces":sum(new.values()),"missing":missing,"extra":extra,"equivalent":not(missing or extra),"quantization_m":1e-6}
if __name__=="__main__":
    r=compare(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(r,sort_keys=True))
    if not r["equivalent"]:raise SystemExit(1)
