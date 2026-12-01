"""Verify the declared verification contract of every production build unit.

Ownership, versions and dependency graph are not copied: they come from the
existing lock files and the current Go module plan. This check validates
references to real CI checks, not their execution or semantic test coverage.
"""
import argparse
import fnmatch
import json
import posixpath
import re
from pathlib import Path
from verify_components import ROOT, read_file, resolve

CONTRACT = "docs/examples/unit-verification.json"
MODES = ("fast", "art", "engine", "review", "lighting", "definition")
KINDS = {"go-test", "python-test", "python-validator", "pipeline-validation", "historical-pipeline-contract", "godot-contract"}
STEP = re.compile(r"(?m)^      - name: ([^\n]+)\n")
PY_DISCOVERY = re.compile(r"-m\s+unittest\s+discover\s+-s\s+(\S+)\s+-p\s+['\"]([^'\"]+)['\"]")
SOURCE_TEST = re.compile(r"\bfunc\s+Test[A-Z]\w*\s*\(")
PY_TEST = re.compile(r"(?m)^\s+def\s+test_\w+\s*\(")


def load(root, path):
    return json.loads(read_file(root, path))


def step_body(workflow, name):
    """Match the current workflow step style, fail closed on ambiguity."""
    matches = list(STEP.finditer(workflow))
    found = [i for i, m in enumerate(matches) if m.group(1).strip() == name]
    if len(found) != 1:
        raise ValueError(f"missing/ambiguous workflow step {name}")
    m = matches[found[0]]
    tail = workflow[m.end():]
    end = re.search(r"(?m)^ {0,6}\S", tail)
    return tail[:end.start()] if end else tail


def reaches(units, source, target):
    """A unit may be checked by itself or a declared downstream consumer."""
    stack, visited = [source], set()
    while stack:
        node = stack.pop()
        if node == target:
            return True
        if node in visited:
            continue
        visited.add(node)
        stack.extend(units[node]["dependencies"])
    return False


def task_depends(tasks, task, supplier):
    stack, visited = [task], set()
    while stack:
        node = stack.pop()
        if node == supplier:
            return True
        if node in visited:
            continue
        visited.add(node)
        stack.extend(tasks[node].get("dependencies") or [])
    return False


