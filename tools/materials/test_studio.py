"""Catalog and Material Studio tests; no network or renderer required."""
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageStat
from studio import build,calibrate
from architectural_surface import BINDINGS, periodic_noise, tile
from validate_catalog import load,validate

class StudioTests(unittest.TestCase):
    def test_catalog(self):
        catalog,recipe=load()
        self.assertEqual(validate(catalog,recipe),8)
        bad=copy.deepcopy(catalog)
        bad["bindings"]["Stone"]="unknown"
        with self.assertRaises(ValueError): validate(bad,recipe)
        bad=copy.deepcopy(catalog)
        bad["materials"]["glass_dark_01"]["roughness"]=-.1
        with self.assertRaises(ValueError): validate(bad,recipe)
        bad=copy.deepcopy(catalog)
        bad["materials"]["brick_weathered_01"]["tile_m"]=[0,1]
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
    def test_architectural_candidate(self):
        im=Image.new("RGB",(512,256),(100,100,100))
        for profile in ("fired_brick_v1","cut_ashlar_v1"):
            maps=tile(im,profile)
            repeat=tile(im,profile)
            self.assertEqual(set(maps),{"albedo","normal_gl","roughness"})
            for role,image in maps.items():
                self.assertEqual(image.size,im.size)
                self.assertEqual(image.tobytes(),repeat[role].tobytes())
            self.assertEqual(maps["normal_gl"].getchannel("B").getextrema()[1],255)
            self.assertGreater(ImageStat.Stat(maps["albedo"].convert("L")).stddev[0],2)
            self.assertGreater(ImageStat.Stat(maps["roughness"]).stddev[0],2)
        with self.assertRaises(ValueError):
            tile(Image.new("RGB",(8,8)),"fired_brick_v1")
    def test_weathered_architectural_candidate(self):
        im=Image.new("RGB",(256,128),(100,100,100))
        self.assertEqual(BINDINGS,{"brick":"fired_brick_v2","stone":"cut_ashlar_v2"})
        for profile in BINDINGS.values():
            old=tile(im,profile.replace("_v2","_v1"))
            new=tile(im,profile)
            repeat=tile(im,profile)
            for role in new:
                self.assertEqual(new[role].size,old[role].size)
                self.assertEqual(new[role].tobytes(),repeat[role].tobytes())
                self.assertNotEqual(new[role].tobytes(),old[role].tobytes())
            self.assertGreaterEqual(new["normal_gl"].getchannel("B").getextrema()[0],127)
        for u,v in ((0,.2),(.123,.456),(-.21,.4),(.5,0)):
            n=periodic_noise(u,v,13,7,23)
            self.assertAlmostEqual(n,periodic_noise(u+1,v,13,7,23),places=12)
            self.assertAlmostEqual(n,periodic_noise(u,v+1,13,7,23),places=12)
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
