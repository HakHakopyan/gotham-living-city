"""Split verified artwork outputs into independently transportable diagnostic layers."""
import json
import re
import sys
import zipfile
from pathlib import Path
from package_artwork import journal_outputs, identity, sha, MAX_BYTES
from verify_components import ROOT, read_file

LAYERS=("materials","geometry","visual")
def classify(path):
    if path.startswith(("assets/pbr_downloaded/","build/material-studio/","build/artwork/materials/")) or path in ("assets/generated/material-studio.json","build/artwork/material-studio.json","build/artwork/provenance.json"):
        return "materials"
    if path.startswith("assets/generated/") and path!="assets/generated/validation.json" or path.endswith((".glb",".blend")):
        return "geometry"
    return "visual"

def groups(journal):
    out={k:{} for k in LAYERS}
    for path,h in journal_outputs(journal).items():
        out[classify(path)][path]=h
    if not all(out.values()):
        raise ValueError("incomplete layers")
    return out

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def descriptors(journal, source):
    g=groups(journal)
    result={}
    for i,layer in enumerate(LAYERS):
        m={"schema":1,"scope":"diagnostic_only","layer":layer,"source":source,
           "outputs":g[layer],"suppliers":{k:result[k]["key"] for k in LAYERS[:i]}}
        m["key"]=sha(canonical(m))
        result[layer]=m
    return result

def create(root,dest):
    j=json.loads(read_file(root,"build/pipeline/old_01-art.json"))
    manifests=descriptors(j,identity(root))
    dest.mkdir(parents=True,exist_ok=False)
    for layer,m in manifests.items():
        folder=dest/layer
        folder.mkdir()
        with zipfile.ZipFile(folder/"files.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for path,h in sorted(m["outputs"].items()):
                data=read_file(root,path)
                if sha(data)!=h:
                    raise ValueError("changed output "+path)
                z.writestr(path,data)
        (folder/"manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    (dest/"index.json").write_text(json.dumps({k:m["key"] for k,m in manifests.items()},sort_keys=True)+"\n")

def verify(folder,expected):
    if folder.is_symlink() or set(p.name for p in folder.iterdir())!={"files.zip","manifest.json"}:
        raise ValueError("unexpected layer inventory")
    m=json.loads(read_file(folder,"manifest.json"))
    if m!=expected:
        raise ValueError("layer identity mismatch")
    archive=folder/"files.zip"
    if archive.is_symlink():
        raise ValueError("symlink archive")
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist()
        if len(infos)!=len(m["outputs"]) or set(z.namelist())!=set(m["outputs"]) or sum(i.file_size for i in infos)>MAX_BYTES:
            raise ValueError("incorrect layer inventory")
        for i in infos:
            if i.is_dir() or classify(i.filename)!=m["layer"] or sha(z.read(i))!=m["outputs"][i.filename]:
                raise ValueError("layer bytes mismatch")
    return m["key"]

if __name__=="__main__":
    op=sys.argv[1]
    if op=="create":
        create(ROOT,Path(sys.argv[2]))
    elif op=="verify":
        layer=sys.argv[2]
        j=json.loads(read_file(ROOT,"build/pipeline/old_01-art.json"))
        print(verify(Path(sys.argv[3]),descriptors(j,identity(ROOT))[layer]))
    else:
        raise ValueError("unknown operation")
