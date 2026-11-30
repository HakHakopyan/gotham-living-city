"""Independent candidate packages for existing art DAG tasks; diagnostic only."""
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from asset_compiler import checkout, check_producer, producer, install, expected_outputs, checked_journal
from package_artwork import MAX_BYTES, allowed, sha
from verify_components import ROOT, read_file, resolve

TASKS = ("materials", "lab_blender", "hero_blender")
HEX = re.compile(r"[0-9a-f]{64}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
ENV_FILE = "build/asset-task-environment.json"
SHARED = (
    "sdk/cmd/gotham/pipeline_adapters.go", "sdk/cmd/gotham/pipeline_workspace.go",
    "sdk/cmd/gotham/pipeline_core.go", "sdk/cmd/gotham/pipeline_cli.go",
    "sdk/cmd/gotham/pipeline_asset_tasks.go", "sdk/registry.json",
    "tools/integration/asset_tasks.py", "tools/integration/asset_compiler.py",
    "tools/integration/package_artwork.py", "tools/integration/verify_components.py",
    "toolchain.lock.json", ".github/workflows/android-preview.yml",
)
UNIT_IDS = {
    "materials": ("materials.catalog", "materials.studio"),
    "lab_blender": ("materials.catalog", "materials.studio", "render.lab"),
    "hero_blender": ("materials.catalog", "materials.studio", "architecture.geometry", "render.hero", "core.grac", "world_definition.compiler"),
}

def key(x):
    return sha(json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())

def environment():
    import PIL
    import importlib.metadata
    if platform.system()!="Linux" or platform.machine()!="x86_64" or os.environ.get("GOTHAM_ART_WORKERS")!="1":
        raise ValueError("unsupported diagnostic runner")
    if not os.environ.get("ImageVersion") or not os.environ.get("ImageOS"):
        raise ValueError("unknown runner image")
    cpu = Path("/proc/cpuinfo").read_text().split("\n\n")[0]
    cpu = sorted(line for line in cpu.splitlines() if line.split(":")[0].strip() in ("vendor_id","model name","flags","cpu family","model","stepping"))
    if not cpu:
        raise ValueError("missing CPU identity")
    dpkg = subprocess.check_output(["dpkg-query","-W"],text=True)
    dist=importlib.metadata.distribution("Pillow")
    pillow={str(p):sha(dist.locate_file(p).read_bytes()) for p in (dist.files or [])
            if "__pycache__" not in p.parts and dist.locate_file(p).is_file()}
    if not pillow:
        raise ValueError("missing Pillow inventory")
    blender=shutil.which(os.environ.get("GOTHAM_BLENDER","blender"))
    if not blender:
        raise ValueError("missing verified Blender")
    common={"image":os.environ["ImageOS"]+":"+os.environ["ImageVersion"],"os":platform.platform(),
            "cpu":cpu,"dpkg":sha("\n".join(sorted(dpkg.splitlines())).encode()),
            "python":sys.version,"python_binary":sha(Path(sys.executable).read_bytes()),
            "pillow":PIL.__version__,"pillow_files":key(pillow),
            "locale":{k:os.environ.get(k,"") for k in ("LANG","LC_ALL","LC_CTYPE","TZ")},
            "workers":"1","go":subprocess.check_output(["go","version"],text=True).strip()}
    return {"schema":1,"common":common,"blender":{"binary":sha(Path(blender).read_bytes()),
            "version":subprocess.check_output([blender,"--version"],text=True).splitlines()[0]}}

def clean_checkout(root):
    current=checkout(root)
    if subprocess.check_output(["git","ls-files","--others","--exclude-standard","-z"],cwd=root):
        raise ValueError("unknown untracked inputs")
    return current

def task_identity(root, task, inputs, env):
    tid=task["id"]
    if tid not in TASKS or task.get("parallel_group") or env.get("schema")!=1:
        raise ValueError("unsupported task or environment")
    declared=task.get("inputs") or []
    outputs=task.get("outputs") or []
    if len(set(declared))!=len(declared) or set(inputs)!=set(declared) or any(not HEX.fullmatch(h) for h in inputs.values()):
        raise ValueError("incomplete exact input hashes")
    if not outputs or len(set(outputs))!=len(outputs) or any(not allowed(p) for p in outputs):
        raise ValueError("invalid output contract")
    report=resolve(root,json.loads(read_file(root,"components.lock.json")))
    owners={p:h for c in report["components"] for p,h in c["sha256"].items()}
    units={u["id"]:u for u in json.loads(read_file(root,"docs/examples/submodules.lock.json"))["units"]}
    versions={}
    files=set(SHARED)
    for uid in UNIT_IDS[tid]:
        u=units[uid]
        versions[uid]=u["version"]
        files.update(u["files"])
    if tid=="materials":
        files.update(("tools/fetch_pbr_assets.py","tools/materials/studio.py"))
        if len([p for p in inputs if p.startswith("build/material-source-seed/")])!=10:
            raise ValueError("materials reuse requires complete locked source seed")
    else:
        required={"tools/blender/material_adapter.py"}
        if tid=="lab_blender":
            required.update(("tools/blender/build_material_lab.py","tools/materials/lab_spec.json"))
        else:
            required.update(("tools/blender/build_old_01.py","tools/blender/grac_bridge.py","world-definition/old_01.assets.json","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"))
        if not required<=set(inputs):
            raise ValueError("missing isolated Blender source closure")
    for p in inputs:
        if p in owners:
            if inputs[p]!=owners[p]:
                raise ValueError("declared source hash changed")
            files.add(p)
        elif not p.startswith(("assets/generated/","assets/pbr_downloaded/","build/material-studio/","build/material-source-seed/")):
            raise ValueError("unknown input "+p)
    source={p:sha(read_file(root,p)) for p in sorted(files)}
    if not env.get("common") or (tid!="materials" and not env.get("blender")):
        raise ValueError("incomplete environment")
    return {"schema":2,"task":tid,"unit_versions":versions,"sources":source,
            "inputs":inputs,"outputs":sorted(outputs),"dependencies":sorted(task.get("dependencies") or []),
            "environment":env["common"] if tid=="materials" else {"common":env["common"],"blender":env["blender"]},
            "closure":"candidate_only"}

def history_ok(root, prior, current):
    if prior==current:
        return
    subprocess.run(["git","merge-base","--is-ancestor",prior,current],cwd=root,check=True)
    lock=json.loads(read_file(root,"components.lock.json"))
    owned={p for c in lock["components"] for p in c["files"]}
    known={"components.lock.json","docs/examples/submodules.lock.json","docs/CI_OPTIMIZATION.md",
           "docs/DEVELOPMENT_LOG.md","docs/STAGE_VALIDATION.md"}
    raw=subprocess.check_output(["git","diff","--name-only","-z",prior,current,"--"],cwd=root)
    for p in raw.decode().split("\0"):
        if p and p not in owned and p not in known and not p.startswith("weather-studio/"):
            raise ValueError("shared or unknown cross-commit change: "+p)

def verify_package(folder, expected, stage=None):
    if folder.is_symlink() or set(p.name for p in folder.iterdir())!={"manifest.json","files.zip"}:
        raise ValueError("unexpected task package inventory")
    m=json.loads(read_file(folder,"manifest.json"))
    if set(m)!={"identity","key","producer","outputs"} or m["identity"]!=expected or m["key"]!=key(expected):
        raise ValueError("incompatible task key")
    check_producer(m["producer"],m["producer"]["checkout"])
    out=m["outputs"]
    if set(out)!=set(expected["outputs"]) or any(not HEX.fullmatch(h) for h in out.values()):
        raise ValueError("invalid task output inventory")
    archive=folder/"files.zip"
    if archive.is_symlink():
        raise ValueError("symlink package")
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist()
        if len(infos)!=len(out) or set(z.namelist())!=set(out) or sum(i.file_size for i in infos)>MAX_BYTES:
            raise ValueError("bad archive inventory")
        for i in infos:
            if not allowed(i.filename) or i.is_dir() or stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG):
                raise ValueError("unsafe archive entry")
            data=z.read(i)
            if sha(data)!=out[i.filename]:
                raise ValueError("task output checksum mismatch")
            if stage is not None:
                p=stage/i.filename
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:
                    f.write(data)
    return m

