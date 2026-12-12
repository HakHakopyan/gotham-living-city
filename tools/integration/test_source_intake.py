import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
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
        data += bytes(12)+bytes([255,0,0,0])*3
        for off,typ in ((42,5121),(54,5121)):
            doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':12})
            doc['accessors'].append({'bufferView':len(doc['bufferViews'])-1,'componentType':typ,'count':3,'type':'VEC4'})
        doc['accessors'][3]['normalized']=True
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

    def test_numeric_nonfinite_and_budget(self):
        d,b=fixture()
        for value in (float('nan'),float('inf'),-float('inf')):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'nonfinite accessor'):
                inspect_glb(encode(d,struct.pack('<f',value)+b[4:]))
        with patch('source_intake.MAX_NUMERIC_VALUES',8),self.assertRaisesRegex(ValueError,'numeric inspection budget'):
            inspect_glb(encode(d,b))
        self.assertEqual(inspect_glb(encode(d,b))['numeric_checks']['float_values'],9)

    def test_skin_weights_and_joint_indices(self):
        d,b=fixture('skinned')
        evidence=inspect_glb(encode(d,b))['numeric_checks']
        self.assertEqual((evidence['unique_skin_bindings'],evidence['skin_vertices']),(1,3))
        for off,value,reason in ((42,1,'joint index range'),(54,0,'skin weight sum'),(55,255,'skin weight sum')):
            with self.subTest(off=off),self.assertRaisesRegex(ValueError,reason):
                inspect_glb(encode(d,b[:off]+bytes([value])+b[off+1:]))
        d['accessors'][3]['normalized']=False
        with self.assertRaisesRegex(ValueError,'weight accessor format'):inspect_glb(encode(d,b))

    def test_float_skin_weights_and_strides(self):
        d,b=fixture('skinned')
        # Strided float VEC4 with padding; negative/zero/NaN values must not pass.
        for weights,reason in (((1.,0.,0.,0.),None),((.8,.3,-.1,0.),'skin weight range'),
                               ((0.,0.,0.,0.),'skin weight sum'),((float('nan'),0.,0.,0.),'nonfinite accessor')):
            doc=copy.deepcopy(d)
            raw=b+bytes(2)+struct.pack('<5f',*weights,123.)*3
            doc['bufferViews'][3].update(byteOffset=len(b)+2,byteLength=60,byteStride=20)
            doc['accessors'][3].update(componentType=5126,normalized=False)
            doc['buffers'][0]['byteLength']=len(raw)
            if reason:
                with self.subTest(reason=reason),self.assertRaisesRegex(ValueError,reason):inspect_glb(encode(doc,raw))
            else:self.assertEqual(inspect_glb(encode(doc,raw))['numeric_checks']['skin_vertices'],3)

    def test_additional_skin_sets(self):
        d,b=fixture('skinned')
        attrs=d['meshes'][0]['primitives'][0]['attributes']
        attrs.update(JOINTS_1=2,WEIGHTS_1=3)
        with self.assertRaisesRegex(ValueError,'skin weight sum'):inspect_glb(encode(d,b))
        # Split normalized weight over two sets, without silently discarding either.
        d['nodes'].append({})
        d['skins'][0]['joints'].append(2)
        raw=b[:54]+bytes([128,0,0,0])*3+bytes([1,0,0,0])*3
        d['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':12})
        d['accessors'].append({'bufferView':4,'componentType':5121,'count':3,'type':'VEC4'})
        attrs['JOINTS_1']=4
        d['buffers'][0]['byteLength']=len(raw)
        self.assertEqual(inspect_glb(encode(d,raw))['numeric_checks']['skin_vertices'],3)
        del attrs['JOINTS_1']
        with self.assertRaisesRegex(ValueError,'unpaired skin influence sets'):inspect_glb(encode(d,raw))

    def test_animation_timeline_and_output(self):
        d,b=fixture('skinned')
        def animated(times=(0.,1.),interpolation='LINEAR',out_count=2):
            doc=copy.deepcopy(d)
            raw=b+bytes((-len(b))%4)
            for vals,typ,count in ((times,'SCALAR',len(times)),((0.,)*3*out_count,'VEC3',out_count)):
                payload=struct.pack('<'+'f'*len(vals),*vals)
                doc['bufferViews'].append({'buffer':0,'byteOffset':len(raw),'byteLength':len(payload)})
                doc['accessors'].append({'bufferView':len(doc['bufferViews'])-1,'componentType':5126,'count':count,'type':typ})
                raw+=payload
            doc['buffers'][0]['byteLength']=len(raw)
            doc['animations']=[{'samplers':[{'input':4,'output':5,'interpolation':interpolation}],
                                'channels':[{'sampler':0,'target':{'node':1,'path':'translation'}}]}]
            return doc,raw
        for times in ((0.,0.),(1.,0.),(-1.,0.)):
            with self.subTest(times=times),self.assertRaisesRegex(ValueError,'animation time order'):
                inspect_glb(encode(*animated(times)))
        for kwargs,reason in (({'interpolation':'UNKNOWN'},'animation interpolation'),
                              ({'out_count':1},'animation output format/count'),
                              ({'interpolation':'CUBICSPLINE'},'animation output format/count')):
            with self.subTest(kwargs=kwargs),self.assertRaisesRegex(ValueError,reason):inspect_glb(encode(*animated(**kwargs)))
        for kwargs in ({},{'interpolation':'STEP'},{'interpolation':'CUBICSPLINE','out_count':6}):
            self.assertEqual(inspect_glb(encode(*animated(**kwargs)))['numeric_checks']['animation_channels'],1)
        doc,raw=animated();doc['animations'][0]['channels'][0]['target']['path']='rotation'
        with self.assertRaisesRegex(ValueError,'animation output format/count'):inspect_glb(encode(doc,raw))

    def test_shared_skin_numeric_binding(self):
        d,b=fixture('skinned');d['nodes'].append({'mesh':0,'skin':0})
        report=inspect_glb(encode(d,b))
        self.assertEqual(report['skinned_nodes'],[0,2])
        self.assertEqual(report['numeric_checks']['unique_skin_bindings'],1)
        self.assertEqual(report['numeric_checks']['skin_vertices'],3)

    def test_morph_output_count(self):
        d,b=fixture()
        d['meshes'][0]['primitives'][0]['targets']=[{'POSITION':0},{'POSITION':0}]
        b+=bytes((-len(b))%4)
        for vals in ((0.,1.),(.1,.2,.3,.4)):
            raw=struct.pack('<'+'f'*len(vals),*vals)
            d['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':len(raw)})
            d['accessors'].append({'bufferView':len(d['bufferViews'])-1,'componentType':5126,'count':len(vals),'type':'SCALAR'})
            b+=raw
        d['buffers'][0]['byteLength']=len(b)
        d['animations']=[{'samplers':[{'input':2,'output':3}],
                          'channels':[{'sampler':0,'target':{'node':0,'path':'weights'}}]}]
        self.assertEqual(inspect_glb(encode(d,b))['numeric_checks']['animation_channels'],1)
        d['accessors'][3]['count']=2
        with self.assertRaisesRegex(ValueError,'animation output format/count'):inspect_glb(encode(d,b))

    def test_mixed_batch_blocks_only_corrupt_member(self):
        rows=[self.row(x) for x in ('static','articulated','skinned')]
        d,b=fixture('skinned');raw=encode(d,b[:54]+bytes(12))
        (self.root/'skinned.glb').write_bytes(raw);rows[2]['source_sha256']=sha(raw)
        result=self.run_rows(*rows)
        self.assertEqual([x['status'] for x in result['results']],['INTAKE_CANDIDATE','INTAKE_CANDIDATE','BLOCKED_ASSET'])
        self.assertEqual(result['results'][2]['reason'],'skin weight sum')
        self.assertFalse(result['release_authorized'])

if __name__=='__main__':unittest.main()
