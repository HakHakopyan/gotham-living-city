"""Reproduce exact private capture inputs; verify source-free restore and parity."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from audit import GLB
from source_free_capture import BOUND, POSES, canonical, pack, restore, require, sha


def run(source, receipt, parts, poses, output):
    output.mkdir(exist_ok=False)
    bundle=output/'bundle'; digest=pack(source,receipt,parts,poses,bundle)
    repeat=output/'repeat'; require(pack(source,receipt,parts,poses,repeat)==digest,'pack repeat')
    require({p.name:sha(p.read_bytes()) for p in bundle.iterdir()}=={p.name:sha(p.read_bytes()) for p in repeat.iterdir()},'resource repeat')
    shutil.rmtree(repeat)
    # The consumer environment contains the capture bytes and two stdlib-only scripts,
    # not source files, prepared JSON, GRAC, Blender, NumPy, SciPy or VTK.
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp); shutil.copytree(bundle,t/'bundle')
        for name in ('source_free_capture.py','recompose.py'):
            shutil.copyfile(Path(__file__).with_name(name),t/name)
        result=json.loads(subprocess.check_output([sys.executable,'-S','source_free_capture.py','restore','bundle',digest,'restored'],cwd=t,text=True))
        shutil.copytree(t/'restored',output/'restored')
    again=restore(bundle,digest,output/'repeat-restore');require(again==result and result['bike']==BOUND,'restore repeat')
    shutil.rmtree(output/'repeat-restore')
    comparisons={}
    for name in POSES:
        a=GLB(poses/f'fit-static-{name}.glb');b=GLB(output/'restored'/f'{name}.glb')
        require(a.sha==POSES[name] and a.parent==b.parent and set(a.nodes)==set(b.nodes),'pose identity/hierarchy')
        counts={};surfaces=0
        for node in a.nodes:
            require(np.array_equal(a.world[node],b.world[node]),'world transform')
            x,y=a.surfaces(node),b.surfaces(node);require(x.keys()==y.keys(),'surface inventory')
            count=0
            for label,(mat,v) in x.items():
                mat2,v2=y[label]
                require({**mat,'emissiveFactor':mat.get('emissiveFactor',[0,0,0])}=={**mat2,'emissiveFactor':mat2.get('emissiveFactor',[0,0,0])},'material parity')
                require(v.keys()==v2.keys() and all(np.array_equal(v[k],v2[k]) for k in v),'attribute parity')
                count+=len(v['POSITION']);surfaces+=1
            counts[node]=count
        require(sum(counts.values())==39409 and surfaces==26,'pose totals')
        comparisons[name]={'triangles':sum(counts.values()),'surfaces':surfaces,'node_triangles':counts,'exact_attributes_and_world_transforms':True}
    negatives=[]
    m=json.loads((bundle/'capture-input.json').read_bytes())
    def reject(label,fn,mutate=None):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);p=t/'bundle';shutil.copytree(bundle,p);target=t/'out'
            claimed=digest
            if mutate is not None:
                value=copy.deepcopy(m);mutate(value);raw=canonical(value);(p/'capture-input.json').write_bytes(raw);claimed=sha(raw)
            if fn is not None: claimed=fn(p,claimed)
            try: restore(p,claimed,target)
            except (ValueError,FileNotFoundError):
                require(not target.exists(),'invalid input created output');negatives.append(label)
            else: raise AssertionError('accepted '+label)
    key=m['variants']['bike']['chunks'][0]
    def corrupt(p,d):
        f=p/key;raw=bytearray(f.read_bytes());raw[-1]^=1;f.write_bytes(raw);return d
    def missing(p,d): (p/key).unlink();return d
    def extra(p,d): (p/'extra').write_bytes(b'x');return d
    def symlink(p,d):
        f=p/key;f.unlink();f.symlink_to(bundle/key);return d
    reject('wrong manifest digest',lambda p,d:'0'*64)
    reject('corrupt leaf',corrupt);reject('missing leaf',missing);reject('extra resource',extra);reject('symlink resource',symlink)
    reject('release flag',None,lambda v:v.__setitem__('release_authorized',True))
    reject('duplicate leaf',None,lambda v:v['variants']['bike']['chunks'].__setitem__(1,key))
    reject('reordered chunks',None,lambda v:v['variants']['left']['chunks'].reverse())
    reject('substituted pose suffix',None,lambda v:v['variants']['left']['chunks'].__setitem__(-1,v['variants']['right']['chunks'][-1]))
    reject('changed pivot',None,lambda v:v['variants']['left']['header']['nodes'][0]['translation'].__setitem__(0,0.2))
    reject('wrong declared length',None,lambda v:v['resources'][key].__setitem__('bytes',1))
    reject('path traversal resource key',None,lambda v:v['resources'].__setitem__('../other',v['resources'].pop(key)))
    report={'scope':'offline diagnostic, not city schema or runtime admission','manifest_sha256':digest,'restored_sha256':result,'variants':comparisons,'bundle_bytes':sum(p.stat().st_size for p in bundle.iterdir()),'separate_glb_bytes':sum(p.stat().st_size for p in (output/'restored').iterdir()),'resources':len(m['resources']),'negative_checks':negatives,'source_free_stdlib_restore':True,'renderer':'NOT_RUN','release_authorized':False}
    (output/'receipt.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','receipt','parts','poses','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.source,a.receipt,a.parts,a.poses,a.output)
