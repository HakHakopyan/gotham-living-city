"""Catalog and Material Studio tests; no network or renderer required."""
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageStat
from studio import build,calibrate
from validate_catalog import validate

class StudioTests(unittest.TestCase):
    def test_catalog(self):
        for prefix in ("sample","alternative"):
            mid=prefix+"_finish"
            material={"revision":1,"state":"REWORK","name":"Fixture","maps":None,
                      "base_color":"#BBAAAA","roughness":.7,"metallic":.2,
                      "normal_strength":.5,"tile_m":[1,2],"emission_color":"#000000","emission_strength":0}
            catalog={"schema":1,"materials":{mid:material},"bindings":{"surface":mid}}
            recipe={"schema":1,"materials":{}}
            self.assertEqual(validate(catalog,recipe,["surface"]),1)
            self.assertEqual(validate(catalog,recipe),1)
            with self.assertRaises(ValueError): validate(catalog,recipe,["unknown"])
            bad=copy.deepcopy(catalog)
            bad["bindings"]["surface"]="unknown"
            with self.assertRaises(ValueError): validate(bad,recipe)
            bad=copy.deepcopy(catalog)
            bad["materials"][mid]["roughness"]=-.1
            with self.assertRaises(ValueError): validate(bad,recipe)
            bad=copy.deepcopy(catalog)
            bad["materials"][mid]["tile_m"]=[0,1]
            with self.assertRaises(ValueError): validate(bad,recipe)
    def test_calibration(self):
        im=Image.new("RGB",(16,16))
        im.putdata([(30+i%60,40+i%60,10+i%60) for i in range(256)])
        out=calibrate(im,126,.87,[1.015,1,.975])
        self.assertEqual(out.size,im.size)
        stats=ImageStat.Stat(out)
        self.assertGreater(stats.stddev[1],5)
        self.assertAlmostEqual(stats.mean[1],126,delta=1)
        self.assertLess(stats.mean[0]-stats.mean[2],8)
        self.assertEqual(out.tobytes(),calibrate(im,126,.87,[1.015,1,.975]).tobytes())
    def test_source_lock(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/"source";source.mkdir()
            spec={"asset":"test","size":[8,8],"hashes":{},"albedo_target":126,"contrast":.87,"tint":[1,1,1]}
            for role in ("albedo","normal_gl","roughness"):
                p=source/f"stone_{role}.jpg"
                Image.new("L" if role=="roughness" else "RGB",(8,8)).save(p)
                spec["hashes"][role]=hashlib.sha256(p.read_bytes()).hexdigest()
            recipe={"materials":{"stone":spec}}
            build(source,root/"out",root/"report.json",recipe)
            self.assertTrue((root/"out/stone_albedo.png").is_file())
            self.assertTrue((root/"out/material-swatches.png").is_file())
            with (source/"stone_albedo.jpg").open("ab") as f: f.write(b"changed")
            with self.assertRaises(ValueError):
                build(source,root/"out",root/"report.json",recipe)

if __name__=="__main__":
    unittest.main()
