"""GHCR artwork transport. Explicit digest only; no mutable tag reuse or forged journals."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from verify_components import ROOT, read_file, resolve

TASKS = {"preflight", "materials", "lab_blender", "hero_blender", "art_validate", "art_package"}
PREFIXES = ("assets/generated/", "assets/pbr_downloaded/", "build/artwork/", "build/material-studio/")
MAX_BYTES = 2 * 1024**3

def sha(data):
    return hashlib.sha256(data).hexdigest()

def allowed(p):
    return isinstance(p, str) and p.startswith(PREFIXES) and Path(p).as_posix() == p and ".." not in Path(p).parts and "\\" not in p

def identity(root):
    # Conservative exact source closure for pilot; excludes no tracked inputs.
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    return {"schema": 1, "profile": "art", "platform": "linux-amd64",
            "source": {p: sha(read_file(root,p)) for p in sorted(set(files)-{""})}}

def journal_outputs(j):
    if j["mode"] != "art" or j["asset"] != "old_01" or j["state"] != "TECHNICAL_PASS" or set(j["tasks"]) != TASKS:
        raise ValueError("not a fresh successful art journal")
    out = {}
    for task in j["tasks"].values():
        if task["status"] != "PASS":
            raise ValueError("failed task")
        for p, h in task.get("outputs", {}).items():
            if not allowed(p) or p in out or not re.fullmatch("[0-9a-f]{64}",h):
                raise ValueError("invalid output contract")
            out[p] = h
    if not {"assets/generated/old_01.glb", "assets/generated/material_lab/lab.glb", "assets/pbr_downloaded/provenance.json"} <= out.keys():
        raise ValueError("incomplete artwork")
    return out

def create(root, dest):
    dest.mkdir(parents=True, exist_ok=False)
    j = json.loads(read_file(root,"build/pipeline/old_01-art.json"))
    out = journal_outputs(j)
    with zipfile.ZipFile(dest/"artwork.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for p,h in sorted(out.items()):
            data = read_file(root,p)
            if sha(data)!=h:
                raise ValueError("changed output "+p)
            z.writestr(p,data)
    m = {"identity":identity(root),"outputs":out,"journal":j,
         "producer":subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()}
    (dest/"manifest.json").write_text(json.dumps(m,sort_keys=True,indent=2)+"\n")

def verify(root, folder, staging=None):
    if folder.is_symlink() or set(p.name for p in folder.iterdir()) != {"artwork.zip","manifest.json"}:
        raise ValueError("unexpected package inventory")
    m=json.loads(read_file(folder,"manifest.json"))
    if m["identity"] != identity(root) or m["outputs"] != journal_outputs(m["journal"]):
        raise ValueError("incompatible source or output contract")
    # No extractall; only exact declared regular files, bounded size.
    if (folder/"artwork.zip").is_symlink():
        raise ValueError("symlink archive")
    with zipfile.ZipFile(folder/"artwork.zip") as z:
        infos=z.infolist()
        if len(infos)!=len(m["outputs"]) or set(z.namelist())!=set(m["outputs"]) or sum(i.file_size for i in infos)>MAX_BYTES:
            raise ValueError("unexpected archive inventory")
        for i in infos:
            if not allowed(i.filename) or i.is_dir():
                raise ValueError("unsafe archive entry")
            data=z.read(i)
            if sha(data)!=m["outputs"][i.filename]:
                raise ValueError("bad output hash")
            if staging is not None:
                p=staging/i.filename
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:
                    f.write(data)
    return m

if __name__=="__main__":
    op,folder=sys.argv[1:3]
    folder=Path(folder)
    if op=="create":
        create(ROOT,folder)
    elif op=="verify":
        verify(ROOT,folder)
    elif op=="restore-diagnostic":
        stage=Path(sys.argv[3])
        stage.mkdir(parents=True,exist_ok=False)
        try:
            verify(ROOT,folder,stage)
        except Exception:
            shutil.rmtree(stage)
            raise
    else:
        raise ValueError("unknown operation")
    print("Artwork package "+op+" PASS")
