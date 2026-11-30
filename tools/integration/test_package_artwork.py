import unittest
from package_artwork import allowed, journal_outputs

class ArtworkPackageTests(unittest.TestCase):
    def test_paths(self):
        self.assertTrue(allowed("assets/generated/old_01.glb"))
        for p in ("../x","assets/generated/../../x","/etc/passwd","assets/generated/a\\b","build/other"):
            self.assertFalse(allowed(p))
    def test_failed_or_incomplete_journal(self):
        with self.assertRaises((ValueError,KeyError)):
            journal_outputs({"mode":"art","asset":"old_01","state":"DIAGNOSTIC_PASS","tasks":{}})
