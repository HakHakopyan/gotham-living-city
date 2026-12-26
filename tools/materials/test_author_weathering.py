import json
import tempfile
import unittest
import subprocess
import sys
import os
from unittest.mock import Mock
from author_bake_cache import cached_bake
from pathlib import Path
from PIL import Image
from bake_author_weathering import bake, basis, pixel, detail_fields

class AuthorWeatheringTest(unittest.TestCase):
    def setUp(self):
        self.mat={"color":"#34445F","worn_color":"#B5A078","patina_color":"#43716F","roughness":.48,"metallic":.45,"edge_wear":.7,"touch_wear":.6,"dirt":.3,"patina":.5,"contact":.2,"relief":.1,"expose_metal":.85,"edge_width_cm":1.0}
        self.mesh={"schema":2,"vertices_cm":[[0,0,0],[20,0,0],[20,0,30],[0,0,30]],"faces":[{"slot":"touch_edge","indices":[0,1,2,3]}]}
        self.ap={"schema":1,"seed":127,"materials":{"touch_edge":self.mat}}
    def test_bake_repeat_and_clean(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=bake(self.mesh,self.ap,root/"a",True)
            b=bake(self.mesh,self.ap,root/"b",True)
            c=bake(self.mesh,self.ap,root/"c",False)
            self.assertEqual(a,b)
            self.assertNotEqual(a["maps"]["albedo"],c["maps"]["albedo"])
            with Image.open(root/"c/weather_masks.png") as im:
                self.assertEqual(im.getextrema(),((0,0),(0,0),(0,0),(0,0)))
            with Image.open(root/"a/weather_masks.png") as im:
                self.assertGreater(im.getchannel(0).getextrema()[1],100)
            p=json.loads((root/"a/prepared.json").read_text())
            self.assertEqual(p["surfaces"][0]["indices"],[0,1,2,0,2,3])
            self.assertEqual(len(p["textures"]),3)
    def test_reject_concave(self):
        with self.assertRaises(ValueError):
            basis([(0,0,0),(3,0,0),(1,1,0),(3,3,0),(0,3,0)])
    def test_semantics(self):
        poly=[(0,0),(20,0),(20,30),(0,30)]
        low=pixel(10,10,poly,(10,0,10),self.mat,True,7,True)[3]
        high=pixel(10,10,poly,(10,0,300),self.mat,True,7,True)[3]
        self.assertGreater(low[1],high[1])

    def test_persistent_bake_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            mesh=json.dumps(self.mesh).encode()
            appearance=json.dumps(self.ap).encode()
            producer=Mock(wraps=bake)
            a,first=cached_bake(mesh,appearance,root/"a",True,root/"cas",producer)
            b,warm=cached_bake(mesh,appearance,root/"b",True,root/"cas",producer)
            self.assertEqual(first["status"],"BUILT")
            self.assertEqual(warm["status"],"HIT")
            self.assertEqual(first["key"],warm["key"])
            self.assertEqual(a,b)
            self.assertEqual(producer.call_count,1)
            for name in ("albedo.png","normal.png","orm.png","weather_masks.png","prepared.json"):
                self.assertEqual((root/"a"/name).read_bytes(),(root/"b"/name).read_bytes())
            altered=json.loads(appearance)
            altered["materials"]["touch_edge"]["dirt"]=.9
            _,changed=cached_bake(mesh,json.dumps(altered).encode(),root/"c",True,root/"cas",producer)
            self.assertNotEqual(first["key"],changed["key"])
            self.assertEqual(changed["status"],"BUILT")
            self.assertEqual(producer.call_count,2)
            (root/"cas"/first["key"]/"albedo.png").write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                cached_bake(mesh,appearance,root/"d",True,root/"cas",producer)
            self.assertEqual(producer.call_count,2)
            self.assertFalse((root/"d").exists())

    def test_localized_detail(self):
        mat=dict(self.mat,scratch=.7,chip=.6,runoff=.8)
        marks=[detail_fields(float(x),float(y),(float(x),0.,float(y)),.4,mat,True,7.) for x in range(40) for y in range(40)]
        for idx in range(3):
            values=[m[idx] for m in marks]
            self.assertEqual(min(values),0.)
            self.assertGreater(max(values),.08)
        self.assertEqual(detail_fields(5.,8.,(5.,0.,8.),.4,mat,True,7.,False)[2],0.)
        poly=[(0,0),(20,0),(20,30),(0,30)]
        self.assertEqual(pixel(5,8,poly,(5,0,8),mat,True,7,False),pixel(5,8,poly,(5,0,8),self.mat,True,7,False))
        self.assertTrue(any(pixel(x,y,poly,(x,0,y),mat,True,7,True)!=pixel(x,y,poly,(x,0,y),self.mat,True,7,True) for x in range(1,19) for y in range(1,29)))

    def test_requested_parallel_variants(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            mesh=root/"mesh.json"
            appearance=root/"appearance.json"
            mesh.write_text(json.dumps(self.mesh))
            appearance.write_text(json.dumps(dict(self.ap,age_years=35)))
            script=Path(__file__).with_name("bake_author_weathering.py")
            env=dict(os.environ,GOTHAM_AUTHOR_BAKE_CAS=str(root/"cache"))
            def run(name,options):
                subprocess.run([sys.executable,"-B",str(script),str(mesh),str(appearance),str(root/name),*options],env=env,check=True)
                return json.loads((root/name/"receipt.json").read_text())
            single=run("single",["--variant","aged","--no-review"])
            self.assertEqual(set(single["variants"]),{"aged"})
            self.assertFalse((root/"single/clean").exists())
            both=run("both",["--workers","2","--no-review"])
            self.assertEqual(both["cache"]["aged"]["status"],"HIT")
            self.assertEqual(both["cache"]["clean"]["status"],"BUILT")
            self.assertEqual(both["timing"]["workers"],2)
            self.assertEqual(single["variants"]["aged"],both["variants"]["aged"])
            self.assertEqual((root/"single/aged/prepared.json").read_bytes(),(root/"both/aged/prepared.json").read_bytes())
            self.assertFalse((root/"both/surface-inspector.html").exists())
