"""Research consumer of existing Asset Compiler GLB/manifest; no second compiler."""
import hashlib
import json
import re
import struct
from pathlib import Path
from surface_aggregation import aggregate

def compile_surfaces(glb, manifest, catalog, rows):
    data = Path(glb).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if manifest.get("asset") != "old_01" or manifest.get("glb_sha256") != digest:
        raise ValueError("unverified asset handoff")
    if len(data)<20 or struct.unpack_from("<4sII",data) != (b"glTF",2,len(data)):
        raise ValueError("invalid GLB")
    size, kind = struct.unpack_from("<II",data,12)
    if kind != 0x4e4f534a or size > len(data)-20:
        raise ValueError("invalid GLB JSON")
    doc = json.loads(data[20:20+size])
    nodes = doc.get("nodes",[])
    roots = doc["scenes"][doc.get("scene",0)]["nodes"]
    targets = {}
    def visit(i,prefix,ancestors):
        if i in ancestors:
            raise ValueError("cyclic GLB nodes")
        node = nodes[i]
        name = node.get("name","")
        if not re.fullmatch(r"[A-Za-z0-9_-]+",name):
            raise ValueError("invalid node name")
        path = prefix+name
        if path in targets:
            raise ValueError("ambiguous node path")
        targets[path] = node
        for child in node.get("children",[]):
            visit(child,path+"/",ancestors|{i})
    for i in roots:
        visit(i,"",set())
    zones = aggregate(rows)
    for zone in zones:
        node = targets.get(zone["node_path"],{})
        if "mesh" not in node or zone["material_id"] not in catalog["materials"]:
            raise ValueError("unresolved mesh or material")
        if catalog["bindings"].get(zone["node_path"].split("/")[-1]) != zone["material_id"]:
            raise ValueError("material binding mismatch")
    return {"schema_version":1,"asset_id":"old_01","glb_sha256":digest,"coordinate_system":"gltf_y_up_meters","surfaces":zones}

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    for name in ("glb","manifest","catalog","rows","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    result=compile_surfaces(a.glb,*(json.loads(x.read_text()) for x in (a.manifest,a.catalog,a.rows)))
    with a.output.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
