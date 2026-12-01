"""DOC-05: bounded compatibility gate for public declarations, schemas and task IO.

Compare a pinned, verified ancestor and the immediate previous integration
head. Semantic equivalence is not inferred from syntax. Breaking/unknown
contract changes require an exact migration declaration and version updates.
No Blender, Godot or network.
"""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path
from verify_components import ROOT

POLICY = "docs/examples/compatibility-policy.json"
MODES = ("fast", "art", "engine", "review", "lighting", "definition")
HEX = re.compile(r"^[0-9a-f]{40}$")
ADR = re.compile(r"^docs/adr/[0-9]{4}-[a-z0-9-]+\.md$")
PRIVATE_TYPES = ("pipelineTask", "taskRecord", "pipelineJournal")
ANNOTATIONS = {"title", "description", "$comment", "examples"}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def read(root, rel):
    return json.loads((root / rel).read_text(encoding="utf-8"))


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def ancestor(root, ref, head):
    if not HEX.fullmatch(ref) or git(root, "rev-parse", ref).decode().strip() != ref:
        raise ValueError("invalid compatibility baseline " + ref)
    subprocess.run(["git", "merge-base", "--is-ancestor", ref, head], cwd=root, check=True)


def locks(root):
    components = {c["id"]: c for c in read(root, "components.lock.json")["components"]}
    units = {u["id"]: u for u in read(root, "docs/examples/submodules.lock.json")["units"]}
    owners = {p: uid for uid, u in units.items() for p in u["files"]}
    return components, units, owners


def go_api(root, owners):
    files = {p: (root / p).read_text(encoding="utf-8") for p in owners
             if p.endswith(".go") and not p.endswith("_test.go")}
    env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local")
    result = subprocess.check_output(
        ["go", "run", str(ROOT / "tools/integration/scan_go_api.go")],
        cwd=ROOT, env=env, input=canonical({"Files": files, "PrivateTypes": PRIVATE_TYPES}).encode())
    return json.loads(result)


def schema_shape(value, in_properties=False):
    if isinstance(value, dict):
        return {k: schema_shape(v, k in ("properties", "$defs", "patternProperties"))
                for k, v in value.items() if in_properties or k not in ANNOTATIONS}
    if isinstance(value, list):
        return [schema_shape(v) for v in value]
    return value


