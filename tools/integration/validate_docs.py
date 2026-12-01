"""Deterministic, offline documentation checks. No external URL requests.

Scope: tracked Markdown file/directory links (inline links/images and reference
definitions), central ADR index, required documents/index and CI profile
contract. Historical prose, external URLs and heading fragments are not
interpreted as current contracts. Code fences and inline code are examples.
"""
import argparse
import json
import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {
    "README.md", "AGENTS.md", "ROADMAP.md", "docs/README.md", "docs/PRODUCT_DIRECTION.md",
    "docs/CURRENT_STATE.md", "docs/ARCHITECTURE.md", "docs/COMMANDS.md",
    "docs/DEVELOPMENT_STAGES.md", "docs/DEVELOPMENT_LOG.md",
    "docs/STAGE_VALIDATION.md", "docs/BUILD_TROUBLESHOOTING.md",
    "docs/CI_OPTIMIZATION.md", "docs/COMPONENT_BOUNDARIES.md",
    "docs/COMPONENT_INTEGRATION.md", "docs/COMPONENT_CI.md",
    "docs/GOTHAM_SDK.md", "docs/PIPELINE_CORE.md",
    "docs/RECURSIVE_ASSET_COMPILER.md", "docs/ART_PIPELINE.md",
    "docs/MATERIAL_LIBRARY.md", "docs/LIGHTING_STUDIO.md",
    "docs/LIGHTING_STUDIO_ICD.md", "docs/adr/README.md",
}
ADR_INDEX = "docs/adr/README.md"
ADR_NAME = re.compile(r"^(\d{4})-[a-z0-9][a-z0-9-]*\.md$")
ADR_ROW = re.compile(
    r"^\|\s*\[ADR-(\d{4})\]\(([^)]+)\)\s*\|[^|]*\|\s*"
    r"(Accepted|Proposed|Rejected|Superseded)\b[^|]*\|\s*$"
)
RESERVED_ADRS = {"0010", "0011", "0012"}
FENCE = re.compile(r"^ {0,3}([~]{3,}|[\x60]{3,})(.*)$")
INLINE_CODE = re.compile(r"([\x60]+).*?\1")
INLINE_LINK = re.compile(
    r"\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s()]+))"
    r"(?:\s+['\"][^'\"]*['\"])?\s*\)"
)
REFERENCE_LINK = re.compile(r"^ {0,3}\[(?!\^)[^\]]+\]:\s*(?:<([^>\n]+)>|([^\s]+))")
PROFILE_START = "<!-- ci-profile-contract:start -->"
PROFILE_END = "<!-- ci-profile-contract:end -->"
CODE_TOKEN = re.compile(r"\x60([a-z][a-z0-9-]*)\x60")


