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
scale=manifest.get("night_window_scale",1.0)
assert type(scale) in (float,int) and 0 <= scale <= 1, "invalid scene window scale"
provenance=json.loads((ASSETS/"pbr_downloaded/provenance.json").read_text())
assert len(provenance)==3
for record in provenance.values():
    assert record["license"]=="CC0-1.0" and len(record["files"])==3
    for name,digest in record["files"].items():
        assert Path(name).name==name
        assert hashlib.sha256((ASSETS/"pbr_downloaded"/name).read_bytes()).hexdigest()==digest
assert hashlib.sha256((ASSETS/"materials/catalog.json").read_bytes()).hexdigest()==manifest["catalog_sha256"]
catalog=json.loads((ASSETS/"materials/catalog.json").read_text())
assert set(catalog["bindings"].values()) <= {m.get("name") for m in doc["materials"]}, "missing catalog material in GLB"
studio_path=P/"material-studio.json"
assert hashlib.sha256(studio_path.read_bytes()).hexdigest()==manifest["material_studio_sha256"]
studio=json.loads(studio_path.read_text())
recipe_path=ROOT/"tools/materials/recipe.json"
assert studio["recipe_sha256"]==hashlib.sha256(recipe_path.read_bytes()).hexdigest()
recipe=json.loads(recipe_path.read_text())["materials"]
assert set(studio["materials"])==set(recipe)
for label,spec in recipe.items():
    record=studio["materials"][label]
    assert record["source_hashes"]==spec["hashes"]
    assert record["size"]==spec["size"]
    for role,expected in spec["hashes"].items():
        assert provenance[label]["files"][f"{label}_{role}.jpg"]==expected
    if "albedo_target" in spec:
        derived=record["derived_albedo"]
        assert len(derived["sha256"])==64
        assert derived["file"]==f"{label}_albedo.png"
        assert all(0<=v<=255 for v in derived["mean_rgb"])
# Older exact lighting references intentionally have no architectural candidate.
if "architectural_candidate" in manifest:
    assert manifest["architectural_candidate"]=={"brick":"fired_brick_v1","stone":"cut_ashlar_v1"}
    for label,profile in manifest["architectural_candidate"].items():
        candidate=studio["materials"][label]["architectural_candidate"]
        assert candidate["profile"]==profile and candidate["tile_m"]==[2.0,1.0]
        assert set(candidate["maps"])=={"albedo","normal_gl","roughness"}
        for role,record in candidate["maps"].items():
            assert record["file"]==f"{label}_architectural_{role}.png"
            assert len(record["sha256"])==64 and all(c in "0123456789abcdef" for c in record["sha256"])
    # The exporter may pack roughness into metallic-roughness; verify albedo and normal identities.
    image_names={i.get("name","") for i in doc.get("images",[])}
    for label in manifest["architectural_candidate"]:
        for role in ("albedo","normal_gl"):
            assert any(f"{label}_architectural_{role}" in name for name in image_names), (label,role,image_names)
report={"triangles":triangles,"vertices":vertices,"primitives":primitives,"glb_bytes":len(raw),"embedded_images":len(doc.get("images",[])), "sha256":manifest["glb_sha256"]}
(P/"validation.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
