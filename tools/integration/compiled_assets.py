"""Scoped, trusted offline resource pack. No Blender executable or fallback.

Prepared model bytes and reference evidence are independent facets, transported
together in this first S01 pilot. Only a fresh verified producer may publish.
"""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from asset_compiler import checkout, check_producer, producer, check_fresh, install
from package_artwork import sha, MAX_BYTES
from verify_components import ROOT, read_file, resolve

FACETS=("materials","models","references")
# Explicit producer closure. Unrelated runtime/camera consumers are excluded;
# new producer inputs require a contract update. Toolchain remains conservative.
SOURCES=(
    "toolchain.lock.json","sdk/go.mod","sdk/registry.json",
    "sdk/cmd/gotham/pipeline_adapters.go","sdk/cmd/gotham/pipeline_workspace.go",
    "sdk/cmd/gotham/grac_cli.go","sdk/cmd/gotham/grac/mesh.go",
    "sdk/cmd/gotham/grac/graph.go","sdk/cmd/gotham/grac/build.go",
    "sdk/cmd/gotham/grac/store.go","sdk/worlddefinition/assets.go",
    "world-definition/old_01.assets.json","world-definition/asset-v2.schema.json",
    "tools/blender/build_old_01.py","tools/blender/grac_bridge.py",
    "tools/blender/build_material_lab.py","tools/blender/material_adapter.py",
    "tools/materials/lab_spec.json","tools/materials/recipe.json",
    "tools/materials/studio.py","tools/fetch_pbr_assets.py",
    "assets/materials/catalog.json","tools/integration/compiled_assets.py",
    "tools/integration/provision_blender.sh",
)
HEX=re.compile(r"^[0-9a-f]{64}$")
DIGEST=re.compile(r"^sha256:[0-9a-f]{64}$")
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def source(root):
    # Verify canonical component ownership and current pinned source bytes.
    resolve(root,json.loads(read_file(root,"components.lock.json")))
    return {p:sha(read_file(root,p)) for p in SOURCES}
def identity(root):
    return {"schema":1,"asset":"old_01","target":"static-s01-linux","sources":source(root)}
def key(root):
    return sha(canonical(identity(root)))
def inventory():
    materials={"assets/pbr_downloaded/provenance.json","assets/generated/material-studio.json"}
    for label in ("brick","stone","road"):
        for role in ("albedo","roughness","normal_gl"):
            materials.add(f"assets/pbr_downloaded/{label}_{role}.jpg")
    for p in ("brick_albedo.png","stone_albedo.png","material-swatches.png"):
        materials.add("build/material-studio/"+p)
        materials.add("build/artwork/materials/"+p)
    materials.update(("build/artwork/material-studio.json","build/artwork/provenance.json"))
    models={"assets/generated/old_01.glb","assets/generated/manifest.json",
            "assets/generated/material_lab/lab.glb","assets/generated/material_lab/manifest.json",
            "build/artwork/old_01.glb","build/artwork/manifest.json"}
    refs={f"build/artwork/{mode}{suffix}.png" for mode in ("day","night") for suffix in ("","_2","_3")}
    refs.update("build/artwork/material-lab/"+p for p in ("neutral.png","warm.png","night.png","metadata.json"))
    return {"materials":materials,"models":models,"references":refs}
def descriptors(outputs):
    result={}
    for layer,paths in inventory().items():
        m={"outputs":{p:outputs[p] for p in sorted(paths)},
           "requires":{prior:result[prior]["key"] for prior in result}}
        m["key"]=sha(canonical(m))
        result[layer]=m
    return result
def validate_links(root):
    def j(p):return json.loads(read_file(root,p))
    def h(p):return sha(read_file(root,p))
    hero=j("assets/generated/manifest.json")
    lab=j("assets/generated/material_lab/manifest.json")
    cat=h("assets/materials/catalog.json")
    studio=h("assets/generated/material-studio.json")
    if hero["glb_sha256"]!=h("assets/generated/old_01.glb") or lab["glb_sha256"]!=h("assets/generated/material_lab/lab.glb"):
        raise ValueError("model digest mismatch")
    if any(v["catalog_sha256"]!=cat or v["material_studio_sha256"]!=studio for v in (hero,lab)):
        raise ValueError("material dependency mismatch")
    if h("build/artwork/manifest.json")!=h("assets/generated/manifest.json") or h("build/artwork/old_01.glb")!=hero["glb_sha256"]:
        raise ValueError("hero reference/model link mismatch")
    meta=j("build/artwork/material-lab/metadata.json")
    for name in ("glb_sha256","spec_sha256","catalog_sha256","material_studio_sha256","spec","samples"):
        if meta[name]!=lab[name]:raise ValueError("lab reference/model link mismatch")