def prose_lines(text):
    """Preserve line numbers while ignoring comments and fenced examples."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"),
                  text, flags=re.S)
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        if line.startswith(("    ", "\t")):
            continue
        yield number, INLINE_CODE.sub("", line)


def links(text):
    for line, value in prose_lines(text):
        for m in INLINE_LINK.finditer(value):
            yield line, m.group(1) or m.group(2)
        m = REFERENCE_LINK.match(value)
        if m:
            yield line, m.group(1) or m.group(2)


def resolve_link(source, href):
    """Return a repo-relative target or None for external/fragment-only links."""
    parsed = urlsplit(href)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    path = unquote(parsed.path, errors="strict")
    if "\\" in path or "\x00" in path:
        raise ValueError("invalid path")
    target = posixpath.normpath(
        path.lstrip("/") if path.startswith("/") else
        posixpath.join(posixpath.dirname(source), path)
    )
    if target == ".." or target.startswith("../"):
        raise ValueError("target escapes repository")
    return target


def check_links(root, documents, tracked):
    errors = []
    count = 0
    directories = {"."}
    for path in tracked:
        parent = posixpath.dirname(path)
        while parent:
            directories.add(parent)
            parent = posixpath.dirname(parent)
    for source, body in sorted(documents.items()):
        for line, href in links(body):
            try:
                target = resolve_link(source, href)
                if target is None:
                    continue
                count += 1
                path = root / target
                if not path.resolve().is_relative_to(root.resolve()):
                    raise ValueError("target escapes repository through symlink")
                if not ((target in tracked and path.is_file()) or
                        (target in directories and path.is_dir())):
                    raise ValueError("missing tracked target " + target)
            except (ValueError, UnicodeError, OSError, RuntimeError) as exc:
                errors.append(f"{source}:{line}: {href}: {exc}")
    return count, errors


def check_adrs(documents):
    errors = []
    central = {}
    groups = {}
    for path in sorted(documents):
        parent, name = posixpath.split(path)
        if not (parent == "docs/adr" or parent.endswith("/docs/adr")) or name == "README.md":
            continue
        m = ADR_NAME.fullmatch(name)
        if not m:
            errors.append(f"{path}: invalid ADR filename")
            continue
        key = (parent, m.group(1))
        if key in groups:
            errors.append(f"{path}: duplicate ADR number; already used by {groups[key]}")
        groups[key] = path
        if parent == "docs/adr":
            central[m.group(1)] = name
            if m.group(1) in RESERVED_ADRS:
                errors.append(f"{path}: reserved historical ADR number")
    indexed = {}
    for line, value in prose_lines(documents.get(ADR_INDEX, "")):
        if not re.match(r"^\|\s*\[ADR-", value):
            continue
        m = ADR_ROW.fullmatch(value)
        if not m:
            errors.append(f"{ADR_INDEX}:{line}: malformed ADR index row or status")
            continue
        number, filename, _ = m.groups()
        if number in indexed:
            errors.append(f"{ADR_INDEX}:{line}: duplicate ADR-{number}")
        indexed[number] = filename
    for number, filename in sorted(central.items()):
        if indexed.get(number) != filename:
            errors.append(f"{ADR_INDEX}: missing or mismatched ADR-{number} ({filename})")
    for number in sorted(set(indexed) - set(central)):
        errors.append(f"{ADR_INDEX}: indexed ADR-{number} does not exist")
    return len(central), len(groups), errors


def check_required(documents):
    errors = [f"missing required document: {p}" for p in sorted(REQUIRED - set(documents))]
    indexed = set()
    for _, href in links(documents.get("docs/README.md", "")):
        try:
            target = resolve_link("docs/README.md", href)
        except (ValueError, UnicodeError):
            continue  # check_links reports the error with its location.
        if target:
            indexed.add(target)
    for path in sorted((REQUIRED - {"docs/README.md"}) - indexed):
        errors.append(f"docs/README.md: required document not indexed: {path}")
    return errors


def check_profiles(agents, profiles, workflow):
    errors = []
    actual = {}
    for entry in profiles:
        name, tools = entry.get("name"), entry.get("tools")
        if not isinstance(name, str) or not isinstance(tools, list) or not tools or not all(isinstance(t, str) for t in tools):
            errors.append("Go CI profile output contains an invalid entry")
            continue
        if name in actual or len(set(tools)) != len(tools):
            errors.append(f"Go CI profile output contains duplicate name/tool: {name}")
        actual[name] = set(tools)
    documented = {}
    if agents.count(PROFILE_START) != 1 or agents.count(PROFILE_END) != 1 or agents.index(PROFILE_START) > agents.index(PROFILE_END):
        errors.append("AGENTS.md: expected one marked CI profile contract table")
    else:
        body = agents.split(PROFILE_START, 1)[1].split(PROFILE_END, 1)[0]
        for line in body.splitlines():
            if not line.startswith("|"):
                continue
            cells = [x.strip() for x in line.strip("|").split("|")]
            if cells[0] == "Profile" or re.fullmatch(r"[-: ]+", cells[0]):
                continue
            if len(cells) != 3:
                errors.append("AGENTS.md: malformed profile contract row")
                continue
            names, tools = CODE_TOKEN.findall(cells[0]), CODE_TOKEN.findall(cells[2])
            if len(names) != 1 or not tools or len(tools) != len(set(tools)):
                errors.append(f"AGENTS.md: invalid profile ID/tool tokens: {cells[0]}")
                continue
            if names[0] in documented:
                errors.append(f"AGENTS.md: duplicate CI profile {names[0]}")
            documented[names[0]] = set(tools)
    for name in sorted(set(actual) | set(documented)):
        if actual.get(name) != documented.get(name):
            errors.append(f"AGENTS.md: profile {name}: documented tools "
                          f"{sorted(documented.get(name, []))}, Go CLI {sorted(actual.get(name, []))}")
    # Deliberately narrow parser for the current YAML inline choices contract.
    # A change in the dispatch representation requires updating this check.
    match = re.search(r"(?m)^      profile:\s*\n((?:        [^\n]*\n)+)", workflow)
    choices = re.search(r"(?m)^        options: \[([^\]]+)\]\s*$", match.group(1)) if match else None
    options = [v.strip().strip("'\"") for v in choices.group(1).split(",")] if choices else []
    if len(options) != len(set(options)) or set(options) != set(actual):
        errors.append("android-preview.yml: workflow_dispatch profile choices differ from Go CLI")
    return len(actual), errors


def check_direction(documents):
    """Narrow structured lock; never infer semantic or visual correctness."""
    errors = []
    state = documents.get("docs/CURRENT_STATE.md", "")
    start, end = "<!-- active-direction:start -->", "<!-- active-direction:end -->"
    if state.count(start) != 1 or state.count(end) != 1 or state.index(start) > state.index(end):
        return ["CURRENT_STATE.md: expected exactly one active-direction block"]
    fields = {}
    for line in state.split(start, 1)[1].split(end, 1)[0].strip().splitlines():
        key, sep, value = line.partition(": ")
        if not sep or key in fields:
            errors.append("CURRENT_STATE.md: malformed or duplicate active-direction field")
        else:
            fields[key] = value
    expected = {"art_direction": "stylized_noir", "camera_contract": "view_independent",
                "legacy_asset": "regression_only"}
    if set(fields) != set(expected) | {"active_task"}:
        errors.append("CURRENT_STATE.md: unexpected direction fields")
    for key, value in expected.items():
        if fields.get(key) != value:
            errors.append("CURRENT_STATE.md: direction lock mismatch: " + key)
    if fields.get("active_task") not in {"AD01", "AD02", "AD03"}:
        errors.append("CURRENT_STATE.md: unknown active task; reconcile Product Direction")
    agents = documents.get("AGENTS.md", "")
    first_section = agents.split("## Build troubleshooting", 1)[0]
    if "docs/PRODUCT_DIRECTION.md" not in first_section or "docs/CURRENT_STATE.md" not in first_section:
        errors.append("AGENTS.md: direction and active task must be first-read links")
    return errors


def validate(root, tracked, profiles):
    documents = {}
    errors = []
    for path in sorted(tracked):
        if not path.lower().endswith(".md"):
            continue
        try:
            target = root / path
            if target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
                raise ValueError("unsafe Markdown path")
            documents[path] = target.read_text(encoding="utf-8")
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            errors.append(f"{path}: unreadable Markdown: {exc}")
    local_count, link_errors = check_links(root, documents, tracked)
    central_count, adr_count, adr_errors = check_adrs(documents)
    workflow = (root / ".github/workflows/android-preview.yml").read_text(encoding="utf-8")
    profile_count, profile_errors = check_profiles(documents.get("AGENTS.md", ""), profiles, workflow)
    errors += link_errors + adr_errors + check_required(documents) + profile_errors + check_direction(documents)
    return {
        "schema": 1, "status": "FAIL" if errors else "PASS",
        "markdown_files": len(documents), "local_links_checked": local_count,
        "central_adrs": central_count, "adr_files_all_namespaces": adr_count,
        "required_documents": len(REQUIRED), "ci_profiles": profile_count,
        "errors": errors,
        "scope": "tracked local links and structured documentation contracts; no external URLs or heading anchors",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", type=Path, required=True,
                        help="JSON emitted by gotham ci profiles")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    profiles = json.loads(args.profiles.read_text(encoding="utf-8"))
    if not isinstance(profiles, list) or not profiles or not all(isinstance(v, dict) for v in profiles):
        parser.error("expected a nonempty Go CI profile list")
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z", "--cached"], cwd=ROOT
    ).decode("utf-8").rstrip("\x00").split("\x00")) - {""}
    report = validate(ROOT, tracked, profiles)
    output = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
