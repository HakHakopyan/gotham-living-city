"""Package the independently compiled Core binary; no runtime assets or secrets."""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from verify_components import read_file, resolve

ROOT = Path(__file__).resolve().parents[2]
BUILD_ENV = {"CGO_ENABLED":"0", "GOOS":"linux", "GOARCH":"amd64", "GOAMD64":"v1", "GOENV":"off", "GOWORK":"off", "GOTOOLCHAIN":"local", "GOFLAGS":"", "GOEXPERIMENT":"", "GOPROXY":"off", "GOSUMDB":"off", "GODEBUG":""}

def build_env():
    return {**os.environ, **BUILD_ENV}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def identity(root):
    lock = json.loads(read_file(root, "components.lock.json"))
    report = resolve(root, lock)
    core = next(c for c in report["components"] if c["id"] == "core")
    definition = next(c for c in report["components"] if c["id"] == "world_definition")
    env = build_env()
    go = subprocess.check_output(["go", "version"], text=True, env=env).strip()
    if go != "go version go1.23.12 linux/amd64":
        raise ValueError("unexpected Go version/platform")
    if read_file(root, "sdk/go.mod") != b"module gotham/sdk\n\ngo 1.23.0\n":
        raise ValueError("external dependency or Go module change requires closure review")
    # Verify the local SDK source tree against canonical owners. Tests are
    # included conservatively, but unrelated asset bytes and checkout SHA are not.
    expected = {p:h for c in (core,definition) for p,h in c["sha256"].items()
                if p.startswith("sdk/") and (p.endswith(".go") or p=="sdk/go.mod")}
    actual = {p.relative_to(root).as_posix() for p in (root/"sdk").rglob("*")
              if p.is_file() and (p.suffix==".go" or p.name in ("go.mod","go.sum","go.work"))}
    if set(expected) != actual:
        raise ValueError("incomplete Go source closure")
    goroot = Path(subprocess.check_output(["go","env","GOROOT"], text=True, env=env).strip())
    distribution = {}
    for folder in ("src","pkg/tool","bin"):
        for p in sorted((goroot/folder).rglob("*")):
            if p.is_file():
                distribution[p.relative_to(goroot).as_posix()] = sha(p.read_bytes())
    if not distribution:
        raise ValueError("empty Go toolchain")
    return {"schema":2,"component":"core","version":core["version"],
            "definition_version":definition["version"],"source_sha256":expected,
            "distribution_sha256":sha(json.dumps(distribution,sort_keys=True,separators=(",",":")).encode()),
            "build_env":BUILD_ENV,"go":go,"target":"linux/amd64",
            "flags":["-trimpath","-buildvcs=false"]}

def identity_key(expected):
    return sha(json.dumps(expected,sort_keys=True,separators=(",",":")).encode())

def producer(root):
    return {"checkout":subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip(),
            "repository":os.environ.get("GITHUB_REPOSITORY","local"),
            "ref":os.environ.get("GITHUB_REF","local"),
            "run":os.environ.get("GITHUB_RUN_ID","0"),
            "attempt":os.environ.get("GITHUB_RUN_ATTEMPT","0"),
            "clean_repeat":os.environ.get("CORE_CLEAN_REPEAT")=="1"}

def verify_producer(p, registry=False):
    if not isinstance(p,dict) or set(p)!={"checkout","repository","ref","run","attempt","clean_repeat"}:
        raise ValueError("missing producer provenance")
    if not re.fullmatch(r"[0-9a-f]{40}",p["checkout"]) or not p["run"].isdigit() or not p["attempt"].isdigit() or type(p["clean_repeat"]) is not bool:
        raise ValueError("invalid producer provenance")
    if registry and (p["repository"].lower()!="hakhakopyan/gotham-living-city" or
                     p["ref"]!="refs/heads/feature/component-integration" or
                     not p["clean_repeat"] or int(p["run"])<1 or int(p["attempt"])<1):
        raise ValueError("unapproved registry producer")


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("not a regular package file")
    return path.read_bytes()

def make_manifest(folder, expected):
    binary = regular(folder / "gotham-sdk")
    if len(binary) < 64 or binary[:4] != b"\x7fELF":
        raise ValueError("invalid binary")
    return {"identity": expected, "key": identity_key(expected),
            "files": {"gotham-sdk": {"sha256": sha(binary), "size": len(binary)}}}

def verify(folder, expected, registry=False):
    if folder.is_symlink() or set(p.name for p in folder.iterdir()) != {"manifest.json", "gotham-sdk"}:
        raise ValueError("unexpected package inventory")
    recorded = json.loads(regular(folder / "manifest.json"))
    if expected.get("schema")==2:
        verify_producer(recorded.pop("producer",None),registry)
    if recorded != make_manifest(folder, expected):
        raise ValueError("package identity or bytes mismatch")

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "key":
        print(identity_key(identity(ROOT)))
        raise SystemExit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        subprocess.run(["go","build","-trimpath","-buildvcs=false","-o",str(Path(sys.argv[2]).resolve()),"./cmd/gotham"],cwd=ROOT/"sdk",env=build_env(),check=True)
        raise SystemExit(0)
    if len(sys.argv) != 3 or sys.argv[1] not in ("create", "verify", "verify-registry"):
        raise SystemExit("usage: package_core.py create|verify DIRECTORY")
    folder = Path(sys.argv[2])
    expected = identity(ROOT)
    if sys.argv[1] == "create":
        (folder / "manifest.json").write_text(json.dumps({**make_manifest(folder, expected),"producer":producer(ROOT)}, sort_keys=True, indent=2)+"\n")
    verify(folder, expected,sys.argv[1]=="verify-registry")
    print("Core package manifest PASS")
