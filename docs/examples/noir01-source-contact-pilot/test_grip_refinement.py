import argparse, copy, json
from pathlib import Path
from audit import GLB
from validate_grip import parameters


def run(rig,bike,params):
    b=GLB(bike);d=json.loads(params.read_bytes());assert parameters(json.dumps(d),rig,b)
    mutations=[('bad bike',lambda x:x.update(bike_sha256='0'*64)),('bad rig',lambda x:x.update(rig_sha256='0'*64)),('missing side',lambda x:x['parameters'].pop('l')),('extra side',lambda x:x['parameters'].update(z=x['parameters']['l'])),('bad length',lambda x:x['parameters']['l'].pop()),('nan',lambda x:x['parameters']['l'].__setitem__(0,float('nan'))),('wrist bounds',lambda x:x['parameters']['l'].__setitem__(0,4)),('curl bounds',lambda x:x['parameters']['r'].__setitem__(9,-1))]
    for name,fn in mutations:
        v=copy.deepcopy(d);fn(v)
        try:parameters(json.dumps(v),rig,b)
        except ValueError:pass
        else:raise AssertionError(name)
    print('8 parameter negatives passed')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('rig','bike','params'):p.add_argument(n,type=Path)
    a=p.parse_args();run(a.rig,a.bike,a.params)
