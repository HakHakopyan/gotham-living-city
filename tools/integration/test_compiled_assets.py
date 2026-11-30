import unittest
from compiled_assets import inventory,descriptors,FACETS
class CompiledAssetsTests(unittest.TestCase):
    def test_scoped_facets(self):
        inv=inventory()
        self.assertEqual(tuple(inv),FACETS)
        self.assertEqual(sum(map(len,inv.values())),len(set().union(*inv.values())))
        self.assertFalse(any(p.endswith(".blend") for p in set().union(*inv.values())))
        out={p:"a"*64 for p in set().union(*inv.values())}
        a=descriptors(out)
        out["build/artwork/day.png"]="b"*64
        b=descriptors(out)
        self.assertEqual(a["materials"],b["materials"])
        self.assertEqual(a["models"],b["models"])
        self.assertNotEqual(a["references"],b["references"])
        out["assets/generated/old_01.glb"]="c"*64
        c=descriptors(out)
        self.assertEqual(b["materials"],c["materials"])
        self.assertNotEqual(b["models"],c["models"])
        self.assertNotEqual(b["references"],c["references"])
