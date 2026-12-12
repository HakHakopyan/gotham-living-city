"""Offline schema and cross-field validation for exported metadata."""
import hashlib
import json
import re
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

def validate(data, glb, schema, materials):
    Draft202012Validator(schema).validate(data)
    if hashlib.sha256(glb).hexdigest() != data["glb_sha256"]:
        raise ValueError("GLB hash mismatch")
    ids = set()
    for s in data["surfaces"]:
        if s["id"] in ids:
            raise ValueError("duplicate surface ID")
        ids.add(s["id"])
        if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", s["node_path"]):
            raise ValueError("unsafe node path")
        if s["material_id"] not in materials:
            raise ValueError("unknown material")
    return data

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    schema = json.loads((Path(__file__).parents[1]/"contracts/object_surface.schema.json").read_text())
    validate(json.loads((folder/"sample.surface.json").read_text()),(folder/"sample.glb").read_bytes(),schema,{"lab.metal"})
    print("Surface metadata validation PASS")
