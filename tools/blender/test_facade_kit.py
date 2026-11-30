"""Portable facade-kit tests: two distinct buildings, geometry, recipes, failure modes."""
import math
import unittest

from architecture import Architecture
from facade_kit import (WindowDetail, compose, rectangular_row, glazing_faces,
                        entrance_portal, service_vent)
from old_01_geometry import build_geometry


class FacadeKitTests(unittest.TestCase):
    def assert_mesh_valid(self, groups):
        self.assertTrue(groups)
        for group, (verts, faces) in groups.items():
            self.assertTrue(group and verts and faces)
            for vert in verts:
                self.assertEqual(len(vert), 3)
                self.assertTrue(all(math.isfinite(v) for v in vert))
            for face in faces:
                self.assertGreaterEqual(len(face), 3)
                self.assertEqual(len(face), len(set(face)))
                self.assertTrue(all(0 <= i < len(verts) for i in face))

    def test_composable_on_two_unrelated_envelopes(self):
        def assemble(width, depth, top, facade_group, glazing_group, front):
            groups = {}
            arch = Architecture(width, depth, groups)
            style = WindowDetail(frame_group="Steel", sill_group="Sandstone",
                                 dark_group="DarkGlass")
            recipe = [
                {"type": "cornice_bands", "params": {
                    "bands": [(top-.15, .16, .28)], "material": "Sandstone"}},
                {"type": "window_row", "params": {
                    "side": front, "low": 4.0, "high": 7.7,
                    "wall": facade_group, "detail": style,
                    "openings": [(-2.2, 4.5, 1.5, 2.2, glazing_group),
                                 (2.2, 4.5, 1.5, 2.2, ("WarmGlass", "DarkGlass", .25))]}},
                {"type": "vertical_rib", "params": {
                    "side": front, "u": 0.0, "z": 6.0,
                    "width": .30, "height": 2.2, "material": facade_group}},
                {"type": "stepped_parapet", "params": {
                    "side": front, "top": top, "material": "Sandstone",
                    "public": False}},
            ]
            self.assertIs(compose(arch, recipe), groups)
            self.assert_mesh_valid(groups)
            self.assertIn(facade_group, groups)
            self.assertIn(glazing_group, groups)
            self.assertIn("Steel", groups)
            self.assertIn("Sandstone", groups)
            return groups
        warehouse = assemble(14, 17, 15, "IndustrialBrick", "GreenGlass", 0)
        office = assemble(20, 25, 23, "OfficeStone", "BlueGlass", 3)
        self.assertNotEqual(warehouse, office)
        self.assertEqual(warehouse, assemble(14, 17, 15, "IndustrialBrick", "GreenGlass", 0))

    def test_street_entrance_and_service_vent_independent_of_building(self):
        a,b={},{}
        entrance_portal(Architecture(23,25,a),0)
        service_vent(Architecture(14,16,b),2,1.3,metal="Iron",stone="Concrete",center_z=3.5)
        self.assert_mesh_valid(a)
        self.assert_mesh_valid(b)
        self.assertEqual(set(a), {"Stone","Metal"})
        self.assertEqual(set(b), {"Iron","Concrete"})

    def test_invalid_recipe_rejected_before_mutation(self):
        for bad in ([{"type":"unknown","params":{}}],
                    [{"type":"entrance_portal","params":{"side":0}},
                     {"type":"window_row","params":{"unwanted":1}}],
                    [{"type":"cornice_bands","params":{"material":"Stone"}}]):
            with self.subTest(bad=bad):
                groups={}
                with self.assertRaises(ValueError):
                    compose(Architecture(12,14,groups), bad)
                self.assertEqual(groups,{})
        with self.assertRaises(ValueError):
            compose(Architecture(12,14,{}),[{"type":"__import__","params":{}}])

    def test_window_row_rejects_overlap_and_invalid_panes(self):
        arch=Architecture(14,16,{})
        with self.assertRaises(ValueError):
            rectangular_row(arch,0,4,8,[
                (-1,4.5,2.4,2.0,"DarkGlass"),(0,4.5,2.4,2.0,"DarkGlass")])
        with self.assertRaises(ValueError):
            glazing_faces(arch,0,-1,1,1,3,("Warm","Dark",1.0))
        with self.assertRaises(ValueError):
            glazing_faces(arch,0,-1,1,1,3,("Warm","Dark",float("nan")))

    def test_legacy_old_01_is_deterministic_and_under_budget(self):
        baseline=build_geometry()
        self.assertEqual(baseline,build_geometry())
        self.assertEqual(set(baseline),{"Masonry","Stone","Roof","Metal",
                                       "WarmWindows","CoolWindows","UnlitWindows"})
        triangles=sum(len(face)-2 for _,faces in baseline.values() for face in faces)
        self.assertLessEqual(triangles,50000)
        self.assert_mesh_valid(baseline)


if __name__=="__main__":
    unittest.main()
