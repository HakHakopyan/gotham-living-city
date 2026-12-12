"""Synthetic material profile checks; no Gotham content or installed fonts."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from bake_urban_surfaces import bake


class IllustratedWallsTest(unittest.TestCase):
    def test_profile_is_deterministic_and_wall_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "font").write_bytes(b"unused synthetic font")
            spec = root / "spec.json"
            tiles = {k: {"type": k, "color": "#827064", "size_m": [2, 2]}
                     for k in ("brick", "stone", "asphalt", "paving")}
            data = {"seed": 13, "wall_finish": "illustrated-v1", "tiles": tiles,
                    "signs": {}, "font": "font", "subfont": "font"}
            spec.write_text(json.dumps(data))
            before = bake(spec, root / "before", root, legacy_walls=True)
            after = bake(spec, root / "after", root)
            self.assertEqual(after, bake(spec, root / "repeat", root))
            self.assertEqual(before["wall_finish"], "legacy")
            self.assertEqual(after["wall_finish"], "illustrated-v1")
            for k in tiles:
                a, b = before["tiles"][k], after["tiles"][k]
                self.assertEqual(a["size_m"], b["size_m"])
                if k in ("asphalt", "paving"):
                    self.assertEqual(a, b)
                    continue
                self.assertEqual(a["maps"]["orm"], b["maps"]["orm"])
                for name in ("albedo", "normal"):
                    self.assertNotEqual(a["maps"][name], b["maps"][name])
                def relief(variant):
                    with Image.open(root / variant / (k + "-normal.png")) as im:
                        xy = np.asarray(im, dtype=float)[:, :, :2] - 127.5
                    return float(np.sqrt(np.mean(xy * xy)))
                self.assertLess(relief("after"), relief("before") * 0.6)
            data["wall_finish"] = "unknown"
            spec.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                bake(spec, root / "invalid", root)
