import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from prepared_runtime_handoff import prepare, verify


def sha(b):
    return hashlib.sha256(b).hexdigest()


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.source=self.root/"source"
        self.source.mkdir()
        self.out=self.root/"handoff"
        self.commit="a"*40
        doc={"meshes":[{}],"nodes":[{}],"materials":[{}],"images":[{"bufferView":0}],"buffers":[{"byteLength":4}]}
        raw=json.dumps(doc).encode()
        raw+=b" "*((-len(raw))%4)
        self.glb=struct.pack("<4sIII4s",b"glTF",2,20+len(raw),len(raw),b"JSON")+raw
        rows=[]
        for name in ("fixture.a","fixture.b"):
            d=self.source/name;d.mkdir()
            prepared=b'{"surfaces":[{}]}';appearance=b'{"materials":{"sample":{}}}'
            for file,data in (("asset.glb",self.glb),("prepared.json",prepared),("appearance.json",appearance)):
                (d/file).write_bytes(data)
            rows.append({"request":{"id":name},"ref":name+"@1.0.0","glb_sha256":sha(self.glb),
                         "prepared_sha256":sha(prepared),"appearance_sha256":sha(appearance),"road_key":"b"*64})
        road=self.source/"roads"/("b"*64);road.mkdir(parents=True)
        files={}
        for name in ("albedo.png","normal.png","orm.png","damage.png"):
            data=name.encode();(road/name).write_bytes(data);files[name]=sha(data)
        self.receipt={"schema":1,"scope":"district_prepared_diagnostic","release_authorized":False,
                      "rows":rows,"roads":{"b"*64:{"files":files}}}
        self.write()

    def write(self):
        (self.source/"district.json").write_text(json.dumps(self.receipt))

    def test_roundtrip(self):
        doc=prepare(self.source,self.out,self.commit)
        self.assertEqual(doc,verify(self.out,self.commit))
        self.assertFalse(doc["release_authorized"])
        self.assertEqual(len(doc["resources"]),2)
        with self.assertRaises(ValueError): verify(self.out,"c"*40)
        (self.out/"fixture.a.glb").write_bytes(b"tamper")
        with self.assertRaises(ValueError): verify(self.out,self.commit)

    def test_bad_receipt(self):
        self.receipt["rows"][0]["request"]["id"]="../escape";self.write()
        with self.assertRaises(ValueError): prepare(self.source,self.out,self.commit)
        self.assertFalse(self.out.exists())

    def test_bad_prepared_bytes(self):
        (self.source/"fixture.a/prepared.json").write_text("{}")
        with self.assertRaises(ValueError): prepare(self.source,self.out,self.commit)
        self.assertFalse(self.out.exists())

    def test_no_release(self):
        self.receipt["release_authorized"]=True;self.write()
        with self.assertRaises(ValueError): prepare(self.source,self.out,self.commit)
