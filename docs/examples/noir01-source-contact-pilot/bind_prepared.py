"""Diagnostic: bind immutable prepared static GLBs to a verified source hierarchy.
No geometry generation, source binary publication, or production admission.
"""
import argparse
import copy
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from audit import GLB, require, sha
from recompose import encode

FIELDS = {'asset','scene','scenes','nodes','materials','meshes','accessors','bufferViews','buffers'}


def bind(source, receipt_path, receipt_sha, directory):
    raw = receipt_path.read_bytes()
    require(sha(raw) == receipt_sha, 'receipt digest mismatch')
    receipt = json.loads(raw)
    src = GLB(source)
    require(set(src.d) == FIELDS and src.sha == receipt['source_sha256'], 'source identity or semantics')
    require(receipt['source_hierarchy'] == src.d['nodes'] and receipt['material_and_triangle_parity'] is True and receipt['release_authorized'] is False, 'hierarchy or receipt scope')
    rows = {r['name']:r for r in receipt['groups']}
    require(len(rows) == len(receipt['groups']) and set(rows) == set(src.nodes), 'group inventory')
    roots = receipt['cold']['roots']
    require(roots == receipt['warm']['roots'] and len(roots) == len(rows) and len(set(roots.values())) == len(rows), 'prepared root inventory')
    keys = {v:k for k,v in roots.items()}
    require(set(keys) == {r['prepared_sha256'] for r in rows.values()}, 'prepared identity coverage')
    d = {k:copy.deepcopy(src.d[k]) for k in ('scene','scenes','nodes')}
    d.update(asset={'version':'2.0','generator':'Gotham prepared group binding diagnostic'}, buffers=[{}], meshes=[], accessors=[], bufferViews=[], materials=[])
    binary = bytearray()
    for node in d['nodes']:
        name = node['name']; row = rows[name]; key = keys[row['prepared_sha256']]
        require(len(key) == 64 and all(c in '0123456789abcdef' for c in key), 'unsafe recipe key')
        part = GLB(directory/(key+'.glb'))
        require(part.sha == row['glb_sha256'] and set(part.d) == FIELDS, 'part digest or semantics')
        require(len(part.d['scenes']) == 1 and part.d['scene'] == 0 and sorted(part.d['scenes'][0]['nodes']) == list(range(len(part.nodes))), 'nonflat part scene')
        expected = src.surfaces(name); actual = {}
        primitives = []
        va, aa, ma = (len(d[k]) for k in ('bufferViews','accessors','materials'))
        for pnode in part.d['nodes']:
            require(set(pnode) == {'name','mesh'}, 'nonidentity prepared node')
            for label, surface in part.surfaces(pnode['name']).items():
                require(label not in actual, 'duplicate part surface')
                actual[label] = surface
            for p in copy.deepcopy(part.d['meshes'][pnode['mesh']]['primitives']):
                require(set(p) <= {'attributes','indices','material','mode'} and p.get('mode',4) == 4, 'unsupported primitive')
                p['attributes'] = {k:v+aa for k,v in p['attributes'].items()}
                p['indices'] += aa; p['material'] += ma; primitives.append(p)
        require(set(actual) == set(expected) and len(actual) == row['surfaces'], 'surface inventory')
        count = absent = 0
        for label,(mat,attrs) in expected.items():
            m,a = actual[label]
            require({**mat,'emissiveFactor':[0,0,0]} == m, 'material parity')
            require(set(a) == set(attrs) and all(np.array_equal(a[k],v) for k,v in attrs.items()), 'attribute parity')
            count += len(a['POSITION']); absent += int('TEXCOORD_0' not in a)
        require((count,absent) == (row['triangles'],row['uv_absent_surfaces']), 'triangle inventory')
        for v in copy.deepcopy(part.d['bufferViews']):
            require(v['buffer'] == 0, 'external buffer')
            v['byteOffset'] = v.get('byteOffset',0)+len(binary); d['bufferViews'].append(v)
        for a in copy.deepcopy(part.d['accessors']):
            require('sparse' not in a and 'bufferView' in a, 'unsupported accessor')
            a['bufferView'] += va; d['accessors'].append(a)
        d['materials'].extend(copy.deepcopy(part.d['materials']))
        binary.extend(part.b); binary.extend(b'\0'*(-len(binary)%4))
        node['mesh'] = len(d['meshes']); d['meshes'].append({'name':name,'primitives':primitives})
    return d, binary


def pose(d, joint, degrees, axis):
    result = copy.deepcopy(d)
    n, = [n for n in result['nodes'] if n['name'] == joint]
    q = Rotation.from_quat(n.get('rotation',[0,0,0,1]))
    n['rotation'] = (q*Rotation.from_rotvec(np.radians(degrees)*np.asarray(axis))).as_quat().tolist()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source','receipt'): p.add_argument(name,type=Path)
    p.add_argument('receipt_sha'); p.add_argument('parts',type=Path); p.add_argument('output',type=Path)
    a = p.parse_args(); d,b = bind(a.source,a.receipt,a.receipt_sha,a.parts)
    with a.output.open('xb') as f: f.write(encode(d,b))
    print(sha(a.output.read_bytes()))


if __name__ == '__main__': main()
