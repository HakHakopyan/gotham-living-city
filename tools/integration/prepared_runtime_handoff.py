"""Verify native prepared candidate bytes and build a bounded runtime handoff.

The producer's receipt is data, not an instruction to run arbitrary commands.
No default catalog, model, material or placement. No release authorization.
"""
import argparse
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

ID = re.compile(r"[a-z][a-z0-9_.-]{0,127}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
LIMIT = 64 * 1024 * 1024


def read(root, rel, limit=LIMIT):
    p = root
    for part in Path(rel).parts:
        if part in ("", ".", "..") or part.startswith("/") or "\\" in part:
            raise ValueError("unsafe resource path")
        p = p / part
        if p.is_symlink():
            raise ValueError("symlink resource")
    if not p.is_file() or not 0 < p.stat().st_size <= limit:
        raise ValueError("missing or oversized resource: " + rel)
    return p.read_bytes()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified(root, rel, digest):
    if not isinstance(digest, str) or not SHA.fullmatch(digest):
        raise ValueError("invalid digest")
    raw = read(root, rel)
    if sha(raw) != digest:
        raise ValueError("resource digest mismatch: " + rel)
    return raw


def glb_contract(raw):
    if len(raw) < 20:
        raise ValueError("short GLB")
    magic, version, length, chunk, tag = struct.unpack_from("<4sIII4s", raw)
    if magic != b"glTF" or version != 2 or length != len(raw) or tag != b"JSON" or chunk > len(raw)-20:
        raise ValueError("invalid GLB header")
    doc = json.loads(raw[20:20+chunk])
    if not doc.get("meshes") or not doc.get("nodes") or doc.get("animations") or doc.get("skins"):
        raise ValueError("invalid static resource")
    if any("uri" in x for x in doc.get("buffers", [])+doc.get("images", [])):
        raise ValueError("external resource not allowed")
    if not doc.get("materials") or not doc.get("images"):
        raise ValueError("prepared material payload missing")
    return len(doc["meshes"])


def prepare(source, target, checkout):
    if not re.fullmatch(r"[a-f0-9]{40}", checkout):
        raise ValueError("exact checkout required")
    receipt_raw = read(source, "district.json", 2 << 20)
    receipt = json.loads(receipt_raw)
    if receipt.get("schema") != 1 or receipt.get("scope") != "district_prepared_diagnostic" or receipt.get("release_authorized") is not False:
        raise ValueError("invalid prepared receipt")
    rows = receipt["rows"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError("invalid resource count")
    ids = set()
    resources = []
    target.mkdir(parents=True, exist_ok=False)
    try:
        for row in rows:
            name = row["request"]["id"]
            if not isinstance(name, str) or not ID.fullmatch(name) or name in ids:
                raise ValueError("duplicate or unsafe resource identity")
            ids.add(name)
            glb = verified(source, name+"/asset.glb", row["glb_sha256"])
            prepared = verified(source, name+"/prepared.json", row["prepared_sha256"])
            appearance = verified(source, name+"/appearance.json", row["appearance_sha256"])
            mesh_count = glb_contract(glb)
            if not json.loads(prepared).get("surfaces") or not json.loads(appearance).get("materials"):
                raise ValueError("empty prepared inputs")
            file = name+".glb"
            (target/file).write_bytes(glb)
            resources.append({"id":name,"ref":row["ref"],"file":file,
                              "sha256":sha(glb),"meshes":mesh_count})
        # Dry road maps are verified but not installed as a runtime road.
        roads = receipt["roads"]
        for key,row in roads.items():
            if not SHA.fullmatch(key) or set(row["files"]) != {"albedo.png","normal.png","orm.png","damage.png"}:
                raise ValueError("invalid road map inventory")
            for name,digest in row["files"].items():
                verified(source, "roads/"+key+"/"+name, digest)
        if any(row["road_key"] not in roads for row in rows):
            raise ValueError("missing referenced road maps")
        result = {"schema":1,"scope":"prepared_runtime_diagnostic","checkout":checkout,
                  "source_receipt_sha256":sha(receipt_raw),"resources":resources,
                  "verified_road_sets":len(roads),"release_authorized":False}
        (target/"handoff.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        return result
    except Exception:
        shutil.rmtree(target)
        raise


def verify(target, checkout):
    doc=json.loads(read(target,"handoff.json",2<<20))
    if doc.get("schema") != 1 or doc.get("scope") != "prepared_runtime_diagnostic" or doc.get("checkout") != checkout or doc.get("release_authorized") is not False:
        raise ValueError("handoff identity mismatch")
    rows=doc["resources"]
    if not 1 <= len(rows) <= 64:
        raise ValueError("invalid handoff count")
    expected={"handoff.json"}
    for row in rows:
        name=row["id"]
        if not ID.fullmatch(name) or row["file"] != name+".glb" or row["file"] in expected:
            raise ValueError("invalid runtime inventory")
        expected.add(row["file"])
        if glb_contract(verified(target,row["file"],row["sha256"])) != row["meshes"]:
            raise ValueError("mesh inventory differs")
    if {p.name for p in target.iterdir()} != expected:
        raise ValueError("unexpected handoff file")
    return doc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="op",required=True)
    p=sub.add_parser("prepare")
    p.add_argument("source",type=Path);p.add_argument("target",type=Path);p.add_argument("checkout")
    p=sub.add_parser("verify")
    p.add_argument("target",type=Path);p.add_argument("checkout")
    a=parser.parse_args()
    result=prepare(a.source,a.target,a.checkout) if a.op=="prepare" else verify(a.target,a.checkout)
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
