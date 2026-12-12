import tempfile
import unittest
from pathlib import Path
from validate_import_boundaries import (
    edge_error, python_modules, python_refs, godot_refs, reachable,
    source_owners, go_imports, ROOT,
)


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.components = {
            "consumer": {"dependencies": {"provider": "1"}},
            "provider": {"dependencies": {}},
        }
        self.units = {
            "consumer.main": {"owner": "consumer", "dependencies": {"provider.adapter": "1"}},
            "provider.adapter": {"owner": "provider", "dependencies": {"provider.catalog": "1"}},
            "provider.catalog": {"owner": "provider", "dependencies": {}},
        }
        self.owners = {"main.py": "consumer.main", "adapter.py": "provider.adapter", "catalog.json": "provider.catalog"}

    def test_direct_and_transitive(self):
        self.assertIsNone(edge_error(self.components, self.units, self.owners, "main.py", "adapter.py", "python"))
        self.assertIsNone(edge_error(self.components, self.units, self.owners, "main.py", "catalog.json", "data"))
        self.assertIn("direct code", edge_error(self.components, self.units, self.owners, "main.py", "catalog.json", "go"))
        self.assertIn("component dependency", edge_error(self.components, self.units, self.owners, "adapter.py", "main.py", "python"))

    def test_python_ast(self):
        modules = python_modules(["tools/a.py", "tools/b.py", "tools/p/__init__.py", "tools/p/x.py"])
        refs, errors = python_refs("tools/a.py",
            "# import fake\nimport os, b as other\nfrom p import x\n__import__('b')\nimport nonexistent\n", modules)
        self.assertIn((2, "tools/b.py", "python"), refs)
        self.assertIn((3, "tools/p/x.py", "python"), refs)
        self.assertIn((4, "tools/b.py", "python"), refs)
        self.assertEqual(errors, [(5, "unresolved Python import nonexistent")])

    def test_python_ambiguous_and_dynamic(self):
        modules = python_modules(["tools/a.py", "other/a.py"])
        _, errors = python_refs("third/source.py", "import a\n__import__(name)\n", modules)
        self.assertEqual(len(errors), 2)
        self.assertIn("ambiguous", errors[0][1])
        self.assertIn("nonliteral", errors[1][1])

    def test_sam_export_dependencies_are_local_to_the_exporter(self):
        exporter = "tools/visual/reference_segmentation/export/export_checkpoint.py"
        imports = "import torch, coremltools\nfrom sam2.build_sam import build_sam2\n"
        self.assertEqual(python_refs(exporter, imports, {}), ([], []))
        _, errors = python_refs("tools/visual/preview.py", imports, {})
        self.assertEqual(len(errors), 3)

    def test_godot_static(self):
        content = '# preload("res://missing.gd")\nconst A=preload("res://city/a.gd")\nvar b="res://assets/generated/model.glb"\nvar c=load("res://missing.gd")\nvar d="res://assets/materials/catalog.json"\n'
        refs, errors, generated = godot_refs("city/main.gd", content, {"city/a.gd": "r", "assets/materials/catalog.json": "m"})
        self.assertEqual(refs, [(2, "city/a.gd", "godot"), (5, "assets/materials/catalog.json", "data")])
        self.assertEqual(generated, [(3, "assets/generated/model.glb")])
        self.assertEqual(len(errors), 1)
        self.assertIn("missing.gd", errors[0][1])

    def test_scene_and_shader(self):
        refs, errors, _ = godot_refs("city/main.tscn", '[ext_resource type="Script" path="res://city/a.gd" id="1"]', {"city/a.gd": "r"})
        self.assertEqual(refs, [(1, "city/a.gd", "godot")])
        self.assertFalse(errors)
        refs, errors, _ = godot_refs("shaders/a.gdshader", '#include "common.gdshaderinc"\n// "res://missing.gd"\n', {"shaders/common.gdshaderinc": "r"})
        self.assertEqual(refs, [(1, "shaders/common.gdshaderinc", "godot")])
        self.assertFalse(errors)

    def test_generated_path_cannot_hide_source_import(self):
        _, errors, generated = godot_refs("city/main.gd", 'const A=preload("res://assets/generated/hidden.gd")', {})
        self.assertEqual(len(errors), 1)
        self.assertFalse(generated)

    def test_go_parser_actual(self):
        refs, std = go_imports(ROOT, ["sdk/cmd/gotham/grac/mesh.go"])
        self.assertIn("context", std)
        self.assertTrue(any(r["import"] == "gotham/sdk/worlddefinition" and r["line"] > 0 for r in refs))
