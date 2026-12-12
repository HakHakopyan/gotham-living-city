"""Resolve a Definition review tree with unique ownership of each part."""
from pathlib import Path
import re

if __package__:
    from .card import read, verified_path
else:
    from card import read, verified_path


def load_tree(parent, pin, definition_node, labels):
    path = verified_path(Path(parent), pin)
    document = read(path)
    if document["definition_node"] != definition_node:
        raise ValueError("Group tree belongs to another Definition node")
    ids = set()
    leaves = set()

    def convert(node, root=False):
        if "part" in node:
            part = node["part"]
            if root or set(node) != {"part"} or part not in labels or part in leaves:
                raise ValueError(f"Unknown, repeated or invalid review part: {part}")
            leaves.add(part)
            return {"id": part, "label": labels[part], "kind": "part", "children": []}
        key = node["id"]
        label = node["label"]
        if (not isinstance(key, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", key) or
                key in ids or key in labels or not isinstance(label, str) or not label.strip()):
            raise ValueError(f"Unknown, repeated or invalid review group: {key}")
        ids.add(key)
        children = [convert(child) for child in node["children"]]
        if not children:
            raise ValueError(f"Empty review group: {key}")
        return {"id": key, "label": label, "kind": "assembly" if root else "group", "children": children}

    return path, convert(document["tree"], root=True)


def leaf_ids(node):
    if node["kind"] == "part":
        return [node["id"]]
    return [part for child in node["children"] for part in leaf_ids(child)]


def groups(node):
    for child in node["children"]:
        if child["kind"] == "group":
            yield child
            yield from groups(child)


def top_groups(tree):
    return {part: child["id"] for child in tree["children"] for part in leaf_ids(child)}
