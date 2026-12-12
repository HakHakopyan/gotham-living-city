"""Recompose exact motorcycle source + three actual static skin meshes, diagnostic only.
No Blender rebake, no engine/runtime admission, no texture synthesis or new compiler.
"""
import argparse
import copy
import hashlib
import json
import math
import struct
from pathlib import Path

BIKE = 'a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134'
RIG = 'd6f3b64cab629f6ddca9ba063811aeffd3663a8a4e49ade47cd9505dc2bbd70f'
POSES = {
    'left': '04ad5e8c30462284a9de868151223feb34bba73ee7dde503b4b3dd9db50254a5',
    'centre': 'c8de442cf3b8d06c82a7ab59d9e48de0c36dd11b50a988434a9c699f6a5f4676',
    'right': '2d2e04c752d13f674b1a1f0a0ca7c788bd3bd7e480c47373555f16124a5276bf',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, digest=None):
    raw = Path(path).read_bytes()
    require(digest is None or sha(raw) == digest, 'input digest mismatch')
    require(28 <= len(raw) <= 64 * 1024**2, 'invalid size')
    magic, version, size, n, tag = struct.unpack_from('<4sIII4s', raw)
    require((magic, version, size, tag) == (b'glTF', 2, len(raw), b'JSON') and 28+n <= len(raw), 'invalid header')
    m, tag = struct.unpack_from('<I4s', raw, 20+n)
    require(tag == b'BIN\0' and 28+n+m == len(raw), 'invalid binary chunk')
    d = json.loads(raw[20:20+n]); b = raw[28+n:]
    require(d['buffers'] == [{'byteLength': len(b)}], 'unsupported buffer')
    return d, b


def encode(d, b):
    d['buffers'][0]['byteLength'] = len(b)
    s = json.dumps(d, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    s += b' ' * (-len(s) % 4)
    require(len(b) % 4 == 0, 'unaligned buffer')
    return struct.pack('<4sIII4s', b'glTF', 2, 28+len(s)+len(b), len(s), b'JSON') + s + struct.pack('<I4s', len(b), b'BIN\0') + b


def names(d):
    n = {x['name']: x for x in d['nodes']}
    require(len(n) == len(d['nodes']), 'duplicate node name')
    return n


def recompose(base, source_bytes, rig, pose, pose_bytes, angle):
    # Scope is explicit: these exact untextured static snapshots only.
    fields = {'asset','scene','scenes','nodes','materials','meshes','accessors','bufferViews','buffers'}
    require(set(base) == fields and set(pose) == fields, 'unsupported payload semantics')
    d = copy.deepcopy(base); binary = bytearray(source_bytes)
    src_nodes, posed_nodes = names(base), names(pose)
    skin_names = {'Fit_'+n['name'] for n in rig['nodes'] if 'mesh' in n and 'skin' in n}
    require(len(skin_names) == 3 and set(posed_nodes)-set(src_nodes)-skin_names == {'Fit_Icosphere'}, 'unexpected pose inventory')
    require(all(x in posed_nodes for x in skin_names|set(src_nodes)), 'missing mesh')
    # Right-multiply source quaternion by the intended local +Y steering rotation.
    x,y,z,w = src_nodes['Fork']['rotation']; s = math.sin(math.radians(angle)/2); c = math.cos(math.radians(angle)/2)
    target = [x*c-z*s, y*c+w*s, z*c+x*s, w*c-y*s]
    q = posed_nodes['Fork']['rotation']; err = min(max(abs(a-b) for a,b in zip(target,q)),max(abs(a+b) for a,b in zip(target,q)))
    require(err < 1e-6, 'fork rotation mismatch')
    names(d)['Fork']['rotation'] = target
    views, accessors, materials = {}, {}, {}
    def append_view(i):
        if i not in views:
            v=copy.deepcopy(pose['bufferViews'][i]); off=v.get('byteOffset',0); size=v['byteLength']
            require(v['buffer']==0 and 0<=off<=off+size<=len(pose_bytes), 'invalid rider view')
            views[i]=len(d['bufferViews']); v['byteOffset']=len(binary)
            binary.extend(pose_bytes[off:off+size]);binary.extend(b'\0'*(-len(binary)%4));d['bufferViews'].append(v)
        return views[i]
    def append_accessor(i):
        if i not in accessors:
            a=copy.deepcopy(pose['accessors'][i]);require('bufferView' in a and 'sparse' not in a,'unsupported accessor')
            a['bufferView']=append_view(a['bufferView']);accessors[i]=len(d['accessors']);d['accessors'].append(a)
        return accessors[i]
    def append_material(i):
        if i not in materials:
            mat=copy.deepcopy(pose['materials'][i]);require(set(mat)<={'name','doubleSided','pbrMetallicRoughness'} and set(mat.get('pbrMetallicRoughness',{}))<={'baseColorFactor','metallicFactor','roughnessFactor'},'unsupported rider material')
            materials[i]=len(d['materials']);d['materials'].append(mat)
        return materials[i]
    for name in sorted(skin_names):
        node=copy.deepcopy(posed_nodes[name]);require(set(node)<={'name','mesh','translation','rotation','scale','extras'},'unsupported rider node')
        mesh=copy.deepcopy(pose['meshes'][node['mesh']]);require(set(mesh)<={'name','primitives'},'unsupported rider mesh')
        for p in mesh['primitives']:
            require(set(p)<={'attributes','indices','material','mode'} and p.get('mode',4)==4,'unsupported rider primitive')
            p['attributes']={k:append_accessor(v) for k,v in p['attributes'].items()};p['indices']=append_accessor(p['indices'])
            if 'material' in p:p['material']=append_material(p['material'])
        node['mesh']=len(d['meshes']);d['meshes'].append(mesh)
        d['scenes'][d['scene']]['nodes'].append(len(d['nodes']));d['nodes'].append(node)
    return encode(d, binary)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('bike');ap.add_argument('rider',type=Path);ap.add_argument('out',type=Path);args=ap.parse_args()
    base,b=read(args.bike,BIKE);rig,_=read(args.rider/'rider-neutral.glb',RIG);args.out.mkdir(exist_ok=False)
    for label,angle in zip(POSES,(-15,0,15)):
        pose,pb=read(args.rider/f'fit-static-{label}.glb',POSES[label]);raw=recompose(base,b,rig,pose,pb,angle)
        (args.out/f'fit-static-{label}.glb').write_bytes(raw);print(label,sha(raw),len(raw))


if __name__ == '__main__':
    main()
