"""Negative-only CI route prefilter. Never authorizes Asset Build.

The Go router remains authoritative for candidates. This prefilter can only
select FULL, when a verified diff is outside the router's possible scope.
"""
import json
import re
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile(r"^[0-9a-f]{40}$")
METADATA = {"components.lock.json", "docs/examples/submodules.lock.json",
            "docs/DEVELOPMENT_LOG.md", "docs/CI_OPTIMIZATION.md"}
def possible(paths):
    candidates = [p for p in paths if p not in METADATA]
    return bool(candidates) and all(re.fullmatch(r"sdk/cmd/gotham/grac/[^/]+\.go", p) for p in candidates)
def run(root, base):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)
    if not SHA.fullmatch(base):
        return None
    try:
        head = git("rev-parse", "HEAD").decode().strip()
        subprocess.run(["git", "merge-base", "--is-ancestor", base, head], cwd=root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if git("status", "--porcelain=v1", "-z", "--untracked-files=all"):
            return None
        raw = git("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only", "-z", base, head)
        if raw and not raw.endswith(b"\0"):
            return None
        paths = raw.decode("utf-8").rstrip("\0").split("\0") if raw else []
        if git("rev-parse", "HEAD").decode().strip() != head:
            return None
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        return None
    if possible(paths):
        return None
    return {"schema":1,"profile":"full","tools":["go","blender","godot"],
            "reason":"negative-only prefilter: diff outside possible cache-only scope",
            "base":base,"head":head,"changed_paths":paths,"asset_proof_required":False,
            "release_authorized":False}
if __name__ == "__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: ci_route_prefilter.py BASE_SHA")
    report=run(ROOT,sys.argv[1])
    if report is None:
        raise SystemExit(2)
    print(json.dumps(report,sort_keys=True))
