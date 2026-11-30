"""Package the independently compiled Core binary; no runtime assets or secrets."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def identity(root):
    lock = json.loads((root / "components.lock.json").read_text())
    core = next(c for c in lock["components"] if c["id"] == "core")
    go = subprocess.check_output(["go", "version"], text=True).strip()
    if not go.startswith("go version go1.23.12 "):
        raise ValueError("unexpected Go version")
    return {"schema": 1, "component": "core", "version": core["version"],
            "source_pins": core["files"], "dependencies": core["dependencies"],
            "lock_sha256": sha((root / "components.lock.json").read_bytes()),
            "toolchain_sha256": sha((root / "toolchain.lock.json").read_bytes()),
            "go": go, "target": "linux/amd64", "cgo": False,
            "flags": ["-trimpath", "-buildvcs=false"]}

def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("not a regular package file")
    return path.read_bytes()

def make_manifest(folder, expected):
    binary = regular(folder / "gotham-sdk")
    if len(binary) < 64 or binary[:4] != b"\x7fELF":
        raise ValueError("invalid binary")
    return {"identity": expected, "key": sha(json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()),
            "files": {"gotham-sdk": {"sha256": sha(binary), "size": len(binary)}}}

def verify(folder, expected):
    if folder.is_symlink() or set(p.name for p in folder.iterdir()) != {"manifest.json", "gotham-sdk"}:
        raise ValueError("unexpected package inventory")
    recorded = json.loads(regular(folder / "manifest.json"))
    if recorded != make_manifest(folder, expected):
        raise ValueError("package identity or bytes mismatch")

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("create", "verify"):
        raise SystemExit("usage: package_core.py create|verify DIRECTORY")
    folder = Path(sys.argv[2])
    expected = identity(ROOT)
    if sys.argv[1] == "create":
        (folder / "manifest.json").write_text(json.dumps(make_manifest(folder, expected), sort_keys=True, indent=2)+"\n")
    verify(folder, expected)
    print("Core package manifest PASS")
