"""O1: verify downloaded full evidence and exact compact subset; C11: derive diagnostic views.
No rendering, no physics changes, no generated results used as build inputs.
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path, PurePosixPath

COMPACT = {"snow.mp4", "weather-cycle.mp4", "cinematic-snow.mp4", "source-commit.txt"}

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("invalid evidence root")
    files = {}
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("symlink in evidence")
        if p.is_file():
            files[p.relative_to(root).as_posix()] = sha(p)
        elif not p.is_dir():
            raise ValueError("nonregular evidence")
    return files

def manifest(root):
    result = {}
    for line in (root / "SHA256SUMS.txt").read_text().splitlines():
        m = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if not m:
            raise ValueError("invalid checksum line")
        digest, name = m.groups()
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or p.as_posix() != name or name in result or name == "SHA256SUMS.txt":
            raise ValueError("unsafe or duplicate checksum path")
        result[name] = digest
    return result

def verify(full, compact, commit):
    actual = inventory(full)
    if "SHA256SUMS.txt" not in actual:
        raise ValueError("missing full checksum list")
    actual.pop("SHA256SUMS.txt")
    if actual != manifest(full):
        raise ValueError("full evidence inventory or SHA mismatch")
    review = inventory(compact)
    if set(review) != COMPACT or any(actual.get(n) != d for n,d in review.items()):
        raise ValueError("compact artifact does not match full evidence")
    if (full / "source-commit.txt").read_text().strip() != commit:
        raise ValueError("checkout SHA mismatch")
    return actual

def select(profile):
    if profile == "snapshot":
        return [f"{folder}/frame_{i:04d}.png" for folder in ("cycle", "cinematic") for i in (224,449,674,899)]
    if profile == "motion":
        return sorted(COMPACT - {"source-commit.txt"})
    if profile == "comparison":
        return ["validation.json", "first/metadata.json", "repeat/metadata.json", "cycle/cycle.json", "cinematic/cycle.json"] + [f"{folder}/frame_{i:04d}.png" for folder in ("first","repeat") for i in (0,30,60,89)] + [f"{folder}/frame_{i:04d}.png" for folder in ("cycle","cinematic") for i in (224,449,674,899)]
    if profile == "none":
        return []
    raise ValueError("unknown profile")

def run(full, compact, output, commit, profile):
    files = verify(full, compact, commit)
    selected = select(profile)
    if any(n not in files for n in selected):
        raise ValueError("missing diagnostic input")
    output.mkdir(parents=True, exist_ok=False)
    for n in selected:
        dst = output / n
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(full / n, dst)
        if sha(dst) != files[n]:
            raise ValueError("diagnostic copy mismatch")
    report = {"schema":1,"source_commit":commit,"profile":profile,
              "status":"DIAGNOSTIC_ONLY","full_required":True,
              "full_files_verified":len(files),"compact_files_verified":len(COMPACT),
              "full_manifest_sha256":sha(full / "SHA256SUMS.txt"),
              "selected_sha256":{n:files[n] for n in selected}}
    (output / "verification.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("full",type=Path)
    p.add_argument("compact",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("commit")
    p.add_argument("profile",choices=["none","snapshot","motion","comparison"])
    a = p.parse_args()
    run(a.full,a.compact,a.output,a.commit,a.profile)
