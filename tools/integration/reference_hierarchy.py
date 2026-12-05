"""Offline inventory validation for the selected world's pinned reference hierarchy.

This verifies taxonomy and tracked local-rule identities only. Missing rules are
reported as uncovered nodes, not treated as an approved or complete art chain.
"""
import re


NODE = r"[a-z][a-z0-9_]*"
TREE_ROW = re.compile(rf"( *)({NODE})(/?)")
RULE_PATH = rf"{NODE}(?:/{NODE})*/RULES\.md"
PIN_ROW = re.compile(rf"\| \[({RULE_PATH})\]\(({RULE_PATH})\) \| `([0-9a-f]{{40}})` \|")
PIN_HEADER = "| Node document | Git blob |"
PIN_DIVIDER = re.compile(r"\| *:?-{3,}:? *\| *:?-{3,}:? *\|")


def parse_inventory(body):
    """Read existing two-space text trees and exact local-rule pin tables."""
    nodes = {}
    parents = set()
    pins = {}
    lines = body.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if line.startswith("```") or line.startswith("~~~"):
            fence = re.match(r"(`{3,}|~{3,})(.*)", line)
            if fence is None:
                continue
            delimiter, language = fence.groups()
            start = i
            while i < len(lines) and lines[i] != delimiter:
                i += 1
            if i == len(lines):
                raise ValueError("unclosed reference hierarchy fence")
            tree = lines[start:i]
            i += 1
            if language != "text" or not tree or not re.fullmatch(NODE + "/", tree[0]):
                continue  # illustrative layout or unrelated code, never a taxonomy
            stack = []
            for row in tree:
                m = TREE_ROW.fullmatch(row)
                if m is None:
                    raise ValueError("malformed taxonomy row: " + row)
                indent, name, branch = m.groups()
                depth = len(indent) // 2
                if len(indent) % 2 or depth > len(stack):
                    raise ValueError("invalid taxonomy depth: " + row)
                stack = stack[:depth]
                if stack:
                    parent = "/".join(stack)
                    if not nodes[parent]:
                        raise ValueError("taxonomy leaf has children: " + parent)
                    parents.add(parent)
                stack.append(name)
                path = "/".join(stack)
                if path in nodes:
                    raise ValueError("duplicate taxonomy node: " + path)
                nodes[path] = bool(branch)
        elif line == PIN_HEADER:
            if i == len(lines) or not PIN_DIVIDER.fullmatch(lines[i]):
                raise ValueError("malformed local-rule pin table header")
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                row = PIN_ROW.fullmatch(lines[i])
                i += 1
                if row is None:
                    raise ValueError("malformed local-rule pin row")
                label, path, digest = row.groups()
                if label != path:
                    raise ValueError("local-rule label/path mismatch: " + path)
                if path in pins:
                    raise ValueError("duplicate local-rule pin: " + path)
                pins[path] = digest
    if not nodes:
        raise ValueError("missing reference taxonomy")
    for node, branch in nodes.items():
        if branch != (node in parents):
            raise ValueError("empty taxonomy branch: " + node)
    for path in pins:
        node = path.rsplit("/", 1)[0]
        if node not in nodes:
            raise ValueError("rule pin outside taxonomy: " + path)
        if "/" in node and node.rsplit("/", 1)[0] + "/RULES.md" not in pins:
            raise ValueError("missing ancestor local-rule pin: " + path)
    return nodes, pins


def check_reference_hierarchy(root, tracked, scope, body, verify_blob):
    nodes, pins = parse_inventory(body)
    expected = {scope + path for path in pins}
    actual = {path for path in tracked if path.startswith(scope) and path.endswith("/RULES.md")}
    if actual != expected:
        missing = sorted(expected - actual)
        unregistered = sorted(actual - expected)
        raise ValueError(f"reference rule inventory mismatch: missing={missing}, unregistered={unregistered}")
    for path, digest in sorted(pins.items()):
        verify_blob(root, tracked, scope + path, digest, scope)
    return {"nodes": len(nodes), "local_rules": len(pins), "uncovered_nodes": len(nodes) - len(pins)}
