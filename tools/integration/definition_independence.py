"""Detect new literal dependencies on product data.

Existing debt is measured against an exact historical commit, not a mutable
allowlist. This is a lexical/AST-assisted guard, not a data-flow proof.
"""
import ast
import collections
import io
import json
import os
import re
import subprocess
import tarfile
from pathlib import PurePosixPath

BASELINE = "1e20de80e59b97083b3297651105b1ab6acf7727"
SUFFIXES = {".go", ".py", ".gd", ".gdshader", ".gdshaderinc", ".tscn", ".tres",
            ".godot", ".sh", ".rs", ".cs", ".cpp", ".h", ".js", ".ts"}
# These three exact files implement the rule, negative tests and absence probe.
# No product adapters, engine modules, or entire directories are exempt.
CONTROL = {"tools/integration/definition_independence.py",
           "tools/integration/test_definition_independence.py",
           "tools/integration/content_free_build.py"}
DATA_PATH = re.compile(
    r'(?:(?:world-definition|cities|content|products)/[a-zA-Z0-9_./-]+|sdk/registry\.json|'
    r'assets/materials/catalog\.json|assets/generated/[a-zA-Z0-9_./-]+\.(?:glb|gltf|json|png)|'
    r'docs/examples/[a-zA-Z0-9_./-]+\.json)')
STRUCTURAL = {"docs/examples/submodules.lock.json", "docs/examples/unit-verification.json",
              "docs/examples/component-ci-contract.json", "docs/examples/compatibility-policy.json",
              "docs/examples/ci-module-inventory.json"}
LEXICAL = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/|#[^\n]*)|'
    r'(?P<string>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\x60[^\x60]*\x60)')
IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]*$")


def is_source(path):
    return PurePosixPath(path).suffix in SUFFIXES and path not in CONTROL


def is_content(path):
    return (path.startswith(("world-definition/", "cities/", "content/", "products/")) and path.endswith(".json")
            and not path.endswith((".schema.json", "/schema.json"))) or path == "sdk/registry.json"


def product_ids(files):
    """Derive declared identities; do not ban generic kind/slot names."""
    ids = set()
    for path, data in files.items():
        if not is_content(path):
            continue
        doc = json.loads(data)
        if not isinstance(doc, dict):
            continue
        for group in ("models", "entities", "assets", "nodes"):
            for row in doc.get(group, []):
                if not isinstance(row, dict):
                    continue
                value = row.get("id")
                if not isinstance(value, str) or not IDENT.fullmatch(value):
                    continue
                if group == "nodes" and "." not in value:
                    continue
                ids.add(value)
        city = doc.get("city")
        if isinstance(city, str) and "@" in city:
            ids.add(city.split("@", 1)[0])
    return ids


def literals(path, source):
    if path.endswith(".py"):
        tree = ast.parse(source, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                yield node.value, node.lineno
        return
    if path.endswith(".sh"):
        for n, line in enumerate(source.splitlines(), 1):
            if not line.lstrip().startswith("#"):
                yield line, n
        return
    for m in LEXICAL.finditer(source):
        if m.group("string"):
            yield m.group("string")[1:-1], source.count("\n", 0, m.start()) + 1


def findings(files, ids, go_rows=None):
    patterns = [(v, re.compile(r"(?<![A-Za-z0-9_.-])" + re.escape(v)
                              + r"(?![A-Za-z0-9_.-])")) for v in sorted(ids)]
    rows = []
    for path, source in sorted(files.items()):
        if not is_source(path):
            continue
        values = go_rows.get(path, []) if go_rows is not None and path.endswith(".go") else literals(path, source)
        for literal, line in values:
            for m in DATA_PATH.finditer(literal):
                value = m.group()
                if value in STRUCTURAL or value.endswith((".schema.json", "/schema.json")):
                    continue
                if value.endswith("/"):
                    continue
                rows.append((path, "content_path", value, line))
            for value, regex in patterns:
                for _ in regex.finditer(literal):
                    rows.append((path, "content_id", value, line))
    return rows


def ratchet(before, after):
    """Each existing occurrence is debt; new occurrences or new files fail."""
    budget = collections.Counter(row[:3] for row in before)
    debt, violations = [], []
    for path, kind, value, line in after:
        key = (path, kind, value)
        row = dict(path=path, kind=kind, value=value, line=line)
        if budget[key]:
            budget[key] -= 1
            debt.append(row)
        else:
            violations.append(row)
    return debt, violations, sum(budget.values())


def checked_files(root):
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    result = {}
    for path in sorted(set(paths)):
        if not path or not (is_source(path) or is_content(path)):
            continue
        p = root / path
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
            raise ValueError("unsafe independence scan path: " + path)
        result[path] = p.read_text(encoding="utf-8")
    return result


def baseline_files(root, ref):
    if not re.fullmatch(r"[0-9a-f]{40}", ref):
        raise ValueError("invalid independence baseline")
    subprocess.run(["git", "merge-base", "--is-ancestor", ref, "HEAD"],
                   cwd=root, check=True)
    raw = subprocess.check_output(["git", "archive", "--format=tar", ref], cwd=root)
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for member in archive:
            if member.isfile() and (is_source(member.name) or is_content(member.name)):
                result[member.name] = archive.extractfile(member).read().decode("utf-8")
    return result


def scan_go_literals(root, snapshots):
    sources = {f"{index}/{path}": source for index, files in enumerate(snapshots)
               for path, source in files.items() if is_source(path) and path.endswith(".go")}
    env = dict(os.environ, GOWORK="off", GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local")
    result = subprocess.check_output(
        ["go", "run", str(root / "tools/integration/scan_go_imports.go"), "--literals"],
        input=json.dumps(sources).encode(), cwd=root, env=env)
    rows = [collections.defaultdict(list) for _ in snapshots]
    for row in json.loads(result):
        index, path = row["source"].split("/", 1)
        rows[int(index)][path].append((row["value"], row["line"]))
    return rows


def validate_independence(root, previous=None):
    if previous is None:
        previous = subprocess.check_output(["git", "rev-parse", "HEAD^1"], cwd=root).decode().strip()
    old, prior, new = baseline_files(root, BASELINE), baseline_files(root, previous), checked_files(root)
    ids = product_ids(old) | product_ids(prior) | product_ids(new)
    old_go, prior_go, new_go = scan_go_literals(root, [old, prior, new])
    before, after = findings(old, ids, old_go), findings(new, ids, new_go)
    debt, violations, removed = ratchet(before, after)
    _, reintroduced, _ = ratchet(findings(prior, ids, prior_go), after)
    violations = [dict(row, comparison="original") for row in violations] + [dict(row, comparison="previous") for row in reintroduced]
    return {"schema": 1, "status": "FAIL" if violations else "PASS",
            "scope": "literal_definition_independence_no_new_debt",
            "baseline": BASELINE, "previous": previous, "content_identities": len(ids),
            "source_files": sum(is_source(p) for p in new),
            "remaining_debt_count": len(debt), "removed_debt_count": removed,
            "remaining_debt": debt, "new_violations": violations,
            "fully_independent": not debt and not violations,
            "limitations": ["Literal/AST-assisted analysis, not dynamic data-flow proof",
                            "Legacy debt remains until migration",
                            "Product selection belongs in explicit composition manifests and content checks",
                            "Existing import boundary and runtime/content tests remain mandatory"]}
