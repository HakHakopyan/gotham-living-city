"""Negative checks on the actual serialized v3 diagnostic, without rebuilding it."""
import argparse, copy, tempfile
from pathlib import Path
import numpy as np
from grip_motion import unpack, tracks, read_params, require
from recompose import encode


def run(source, clip, params):
    src=source.read_bytes();raw=clip.read_bytes();d,b=unpack(raw);times=np.arange(121)/60
    active={c['target']['node'] for c in d['animations'][0]['channels']};nodes=d['nodes'];tracks(raw,src,times,active,nodes)
    tests=[]
    def reject(name,mutate):
        x=copy.deepcopy(d);buf=bytearray(b);mutate(x,buf)
        try:tracks(encode(x,buf),src,times,active,nodes)
        except (ValueError,KeyError,IndexError):tests.append(name);return
        raise AssertionError('accepted '+name)
    reject('source binary',lambda x,y:y.__setitem__(0,y[0]^1))
    reject('source mesh',lambda x,y:x['meshes'].pop())
    reject('node translation',lambda x,y:x['nodes'][0].update(translation=[1,2,3]))
    reject('missing track',lambda x,y:x['animations'][0]['channels'].pop())
    reject('duplicate track',lambda x,y:x['animations'][0]['channels'].append(copy.deepcopy(x['animations'][0]['channels'][0])))
    reject('wrong target',lambda x,y:x['animations'][0]['channels'][0]['target'].update(path='translation'))
    def change_value(x,y,key):
        a=x['accessors'][x['animations'][0]['samplers'][0][key]];v=x['bufferViews'][a['bufferView']];off=v['byteOffset'];y[off:off+4]=np.array([np.nan if key=='output' else 1],dtype='<f4').tobytes()
    reject('wrong clock',lambda x,y:change_value(x,y,'input'))
    reject('nonfinite quaternion',lambda x,y:change_value(x,y,'output'))
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/'params.json';f.write_bytes(params.read_bytes()+b'\n')
        try:read_params(f)
        except ValueError:tests.append('wrong parameter digest')
        else:raise AssertionError('accepted changed parameters')
    print('PASS',len(tests),tests)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','clip','params'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.source,a.clip,a.params)