def check_check(root, uid, check, units, owners, plans, workflow_names, asset=None):
    kind = check["kind"]
    expected = {"kind", "workflow", "step", "files"}
    if kind in ("pipeline-validation", "historical-pipeline-contract"):
        expected |= {"mode", "verify_task"}
    if kind not in KINDS or set(check) != expected:
        raise ValueError("invalid verification kind/fields")
    files = check["files"]
    if not isinstance(files, list) or not files or len(files) != len(set(files)):
        raise ValueError("missing/duplicate verification files")
    workflow = check["workflow"]
    if workflow not in workflow_names or not isinstance(check["step"], str):
        raise ValueError("unknown CI workflow/step")
    workflow_text = read_file(root, ".github/workflows/" + workflow).decode()
    body = step_body(workflow_text, check["step"])
    prefix = workflow_text[:next(m.start() for m in STEP.finditer(workflow_text) if m.group(1).strip() == check["step"])]
    jobs = list(re.finditer(r"(?m)^  [a-z][a-z0-9-]*:\s*$", prefix))
    header = prefix[jobs[-1].end():].split("    steps:", 1)[0] if jobs else ""
    disabled = "    if: ${{ false }}" in header
    if (kind == "historical-pipeline-contract") != disabled:
        raise ValueError("historical checks must be disabled and active checks must not be disabled")
    for path in files:
        owner = owners.get(path)
        if owner is None or not reaches(units, owner, uid):
            raise ValueError(f"unowned/unrelated verification source {path}")
        content = read_file(root, path).decode("utf-8")
        if kind == "go-test":
            if workflow != "sdk-checks.yml" or "go test -count=1 -race ./..." not in body or not path.startswith("sdk/") or not path.endswith("_test.go") or not SOURCE_TEST.search(content):
                raise ValueError(f"Go test not covered by declared CI step: {path}")
        elif kind == "python-test":
            # SDK workflow executes from sdk/. Resolve discovery paths there.
            discovery = PY_DISCOVERY.findall(body)
            if workflow != "sdk-checks.yml" or not path.endswith(".py") or not PY_TEST.search(content) or not any(
                (posixpath.dirname(path) == posixpath.normpath("sdk/" + folder) or
                 posixpath.dirname(path).startswith(posixpath.normpath("sdk/" + folder) + "/"))
                and fnmatch.fnmatchcase(posixpath.basename(path), pattern)
                for folder, pattern in discovery
            ):
                raise ValueError(f"Python test not discovered by declared CI step: {path}")
        elif kind == "python-validator":
            if workflow != "sdk-checks.yml" or not path.endswith(".py") or "../" + path not in body:
                raise ValueError(f"validator not invoked by declared CI step: {path}")
        elif kind == "godot-contract":
            if not path.endswith(".gd") or path not in body or "--script res://" not in body:
                raise ValueError(f"Godot contract not invoked: {path}")
        else:
            mode = check["mode"]
            if mode == "lighting-lab":
                if workflow != "lighting-studio.yml" or "pipeline lighting-lab run job.json" not in body or mode not in plans:
                    raise ValueError("portable lighting job not invoked by declared CI step")
            elif (mode not in MODES or not isinstance(asset, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", asset)
                    or f"pipeline run {asset} {mode}" not in body):
                raise ValueError("pipeline mode not invoked by declared CI step")
            tasks = plans[mode]
            supplier, verifier = units[uid].get("task"), check["verify_task"]
            if not supplier or supplier not in tasks or verifier not in tasks or not task_depends(tasks, verifier, supplier):
                raise ValueError("pipeline verifier not downstream of unit task")
            if not path.endswith((".py", ".gd")):
                raise ValueError(f"invalid pipeline validator source {path}")
            # The task adapter itself must name the validator script. This is
            # a reference check, not a proof that every execution branch runs it.
            adapter = read_file(root, "sdk/cmd/gotham/pipeline_adapters.go").decode()
            rel = path if not path.startswith("tests/") else "res://" + path
            if '"' + rel + '"' not in adapter:
                raise ValueError(f"validator is not referenced by pipeline adapter: {path}")


def verify(root, module_plan, plans, contract, lock, units_lock, ci_contract):
    resolved = resolve(root, lock)  # canonical ownership, pins, version, dependency checks
    units = {u["id"]: u for u in units_lock["units"]}
    actual = module_plan["units"]  # emitted by Go modulePlan, already checks version bumps
    errors = []
    owners = {}
    parent_pins = {c["id"]: c["files"] for c in lock["components"]}
    if len(units) != len(units_lock["units"]) or set(actual) != set(units):
        errors.append("module plan/unit inventory mismatch")
    for uid, u in units.items():
        expected = {"version": u["version"], "dependencies": u["dependencies"],
                    "source_pins": {p: parent_pins[u["owner"]][p] for p in u["files"]}}
        if u.get("task"):
            expected["task"] = u["task"]
        if actual.get(uid) != expected:
            errors.append(f"{uid}: actual Go module plan differs from canonical lock")
        for path in u["files"]:
            if path in owners:
                errors.append(f"{path}: duplicate unit owner")
            owners[path] = uid
    if set(owners) != set().union(*(set(c["files"]) for c in lock["components"])):
        errors.append("incomplete unit ownership")
    if contract.get("schema") != 1 or contract.get("scope") != "production_build_units" or set(contract) != {"schema", "scope", "units"}:
        errors.append("invalid verification contract schema/scope")
    rows = contract["units"]
    for uid in sorted(set(units) - set(rows)):
        errors.append(f"{uid}: no declared verification")
    for uid in sorted(set(rows) - set(units)):
        errors.append(f"{uid}: stale verification for unknown unit")
    task_plans = {}
    targets = {plans[mode].get("asset") for mode in MODES}
    asset = next(iter(targets)) if len(targets) == 1 else None
    if not isinstance(asset, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", asset):
        errors.append("missing/inconsistent explicit task plan target")
    for mode in MODES:
        p = plans[mode]
        tasks = {t["id"]: t for t in p["tasks"]}
        if p.get("mode") != mode or p.get("asset") != asset or len(tasks) != len(p["tasks"]):
            errors.append(f"{mode}: invalid Go task plan")
        task_plans[mode] = tasks
    if "lighting-lab" in plans:
        p = plans["lighting-lab"]
        tasks = {t["id"]: t for t in p["tasks"]}
        if p.get("scope") != "portable_lighting_lab" or p.get("release_authorized") is not False or len(tasks) != len(p["tasks"]):
            errors.append("invalid portable lighting task plan")
        elif any(not set(t.get("dependencies") or []).issubset(tasks) for t in tasks.values()):
            errors.append("portable lighting plan has undeclared dependencies")
        else:
            task_plans["lighting-lab"] = tasks
    workflows = set(ci_contract["full_workflows"])
    check_count = 0
    verified = {}
    for uid in sorted(set(units) & set(rows)):
        checks = rows[uid]
        if not isinstance(checks, list) or not checks:
            errors.append(f"{uid}: empty verification")
            continue
        verified[uid] = []
        seen = set()
        for check in checks:
            try:
                key = json.dumps(check, sort_keys=True)
                if key in seen:
                    raise ValueError("duplicate verification")
                seen.add(key)
                check_check(root, uid, check, units, owners, task_plans, workflows, asset)
                check_count += 1
                verified[uid].append(check["kind"])
            except (KeyError, ValueError, TypeError, OSError, UnicodeError) as exc:
                errors.append(f"{uid}: {exc}")
    return {"schema": 1, "scope": "production_build_unit_contract",
            "status": "FAIL" if errors else "PASS",
            "components": len(resolved["components"]), "units": len(units),
            "checks_validated": check_count, "verification": verified,
            "errors": errors, "test_execution_proven": False,
            "note": "Validates declarations against actual Go plans and CI step/source references; historical-pipeline-contract entries are disabled migration evidence; actual tests and gates remain mandatory."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-plan", type=Path, required=True)
    parser.add_argument("--plans", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    def read(p):
        return json.loads(p.read_text(encoding="utf-8"))
    try:
        report = verify(ROOT, read(args.module_plan),
                        {mode: read(args.plans / ("pipeline-" + mode + ".json")) for mode in (*MODES, "lighting-lab")},
                        load(ROOT, CONTRACT), load(ROOT, "components.lock.json"),
                        load(ROOT, "docs/examples/submodules.lock.json"),
                        load(ROOT, "docs/examples/component-ci-contract.json"))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        report = {"schema": 1, "status": "FAIL", "errors": [str(exc)]}
    output = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
