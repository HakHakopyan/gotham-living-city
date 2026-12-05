import hashlib
import tempfile
import unittest
from pathlib import Path

from reference_hierarchy import check_reference_hierarchy, parse_inventory


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


class ReferenceHierarchyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.scope = "world-definition/example/"
        self.tracked = set()
        self.tree = "```text\ncategory/\n  group/\n    object\n  other\n```\n"
        self.header = "| Node document | Git blob |\n|---|---|\n"
        self.parent = self.add_rule("category")
        self.child = self.add_rule("category/group")
        self.body = self.tree + "\n" + self.header + self.parent + self.child

    def add_rule(self, node):
        rel = node + "/RULES.md"
        path = self.scope + rel
        dest = self.root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = ("rule for " + node).encode()
        dest.write_bytes(data)
        self.tracked.add(path)
        return f"| [{rel}]({rel}) | `{blob(data)}` |\n"

    def verify(self, root, tracked, path, digest, scope):
        if path not in tracked or not path.startswith(scope) or blob((root / path).read_bytes()) != digest:
            raise ValueError("rule identity mismatch: " + path)

    def check(self, body=None):
        return check_reference_hierarchy(self.root, self.tracked, self.scope, self.body if body is None else body, self.verify)

    def test_partial_inventory_is_not_full_coverage(self):
        self.assertEqual(self.check(), {"nodes": 4, "local_rules": 2, "uncovered_nodes": 2})

    def test_full_inventory(self):
        self.body += self.add_rule("category/group/object") + self.add_rule("category/other")
        self.assertEqual(self.check(), {"nodes": 4, "local_rules": 4, "uncovered_nodes": 0})

    def test_stale_rule_content(self):
        (self.root / (self.scope + "category/group/RULES.md")).write_text("silent modification")
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            self.check()

    def test_missing_tracked_rule(self):
        self.tracked.remove(self.scope + "category/group/RULES.md")
        with self.assertRaisesRegex(ValueError, "inventory mismatch"):
            self.check()

    def test_unregistered_rule(self):
        self.add_rule("category/other")
        with self.assertRaisesRegex(ValueError, "unregistered"):
            self.check()

    def test_missing_ancestor(self):
        with self.assertRaisesRegex(ValueError, "ancestor"):
            parse_inventory(self.tree + self.header + self.child)

    def test_unknown_node(self):
        with self.assertRaisesRegex(ValueError, "outside taxonomy"):
            parse_inventory(self.body + self.add_rule("category/missing"))

    def test_duplicate_pin_across_tables(self):
        with self.assertRaisesRegex(ValueError, "duplicate local-rule pin"):
            self.check(self.body + "\n" + self.header + self.child)

    def test_invalid_pin_rows(self):
        for row in (self.child.replace("](category/group/", "](category/other/"), self.child.replace("` |", "x` |"), self.child.replace("(category/", "(../category/")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_inventory(self.tree + self.header + self.parent + row)

    def test_invalid_trees(self):
        for text in ("category/\n    object", "category/\n  group\n    object", "category/\n  group/", "category/\n  object\n  object", "category/\n   object"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_inventory("```text\n" + text + "\n```\n")

    def test_other_world_and_illustrative_examples_are_not_coverage(self):
        self.tracked.add("world-definition/unrelated/category/RULES.md")
        example = "```text\n<node>/\n  RULES.md\n```\n\n```md\n" + self.header + self.child + "```\n\n"
        self.assertEqual(self.check(example + self.body)["local_rules"], 2)

    def test_multi_tree_and_tables(self):
        another = "```text\nsecond/\n  leaf\n```\n"
        self.assertEqual(self.check(self.body + "\n" + another + "\n" + self.header + self.add_rule("second")), {"nodes": 6, "local_rules": 3, "uncovered_nodes": 3})

    def test_no_taxonomy_or_unclosed_fence(self):
        for text in (self.header + self.parent, "```text\ncategory/\n  object\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_inventory(text)
