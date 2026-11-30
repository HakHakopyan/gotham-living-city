"""Compare actual fresh and diagnostic task/engine journals. Not release approval."""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path
from ci_task_metrics import summarize

TASKS=("materials","lab_blender","hero_blender")
def load(path):
    return json.loads(path.read_text())
def find(root,name):
    files=list(root.rglob(name))
    if len(files)!=1:
        raise ValueError("expected exactly one "+name+" in "+str(root))
    return load(files[0])
def verify_actual(root,phase,journal,checkout):
    checked={}
    for task in journal["tasks"].values():
        for rel,h in (task.get("outputs") or {}).items():
            if rel.startswith("assets/"):
                path=root/(phase+"-runtime")/rel[len("assets/"):]
            elif rel.startswith("build/artwork/"):
                path=root/(phase+"-blender")/rel[len("build/artwork/"):]
            else:
                continue
            if hashlib.sha256(path.read_bytes()).hexdigest()!=h:
                raise ValueError("actual artifact hash differs: "+phase+" "+rel)
            checked[rel]=h
    marker=root/(phase+"-blender")/"source-commit.txt"
    if marker.read_text().strip()!=checkout:
        raise ValueError("actual artifact source checkout mismatch")
    if "assets/generated/old_01.glb" not in checked:
        raise ValueError("actual hero GLB missing")
    return checked

def job_times(root):
    result={}
    for j in load(root/"jobs.json")["jobs"]:
        name=j["name"]
        if not (name.startswith("ac02-fresh /") or name.startswith("ac02-reuse /")):
            continue
        if j.get("conclusion")!="success":
            continue
        start=datetime.datetime.fromisoformat(j["started_at"].replace("Z","+00:00"))
        end=datetime.datetime.fromisoformat(j["completed_at"].replace("Z","+00:00"))
        result[name]=(end-start).total_seconds()
    return result

def compare(root, checkout):
    if not re.fullmatch(r"[0-9a-f]{40}",checkout):
        raise ValueError("invalid checkout")
    fresh=find(root/"fresh-art","old_01-art.json")
    reused=find(root/"reuse-art","old_01-art-assets.json")
    fengine=find(root/"fresh-engine","old_01-engine.json")
    rengine=find(root/"reuse-engine","old_01-engine.json")
    published=find(root/"published","asset-task-references.json")
    if set(published)!=set(TASKS):
        raise ValueError("missing publication evidence")
    if fresh["state"]!="TECHNICAL_PASS" or reused["state"]!="DIAGNOSTIC_PASS" or fengine["state"]!="TECHNICAL_PASS" or rengine["state"]!="TECHNICAL_PASS":
        raise ValueError("incomplete benchmark")
    if set(fresh["tasks"])!=set(reused["tasks"]) or set(fengine["tasks"])!=set(rengine["tasks"]):
        raise ValueError("task inventory changed")
    for j in (fresh,fengine,rengine):
        if any(t["status"]!="PASS" for t in j["tasks"].values()):
            raise ValueError("failed fresh validator")
    fs={t["task"]:t["seconds"] for t in summarize(fresh)["tasks"]}
    rs={t["task"]:t["seconds"] for t in summarize(reused)["tasks"]}
    rows={}
    for tid,t in reused["tasks"].items():
        if t["status"] not in (("PASS","REUSED_VERIFIED") if tid in TASKS else ("PASS",)):
            raise ValueError("unexpected task status")
        a=fresh["tasks"][tid].get("outputs") or {}
        b=t.get("outputs") or {}
        if set(a)!=set(b):
            raise ValueError("output inventory changed")
        row={"status":t["status"],"fresh_seconds":fs[tid],"reuse_seconds":rs[tid],
             "identical":sorted(p for p in a if a[p]==b[p]),"different":sorted(p for p in a if a[p]!=b[p])}
        if tid in TASKS:
            row["publication"]=published[tid]
        if t["status"]=="REUSED_VERIFIED":
            receipt=find(root/"reuse-art",tid+".json")
            if receipt["consumer"]!=checkout or receipt["outputs"]!=b or receipt["digest"]!=published[tid]["digest"] or receipt["producer"]["checkout"]!=checkout:
                raise ValueError("reuse provenance differs from fresh benchmark")
            row["receipt"]=receipt
        rows[tid]=row
    engine={}
    for tid,a in fengine["tasks"].items():
        x=a.get("outputs") or {};y=rengine["tasks"][tid].get("outputs") or {}
        if set(x)!=set(y):
            raise ValueError("engine output inventory changed")
        engine[tid]={"identical":sorted(p for p in x if x[p]==y[p]),"different":sorted(p for p in x if x[p]!=y[p])}
    actual={phase:verify_actual(root,phase,j,checkout) for phase,j in (("fresh",fresh),("reuse",reused))}
    if set(actual["fresh"])!=set(actual["reuse"]):
        raise ValueError("actual artifact inventory differs")
    hits=[k for k in TASKS if rows[k]["status"]=="REUSED_VERIFIED"]
    return {"schema":1,"checkout":checkout,"scope":"diagnostic_only","execution_authorized_for_release":False,
            "reused":hits,"rebuilt":[k for k in TASKS if k not in hits],"tasks":rows,
            "engine_outputs":engine,"actual_artifact_files_verified":{k:len(v) for k,v in actual.items()},
            "job_seconds":job_times(root),"fresh_art_task_seconds":sum(v or 0 for v in fs.values()),
            "reuse_art_task_seconds":sum(v or 0 for v in rs.values()),
            "fresh_engine_task_seconds":summarize(fengine)["task_seconds_sum"],
            "reuse_engine_task_seconds":summarize(rengine)["task_seconds_sum"],
            "note":"Actual task sums, not job wall time; missing hits or different bytes do not establish equivalence."}

if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1]),sys.argv[2]),indent=2,sort_keys=True))
