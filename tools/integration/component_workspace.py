"""Central integration source-isolation probe, not an OS sandbox or artifact cache."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from verify_components import ROOT, read_file, require, resolve

CHECKS = {
    "architecture": ["-m", "unittest", "discover", "-s", "tools/blender", "-p", "test_architecture.py"],
    "materials": ["-m", "unittest", "discover", "-s", "tools/materials", "-p", "test_*.py"],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def closure(report, component):
    index = {item["id"]: item for item in report["components"]}
    selected = set()

    def visit(mid):
        require(mid in index, f"Unknown component: {mid}")
        if mid in selected:
            return
        selected.add(mid)
        for dep in index[mid]["dependencies"]:
            visit(dep)

    visit(component)
    # resolve() already validates versions/cycles and returns topological order.
    return [item for item in report["components"] if item["id"] in selected]


def verify_snapshot(workspace, expected):
    actual = set()
    require(workspace.is_dir() and not workspace.is_symlink(), "Invalid workspace")
    for path in workspace.rglob("*"):
        require(not path.is_symlink(), f"Symlink in workspace: {path.name}")
        if path.is_dir():
            continue
        require(path.is_file(), f"Nonregular workspace path: {path.name}")
        rel = path.relative_to(workspace).as_posix()
        require(rel in expected, f"Unexpected workspace file: {rel}")
        require(digest(read_file(workspace, rel)) == expected[rel], f"Changed workspace input: {rel}")
        actual.add(rel)
    require(actual == set(expected), f"Missing workspace files: {sorted(set(expected) - actual)}")


def stage_snapshot(root, workspace, report, component):
    """Use a report returned by the existing verifier, recheck copied bytes."""
    require(workspace.is_dir() and not workspace.is_symlink() and not any(workspace.iterdir()),
            "Workspace must be a fresh empty directory")
    selected = closure(report, component)
    expected = {}
    for item in selected:
        for rel, checksum in item["sha256"].items():
            require(rel not in expected, f"Duplicate workspace input: {rel}")
            data = read_file(root, rel)
            require(digest(data) == checksum, f"Changed source after resolution: {rel}")
            path = workspace / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
            expected[rel] = checksum
    verify_snapshot(workspace, expected)
    return {"components": [c["id"] for c in selected], "sha256": expected}


def probe(root, report, component):
    require(component in CHECKS, f"No approved isolation test for {component}")
    with tempfile.TemporaryDirectory(prefix=f"gotham-{component}-") as temp:
        sandbox = Path(temp)
        workspace = sandbox / "source"
        workspace.mkdir()
        snapshot = stage_snapshot(root, workspace, report, component)
        home = sandbox / "home"
        home.mkdir()
        env = {key: value for key, value in os.environ.items()
               if key in {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "SYSTEMROOT"}}
        env.update(HOME=str(home), TMPDIR=str(sandbox), TEMP=str(sandbox), TMP=str(sandbox))
        # -I ignores PYTHONPATH/user-site; -B prevents undeclared pycache writes.
        # These trusted unit tests are not a security sandbox: filesystem/network
        # outside this workspace is not technically blocked.
        subprocess.run([sys.executable, "-I", "-B", *CHECKS[component]], cwd=workspace,
                       env=env, check=True, timeout=120)
        verify_snapshot(workspace, snapshot["sha256"])
        return {"component": component, "status": "SOURCE_TEST_PASS", **snapshot}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", choices=[*CHECKS, "all"], default="all")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = read_file(ROOT, "components.lock.json")
    report = resolve(ROOT, json.loads(raw))
    ids = list(CHECKS) if args.component == "all" else [args.component]
    result = {"schema": 1, "scope": "source_tests_only", "lock_sha256": digest(raw),
              "checks": [probe(ROOT, report, mid) for mid in ids]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive publication: a previous report is not current evidence.
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print("Isolated source checks passed: " + ", ".join(ids))


if __name__ == "__main__":
    main()
