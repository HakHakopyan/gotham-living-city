import hashlib
import json
import struct
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from asset_surface_handoff import compile_surfaces

class HandoffTest(unittest.TestCase):
    def test_handoff(self):
        doc={"scenes":[{"nodes":[0]}],"nodes":[{"name":"Roof","mesh":0}],"meshes":[{}]}
        raw=json.dumps(doc).encode()
        raw+=b" "*((-len(raw))%4)
        data=struct.pack("<4sIIII",b"glTF",2,20+len(raw),len(raw),0x4e4f534a)+raw
        with tempfile.TemporaryDirectory() as tmp:
            glb=Path(tmp)/"old_01.glb"
            glb.write_bytes(data)
            manifest={"asset":"old_01","glb_sha256":hashlib.sha256(data).hexdigest()}
            catalog={"materials":{"slate":{}},"bindings":{"Roof":"slate"}}
            row=dict(zone_id="roof",element_id="roof.1",node_path="Roof",material_id="slate",snow_retention=.8,water_absorption=.1,drainage_per_second=.2,min_m=[0,0,0],size_m=[1,1,1])
            result=compile_surfaces(glb,manifest,catalog,[row])
            self.assertEqual(result["surfaces"][0]["id"],"roof")
            for bad in [dict(row,node_path="Missing"),dict(row,material_id="other")]:
                with self.assertRaises(ValueError):
                    compile_surfaces(glb,manifest,catalog,[bad])
            with self.assertRaises(ValueError):
                compile_surfaces(glb,dict(manifest,glb_sha256="0"*64),catalog,[row])
if __name__=="__main__":
    unittest.main()
