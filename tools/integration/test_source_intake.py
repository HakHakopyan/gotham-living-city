import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
from source_intake import intake, inspect_glb, sha


def fixture(route='static'):
    data = struct.pack('<9f',0,0,0,1,0,0,0,1,0) + struct.pack('<3H',0,1,2)
    doc = {'asset':{'version':'2.0'},'buffers':[{'byteLength':len(data)}],
           'bufferViews':[{'buffer':0,'byteLength':36},{'buffer':0,'byteOffset':36,'byteLength':6}],
           'accessors':[{'bufferView':0,'componentType':5126,'count':3,'type':'VEC3'},
                        {'bufferView':1,'componentType':5123,'count':3,'type':'SCALAR'}],
           'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1}]}],
           'nodes':[{'mesh':0}]}
    if route=='articulated': doc['nodes'].append({'mesh':0})
    if route=='skinned':
        data += bytes(12)+bytes(12)
        for off,typ in ((42,5121),(54,5121)):
            doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':12})
            doc['accessors'].append({'bufferView':len(doc['bufferViews'])-1,'componentType':typ,'count':3,'type':'VEC4'})
        doc['meshes'][0]['primitives'][0]['attributes'].update(JOINTS_0=2,WEIGHTS_0=3)
        doc['nodes'] += [{}]
        doc['nodes'][0]['skin']=0
        doc['skins']=[{'joints':[1]}]
        doc['buffers'][0]['byteLength']=len(data)
    return doc,data


def encode(doc,data):
    j=json.dumps(doc,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
    data+=bytes((-len(data))%4)
    return struct.pack('<4sII',b'glTF',2,28+len(j)+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data


class IntakeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        (self.root/'license.txt').write_bytes(b'test-only license fixture')
    def row(self,route='static'):
        d,b=fixture(route);raw=encode(d,b);(self.root/(route+'.glb')).write_bytes(raw)
        r={'id':route,'source_file':route+'.glb','source_sha256':sha(raw),'license_file':'license.txt',
           'license_sha256':sha((self.root/'license.txt').read_bytes()),'creator':'fixture',
           'source_url':'https://example.invalid/fixture','source_version':'fixture-v1','attribution':'fixture',
           'license_ids':['CC0-1.0'],'rights_review':'recorded_for_adaptation','required_route':route}
        if route=='articulated':r['moving_mesh_nodes']=[1]
        return r
    def run_rows(self,*rows):return intake(self.root,{'schema':1,'sources':list(rows)})
    def test_batch_and_determinism(self):
        rows=[self.row(x) for x in ('static','articulated','skinned')];d=self.run_rows(*rows)
        self.assertEqual(d,self.run_rows(*rows));self.assertTrue(all(x['status']=='INTAKE_CANDIDATE' for x in d['results']))
        self.assertFalse(d['release_authorized']);self.assertFalse(d['art_accepted']);self.assertFalse(d['runtime_verified'])
    def test_wrong_hash(self):
        r=self.row();r['source_sha256']='0'*64;self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
    def test_rights(self):
        for change in ({'license_ids':['CC-BY-NC-4.0']},{'rights_review':'unknown'},{'license_sha256':'0'*64}):
            r=self.row();r.update(change);self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
    def test_path(self):
        r=self.row();r['source_file']='../static.glb';self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
    def test_symlink(self):
        r=self.row();(self.root/'alias.glb').symlink_to(self.root/'static.glb');r['source_file']='alias.glb';self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
    def test_route(self):
        r=self.row('skinned');r['required_route']='static';self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
        r=self.row('articulated');r['moving_mesh_nodes']=[2];self.assertEqual(self.run_rows(r)['results'][0]['status'],'BLOCKED_ASSET')
    def test_duplicate(self):
        r=self.row();self.assertRaises(ValueError,self.run_rows,r,copy.deepcopy(r))
    def test_invalid_glb(self):
        for key,value in [('extensionsRequired',['KHR_draco_mesh_compression']),('images',[{'uri':'https://example.invalid/texture'}]),('nodes',[{'mesh':0,'children':[0]}])]:
            d,b=fixture();d[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):inspect_glb(encode(d,b))
    def test_indices_and_bounds(self):
        d,b=fixture();d['accessors'][0]['count']=4;self.assertRaises(ValueError,inspect_glb,encode(d,b))
        d,b=fixture();b=b[:-2]+struct.pack('<H',3);self.assertRaises(ValueError,inspect_glb,encode(d,b))
    def test_multi_mesh_not_automatic_motion(self):
        r=self.row('articulated');r['required_route']='static';self.assertEqual(self.run_rows(r)['results'][0]['status'],'INTAKE_CANDIDATE')

if __name__=='__main__':unittest.main()
