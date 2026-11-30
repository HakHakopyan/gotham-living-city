"""Asset Compiler v1: existing Go DAG, verified immutable bundle, diagnostic consumer.

Exact-checkout pilot only. Never synthesizes a fresh art journal or approves a release.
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
from package_artwork import TASKS, allowed, identity, journal_outputs, sha, verify
from verify_components import ROOT, read_file

HEX = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")

def json_file(root, path):
    return json.loads(read_file(root, path))

def expected_outputs(plan):
    if plan.get("stage") != "S01" or plan.get("asset") != "old_01" or plan.get("mode") != "art":
        raise ValueError("not the existing S01 art DAG")
    tasks = plan["tasks"]
    if len(tasks) != len(TASKS) or {t["id"] for t in tasks} != TASKS:
        raise ValueError("incomplete art task plan")
    by_task = {}
    seen = set()
    for task in tasks:
        outputs = task.get("outputs") or []
        if task.get("parallel_group"):
            raise ValueError("parallel art producer unsupported in pilot")
        for p in outputs:
            if not allowed(p) or p in seen:
                raise ValueError("invalid or duplicate planned output")
            seen.add(p)
        by_task[task["id"]] = set(outputs)
    if not seen or not {"assets/generated/old_01.glb", "assets/generated/material_lab/lab.glb",
                        "assets/pbr_downloaded/provenance.json", "build/artwork/source-commit.txt"} <= seen:
        raise ValueError("missing required plan outputs")
    return by_task

def checked_journal(plan, journal):
    expected = expected_outputs(plan)
    outputs = journal_outputs(journal)
    for task, paths in expected.items():
        if set((journal["tasks"][task].get("outputs") or {})) != paths:
            raise ValueError("journal differs from existing DAG: " + task)
    return outputs

def checkout(root):
    sha1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if not COMMIT.fullmatch(sha1):
        raise ValueError("invalid checkout")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)
    return sha1

def producer(root):
    p = {"repository": os.environ.get("GITHUB_REPOSITORY"),
         "ref": os.environ.get("GITHUB_REF"),
         "event": os.environ.get("GITHUB_EVENT_NAME"),
         "checkout": checkout(root),
         "run": os.environ.get("GITHUB_RUN_ID"),
         "attempt": os.environ.get("GITHUB_RUN_ATTEMPT")}
    if p["event"]=="push" and os.environ.get("GOTHAM_ASSET_BENCHMARK")=="fresh":
        p["benchmark_caller"]=os.environ.get("GOTHAM_ASSET_BENCHMARK_CALLER")
    check_producer(p, p["checkout"])
    if p["checkout"] != os.environ.get("GITHUB_SHA"):
        raise ValueError("checkout does not match workflow source")
    return p

def check_producer(p, expected_checkout):
    fields={"repository","ref","event","checkout","run","attempt"}
    if not isinstance(p,dict):
        raise ValueError("missing producer metadata")
    if p.get("event")=="push":
        fields.add("benchmark_caller")
    if set(p)!=fields:
        raise ValueError("missing producer metadata")
    trusted_event=(p["event"]=="workflow_dispatch" or (p["event"]=="push" and p.get("benchmark_caller")=="HakHakopyan/gotham-living-city/.github/workflows/component-packages.yml@refs/heads/feature/component-integration"))
    if (p["repository"] != "HakHakopyan/gotham-living-city" or
        p["ref"] != "refs/heads/feature/component-integration" or
        not trusted_event or
        not COMMIT.fullmatch(p["checkout"]) or p["checkout"] != expected_checkout or
        any(not isinstance(p[k], str) or not re.fullmatch(r"[1-9][0-9]*", p[k]) for k in ("run","attempt"))):
        raise ValueError("unapproved producer or mismatched checkout")

def check_fresh(root, plan):
    journal = json_file(root, "build/pipeline/old_01-art.json")
    outputs = checked_journal(plan, journal)
    for p,h in outputs.items():
        if sha(read_file(root,p)) != h:
            raise ValueError("actual output differs from journal: " + p)
    if read_file(root, "build/artwork/source-commit.txt").decode().strip() != checkout(root):
        raise ValueError("art source mismatch")
    return outputs

def strict_zip(folder):
    with zipfile.ZipFile(folder/"artwork.zip") as z:
        for i in z.infolist():
            if stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG):
                raise ValueError("nonregular archive entry")

def seal(root, folder, plan):
    m = verify(root, folder)
    strict_zip(folder)
    if checked_journal(plan,m["journal"]) != m["outputs"] or check_fresh(root,plan) != m["outputs"]:
        raise ValueError("incomplete producer inventory")
    p = producer(root)
    if m["producer"] != p["checkout"]:
        raise ValueError("package producer mismatch")
    m["asset_compiler"] = {"schema":1,"scope":"exact_checkout_diagnostic","producer":p}
    (folder/"manifest.json").write_text(json.dumps(m,sort_keys=True,indent=2)+"\n")

def safe_destination(root, rel):
    if not allowed(rel) or any(x in ("", ".", "..") for x in rel.split("/")):
        raise ValueError("unsafe destination")
    p = root
    for part in rel.split("/")[:-1]:
        p = p/part
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            raise ValueError("unsafe destination parent")
    p = p/rel.split("/")[-1]
    if p.exists() or p.is_symlink():
        raise ValueError("destination already exists: " + rel)
    return p

def install(root, stage, outputs):
    # Preflight every destination before any writes. Never replace an existing file.
    targets = {p:safe_destination(root,p) for p in outputs}
    created = []
    try:
        for p,target in targets.items():
            data = read_file(stage,p)
            if sha(data)!=outputs[p]:
                raise ValueError("staged output changed")
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:
                created.append(target)
                f.write(data)
            if sha(read_file(root,p))!=outputs[p]:
                raise ValueError("installed bytes mismatch")
    except Exception:
        for p in reversed(created):
            p.unlink()
        raise
    return created

def consume(root, folder, plan, digest, receipt):
    if not DIGEST.fullmatch(digest):
        raise ValueError("immutable OCI digest required")
    current=checkout(root)
    m=json_file(folder,"manifest.json")
    meta=m.get("asset_compiler",{})
    if set(meta)!={"schema","scope","producer"} or meta["schema"]!=1 or meta["scope"]!="exact_checkout_diagnostic":
        raise ValueError("not a sealed Asset Compiler package")
    check_producer(meta["producer"],current)
    if m["producer"]!=current or m["identity"]!=identity(root):
        raise ValueError("incompatible source identity")
    outputs=checked_journal(plan,m["journal"])
    if outputs!=m["outputs"]:
        raise ValueError("package inventory mismatch")
    if receipt.exists() or receipt.is_symlink():
        raise ValueError("receipt already exists")
    strict_zip(folder)
    with tempfile.TemporaryDirectory(prefix="asset-restore-") as tmp:
        stage=Path(tmp)
        verify(root,folder,stage)
        if read_file(stage,"build/artwork/source-commit.txt").decode().strip()!=current:
            raise ValueError("packaged source mismatch")
        installed=install(root,stage,outputs)
        report={"schema":1,"scope":"diagnostic_only","execution_authorized_for_release":False,
                "status":"REUSED_VERIFIED","consumer_checkout":current,"package_digest":digest,
                "producer":meta["producer"],"outputs":outputs,
                "blender_tasks_rebuilt":0,"blender_tasks_reused":2}
        receipt_created=False
        try:
            receipt.parent.mkdir(parents=True,exist_ok=True)
            with receipt.open("x") as f:
                receipt_created=True
                f.write(json.dumps(report,indent=2,sort_keys=True)+"\n")
        except Exception:
            for p in reversed(installed):
                p.unlink()
            if receipt_created:
                receipt.unlink()
            raise
    return report

def verify_handoff(root, plan, receipt):
    r=json.loads(receipt.read_text())
    if (r["schema"]!=1 or r["scope"]!="diagnostic_only" or r["status"]!="REUSED_VERIFIED" or
        r["execution_authorized_for_release"] is not False or r["consumer_checkout"]!=checkout(root) or
        not DIGEST.fullmatch(r["package_digest"])):
        raise ValueError("invalid consumer receipt")
    check_producer(r["producer"],r["consumer_checkout"])
    outputs=r["outputs"]
    expected=set().union(*expected_outputs(plan).values())
    if set(outputs)!=expected:
        raise ValueError("consumer inventory differs from DAG")
    for p,h in outputs.items():
        if not HEX.fullmatch(h):
            raise ValueError("invalid output hash")
        # Engine receives the same original artwork/asset artifacts, not the
        # producer's transient calibrated workspace or historical PASS journal.
        if p.startswith(("assets/generated/","assets/pbr_downloaded/","build/artwork/")) and sha(read_file(root,p))!=h:
            raise ValueError("handoff changed: "+p)
    return r

if __name__=="__main__":
    op=sys.argv[1]
    plan=json.loads(Path(sys.argv[2]).read_text())
    if op=="check":
        print("Fresh Asset Compiler inventory PASS:",len(check_fresh(ROOT,plan)))
    elif op=="seal":
        seal(ROOT,Path(sys.argv[3]),plan)
        print("Asset Compiler package sealed")
    elif op=="consume":
        print(json.dumps(consume(ROOT,Path(sys.argv[3]),plan,sys.argv[4],Path(sys.argv[5])),sort_keys=True))
    elif op=="handoff":
        print("Reused asset handoff PASS:",len(verify_handoff(ROOT,plan,Path(sys.argv[3]))["outputs"]))
    else:
        raise ValueError("unknown Asset Compiler command")
