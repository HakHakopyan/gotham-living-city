"""Static architecture dependency check, no Blender/Godot execution.

Checks production-owned Go imports (Go AST), Python imports (ast), and literal
Godot resource links (GDScript/scene/shader/project strings). Compare actual
edges with canonical component + unit locks. Code imports need direct edges;
data references may follow declared transitive unit closure. Generated artifacts
remain file contracts of Pipeline Core, not source imports. This is not a full
language type checker or dynamic filesystem/import analysis.
"""
import argparse
import ast
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from verify_components import ROOT, read_file, resolve
from definition_independence import validate_independence

PY_EXTERNAL = {"bpy", "bmesh", "mathutils", "PIL", "numpy"}
PY_EXPORT_EXTERNAL = {
    "tools/visual/reference_segmentation/export/export_checkpoint.py": {"torch", "coremltools", "sam2"},
}
SOURCE_SUFFIXES = (".gd", ".gdshader", ".gdshaderinc", ".tscn", ".tres", ".py", ".go")
GODOT_FILES = (".gd", ".gdshader", ".gdshaderinc", ".tscn", ".tres", ".godot")
# Generated artifact paths are deliberately excluded from static source edges.
# They are checked separately by the existing producer/consumer contracts.
ARTIFACT_ROOTS = ("assets/generated/", "assets/pbr_downloaded/", "build/")
TOKEN = re.compile(
    r'''(?P<comment>\#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)|'''
    r'''(?P<string>"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')'''
)
GODOT_LINK_CONTEXT = re.compile(r"(?:\b(?:preload|load)\s*\(|\bextends\s+|\bpath\s*=|include\s+)\s*$")


def reachable(units, source, target):
    pending, visited = [source], set()
    while pending:
        node = pending.pop()
        if node == target:
            return True
        if node not in visited:
            visited.add(node)
            pending.extend(units[node]["dependencies"])
    return False


def source_owners(lock, sublock):
    components = {c["id"]: c for c in lock["components"]}
    units = {u["id"]: u for u in sublock["units"]}
    files = {}
    if len(components) != len(lock["components"]) or len(units) != len(sublock["units"]):
        raise ValueError("duplicate component/unit")
    for uid, u in units.items():
        parent = components[u["owner"]]
        for path in u["files"]:
            if path in files or path not in parent["files"]:
                raise ValueError("invalid or duplicate unit file: " + path)
            files[path] = uid
        for dep, version in u["dependencies"].items():
            if dep not in units or units[dep]["version"] != version:
                raise ValueError("invalid unit dependency: " + uid + " -> " + dep)
    if set(files) != set().union(*(set(c["files"]) for c in components.values())):
        raise ValueError("incomplete unit file ownership")
    return components, units, files


def edge_error(components, units, owners, source, target, kind):
    a, b = owners[source], owners[target]
    if a == b:
        return None
    ca, cb = units[a]["owner"], units[b]["owner"]
    if ca != cb and cb not in components[ca]["dependencies"]:
        return f"undeclared component dependency {ca} -> {cb}"
    if kind == "data":
        allowed = reachable(units, a, b)
    else:
        allowed = b in units[a]["dependencies"]
    if not allowed:
        return f"undeclared {'transitive data' if kind == 'data' else 'direct code'} unit dependency {a} -> {b}"
    return None


def python_modules(paths):
    result = {}
    for p in paths:
        if p.endswith(".py"):
            parts = p[:-3].split("/")
            if parts[-1] == "__init__":
                parts.pop()
            for i in range(len(parts)):
                name = ".".join(parts[i:])
                result.setdefault(name, set()).add(p)
    return result


def python_target(source, name, modules):
    candidates = modules.get(name, set())
    if not candidates:
        return None
    same = sorted(p for p in candidates if posixpath.dirname(p) == posixpath.dirname(source))
    if len(same) == 1:
        return same[0]
    if len(candidates) != 1:
        raise ValueError("ambiguous local Python import " + name)
    return next(iter(candidates))


