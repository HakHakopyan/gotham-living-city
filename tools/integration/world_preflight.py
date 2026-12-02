"""Local composition authoring using the existing Go SDK; no new renderer."""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = "preview.composition@1.0.0"
VIEWS = ("front", "right", "rear", "left", "top", "axonometric", "sheet")
EVIDENCE = {f"{mode}_{view}.png" for mode in ("slots", "clay") for view in VIEWS} | {"mesh.json", "inspector.html"}
HEX = re.compile(r"[0-9a-f]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
            f.write("\n")
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def inside(root, name):
    p = Path(name)
    require(not p.is_absolute() and ".." not in p.parts, f"unsafe input: {name}")
    full = root / p
    require(full.is_file() and full.resolve().is_relative_to(root.resolve()), f"missing or unsafe input: {name}")
    return full


def sources(root):
    sdk = root / "sdk"
    files = sorted(p.relative_to(root).as_posix() for p in sdk.rglob("*.go") if not p.name.endswith("_test.go"))
    return files + ["sdk/go.mod"] + (["sdk/go.sum"] if (sdk / "go.sum").is_file() else [])


def inputs(root, names):
    paths = sorted(set(names) | set(sources(root)) | {"tools/integration/world_preflight.py"})
    return {p: sha(inside(root, p)) for p in paths}


def compose(kit, layout):
    require(kit["schema"] == 2 and kit["units"] == "cm", "expected asset catalog in cm")
    require(layout["schema"] == 1 and layout["units"] == "m", "expected Godot layout in meters")
    nodes = kit["nodes"] + layout["nodes"]
    refs = {f'{n["id"]}@{n["version"]}' for n in nodes}
    require(len(refs) == len(nodes) and REF not in refs, "duplicate or reserved asset ref")
    roots = set(layout["roots"])
    require(roots and roots <= refs, "unknown layout root")
    parts, seen = [], set()
    for e in layout["entities"]:
        key, ref, pos = e["id"], e["asset"], e["position"]
        q = e.get("quarter_turns", 0)
        require(isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{0,127}", key) and key not in seen, "invalid entity id")
        require(ref in roots and type(q) is int and 0 <= q <= 3, f"invalid asset or turn: {key}")
        require(len(pos) == 3 and all(type(x) in (int, float) and math.isfinite(x) for x in pos), f"invalid position: {key}")
        seen.add(key)
        x, y, z = pos
        # Same rigid transform as compiled GLB -> Godot (X, Z-up, -Y).
        parts.append({"role": key, "ref": ref, "transform": {"translation_cm": [x*100, -z*100, y*100], "quarter_turns": q}})
    require(parts, "empty scene")
    return {"schema": 2, "units": "cm", "nodes": nodes + [{"id": REF.split("@")[0], "version": "1.0.0", "kind": "composition", "compiler": "assembly/v1", "output": "mesh", "parameters": {}, "parts": parts}], "roots": [REF]}


def run(cmd, root, env):
    subprocess.run([str(x) for x in cmd], cwd=root, env=env, check=True)


def sdk_binary(root, workspace, env):
    workspace.mkdir(parents=True, exist_ok=True)
    binary = workspace / "gotham"
    stamp = workspace / "sdk-build.json"
    version = subprocess.check_output(["go", "version"], cwd=root, env=env, text=True).strip()
    key = {"go": version, "sources": {p: sha(inside(root, p)) for p in sources(root)}}
    if binary.is_file() and stamp.is_file() and read(stamp) == {**key, "binary_sha256": sha(binary)}:
        return binary
    temp = workspace / "gotham.new"
    run(["go", "build", "-C", root / "sdk", "-trimpath", "-o", temp, "./cmd/gotham"], root, env)
    temp.replace(binary)
    write(stamp, {**key, "binary_sha256": sha(binary)})
    return binary


def preview(root, names, workspace, out):
    root, workspace, out = root.resolve(), workspace.resolve(), out.resolve()
    require(not out.exists(), "preview output must be new")
    before = inputs(root, names)
    kit, layout, style, reference = names[:4]
    catalog = compose(read(inside(root, kit)), read(inside(root, layout)))
    env = dict(os.environ, GOTHAM_ROOT=str(root), GOWORK="off", GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local")
    binary = sdk_binary(root, workspace, env)
    cache = workspace / "cas"
    cache.mkdir(exist_ok=True)
    scratch = root / "build"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="world-preflight-", dir=scratch) as tmp:
        source = Path(tmp) / "composition.assets.json"
        write(source, catalog)
        rel = source.relative_to(root).as_posix()
        out.parent.mkdir(parents=True, exist_ok=True)
        run([binary, "author", rel, cache, out, REF], root, env)
        run([binary, "grac", "inspect", rel, cache, out / "inspector.html", REF, "--style", style], root, env)
    require(before == inputs(root, names), "source changed during preview; rerun")
    hashes = {name: sha(out / name) for name in sorted(EVIDENCE)}
    manifest = {"schema": 1, "scope": "placed_definition_geometry_only", "input_hashes": before, "evidence": hashes,
                "mesh_sha256": hashes["mesh.json"], "entities": len(catalog["nodes"][-1]["parts"]),
                "release_authorized": False}
    write(out / "preflight.json", manifest)
    return manifest


def verify_manifest(root, names, manifest, evidence_dir=None):
    require(manifest.get("schema") == 1 and manifest.get("scope") == "placed_definition_geometry_only" and manifest.get("release_authorized") is False, "invalid preview manifest")
    require(manifest.get("input_hashes") == inputs(root, names), "stale preview: inputs changed")
    hashes = manifest.get("evidence", {})
    require(set(hashes) == EVIDENCE and all(isinstance(v, str) and HEX.fullmatch(v) for v in hashes.values()), "missing or invalid preview evidence")
    require(manifest.get("mesh_sha256") == hashes["mesh.json"], "invalid mesh digest")
    require(type(manifest.get("entities")) is int and manifest["entities"] > 0, "invalid entity count")
    if evidence_dir is not None:
        require(all(sha(evidence_dir / n) == h for n, h in hashes.items()), "preview evidence changed")


def review(root, names, evidence_dir, receipt, decision, notes):
    manifest = read(evidence_dir / "preflight.json")
    verify_manifest(root, names, manifest, evidence_dir)
    require(decision in ("ready", "rework") and len(notes.strip()) >= 40, "record concrete visual findings (40+ characters)")
    write(receipt, {"preview": manifest, "review": {"decision": decision, "observations": notes.strip()}, "release_authorized": False})


def verify(root, names, receipt, evidence_dir=None):
    record = read(receipt)
    require(record.get("release_authorized") is False, "not a release approval")
    verify_manifest(root, names, record["preview"], evidence_dir)
    verdict = record["review"]
    require(verdict.get("decision") == "ready" and len(verdict.get("observations", "").strip()) >= 40, "visual review not ready")
    return record


def gate(root, names, receipt, baseline):
    if receipt.is_file():
        verify(root, names, receipt)
        return "READY"
    actual = {}
    for name in sorted(set(names) | set(sources(root)) | {"tools/integration/world_preflight.py"}):
        data = inside(root, name).read_bytes()
        actual[name] = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    require(actual == baseline, "preview review missing for changed composition; run local preview and review")
    return "BOOTSTRAP_UNREVIEWED"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--policy")
    for name in ("kit", "layout", "style", "reference"):
        p.add_argument("--" + name)
    commands = p.add_subparsers(dest="command", required=True)
    build = commands.add_parser("preview")
    build.add_argument("--workspace", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("review")
    check.add_argument("--out", type=Path, required=True)
    check.add_argument("--receipt", type=Path, required=True)
    check.add_argument("--decision", choices=("ready", "rework"), required=True)
    check.add_argument("--notes", required=True)
    guard = commands.add_parser("verify")
    guard.add_argument("--receipt", type=Path, required=True)
    guard.add_argument("--out", type=Path)
    commands.add_parser("gate")
    args = p.parse_args()
    root = args.root.resolve()
    names = (args.kit, args.layout, args.style, args.reference)
    policy = None
    if args.policy:
        require(not any(names), "select policy or explicit inputs, not both")
        policy = read(inside(root, args.policy))
        require(policy.get("schema") == 1, "invalid policy")
        names = tuple(policy[k] for k in ("kit", "layout", "style", "reference"))
        extras = policy.get("additional_inputs", [])
        require(isinstance(extras, list) and all(isinstance(x, str) and x for x in extras), "invalid additional inputs")
        names += tuple(extras)
    require(all(names), "four explicit inputs or a policy are required")
    if args.command == "gate":
        require(policy is not None, "gate requires policy")
        rel = Path(policy["receipt"])
        require(not rel.is_absolute() and ".." not in rel.parts, "unsafe receipt path")
        status = gate(root, names, root / rel, policy["bootstrap_git_blobs"])
        print(status + ": no release approval")
        return
    if args.command == "preview":
        print(json.dumps(preview(root, names, args.workspace, args.out), ensure_ascii=False))
    elif args.command == "review":
        review(root, names, args.out, args.receipt, args.decision, args.notes)
        print("Visual observations recorded; not release approval")
    else:
        verify(root, names, args.receipt, args.out)
        print("Current preview evidence and explicit visual review verified; not release approval")


if __name__ == "__main__":
    main()
