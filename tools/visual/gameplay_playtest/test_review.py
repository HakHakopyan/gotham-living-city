"""Check review contracts without Godot, external validators or city content."""

import math
import unittest

from review import changed_inputs
from road_sections import edges


class ReviewTests(unittest.TestCase):
    def test_compare_inputs(self):
        before = {"kept": "same", "updated": "v1", "removed": "old"}
        after = {"kept": "same", "updated": "v2", "added": "new"}
        self.assertEqual(changed_inputs(before, after), [
            {"input": "added", "before": None, "after": "new"},
            {"input": "removed", "before": "old", "after": None},
            {"input": "updated", "before": "v1", "after": "v2"},
        ])

    def test_road_cross_sections_on_a_turn(self):
        sections = [(0, 0, 2, 1), (2, 0, 3, 1), (3, 2, 1, 2)]
        near, far = edges(sections)
        self.assertEqual(near[0], (0, 2))
        self.assertEqual(far[0], (0, -1))
        for (x, y, near_width, far_width), a, b in zip(sections, near, far):
            self.assertAlmostEqual(math.dist((x, y), a), near_width)
            self.assertAlmostEqual(math.dist((x, y), b), far_width)
            self.assertAlmostEqual(math.dist(a, b), near_width + far_width)

    def test_invalid_road_sections(self):
        valid = [0, 0, 1, 1]
        for sections in ([valid], [valid, valid], [valid, [1, 2, 0, 1]], [valid, [math.inf, 2, 1, 1]]):
            with self.subTest(sections=sections):
                with self.assertRaises(ValueError):
                    edges(sections)