def plan_target(plans):
    ids = {plans[mode]["asset"] for mode in MODES}
    if len(ids) != 1:
        raise ValueError("inconsistent explicit task plan targets")
    target = next(iter(ids))
    if not isinstance(target, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", target):
        raise ValueError("invalid explicit task plan target")
    return target


def historical_target(root, current):
    ids = [row["id"] for row in read(root, "sdk/registry.json")["assets"]]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("invalid historical registry inventory")
    if current in ids:
        return current
    if len(ids) == 1:
        return ids[0]
    raise ValueError("ambiguous historical task plan target; declare migration")


def snapshots(root, plans):
    components, units, owners = locks(root)
    rows = {}
    for symbol, entry in go_api(root, owners).items():
        rows["go:" + symbol] = {"unit": owners[entry["file"]], "shape": entry["shape"]}
    for path, uid in sorted(owners.items()):
        if path.endswith(".schema.json") or path.endswith("/schema.json"):
            rows["schema:" + path] = {"unit": uid, "shape": schema_shape(read(root, path))}
    target = plan_target(plans)
    for mode in MODES:
        plan = plans[mode]
        if plan["mode"] != mode or plan["asset"] != target:
            raise ValueError("invalid task plan " + mode)
        for t in plan["tasks"]:
            key = "task:" + mode + ":" + t["id"]
            if key in rows:
                raise ValueError("duplicate task " + key)
            rows[key] = {"unit": "core.sdk", "shape": {
                k: sorted(set(t.get(k) or [])) for k in ("inputs", "outputs", "dependencies")}}
    return rows, components, units


def compare(before, after):
    changes = []
    for key in sorted(set(before) | set(after)):
        a, b = before.get(key), after.get(key)
        if a == b:
            continue
        if a is None:
            # New independent Go symbols are additive. New schema/task
            # contracts or new methods on existing types remain reviewable.
            if key.startswith("go:"):
                if ":method " not in key:
                    continue
                pkg, method = key.split(":method ", 1)
                receiver = method.rsplit(".", 1)[0]
                # Methods of a newly introduced named type are additive.
                type_key = pkg + ":type " + receiver
                if type_key in after and type_key not in before:
                    continue
            category = "new-contract"
        elif b is None:
            category = "removed-contract"
        else:
            category = "changed-contract"
        changes.append({"contract": key, "category": category,
                        "unit": (b or a)["unit"], "before": sha(a), "after": sha(b)})
    return changes


def version(v):
    parts = tuple(map(int, v.split(".")))
    if len(parts) != 3 or min(parts) < 0:
        raise ValueError("invalid version " + v)
    return parts


def breaking_bump(old, new):
    a, b = version(old), version(new)
    return b > a and (b[0] > a[0] or (a[0] == b[0] == 0 and b[1] > a[1]))


def downstream(units, source):
    reached = {source}
    while True:
        extra = {uid for uid, u in units.items() if reached.intersection(u["dependencies"])}
        if extra <= reached:
            return reached - {source}
        reached |= extra


def check_migration(change, migrations, old_c, new_c, old_u, new_u, root):
    key = (change["contract"], change["before"], change["after"])
    matches = [m for m in migrations if (m["contract"], m["before"], m["after"]) == key]
    if len(matches) != 1:
        return "missing exact migration declaration"
    m = matches[0]
    if (set(m) != {"contract", "before", "after", "adr", "tests"} or
        not ADR.fullmatch(m["adr"]) or not (root / m["adr"]).is_file() or
        not isinstance(m["tests"], list) or not m["tests"]):
        return "migration requires ADR and regression test references"
    for t in m["tests"]:
        if not isinstance(t, str) or not any(t in u["files"] for u in new_u.values()) or not (
            t.endswith("_test.go") or Path(t).name.startswith("test_")):
            return "migration regression test must be owned and named as a test"
    uid = change["unit"]
    if uid not in old_u or uid not in new_u:
        return "unit addition/removal requires explicit compatibility-policy migration"
    a, b = old_u[uid], new_u[uid]
    if a["owner"] != b["owner"]:
        return "ownership migration is not automatically authorized"
    owner = b["owner"]
    if not breaking_bump(a["version"], b["version"]) or not breaking_bump(
        old_c[owner]["version"], new_c[owner]["version"]):
        return "breaking change requires major bump (minor while 0.x) for unit and component"
    for consumer in sorted(downstream(old_u, uid) | downstream(new_u, uid)):
        if consumer not in old_u or consumer not in new_u:
            return "consumer addition/removal requires explicit migration"
        prev, cur = old_u[consumer], new_u[consumer]
        if version(cur["version"]) <= version(prev["version"]):
            return "dependent unit version not updated: " + consumer
        for dep, pin in cur["dependencies"].items():
            if dep not in new_u or pin != new_u[dep]["version"]:
                return "dependent unit pin stale: " + consumer + " -> " + dep
    return None


def load_plans(folder):
    return {mode: read(folder, "pipeline-" + mode + ".json") for mode in MODES}


def old_snapshot(ref, current_target):
    # Extract the exact committed tree, not a mutable checkout or cached report.
    # Go planning does not execute rendering adapters or need generated assets.
    with tempfile.TemporaryDirectory(prefix="gotham-contract-") as tmp:
        root = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(git(ROOT, "archive", "--format=tar", ref))) as tar:
            tar.extractall(root, filter="data")
        env = dict(os.environ, GOTHAM_ROOT=str(root), GOPROXY="off", GOSUMDB="off",
                   GOTOOLCHAIN="local", GOTHAM_ART_WORKERS="1",
                   GOTHAM_MATERIAL_SOURCE_SEED="")
        binary = root / "gotham-compat"
        subprocess.run(["go", "build", "-trimpath", "-o", str(binary), "./cmd/gotham"],
                       cwd=root / "sdk", env=env, check=True)
        target = historical_target(root, current_target)
        plans = {mode: json.loads(subprocess.check_output(
            [str(binary), "pipeline", "plan", target, mode], cwd=root, env=env))
                 for mode in MODES}
        return snapshots(root, plans)


def validate(policy, previous, plans):
    if set(policy) != {"schema", "baseline", "migrations"} or policy["schema"] != 1 or not isinstance(policy["migrations"], list):
        raise ValueError("invalid compatibility policy")
    head = git(ROOT, "rev-parse", "HEAD").decode().strip()
    refs = list(dict.fromkeys([policy["baseline"], previous]))
    for ref in refs:
        ancestor(ROOT, ref, head)
    current, new_c, new_u = snapshots(ROOT, plans)
    report = {"schema": 1, "scope": "bounded_static_contract_compatibility",
              "head": head, "baselines": refs, "contracts": len(current),
              "changes": [], "errors": [], "semantic_equivalence_proven": False}
    for ref in refs:
        old, old_c, old_u = old_snapshot(ref, plan_target(plans))
        for change in compare(old, current):
            result = check_migration(change, policy["migrations"], old_c, new_c, old_u, new_u, ROOT)
            report["changes"].append(dict(change, baseline=ref, status="BLOCKED" if result else "DECLARED_MIGRATION"))
            if result:
                report["errors"].append({"baseline": ref, "contract": change["contract"], "error": result})
    report["status"] = "FAIL" if report["errors"] else "PASS"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True)
    parser.add_argument("--plans", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = validate(read(ROOT, POLICY), args.previous, load_plans(args.plans))
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        report = {"schema": 1, "status": "FAIL", "errors": [str(exc)]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    args.output.write_text(result, encoding="utf-8")
    print(result, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