def python_refs(source, content, modules):
    tree = ast.parse(content, filename=source)
    refs, errors = [], []
    external = sys.stdlib_module_names | PY_EXTERNAL | PY_EXPORT_EXTERNAL.get(source, set())
    def add(node, name):
        if not name:
            return
        try:
            target = python_target(source, name, modules)
            if target:
                refs.append((node.lineno, target, "python"))
            elif name.split(".")[0] not in external:
                errors.append((node.lineno, "unresolved Python import " + name))
        except ValueError as exc:
            errors.append((node.lineno, str(exc)))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                add(node, item.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parent = posixpath.dirname(source).split("/")
                if node.level > len(parent):
                    errors.append((node.lineno, "relative Python import escapes repository"))
                    continue
                prefix = ".".join(parent[:len(parent)-node.level+1])
                name = ".".join(x for x in (prefix, node.module or "") if x)
                # 'from . import sibling' or 'from package import submodule'
                for item in node.names:
                    full = name + "." + item.name
                    add(node, full if full in modules or not node.module else name)
            else:
                name = node.module or ""
                add(node, name)
                for item in node.names:
                    full = name + "." + item.name
                    if full in modules:
                        add(node, full)
        elif isinstance(node, ast.Call):
            fn = node.func
            dynamic = (isinstance(fn, ast.Name) and fn.id == "__import__" or
                       isinstance(fn, ast.Attribute) and fn.attr == "import_module")
            if dynamic:
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    add(node, node.args[0].value)
                else:
                    errors.append((node.lineno, "nonliteral dynamic Python import; explicit review required"))
    return refs, errors


def godot_refs(source, content, owners):
    refs, errors, generated = [], [], []
    # GDScript '#', shader '//' and block comments are ignored; shader #include
    # is a directive, not a GDScript comment.
    if source.endswith((".gdshader", ".gdshaderinc")):
        content = re.sub(r"(?m)^([ \t]*)#include([ \t]+)", r"\1 include\2", content)
    for m in TOKEN.finditer(content):
        if not m.group("string"):
            continue
        token = m.group("string")
        if token.startswith(('"""', "'''")):
            continue
        value = token[1:-1]
        before = content[content.rfind("\n", 0, m.start())+1:m.start()]
        if not value.startswith("res://") and not (GODOT_LINK_CONTEXT.search(before) and value.endswith(SOURCE_SUFFIXES)):
            continue
        line = content.count("\n", 0, m.start()) + 1
        raw = value[6:] if value.startswith("res://") else posixpath.join(posixpath.dirname(source), value)
        target = posixpath.normpath(raw)
        if "\\" in raw or target.startswith("../") or target == ".." or target.startswith("/"):
            errors.append((line, "unsafe Godot resource reference " + value))
            continue
        if target in owners:
            refs.append((line, target, "godot" if target.endswith(SOURCE_SUFFIXES) else "data"))
        elif target.endswith(SOURCE_SUFFIXES):
            errors.append((line, "unowned or missing Godot source reference " + target))
        elif any(target == p.rstrip("/") or target.startswith(p) for p in ARTIFACT_ROOTS):
            generated.append((line, target))
        else:
            errors.append((line, "unowned or missing Godot resource reference " + target))
    return refs, errors, generated


def go_imports(root, files):
    env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local")
    refs = json.loads(subprocess.check_output(
        ["go", "run", "tools/integration/scan_go_imports.go"],
        cwd=root, env=env, input=json.dumps(files).encode()
    ))
    standard = set(subprocess.check_output(["go", "list", "std"], cwd=root, env=env, text=True).splitlines())
    return refs, standard


def validate(root, lock, sublock):
    resolve(root, lock)
    components, units, owners = source_owners(lock, sublock)
    modules = python_modules(owners)
    module = re.search(r"(?m)^module\s+(\S+)\s*$", read_file(root, "sdk/go.mod").decode()).group(1)
    go_files = sorted(p for p in owners if p.endswith(".go"))
    go_packages = {}
    for path in go_files:
        if not path.endswith("_test.go"):
            package = module + "/" + posixpath.dirname(path).removeprefix("sdk/")
            go_packages.setdefault(package, set()).add(path)
    errors, edges, generated = [], [], []
    counts = {"go": len(go_files), "python": 0, "godot": 0}
    def error(source, line, msg):
        errors.append({"source": source, "line": line, "error": msg})
    def add(source, line, target, kind):
        if target not in owners:
            error(source, line, "unowned target " + target)
            return
        a, b = owners[source], owners[target]
        if a != b:
            edges.append({"source": source, "line": line, "target": target,
                          "kind": kind, "consumer": a, "supplier": b})
        reason = edge_error(components, units, owners, source, target, kind)
        if reason:
            error(source, line, reason + " (" + target + ")")
    refs, standard = go_imports(root, go_files)
    for r in refs:
        source, line, name = r["source"], r["line"], r["import"]
        if name in go_packages:
            targets = go_packages[name]
            supplier_units = {owners[p] for p in targets}
            if len(supplier_units) != 1:
                error(source, line, "Go package spans multiple units: " + name)
            else:
                add(source, line, sorted(targets)[0], "go")
        elif name not in standard:
            error(source, line, "unowned local or unapproved external Go import " + name)
    for source in sorted(owners):
        if source.endswith(".py"):
            counts["python"] += 1
            content = read_file(root, source).decode()
            found, issues = python_refs(source, content, modules)
            for line, target, kind in found:
                add(source, line, target, kind)
            for line, msg in issues:
                error(source, line, msg)
        elif source.endswith(GODOT_FILES):
            counts["godot"] += 1
            found, issues, outputs = godot_refs(source, read_file(root, source).decode(), owners)
            for line, target, kind in found:
                add(source, line, target, kind)
            for line, msg in issues:
                error(source, line, msg)
            for line, target in outputs:
                generated.append({"source": source, "line": line, "artifact": target})
    return {"schema": 1, "scope": "production_owned_static_imports",
            "status": "FAIL" if errors else "PASS",
            "scanned_files": counts, "cross_unit_edges": edges,
            "generated_artifact_references": generated, "errors": errors,
            "limitations": ["No dynamic GDScript load resolution or implicit class_name/type analysis",
                            "Generated resource paths are handled by pipeline artifact contracts",
                            "No Python filesystem read/write or arbitrary dynamic import analysis",
                            "Central integration and Weather Studio have separate ownership scopes",
                            "No claim of complete static language or runtime dependency analysis"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--previous", help="exact previous candidate commit for independence ratchet")
    args = parser.parse_args()
    try:
        report = validate(ROOT, json.loads(read_file(ROOT, "components.lock.json")),
                          json.loads(read_file(ROOT, "docs/examples/submodules.lock.json")))
        report["definition_independence"] = validate_independence(ROOT, args.previous)
        if report["definition_independence"]["status"] != "PASS":
            report["status"] = "FAIL"
            report["errors"].append("new concrete product dependencies; see definition_independence")
    except (ValueError, KeyError, TypeError, OSError, SyntaxError, AttributeError, subprocess.CalledProcessError) as exc:
        report = {"schema": 1, "status": "FAIL", "errors": [str(exc)]}
    output = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
