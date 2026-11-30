import unittest
from artwork_layers import classify, descriptors, LAYERS

def fixture():
    tasks={k:{"status":"PASS","outputs":{}} for k in ("preflight","materials","lab_blender","hero_blender","art_validate","art_package")}
    tasks["materials"]["outputs"]["assets/pbr_downloaded/provenance.json"]="a"*64
    tasks["lab_blender"]["outputs"]["assets/generated/material_lab/lab.glb"]="b"*64
    tasks["hero_blender"]["outputs"]["assets/generated/old_01.glb"]="c"*64
    tasks["hero_blender"]["outputs"]["build/artwork/day.png"]="d"*64
    return {"mode":"art","asset":"old_01","state":"TECHNICAL_PASS","tasks":tasks}

class LayerTests(unittest.TestCase):
    def test_partition_and_invalidation(self):
        j=fixture()
        a=descriptors(j,{"source":"exact"})
        self.assertEqual(set(a),set(LAYERS))
        j["tasks"]["hero_blender"]["outputs"]["build/artwork/day.png"]="e"*64
        b=descriptors(j,{"source":"exact"})
        self.assertEqual(a["materials"]["key"],b["materials"]["key"])
        self.assertEqual(a["geometry"]["key"],b["geometry"]["key"])
        self.assertNotEqual(a["visual"]["key"],b["visual"]["key"])
        j["tasks"]["materials"]["outputs"]["assets/pbr_downloaded/provenance.json"]="f"*64
        c=descriptors(j,{"source":"exact"})
        self.assertTrue(all(b[k]["key"]!=c[k]["key"] for k in LAYERS))
    def test_classification(self):
        self.assertEqual(classify("build/artwork/materials/stone_albedo.png"),"materials")
        self.assertEqual(classify("assets/generated/old_01.glb"),"geometry")
        self.assertEqual(classify("assets/generated/validation.json"),"visual")
