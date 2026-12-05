import re
import unittest
from ci_route_prefilter import ROOT, possible, METADATA
class RoutePrefilterTests(unittest.TestCase):
    def test_only_negative(self):
        self.assertTrue(possible(["sdk/cmd/gotham/grac/store.go","components.lock.json"]))
        self.assertTrue(possible(["sdk/cmd/gotham/grac/mesh.go"])) # Go router still rejects
        self.assertFalse(possible(["city/preview.gd","sdk/cmd/gotham/grac/store.go"]))
        self.assertFalse(possible(["components.lock.json"]))
    def test_go_allowed_scope_is_never_rejected(self):
        source=(ROOT/"sdk/cmd/gotham/ci_profiles.go").read_text()
        for var in ("cacheOnlyPaths","routeMetadata"):
            m=re.search(r"var "+var+r"=map\[string\]bool\{([^}]+)\}",source)
            self.assertIsNotNone(m)
            entries=re.findall(r'"([^"]+)":true',m.group(1))
            self.assertTrue(entries)
            if var=="routeMetadata":
                self.assertTrue(set(entries)<=METADATA)
            else:
                self.assertTrue(all(possible([p]) for p in entries))
