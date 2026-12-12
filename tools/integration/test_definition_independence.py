import unittest
from pathlib import Path

from definition_independence import findings, product_ids, ratchet, scan_go_literals


class DefinitionIndependenceTests(unittest.TestCase):
    def test_arbitrary_product_identity_not_a_banned_name_list(self):
        files = {"world-definition/new-city.json":
                 '{"city":"city.new@1.0.0","nodes":[{"id":"new.city.module"}],"entities":[{"id":"unique_entity"}]}'}
        ids = product_ids(files)
        self.assertIn("new.city.module", ids)
        self.assertIn("unique_entity", ids)
        self.assertIn("city.new", ids)
        sources = {
            "sdk/new.go": 'package main\nvar x = "new.city.module@1.0.0"\n// "unique_entity"\n',
            "engine/new.gd": 'var x = "res://world-definition/new-city.json"\n',
            "tools/new.py": 'x = "unique_entity"\n',
            "engine/safe.gd": 'var x = "res://world-definition/asset-v2.schema.json"\n',
        }
        rows = findings(sources, ids)
        self.assertEqual(len(rows), 3)
        self.assertEqual({r[0] for r in rows}, {"sdk/new.go", "engine/new.gd", "tools/new.py"})

    def test_debt_cannot_grow_or_move_to_new_file(self):
        old = findings({"sdk/a.go": 'var p = "world-definition/a.json"'}, set())
        new = findings({"sdk/a.go": 'var p = "world-definition/a.json"\nvar q = "world-definition/a.json"',
                        "sdk/b.go": 'var p = "world-definition/a.json"'}, set())
        debt, errors, removed = ratchet(old, new)
        self.assertEqual((len(debt), len(errors), removed), (1, 2, 0))
        self.assertEqual(ratchet(old, []), ([], [], 1))

    def test_contract_paths_and_synthetic_fixtures_allowed(self):
        sources = {"sdk/test.go": 'var p="sdk/cmd/gotham/testdata/fixture.assets.json"\n'
                                  'var c="world-definition/cities/city.schema.json"\n'
                                  'var d="docs/examples/submodules.lock.json"\n'}
        self.assertEqual(findings(sources, {"city.real"}), [])

    def test_shell_unquoted_and_raw_go_literals(self):
        sources = {"tools/run.sh": "read world-definition/something.json\n",
                   "sdk/a.go": 'var s = \x60{"ref":"city.real@1.0.0"}\x60'}
        self.assertEqual(len(findings(sources, {"city.real"})), 2)

    def test_go_ast_resolves_direct_literal_concatenation(self):
        root = Path(__file__).resolve().parents[2]
        sources = {"sdk/example.go": 'package example\nconst selected = "world-" + "definition/sample.json"\n'}
        rows = scan_go_literals(root, [sources])[0]
        self.assertEqual(len(findings(sources, set(), rows)), 1)
        self.assertEqual(findings(sources, set(), rows)[0][2], "world-definition/sample.json")

    def test_future_city_data_root(self):
        files = {"cities/another/city.json": '{"city":"city.another@1.0.0","entities":[{"id":"another.landmark"}]}',
                 "engine/service.go": 'var ref = "another.landmark"'}
        self.assertEqual(len(findings(files, product_ids(files))), 1)
