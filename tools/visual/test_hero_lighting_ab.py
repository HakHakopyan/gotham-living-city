import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from check_hero_lighting_ab import ORDER, SIZE, review


class HeroLightingABTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"
        self.meta = {"renderer": "mobile", "driver": "vulkan", "tonemap": "filmic",
                     "asset_sha256": "a" * 64, "views": [{}, {}, {}], "resolution": list(SIZE),
                     "lighting": {"night": {"key_energy": .52}},
                     "hero_lighting_ab": {"schema": 1, "variable": "night.key_energy", "order": list(ORDER),
                                          "baseline_key_energy": .52, "candidate_key_energy": .78,
                                          "within_capture_stability": {}}}
        for view in range(1, 4):
            for sample in ORDER:
                self.write_frame(view, sample, 60 if sample.startswith("a") else 90)
                self.meta["hero_lighting_ab"]["within_capture_stability"][f"ab_night_{view}_{sample}"] = 0
        self.write_meta()

    def write_meta(self):
        (self.root / "metadata.json").write_text(json.dumps(self.meta))

    def write_frame(self, view, sample, value):
        im = Image.new("RGB", SIZE, (value, value, value))
        im.paste((20, 20, 20), (0, 0, 360, 960))
        im.save(self.root / f"ab_night_{view}_{sample}.png")

    def test_measurable(self):
        report = review(self.root, self.out)
        self.assertEqual(report["result"], "MEASURABLE")
        self.assertEqual(len(report["views"]), 3)
        self.assertTrue((self.out / "hero-lighting-ab.png").is_file())

    def test_repeat_noise(self):
        self.write_frame(2, "a2", 100)
        self.assertEqual(review(self.root, self.out)["result"], "INCONCLUSIVE")

    def test_missing_frame(self):
        (self.root / "ab_night_1_b1.png").unlink()
        with self.assertRaises(FileNotFoundError):
            review(self.root, self.out)

    def test_bad_metadata(self):
        self.meta["hero_lighting_ab"]["within_capture_stability"]["ab_night_3_a1"] = .6
        self.write_meta()
        with self.assertRaises(ValueError):
            review(self.root, self.out)

    def test_flat_frame(self):
        Image.new("RGB", SIZE, "black").save(self.root / "ab_night_1_a2.png")
        with self.assertRaises(ValueError):
            review(self.root, self.out)


if __name__ == "__main__":
    unittest.main()
