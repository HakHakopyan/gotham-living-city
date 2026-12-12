"""Exact private-input regression; no renderer or device claims."""
import argparse
import copy
import json
from pathlib import Path
import tempfile
import numpy as np
from audit import GLB, require, sha
from bind_prepared import bind, pose
from recompose import encode


def axis_matrix(axis, angle):
    x,y,z = axis; a = np.radians(angle)
    k = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+np.sin(a)*k+(1-np.cos(a))*(k@k)


def run(source, receipt, digest, parts, output):
    original = GLB(source)
    d,b = bind(source,receipt,digest,parts)
    require(encode(d,b) == encode(*bind(source,receipt,digest,parts)), 'nondeterministic binding')
    output.mkdir(exist_ok=False)
    base = output/'bound.glb'; base.write_bytes(encode(d,b))
    actual = GLB(base)
    require(actual.parent == original.parent and set(actual.nodes) == set(original.nodes), 'hierarchy differs')
    require(all(np.array_equal(actual.local[n],original.local[n]) for n in actual.nodes), 'rest pivot differs')
    local = {n:original.surfaces(n) for n in original.nodes}
    triangles = sum(len(a['POSITION']) for surfaces in local.values() for _,a in surfaces.values())
    require(triangles == 25091, 'pilot triangle inventory')
    max_position = max_normal = 0.0; snapshots = {}
    for i in range(49):
        angle = 15*np.sin(2*np.pi*i/48); spin = 360*i/48
        transforms = copy.deepcopy(original.local)
        posed = d
        for name,value,axis in [('Fork',angle,[0,1,0]),('Wheel_Front',spin,[1,0,0]),('Wheel_Rear',spin,[1,0,0])]:
            posed = pose(posed,name,value,axis)
            transforms[name][:3,:3] = transforms[name][:3,:3]@axis_matrix(axis,value)
        expected = {}
        def world(name):
            if name not in expected:
                expected[name] = world(original.parent[name])@transforms[name] if name in original.parent else transforms[name]
            return expected[name]
        f = output/'sample.glb'; f.write_bytes(encode(posed,b)); sample = GLB(f)
        for name in sample.nodes:
            wt = world(name); gt = sample.world[name]
            require(np.allclose(wt,gt,rtol=0,atol=2e-14), 'world transform mismatch')
            surfaces = sample.surfaces(name)
            for label,(_,a) in local[name].items():
                _,v = surfaces[label]
                require(set(a)==set(v) and all(np.array_equal(a[k],v[k]) for k in a), 'local attribute changed')
                pa = a['POSITION']@wt[:3,:3].T+wt[:3,3]; pb = v['POSITION']@gt[:3,:3].T+gt[:3,3]
                na = a['NORMAL']@wt[:3,:3].T; nb = v['NORMAL']@gt[:3,:3].T
                max_position = max(max_position,float(np.max(np.abs(pa-pb))))
                max_normal = max(max_normal,float(np.max(np.abs(na-nb))))
        if i in (0,12,36):
            target = output/f'pose-{i:02d}.glb'; target.write_bytes(f.read_bytes()); snapshots[target.name] = sha(target.read_bytes())
    f.unlink()
    require(max_position<2e-14 and max_normal<2e-14, 'world parity')
    rejected = []
    def reject(label,fn):
        try: fn()
        except (ValueError,FileNotFoundError): rejected.append(label)
        else: raise AssertionError('accepted '+label)
    reject('wrong receipt hash',lambda:bind(source,receipt,'0'*64,parts))
    reject('wrong source',lambda:bind(base,receipt,digest,parts))
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp); changed=t/'receipt.json'; raw=json.loads(receipt.read_bytes())
        def mutation(label,modify):
            value=copy.deepcopy(raw);modify(value);changed.write_text(json.dumps(value));reject(label,lambda:bind(source,changed,sha(changed.read_bytes()),parts))
        mutation('changed pivot',lambda r:r['source_hierarchy'][0]['translation'].__setitem__(0,0.1))
        mutation('duplicate group',lambda r:r['groups'].append(r['groups'][0]))
        mutation('changed resource hash',lambda r:r['groups'][0].__setitem__('glb_sha256','0'*64))
        mutation('changed surface count',lambda r:r['groups'][0].__setitem__('surfaces',99))
        mutation('release flag',lambda r:r.__setitem__('release_authorized',True))
        reject('missing part',lambda:bind(source,receipt,digest,t))
    report=dict(source_sha256=original.sha,part_receipt_sha256=digest,bound_sha256=sha(base.read_bytes()),groups=len(actual.nodes),triangles=triangles,pose_samples=49,max_world_position_error_m=max_position,max_world_normal_component_error=max_normal,snapshot_sha256=snapshots,negative_checks=rejected,renderer='NOT_RUN',release_authorized=False)
    (output/'receipt.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','receipt'):p.add_argument(name,type=Path)
    p.add_argument('receipt_sha');p.add_argument('parts',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.source,a.receipt,a.receipt_sha,a.parts,a.output)
