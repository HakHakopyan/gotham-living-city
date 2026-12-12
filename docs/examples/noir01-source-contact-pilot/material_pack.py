"""Offline constant-PBR packing of a pinned authored static GLB; not a GRAC importer."""
import argparse
import copy
import hashlib
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw):
    magic, version, length, size, kind = struct.unpack_from('<4sIII4s', raw)
    if (magic, version, length, kind) != (b'glTF', 2, len(raw), b'JSON'):
        raise ValueError('invalid GLB')
    doc = json.loads(raw[20:20+size])
    count, tag = struct.unpack_from('<I4s', raw, 20+size)
    if tag != b'BIN\0' or 28+size+count != len(raw):
        raise ValueError('invalid binary chunk')
    if len(doc['buffers']) != 1 or 'uri' in doc['buffers'][0]:
        raise ValueError('expected one embedded buffer')
    return doc, raw[28+size:28+size+doc['buffers'][0]['byteLength']]


def encode(doc, data):
    j = json.dumps(doc, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    j += b' ' * (-len(j) % 4)
    b = bytes(data) + b'\0' * (-len(data) % 4)
    return struct.pack('<4sII', b'glTF', 2, 28+len(j)+len(b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(b), b'BIN\0') + b


def accessor(doc, data, idx, kind, components):
    a = doc['accessors'][idx]
    v = doc['bufferViews'][a['bufferView']]
    dtype = {5126:'<f4', 5123:'<u2', 5125:'<u4', 5121:'u1'}[a['componentType']]
    if a['type'] != kind or 'sparse' in a or a.get('normalized') or 'byteStride' in v:
        raise ValueError('unsupported accessor')
    return np.frombuffer(data, dtype=dtype, count=a['count']*components, offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,components)


def append_view(doc, data, raw, target=None):
    data.extend(b'\0' * (-len(data)%4))
    v = {'buffer':0, 'byteOffset':len(data), 'byteLength':len(raw)}
    if target is not None:
        v['target'] = target
    doc['bufferViews'].append(v)
    data.extend(raw)
    return len(doc['bufferViews'])-1


def srgb_to_linear(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4


def encode_color(v):
    s = 12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055
    return min(255, max(0, math.ceil(s*255)))


def pixels(rgb):
    f = io.BytesIO()
    Image.new('RGB',(4,4),tuple(rgb)).save(f,format='PNG',compress_level=9)
    return f.getvalue()


def projection(pos, idx):
    # Choose the least degenerate of fixed local-space orthogonal projections.
    tri = pos[idx.reshape(-1,3)].astype(np.float64)
    crosses = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area = np.linalg.norm(crosses,axis=1)
    valid = area > 1e-14
    if not valid.any():
        raise ValueError('no nondegenerate source triangles')
    best = None
    for x in range(-2,3):
        for y in range(-2,3):
            for z in range(-2,3):
                n = np.array([x,y,z],dtype=np.float64)
                if not n.any():
                    continue
                n /= np.linalg.norm(n)
                score = np.min(np.abs(crosses[valid]@n)/area[valid])
                if best is None or score > best[0]:
                    best = (score,n)
    n = best[1]
    u = np.cross(n,np.eye(3)[np.argmin(np.abs(n))]); u /= np.linalg.norm(u)
    v = np.cross(n,u)
    xy = pos.astype(np.float64) @ np.stack([u,v],axis=1)
    span = np.ptp(xy,axis=0)
    if min(span) <= 0:
        raise ValueError('degenerate projection bounds')
    uv = ((xy-xy.min(axis=0))/span*.98+.01).astype('<f4')
    t = uv[idx.reshape(-1,3)].astype(np.float64)
    a,b = t[:,1]-t[:,0], t[:,2]-t[:,0]
    bad = int(np.sum(np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])[valid] <= 1e-12))
    if bad:
        raise ValueError('degenerate generated UV triangles')
    return uv, {'source_degenerate_triangles':int((~valid).sum()),'uv_degenerate_nondegenerate_source':bad,'projection_normal':n.tolist(),'min_projected_area_ratio':float(best[0])}


def pack(raw, expected):
    if sha(raw) != expected:
        raise ValueError('source digest mismatch')
    source, original = parse(raw)
    if any(source.get(k) for k in ('images','textures','animations','skins','extensions','extensionsUsed','extensionsRequired')):
        raise ValueError('only static constant-PBR source supported')
    doc = copy.deepcopy(source); data = bytearray(original)
    doc['images'] = []; doc['textures'] = []
    maps = {}; rows = []
    def texture(name, rgb):
        raw = pixels(rgb); maps[name] = raw
        doc['images'].append({'name':name,'mimeType':'image/png','bufferView':append_view(doc,data,raw)})
        doc['textures'].append({'source':len(doc['images'])-1})
        return {'index':len(doc['textures'])-1}
    for i, m in enumerate(doc['materials']):
        if set(m)-{'name','doubleSided','pbrMetallicRoughness'}:
            raise ValueError('unsupported material semantics')
        p = m['pbrMetallicRoughness']
        if set(p)!={'baseColorFactor','roughnessFactor','metallicFactor'} or p['baseColorFactor'][3]!=1:
            raise ValueError('expected opaque constant PBR')
        c=p['baseColorFactor'][:3]; r=p['roughnessFactor']; metal=p['metallicFactor']
        if not all(math.isfinite(x) and 0<=x<=1 for x in [*c,r,metal]):
            raise ValueError('invalid PBR range')
        albedo=[encode_color(x) for x in c]; orm=[255,math.ceil(r*255),math.ceil(metal*255)]
        def residual(value, tex):
            return value/tex if tex else 0.
        p['baseColorTexture']=texture(f'{i:02d}-albedo.png',albedo)
        p['baseColorFactor']=[residual(x,srgb_to_linear(t/255)) for x,t in zip(c,albedo)]+[1.]
        p['metallicRoughnessTexture']=texture(f'{i:02d}-orm.png',orm)
        p['roughnessFactor']=residual(r,orm[1]/255)
        p['metallicFactor']=residual(metal,orm[2]/255)
        # No normal texture is invented or enabled: authored vertex normals remain authoritative.
    for mi,m in enumerate(doc['meshes']):
        for pi,p in enumerate(m['primitives']):
            a=p['attributes']
            if 'TEXCOORD_0' in a:
                continue
            if p.get('mode',4)!=4 or 'indices' not in p:
                raise ValueError('expected indexed triangles')
            pos=accessor(source,original,a['POSITION'],'VEC3',3)
            idx=accessor(source,original,p['indices'],'SCALAR',1)
            uv, info=projection(pos,idx)
            view=append_view(doc,data,uv.tobytes(),34962)
            doc['accessors'].append({'bufferView':view,'componentType':5126,'count':len(uv),'type':'VEC2'})
            a['TEXCOORD_0']=len(doc['accessors'])-1
            rows.append({'mesh':mi,'primitive':pi,'vertices':len(uv),**info})
    doc['buffers'][0]['byteLength']=len(data)
    out=encode(doc,data)
    return out, maps, rows


def verify(source_raw, packed_raw):
    s, original=parse(source_raw); d, data=parse(packed_raw)
    if data[:len(original)]!=original or d['nodes']!=s['nodes'] or d['scenes']!=s['scenes'] or d['scene']!=s['scene']:
        raise ValueError('source geometry, hierarchy or pivots changed')
    for key in ('accessors','bufferViews'):
        if d[key][:len(s[key])]!=s[key]:
            raise ValueError('source buffer metadata changed')
    if len(d['meshes'])!=len(s['meshes']) or len(d['materials'])!=len(s['materials']):
        raise ValueError('source inventory changed')
    surfaces=triangles=added=0; error=0.
    for sm,dm in zip(s['meshes'],d['meshes']):
        if len(sm['primitives'])!=len(dm['primitives']):
            raise ValueError('surface inventory changed')
        for sp,dp in zip(sm['primitives'],dm['primitives']):
            surfaces+=1; triangles+=s['accessors'][sp['indices']]['count']//3
            a=copy.deepcopy(dp)
            if 'TEXCOORD_0' not in sp['attributes']:
                idx=a['attributes'].pop('TEXCOORD_0'); added+=1
                uv=accessor(d,data,idx,'VEC2',2)
                if len(uv)!=s['accessors'][sp['attributes']['POSITION']]['count'] or not np.isfinite(uv).all() or uv.min()<0 or uv.max()>1:
                    raise ValueError('invalid generated UV')
                pos=accessor(s,original,sp['attributes']['POSITION'],'VEC3',3)
                indices=accessor(s,original,sp['indices'],'SCALAR',1)
                expected,_=projection(pos,indices)
                if not np.array_equal(uv,expected):
                    raise ValueError('generated UV mismatch')
            if a!=sp:
                raise ValueError('source primitive changed')
    def read_texture(t):
        v=d['bufferViews'][d['images'][d['textures'][t['index']]['source']]['bufferView']]
        with Image.open(io.BytesIO(data[v['byteOffset']:v['byteOffset']+v['byteLength']])) as im:
            im.load()
            if im.format!='PNG' or im.mode!='RGB' or im.size!=(4,4) or any(lo!=hi for lo,hi in im.getextrema()):
                raise ValueError('invalid constant texture')
            return im.getpixel((0,0))
    for sm,dm in zip(s['materials'],d['materials']):
        if {k:v for k,v in sm.items() if k!='pbrMetallicRoughness'}!={k:v for k,v in dm.items() if k!='pbrMetallicRoughness'}:
            raise ValueError('material identity or culling changed')
        sp=sm['pbrMetallicRoughness']; dp=dm['pbrMetallicRoughness']
        rgb=read_texture(dp['baseColorTexture']); orm=read_texture(dp['metallicRoughnessTexture'])
        if orm[0]!=255 or dp['baseColorFactor'][3]!=1:
            raise ValueError('unexpected material semantics')
        actual=[srgb_to_linear(x/255)*y for x,y in zip(rgb,dp['baseColorFactor'])]+[orm[1]/255*dp['roughnessFactor'],orm[2]/255*dp['metallicFactor']]
        target=sp['baseColorFactor'][:3]+[sp['roughnessFactor'],sp['metallicFactor']]
        error=max(error,max(abs(a-b) for a,b in zip(actual,target)))
    if error>1e-12:
        raise ValueError('linear PBR values changed')
    return {'surfaces':surfaces,'triangles':triangles,'generated_uv_surfaces':added,'materials':len(d['materials']),'images':len(d['images']),'max_linear_pbr_error':error,'source_binary_prefix_preserved':True,'nodes_and_culling_preserved':True}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source',type=Path); p.add_argument('expected_sha256'); p.add_argument('out',type=Path); a=p.parse_args()
    raw=a.source.read_bytes(); packed,maps,uv=pack(raw,a.expected_sha256)
    receipt=verify(raw,packed); receipt.update(source_sha256=sha(raw),packed_sha256=sha(packed),maps={k:sha(v) for k,v in maps.items()},generated_uv=uv,scope='offline_constant_pbr_candidate',prepared_handoff='BLOCKED_CAPABILITY',godot='NOT_RUN',art='REWORK')
    a.out.mkdir(exist_ok=False); (a.out/'asset.glb').write_bytes(packed)
    for name,b in maps.items(): (a.out/name).write_bytes(b)
    (a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print(json.dumps(receipt,sort_keys=True))


if __name__=='__main__':
    main()
