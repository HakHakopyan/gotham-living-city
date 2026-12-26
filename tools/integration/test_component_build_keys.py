import unittest
from component_build_keys import keys, model_diff

class BuildKeyTests(unittest.TestCase):
    def test_dependency_invalidation(self):
        r={"components":[{"id":"a","version":"1","contract":1,"sha256":{"a":"x"},"dependencies":{}},{"id":"b","version":"1","contract":1,"sha256":{"b":"y"},"dependencies":{"a":"1"}},{"id":"c","version":"1","contract":1,"sha256":{"c":"z"},"dependencies":{}}]}
        a=keys(r,{"toolchain":"v1"})
        r["components"][0]["sha256"]["a"]="changed"
        b=keys(r,{"toolchain":"v1"})
        self.assertNotEqual(a["a"],b["a"])
        self.assertNotEqual(a["b"],b["b"])
        self.assertEqual(a["c"],b["c"])
        self.assertNotEqual(b,keys(r,{"toolchain":"v2"}))
    def test_model_diff(self):
        a={"schema":1,"models":[{"id":"building","definition_key":"a"*64},{"id":"car","definition_key":"b"*64}]}
        b={"schema":1,"models":[{"id":"building","definition_key":"a"*64},{"id":"car","definition_key":"c"*64}]}
        self.assertEqual(model_diff(a,b)["changed"],["car"])
        self.assertEqual(model_diff(a,b)["unchanged"],["building"])
        self.assertFalse(model_diff(a,b)["execution_authorized"])