def create_packages(root, plan, dest):
    j=json.loads(read_file(root,"build/pipeline/old_01-art.json"))
    checked_journal(plan,j)
    p=producer(root)
    env=json.loads(read_file(root,ENV_FILE))
    dest.mkdir(parents=True,exist_ok=False)
    index={}
    for task in plan["tasks"]:
        tid=task["id"]
        if tid not in TASKS:
            continue
        rec=j["tasks"][tid]
        inputs=rec.get("inputs") or {}
        for path,h in inputs.items():
            if sha(read_file(root,path))!=h:
                raise ValueError("producer input changed: "+path)
        expected=task_identity(root,task,inputs,env)
        out=rec["outputs"]
        folder=dest/tid
        folder.mkdir()
        with zipfile.ZipFile(folder/"files.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for path,h in sorted(out.items()):
                data=read_file(root,path)
                if sha(data)!=h:
                    raise ValueError("producer output changed: "+path)
                z.writestr(path,data)
        m={"identity":expected,"key":key(expected),"producer":p,"outputs":out}
        (folder/"manifest.json").write_text(json.dumps(m,sort_keys=True,indent=2)+"\n")
        verify_package(folder,expected)
        index[tid]=m["key"]
    if set(index)!=set(TASKS):
        raise ValueError("incomplete task package set")
    (dest/"index.json").write_text(json.dumps(index,sort_keys=True)+"\n")

def registry(tid):
    return "ghcr.io/hakhakopyan/gotham-living-city-asset-"+tid.replace("_","-")

def oras(*args, cwd=None, optional=False):
    r=subprocess.run(["oras",*args],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    if r.returncode:
        if optional:
            return ""
        raise ValueError("registry operation failed: "+args[0])
    return r.stdout.strip()

def publish(root, plan, dest):
    j=json.loads(read_file(root,"build/pipeline/old_01-art.json"))
    checked_journal(plan,j)
    env=json.loads(read_file(root,ENV_FILE))
    p=producer(root)
    index=json.loads(read_file(dest,"index.json"))
    if set(index)!=set(TASKS):
        raise ValueError("invalid package index")
    result={}
    for task in plan["tasks"]:
        tid=task["id"]
        if tid not in TASKS:
            continue
        folder=dest/tid
        expected=task_identity(root,task,j["tasks"][tid]["inputs"],env)
        m=verify_package(folder,expected)
        if m["producer"]!=p or m["key"]!=index[tid] or m["outputs"]!=j["tasks"][tid]["outputs"]:
            raise ValueError("package differs from current trusted producer")
        package=registry(tid)
        alias=package+":key-"+m["key"]
        existing=oras("resolve",alias,optional=True)
        if existing and not DIGEST.fullmatch(existing):
            raise ValueError("invalid existing digest")
        with tempfile.TemporaryDirectory(prefix="asset-publish-") as tmp:
            if existing:
                oras("pull",package+"@"+existing,"-o",tmp)
                old=verify_package(Path(tmp),expected)
                if old["outputs"]!=m["outputs"]:
                    rejected="reject-"+m["key"]
                    if not oras("resolve",package+":"+rejected,optional=True):
                        oras("tag",package+"@"+existing,rejected)
                    if not DIGEST.fullmatch(oras("resolve",package+":"+rejected)):
                        raise ValueError("failed to quarantine nondeterministic key")
                    result[tid]={"status":"NONDETERMINISTIC_QUARANTINED","digest":existing,"key":m["key"]}
                    continue
                result[tid]={"status":"EXISTING_EQUIVALENT","digest":existing,"key":m["key"]}
                continue
            tag=package+":ci-"+p["checkout"]+"-"+p["run"]+"-"+p["attempt"]
            oras("push",tag,"--artifact-type","application/vnd.gotham.asset-task.v2",
                 "--annotation","org.opencontainers.image.source=https://github.com/HakHakopyan/gotham-living-city",
                 "files.zip:application/zip","manifest.json:application/json",cwd=folder)
            digest=oras("resolve",tag)
            if not DIGEST.fullmatch(digest):
                raise ValueError("invalid registry digest")
            oras("pull",package+"@"+digest,"-o",tmp)
            if verify_package(Path(tmp),expected)!=m:
                raise ValueError("registry roundtrip changed package")
            if oras("resolve",alias,optional=True):
                raise ValueError("concurrent package publication; do not overwrite")
            oras("tag",package+"@"+digest,"key-"+m["key"])
            if oras("resolve",alias)!=digest:
                raise ValueError("registry alias changed")
            result[tid]={"status":"PUBLISHED","digest":digest,"key":m["key"]}
    return result

def restore(root, task, inputs):
    current=clean_checkout(root)
    for p,h in inputs.items():
        if sha(read_file(root,p))!=h:
            raise ValueError("actual input differs from Go journal")
    expected=task_identity(root,task,inputs,json.loads(read_file(root,ENV_FILE)))
    tid=task["id"]
    # A known non-reproducible candidate is never eligible for reuse.
    if oras("resolve",registry(tid)+":reject-"+key(expected),optional=True):
        return False
    digest=oras("resolve",registry(tid)+":key-"+key(expected),optional=True)
    if not DIGEST.fullmatch(digest):
        return False
    receipt=root/"build/asset-task-receipts"/(tid+".json")
    if receipt.exists() or receipt.is_symlink():
        raise ValueError("duplicate task receipt")
    with tempfile.TemporaryDirectory(prefix="asset-task-") as tmp:
        folder=Path(tmp)/"package"; stage=Path(tmp)/"stage"; stage.mkdir()
        oras("pull",registry(tid)+"@"+digest,"-o",str(folder))
        m=verify_package(folder,expected,stage)
        history_ok(root,m["producer"]["checkout"],current)
        installed=install(root,stage,m["outputs"])
        created=False
        try:
            receipt.parent.mkdir(parents=True,exist_ok=True)
            with receipt.open("x") as f:
                created=True
                f.write(json.dumps({"schema":1,"scope":"diagnostic_only","status":"REUSED_VERIFIED",
                    "consumer":current,"task":tid,"digest":digest,"key":m["key"],
                    "producer":m["producer"],"outputs":m["outputs"]},sort_keys=True)+"\n")
        except Exception:
            for p in reversed(installed):
                p.unlink()
            if created:
                receipt.unlink()
            raise
    print("Verified task package",tid,digest)
    return True

def verify_diagnostic_handoff(root, plan, journal, receipts):
    expected=expected_outputs(plan)
    if journal.get("mode")!="art-assets" or journal.get("state")!="DIAGNOSTIC_PASS" or set(journal["tasks"])!=set(expected):
        raise ValueError("not a diagnostic art journal")
    reused=[]
    for tid,rec in journal["tasks"].items():
        if rec["status"] not in (("PASS","REUSED_VERIFIED") if tid in TASKS else ("PASS",)):
            raise ValueError("missing fresh validator")
        out=rec.get("outputs") or {}
        if set(out)!=expected[tid]:
            raise ValueError("unexpected task output inventory")
        for p,h in out.items():
            if not HEX.fullmatch(h):
                raise ValueError("invalid handoff hash")
            if p.startswith(("assets/generated/","assets/pbr_downloaded/","build/artwork/")) and sha(read_file(root,p))!=h:
                raise ValueError("handoff mismatch: "+p)
        if rec["status"]=="REUSED_VERIFIED":
            r=json.loads(read_file(receipts,tid+".json"))
            if (r["scope"]!="diagnostic_only" or r["status"]!="REUSED_VERIFIED" or r["task"]!=tid or
                r["consumer"]!=checkout(root) or r["outputs"]!=out or not DIGEST.fullmatch(r["digest"])):
                raise ValueError("missing or incompatible reuse receipt")
            check_producer(r["producer"],r["producer"]["checkout"])
            reused.append(tid)
    if read_file(root,"build/artwork/source-commit.txt").decode().strip()!=checkout(root):
        raise ValueError("current art packaging source mismatch")
    return {"schema":1,"scope":"diagnostic_only","reused":sorted(reused),
            "rebuilt":sorted(set(TASKS)-set(reused)),"execution_authorized_for_release":False}

if __name__=="__main__":
    op=sys.argv[1]
    if op=="environment":
        print(json.dumps(environment(),sort_keys=True))
    elif op=="restore":
        request=json.load(sys.stdin)
        try:
            hit=restore(ROOT,request["task"],request["inputs"])
        except (ValueError,KeyError,OSError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
            print("Asset task miss:",str(e))
            hit=False
        if not hit:
            for path in request["task"]["outputs"]:
                p=ROOT/path
                if p.exists() or p.is_symlink():
                    raise RuntimeError("partial asset restore: "+path)
            raise SystemExit(3)
    elif op in ("create","publish"):
        plan=json.loads(Path(sys.argv[2]).read_text())
        folder=Path(sys.argv[3])
        if op=="create":
            create_packages(ROOT,plan,folder)
        else:
            print(json.dumps(publish(ROOT,plan,folder),sort_keys=True))
    elif op=="handoff":
        print(json.dumps(verify_diagnostic_handoff(ROOT,json.loads(Path(sys.argv[2]).read_text()),
                     json.loads(Path(sys.argv[3]).read_text()),Path(sys.argv[4])),sort_keys=True))
    else:
        raise ValueError("unknown asset task command")