def create(root,dest,plan):
    actual=check_fresh(root,plan)
    p=producer(root)
    m={"schema":1,"identity":identity(root),"key":key(root),"producer":p,
       "facets":descriptors(actual)}
    validate_links(root)
    dest.mkdir(parents=True,exist_ok=False)
    for layer,f in m["facets"].items():
        with zipfile.ZipFile(dest/(layer+".zip"),"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for path,h in f["outputs"].items():
                data=read_file(root,path)
                if sha(data)!=h:raise ValueError("producer bytes changed")
                z.writestr(path,data)
    (dest/"manifest.json").write_bytes(canonical(m))
    return m
def verify(root,folder,stage=None):
    if folder.is_symlink() or {p.name for p in folder.iterdir()}!={"manifest.json",*(x+".zip" for x in FACETS)}:
        raise ValueError("unexpected compiled inventory")
    m=json.loads(read_file(folder,"manifest.json"))
    if set(m)!={"schema","identity","key","producer","facets"} or m["schema"]!=1 or m["identity"]!=identity(root) or m["key"]!=key(root):
        raise ValueError("incompatible compiled producer closure")
    check_producer(m["producer"],m["producer"]["checkout"])
    if set(m["facets"])!=set(FACETS):raise ValueError("invalid facet set")
    outputs={}
    for layer,expected in inventory().items():
        f=m["facets"][layer]
        if set(f["outputs"])!=expected or any(not HEX.fullmatch(v) for v in f["outputs"].values()):
            raise ValueError("unexpected facet outputs")
        outputs.update(f["outputs"])
    if m["facets"]!=descriptors(outputs):raise ValueError("bad facet keys or dependencies")
    total=0
    for layer in FACETS:
        path=folder/(layer+".zip")
        if path.is_symlink() or not path.is_file():raise ValueError("invalid archive")
        with zipfile.ZipFile(path) as z:
            f=m["facets"][layer]["outputs"]
            entries=z.infolist()
            total+=sum(i.file_size for i in entries)
            if total>MAX_BYTES or len(entries)!=len(f) or set(z.namelist())!=set(f):
                raise ValueError("bad archive inventory")
            for i in entries:
                if i.is_dir() or stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG):raise ValueError("unsafe archive entry")
                data=z.read(i)
                if sha(data)!=f[i.filename]:raise ValueError("compiled bytes mismatch")
                if stage is not None:
                    p=stage/i.filename;p.parent.mkdir(parents=True,exist_ok=True)
                    with p.open("xb") as stream:stream.write(data)
    return m,outputs
def consume(root,folder,digest,receipt):
    if not DIGEST.fullmatch(digest):raise ValueError("immutable OCI digest required")
    current=checkout(root)
    if receipt.exists() or receipt.is_symlink():raise ValueError("receipt exists")
    with tempfile.TemporaryDirectory(prefix="compiled-assets-") as tmp:
        stage=Path(tmp)
        m,outputs=verify(root,folder,stage)
        installed=install(root,stage,outputs)
        try:
            validate_links(root)
            r={"schema":1,"scope":"compiled_integration_diagnostic","execution_authorized_for_release":False,
               "consumer_checkout":current,"package_digest":digest,"key":m["key"],
               "producer":m["producer"],"facets":m["facets"],"blender_invocations":0}
            receipt.parent.mkdir(parents=True,exist_ok=True)
            with receipt.open("x") as f:f.write(json.dumps(r,sort_keys=True,indent=2)+"\n")
        except Exception:
            for p in reversed(installed):p.unlink()
            raise
    return r
def handoff(root,receipt):
    r=json.loads(receipt.read_text())
    if r["schema"]!=1 or r["scope"]!="compiled_integration_diagnostic" or r["execution_authorized_for_release"] is not False or r["consumer_checkout"]!=checkout(root) or r["key"]!=key(root) or not DIGEST.fullmatch(r["package_digest"]):
        raise ValueError("bad compiled receipt")
    check_producer(r["producer"],r["producer"]["checkout"])
    outputs={}
    if set(r["facets"])!=set(FACETS):raise ValueError("bad receipt facets")
    for layer,paths in inventory().items():
        f=r["facets"][layer]["outputs"]
        if set(f)!=paths:raise ValueError("bad receipt inventory")
        outputs.update(f)
        for p,h in f.items():
            # Engine does not consume transient calibration workspace.
            if not HEX.fullmatch(h) or (not p.startswith("build/material-studio/") and sha(read_file(root,p))!=h):
                raise ValueError("compiled handoff changed: "+p)
    if descriptors(outputs)!=r["facets"]:raise ValueError("bad receipt dependencies")
    validate_links(root)
    return r
if __name__=="__main__":
    op=sys.argv[1]
    if op=="key":print(key(ROOT))
    elif op=="create":print(create(ROOT,Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text()))["key"])
    elif op=="verify":print(verify(ROOT,Path(sys.argv[2]))[0]["key"])
    elif op=="consume":print(json.dumps(consume(ROOT,Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4])),sort_keys=True))
    elif op=="handoff":print("Compiled handoff PASS",handoff(ROOT,Path(sys.argv[2]))["package_digest"])
    else:raise ValueError("unknown compiled asset operation")
