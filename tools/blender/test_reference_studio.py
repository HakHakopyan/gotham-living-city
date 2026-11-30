"""Offline profile and reusable adapter tests without bpy."""
import unittest
from reference_studio import profile, apply_glazing, apply_quality, GLASS, QUALITY
from types import SimpleNamespace

class ReferenceStudioTests(unittest.TestCase):
    def test_environment_is_directional_and_distinct(self):
        day, night = profile("day"), profile("night")
        for p in (day, night):
            self.assertTrue(all(h > z for h, z in zip(p["horizon"], p["zenith"])))
        self.assertGreater(day["strength"], night["strength"])
        day["strength"] = 0
        self.assertEqual(profile("day")["strength"], .8)
        with self.assertRaises(KeyError):
            profile("unknown")

    def test_glazing_preserves_unrelated_inputs_on_multiple_objects(self):
        def material():
            inputs = {k: SimpleNamespace(default_value=v) for k,v in
                      {"Roughness": .28, "Metallic": .12, "IOR": 1.45, "Emission Strength": .6}.items()}
            return SimpleNamespace(node_tree=SimpleNamespace(nodes={"Principled BSDF":SimpleNamespace(inputs=inputs)}))
        items = [material(), material()]
        apply_glazing(items)
        for m in items:
            p = m.node_tree.nodes["Principled BSDF"].inputs
            self.assertEqual(p["Metallic"].default_value, 0)
            self.assertEqual(p["Roughness"].default_value, GLASS["roughness"])
            self.assertEqual(p["IOR"].default_value, 1.5)
            self.assertEqual(p["Emission Strength"].default_value, .6)

    def test_quality_profile(self):
        scene=SimpleNamespace(cycles=SimpleNamespace(),view_settings=SimpleNamespace())
        apply_quality(scene)
        self.assertEqual(scene.cycles.samples, QUALITY["samples"])
        self.assertTrue(scene.cycles.use_adaptive_sampling)
        self.assertEqual(scene.view_settings.view_transform, "AgX")
