"""Facade socket/profile contract tests. No Blender or Godot imports."""
from copy import deepcopy
import json
import math
import unittest

from architecture import Architecture
from facade_assembly import assemble, load_profiles, validate_profiles
from old_01_geometry import build_geometry


class FacadeAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_profiles()

    def make(self, width=23, depth=25):
        groups = {}
        return Architecture(width, depth, groups), groups

    def test_six_modules_have_uniform_socket_contract(self):
        samples = [
            ("window_row_deep_01", {"side": 0, "low": 5.0, "high": 8.0,
                                      "openings": [(-1,5.5,1.3,1.9,"WarmWindows")]}),
            ("cornice_stone_01", {"bands": [(7.8,.2,.3)]}),
            ("rib_masonry_01", {"side": 0, "u": 3.2, "z": 6.0}),
            ("parapet_flat_01", {"side": 2, "top": 16.0}),
            ("portal_urban_01", {"side": 0}),
            ("louver_service_01", {"side": 1, "u": 2.0}),
        ]
        for profile, params in samples:
            with self.subTest(profile=profile):
                arch, groups = self.make()
                meta = assemble(arch, [{"id":"part_01", "profile":profile,
                                         "params":params}], self.catalog)
                self.assertEqual(meta["schema"], 1)
                self.assertEqual(meta["units"], "m")
                self.assertTrue(groups)
                descriptor = meta["elements"][0]
                self.assertIn("mount", descriptor["sockets"])
                for key, sock in descriptor["sockets"].items():
                    self.assertEqual(key, sock["name"])
                    self.assertIn(sock["kind"], ("facade","opening","fixture"))
                    self.assertEqual(len(sock["position_m"]), 3)
                    self.assertTrue(all(math.isfinite(x) for x in sock["position_m"]))
                    self.assertEqual(len(sock["normal"]), 3)
                    self.assertEqual(sum(abs(v) for v in sock["normal"]), 1)
                json.dumps(meta)  # Blender/GLB manifest handoff

    def test_socket_attachment_moves_real_geometry(self):
        def generate():
            arch, groups = self.make()
            elements = [
                {"id":"entry", "profile":"portal_urban_01",
                 "params":{"side":0, "center":-2.0}},
                {"id":"louver", "profile":"louver_service_01",
                 "params":{"side":0, "u":0.0},
                 "attach":{"to":"entry", "socket":"lintel_top",
                           "offset_u":2.0, "offset_z":0.30}}
            ]
            return groups, assemble(arch, elements, self.catalog)
        g1, meta1 = generate()
        g2, meta2 = generate()
        self.assertEqual(g1, g2)
        self.assertEqual(meta1, meta2)
        parent = meta1["elements"][0]["sockets"]["lintel_top"]
        child = meta1["elements"][1]["sockets"]["mount"]
        self.assertEqual(parent["side"], child["side"])
        self.assertAlmostEqual(child["u"], parent["u"]+2.0)
        self.assertAlmostEqual(child["z"], parent["z"]+0.30)
        self.assertAlmostEqual(meta1["elements"][1]["params"]["center_z"], child["z"])
        self.assertEqual(len(g1["Metal"][1]), 12)  # two boxes, six quad faces each

    def test_window_row_mount_tracks_attachment(self):
        arch, groups = self.make()
        meta = assemble(arch, [
            {"id":"entry", "profile":"portal_urban_01", "params":{
                "side":0, "center":-2.0}},
            {"id":"windows", "profile":"window_row_deep_01", "params":{
                "side":0, "low":5.0, "high":8.0,
                "openings":[(-1.0,5.5,1.3,1.9,"WarmWindows"),
                            (1.0,5.5,1.3,1.9,"WarmWindows")]},
             "attach":{"to":"entry","socket":"lintel_top","offset_z":2.0}}
        ], self.catalog)
        target = meta["elements"][0]["sockets"]["lintel_top"]
        row = meta["elements"][1]
        mount = row["sockets"]["mount"]
        centers = [p[0] for p in row["params"]["openings"]]
        self.assertAlmostEqual(mount["u"],target["u"])
        self.assertAlmostEqual(mount["z"],target["z"]+2.0)
        self.assertAlmostEqual(sum(centers)/len(centers), mount["u"])
        self.assertIn("WarmWindows", groups)

    def test_different_building_envelopes_use_same_profile(self):
        def one(width, depth, side):
            arch, groups = self.make(width, depth)
            m = assemble(arch, [
                {"id":"bay", "profile":"window_row_deep_01", "params":{
                    "side":side, "low":4.0, "high":8.0,
                    "wall":"Brick",
                    "openings":[(-2.2,4.7,1.4,2.1,"Glass"),
                                (2.2,4.7,1.4,2.1,"Glass")]}},
                {"id":"cap", "profile":"cornice_stone_01", "params":{
                    "bands":[(9.0,0.2,.35)], "material":"Limestone"}}
            ], self.catalog)
            return groups, m
        g1,m1 = one(14,17,0)
        g2,m2 = one(23,25,3)
        self.assertIn("Brick", g1)
        self.assertIn("Glass", g2)
        self.assertNotEqual(g1,g2)
        self.assertIn("opening_0",m1["elements"][0]["sockets"])
        self.assertIn("face_3",m2["elements"][1]["sockets"])

    def test_invalid_attachment_is_atomic(self):
        invalids = [
            {"to":["not_hashable"],"socket":"mount"},
            {"to":"missing","socket":"mount"},
            {"to":"entry","socket":"no_such_socket"},
            {"to":"entry","socket":"canopy_under"},  # fixture vs facade
            {"to":"entry","socket":"lintel_top","offset_z":float("nan")},
        ]
        for attach in invalids:
            with self.subTest(attach=attach):
                arch, groups = self.make()
                specs = [
                    {"id":"entry","profile":"portal_urban_01","params":{"side":0}},
                    {"id":"vent","profile":"louver_service_01",
                     "params":{"side":0,"u":0.0},"attach":attach}
                ]
                with self.assertRaises(ValueError):
                    assemble(arch,specs,self.catalog)
                self.assertEqual(groups,{})
        arch, groups = self.make()
        with self.assertRaisesRegex(ValueError,"socket/side"):
            assemble(arch,[
                {"id":"entry","profile":"portal_urban_01","params":{"side":0}},
                {"id":"vent","profile":"louver_service_01",
                 "params":{"side":1,"u":0.0},
                 "attach":{"to":"entry","socket":"lintel_top"}}
            ],self.catalog)
        self.assertEqual(groups,{})

    def test_bad_profiles_rejected(self):
        invalids = [
            ("window_row_deep_01","version",False),
            ("window_row_deep_01","type","__import__"),
            ("window_row_deep_01","params",{"unknown":1}),
        ]
        for key, field, value in invalids:
            with self.subTest(field=field):
                profiles=deepcopy(self.catalog)
                profiles["profiles"][key][field]=value
                with self.assertRaises(ValueError):
                    validate_profiles(profiles)
        self.assertEqual(validate_profiles(self.catalog),6)

    def test_old_01_has_editor_sockets_without_new_geometry(self):
        metadata={}
        groups=build_geometry(component_metadata=metadata)
        self.assertEqual(groups,build_geometry())
        self.assertEqual(len(metadata["elements"]),5)
        self.assertEqual([x["id"] for x in metadata["elements"]],
                         ["street_portal_01","louver_1_0","louver_1_1",
                          "louver_2_0","louver_2_1"])
        self.assertEqual(metadata["elements"][0]["sockets"]["canopy_under"]["kind"],"fixture")
        self.assertEqual(set(groups),{
            "Stone","Metal","Masonry","Roof","WarmWindows","CoolWindows","UnlitWindows"
        })
        json.dumps(metadata)


if __name__=="__main__":
    unittest.main()
