import tempfile
import unittest
from pathlib import Path
from validate_compatibility import compare, breaking_bump, downstream, schema_shape, check_migration, sha


class CompatibilityTests(unittest.TestCase):
    def row(self, shape, unit="core.grac"):
        return {"unit": unit, "shape": shape}

    def test_api_change_removal_addition(self):
        old = {"go:sdk/grac:func Export": self.row("func(int) error")}
        new = {"go:sdk/grac:func Export": self.row("func(string) error"),
               "go:sdk/grac:func New": self.row("func()")}
        changes = compare(old, new)
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["category"], "changed-contract")
        self.assertEqual(compare(old, {})[0]["category"], "removed-contract")
        self.assertFalse(compare({}, {"go:sdk/grac:func New": self.row("func()")}))
        self.assertTrue(compare({}, {"go:sdk/grac:method Mesh.New": self.row("func()")}))

    def test_schema_wire_and_task(self):
        old = {"type": "object", "description": "old", "properties": {"title": {"type": "string"}}}
        new = dict(old, description="new")
        self.assertEqual(schema_shape(old), schema_shape(new))
        new["properties"] = {"title": {"type": "number"}}
        self.assertNotEqual(schema_shape(old), schema_shape(new))
        self.assertTrue(compare({"task:art:a": self.row({"outputs": ["a"]})},
                                {"task:art:a": self.row({"outputs": ["b"]})}))

    def test_version_policy(self):
        self.assertTrue(breaking_bump("0.1.5", "0.2.0"))
        self.assertTrue(breaking_bump("1.2.3", "2.0.0"))
        self.assertFalse(breaking_bump("0.1.5", "0.1.6"))
        self.assertFalse(breaking_bump("1.2.3", "1.3.0"))

    def test_migration_exact_and_consumer(self):
        a = self.row("old")
        b = self.row("new")
        change = compare({"schema:asset": a}, {"schema:asset": b})[0]
        old_c = {"core": {"version": "0.1.0"}}
        new_c = {"core": {"version": "0.2.0"}}
        old_u = {"core.grac": {"owner": "core", "version": "0.1.0", "dependencies": {}, "files": ["sdk/grac/a_test.go"]},
                 "core.sdk": {"owner": "core", "version": "0.1.0", "dependencies": {"core.grac": "0.1.0"}, "files": []}}
        new_u = {"core.grac": dict(old_u["core.grac"], version="0.2.0"),
                 "core.sdk": dict(old_u["core.sdk"], version="0.1.1", dependencies={"core.grac": "0.2.0"})}
        self.assertEqual(downstream(old_u, "core.grac"), {"core.sdk"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adr = "docs/adr/0034-migration.md"
            (root / adr).parent.mkdir(parents=True)
            (root / adr).write_text("approved migration")
            migration = {"contract": change["contract"], "before": sha(a), "after": sha(b),
                         "adr": adr, "tests": ["sdk/grac/a_test.go"]}
            self.assertIn("missing", check_migration(change, [], old_c, new_c, old_u, new_u, root))
            self.assertIsNone(check_migration(change, [migration], old_c, new_c, old_u, new_u, root))
            new_u["core.sdk"]["version"] = "0.1.0"
            self.assertIn("dependent", check_migration(change, [migration], old_c, new_c, old_u, new_u, root))
