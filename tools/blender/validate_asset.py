"""Validate exported GLB, size budgets and asset handoff integrity."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
P = ASSETS / "generated"
glb = P / "old_01.glb"
manifest = json.loads((P / "manifest.json").read_text())
raw = glb.read_bytes()
assert hashlib.sha256(raw).hexdigest() == manifest["glb_sha256"], "GLB hash mismatch"
magic, version, size = struct.unpack_from("<4sII", raw)
assert magic == b"glTF" and version == 2 and size == len(raw)
n, kind = struct.unpack_from("<I4s", raw, 12)
assert kind == b"JSON" and n <= len(raw)-20
doc = json.loads(raw[20:20+n])
assert not doc.get("animations") and not doc.get("cameras")
assert all("uri" not in b for b in doc.get("buffers", [])), "external GLB buffer"
assert all("bufferView" in i and "uri" not in i for i in doc.get("images", [])), "external texture"
names = {node.get("name") for node in doc["nodes"]}
assert {"Masonry","Stone","Roof","Metal","WarmWindows","CoolWindows","UnlitWindows"} <= names, names
triangles = vertices = primitives = 0
for mesh in doc["meshes"]:
    for p in mesh["primitives"]:
        assert p.get("mode",4)==4
        count=doc["accessors"][p["attributes"]["POSITION"]]["count"]
        vertices+=count
        indices=doc["accessors"][p["indices"]]["count"] if "indices" in p else count
        assert indices%3==0
        triangles+=indices//3
        primitives+=1
assert 0 < triangles <= 50000, triangles
assert vertices <= 120000 and primitives <= 12, (vertices,primitives)
assert len(raw) <= 16*1024*1024, len(raw)
assert len(doc.get("images",[])) <= 9
assert manifest["canonical_dimensions_m"] == [23,25,29]
provenance=json.loads((ASSETS/"pbr_downloaded/provenance.json").read_text())
assert len(provenance)==3
for record in provenance.values():
    assert record["license"]=="CC0-1.0" and len(record["files"])==3
    for name,digest in record["files"].items():
        assert Path(name).name==name
        assert hashlib.sha256((ASSETS/"pbr_downloaded"/name).read_bytes()).hexdigest()==digest
report={"triangles":triangles,"vertices":vertices,"primitives":primitives,"glb_bytes":len(raw),"embedded_images":len(doc.get("images",[])), "sha256":manifest["glb_sha256"]}
(P/"validation.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
