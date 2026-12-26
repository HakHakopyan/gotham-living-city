import unittest

from check_lighting_artifacts import check


class LightingArtifactsTests(unittest.TestCase):
    def test_exact_available_pair(self):
        lock = {"runtime_artifact_id": 1, "lab_artifact_id": 2}
        runtime = {"id": 1, "name": "gotham-runtime-assets", "expired": False}
        lab = {"id": 2, "name": "gotham-material-lab", "expired": False}
        self.assertEqual(check(lock, [{"artifacts": [runtime]}, {"artifacts": [lab]}]), [])
        self.assertTrue(check(lock, [{"artifacts": [runtime]}]))
        self.assertTrue(check(lock, [{"artifacts": [runtime, dict(lab, expired=True)]}]))
        self.assertTrue(check(lock, [{"artifacts": [runtime, dict(lab, id=3)]}]))
        self.assertTrue(check(lock, [{"artifacts": [runtime, lab, dict(lab, id=3)]}]))
