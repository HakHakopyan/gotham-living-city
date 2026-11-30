"""Validate exported GLB, size budgets and asset handoff integrity."""
import hashlib
import json
import os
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
assert not any(isinstance(n,str) and n.startswith("SOCKET__") for n in names), "editor sockets leaked into mobile GLB"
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
# Current artwork must have the socket manifest. Lighting Studio intentionally
# consumes the exact, immutable run-65 reference (created before ADR-0011).
# Permit only those historical bytes, only in that dedicated diagnostic job.
assembly = manifest.get("facade_components")
if assembly is None:
    assert os.getenv("GOTHAM_LIGHTING_PROFILE") in ("neutral","warm","night"), "missing component contract"
    assert manifest.get("revision") == "S01-r4", "unexpected legacy facade revision"
    assert manifest.get("glb_sha256") == "e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be", "unexpected legacy asset"
    assert hashlib.sha256((P/"manifest.json").read_bytes()).hexdigest() == "d674fe690f7fa543cd0a27ac06cc81935f9ae6f16139e4ec28046305ea98f265", "legacy facade manifest changed"
else:
    assert isinstance(assembly, dict) and assembly.get("schema") == 1 and assembly.get("units") == "m", "invalid component contract"
    parts = assembly.get("elements", [])
    assert len(parts) == 5, "unexpected S01 facade component count"
    assert len({x.get("id") for x in parts}) == len(parts), "duplicate component IDs"
    for part in parts:
        assert part["profile_version"] >= 1 and part["sockets"], "invalid facade profile/socket"
        assert part["type"] in ("entrance_portal", "service_vent"), "unexpected S01 module"
        for label, sock in part["sockets"].items():
            assert sock["name"] == label and sock["kind"] in ("facade","fixture","opening")
            assert sock["side"] in (0, 1, 2, 3) and len(sock["position_m"]) == 3
            assert len(sock["normal"]) == 3 and sum(abs(n) for n in sock["normal"]) == 1
            assert all(isinstance(c, (int,float)) and abs(c) < 1e5 for c in sock["position_m"]), "invalid socket point"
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
report={"triangles":triangles,"vertices":vertices,"primitives":primitives,"glb_bytes":len(raw),"embedded_images":len(doc.get("images",[])), "sha256":manifest["glb_sha256"]}
(P/"validation.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
