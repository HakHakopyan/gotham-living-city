"""Offline, read-only intake for licensed, self-contained glTF 2.0 sources.

This is an inventory/route gate, not a glTF conformance validator or an art,
license, prepared-resource, or runtime acceptance decision.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

ALLOWED_LICENSES = {'CC0-1.0', 'CC-BY-4.0'}
MAX_BYTES = 64 * 1024 * 1024
MAX_OBJECTS = 100000
MAX_NUMERIC_VALUES = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(root, rel, digest):
    require(isinstance(rel, str) and rel and '\\' not in rel, 'invalid path')
    p = Path(rel)
    require(not p.is_absolute() and '..' not in p.parts, 'unsafe path')
    q = root / p
    require(not any((root / Path(*p.parts[:i])).is_symlink()
                    for i in range(1, len(p.parts) + 1)), 'symlink forbidden')
    require(q.resolve().is_relative_to(root.resolve()) and q.is_file(), 'missing source')
    require(q.stat().st_size <= MAX_BYTES, 'source exceeds size budget')
    data = q.read_bytes()
    require(len(data) <= MAX_BYTES and sha(data) == digest, 'digest mismatch')
    return data


def index(items, i, name):
    require(type(i) is int and 0 <= i < len(items), 'invalid ' + name)
    return items[i]


def inspect_glb(raw):
    require(20 <= len(raw) <= MAX_BYTES, 'GLB size')
    magic, version, size = struct.unpack_from('<4sII', raw)
    require((magic, version, size) == (b'glTF', 2, len(raw)), 'GLB header')
    chunks = []
    off = 12
    while off < len(raw):
        require(off + 8 <= len(raw), 'chunk header')
        n, kind = struct.unpack_from('<I4s', raw, off)
        off += 8
        require(n % 4 == 0 and off + n <= len(raw), 'chunk bounds')
        chunks.append((kind, raw[off:off+n]))
        off += n
        require(len(chunks) <= 2, 'unsupported chunks')
    require([k for k, _ in chunks] == [b'JSON', b'BIN\0'], 'embedded BIN required')
    d = json.loads(chunks[0][1].decode('utf-8'))
    require(d.get('asset', {}).get('version') == '2.0', 'asset version')
    require(not d.get('extensionsRequired'), 'required extension needs offline conversion')
    b = chunks[1][1]
    buffers = d.get('buffers', [])
    require(len(buffers) == 1 and 'uri' not in buffers[0], 'external buffer')
    declared = buffers[0]['byteLength']
    require(type(declared) is int and 0 < declared <= len(b) <= declared + 3, 'BIN length')
    views, acc, meshes, nodes, skins, animations = [d.get(k, []) for k in
        ('bufferViews', 'accessors', 'meshes', 'nodes', 'skins', 'animations')]
    require(all(isinstance(x, list) and len(x) <= MAX_OBJECTS for x in
                (views, acc, meshes, nodes, skins, animations)), 'inventory budget')
    require(meshes and nodes, 'empty model')
    for v in views:
        start, length = v.get('byteOffset', 0), v['byteLength']
        require(v['buffer'] == 0 and type(start) is int and type(length) is int and
                start >= 0 and length > 0 and start + length <= declared, 'view bounds')
    for image in d.get('images', []):
        require('uri' not in image, 'external image')
        index(views, image.get('bufferView'), 'image view')
    sizes = {5120:1, 5121:1, 5122:2, 5123:2, 5125:4, 5126:4}
    widths = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT4':16}
    for a in acc:
        require('sparse' not in a, 'sparse accessor needs offline conversion')
        v = index(views, a.get('bufferView'), 'accessor view')
        require(a.get('componentType') in sizes and a.get('type') in widths, 'accessor format')
        unit = sizes[a['componentType']] * widths[a['type']]
        start, count, stride = a.get('byteOffset', 0), a['count'], v.get('byteStride', unit)
        require(all(type(x) is int for x in (start, count, stride)) and count > 0 and
                start >= 0 and stride >= unit and start + (count-1)*stride + unit <= v['byteLength'],
                'accessor bounds')
    triangles = 0
    primitives = 0
    for m in meshes:
        require(m.get('primitives'), 'empty mesh')
        for p in m['primitives']:
            require(not p.get('extensions') and p.get('mode', 4) == 4, 'unsupported primitive')
            attrs = p['attributes']
            pos = index(acc, attrs.get('POSITION'), 'position')
            require(pos['type'] == 'VEC3' and pos['componentType'] == 5126, 'position format')
            require(all(index(acc, a, 'attribute')['count'] == pos['count'] for a in attrs.values()),
                    'attribute count')
            if 'indices' in p:
                a = index(acc, p['indices'], 'indices')
                require(a['type'] == 'SCALAR' and a['componentType'] in (5121,5123,5125), 'index format')
                v = views[a['bufferView']]
                require('byteStride' not in v, 'strided indices')
                start = v.get('byteOffset',0) + a.get('byteOffset',0)
                fmt = {5121:'B',5123:'H',5125:'I'}[a['componentType']]
                n = a['count']
                end = start + n*sizes[a['componentType']]
                require(all(x[0] < pos['count'] for x in struct.iter_unpack('<'+fmt, memoryview(b)[start:end])), 'index range')
            else:
                n = pos['count']
            require(n % 3 == 0, 'triangle count')
            triangles += n//3
            primitives += 1
    parents = {}
    for i, node in enumerate(nodes):
        if 'mesh' in node: index(meshes, node['mesh'], 'mesh')
        if 'skin' in node:
            index(skins, node['skin'], 'skin')
            m = index(meshes, node.get('mesh'), 'skinned mesh')
            require(all({'JOINTS_0','WEIGHTS_0'} <= p['attributes'].keys() for p in m['primitives']), 'skin attributes')
        for child in node.get('children', []):
            index(nodes, child, 'child')
            require(child not in parents, 'multiple parents')
            parents[child] = i
    done = set()
    for i in range(len(nodes)):
        seen = set()
        while i not in done:
            require(i not in seen, 'node cycle')
            seen.add(i)
            if i not in parents: break
            i = parents[i]
        done.update(seen)
    for skin in skins:
        joints = skin['joints']
        require(joints and len(set(joints)) == len(joints), 'invalid joints')
        for j in joints: index(nodes, j, 'joint')
        if 'inverseBindMatrices' in skin:
            a = index(acc, skin['inverseBindMatrices'], 'inverse bind')
            require(a['type'] == 'MAT4' and a['componentType'] == 5126 and a['count'] == len(joints), 'inverse bind format')
    # Inspect the actual decoded data, not only accessor metadata. Bound work
    # even when malicious accessors/nodes repeatedly alias the same bytes.
    remaining = MAX_NUMERIC_VALUES
    formats = {5120:'b', 5121:'B', 5122:'h', 5123:'H', 5125:'I', 5126:'f'}

    def spend(n):
        nonlocal remaining
        remaining -= n
        require(remaining >= 0, 'numeric inspection budget')

    def rows(i):
        a = acc[i]
        v = views[a['bufferView']]
        width = widths[a['type']]
        fmt = struct.Struct('<' + formats[a['componentType']] * width)
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride', fmt.size)
        spend(a['count'] * width)
        for k in range(a['count']):
            yield fmt.unpack_from(b, start + k * stride)

    float_values = 0
    for i, a in enumerate(acc):
        if a['componentType'] == 5126:
            require(not a.get('normalized', False), 'normalized float accessor')
            require(all(math.isfinite(x) for row in rows(i) for x in row), 'nonfinite accessor')
            float_values += a['count'] * widths[a['type']]

    skin_checks = set()
    skin_vertices = 0
    for node in nodes:
        if 'skin' not in node:
            continue
        joint_count = len(skins[node['skin']]['joints'])
        for p in meshes[node['mesh']]['primitives']:
            attrs = p['attributes']
            joint_keys = {k for k in attrs if k.startswith('JOINTS_')}
            weight_keys = {k for k in attrs if k.startswith('WEIGHTS_')}
            nsets = len(joint_keys)
            require(joint_keys == {f'JOINTS_{i}' for i in range(nsets)} and
                    weight_keys == {f'WEIGHTS_{i}' for i in range(nsets)} and nsets > 0,
                    'unpaired skin influence sets')
            require(nsets <= 8, 'skin influence set budget')
            pairs = tuple((attrs[f'JOINTS_{i}'], attrs[f'WEIGHTS_{i}']) for i in range(nsets))
            key = (joint_count, pairs)
            if key in skin_checks:
                continue
            skin_checks.add(key)
            scales, tolerance = [], 1e-4
            for ji, wi in pairs:
                j, w = acc[ji], acc[wi]
                require(j['type'] == w['type'] == 'VEC4' and j['componentType'] in (5121, 5123)
                        and not j.get('normalized', False), 'joint accessor format')
                require((w['componentType'] == 5126 and not w.get('normalized', False)) or
                        (w['componentType'] in (5121, 5123) and w.get('normalized') is True),
                        'weight accessor format')
                scale = {5121:255, 5123:65535, 5126:1}[w['componentType']]
                scales.append(scale)
                if scale != 1:
                    tolerance += 2 / scale  # four independently rounded components
            streams = [zip(rows(ji), rows(wi)) for ji, wi in pairs]
            for influences in zip(*streams):
                total = 0.0
                for (joints, weights), scale in zip(influences, scales):
                    require(all(0 <= j < joint_count for j in joints), 'joint index range')
                    require(all(0 <= w <= scale for w in weights), 'skin weight range')
                    total += sum(weights) / scale
                require(total > 0 and abs(total-1) <= tolerance, 'skin weight sum')
                skin_vertices += 1

    checked_times = set()
    animation_channels = 0
    for anim in animations:
        for sampler in anim['samplers']:
            ti = sampler['input']
            a = index(acc, ti, 'animation input')
            index(acc, sampler['output'], 'animation output')
            require(a['type'] == 'SCALAR' and a['componentType'] == 5126, 'animation time format')
            require(sampler.get('interpolation', 'LINEAR') in ('LINEAR', 'STEP', 'CUBICSPLINE'),
                    'animation interpolation')
            if ti not in checked_times:
                last = -1.0
                for (t,) in rows(ti):
                    require(t >= 0 and t > last, 'animation time order')
                    last = t
                checked_times.add(ti)
        for channel in anim['channels']:
            sampler = index(anim['samplers'], channel['sampler'], 'animation sampler')
            target = channel['target']
            node = index(nodes, target.get('node'), 'animation target')
            path = target['path']
            factor = 3 if sampler.get('interpolation') == 'CUBICSPLINE' else 1
            expected = acc[sampler['input']]['count'] * factor
            a = acc[sampler['output']]
            if path == 'weights':
                mesh = index(meshes, node.get('mesh'), 'morph target mesh')
                counts = {len(p.get('targets', [])) for p in mesh['primitives']}
                require(len(counts) == 1 and next(iter(counts)) > 0, 'morph target count')
                expected *= next(iter(counts))
                kind = 'SCALAR'
            else:
                kind = {'translation':'VEC3', 'scale':'VEC3', 'rotation':'VEC4'}.get(path)
                require(kind is not None, 'unsupported animation target path')
            require(a['type'] == kind and a['componentType'] == 5126 and a['count'] == expected,
                    'animation output format/count')
            animation_channels += 1
    mesh_nodes = [i for i,n in enumerate(nodes) if 'mesh' in n]
    require(mesh_nodes, 'no mesh nodes')
    bound_skins = [i for i,n in enumerate(nodes) if 'skin' in n]
    return {'triangles':triangles,'primitives':primitives,'meshes':len(meshes),
            'mesh_nodes':mesh_nodes,'nodes':len(nodes),'skins':len(skins),
            'skinned_nodes':bound_skins,
            'numeric_checks':{'float_values':float_values,'unique_skin_bindings':len(skin_checks),
                              'skin_vertices':skin_vertices,'animation_channels':animation_channels},
            'animations':len(animations),'materials':len(d.get('materials',[])),
            'images':len(d.get('images',[])),'extensions_used':d.get('extensionsUsed',[])}


def intake(root, manifest):
    require(manifest.get('schema') == 1, 'manifest schema')
    rows = manifest['sources']
    require(isinstance(rows,list) and 0 < len(rows) <= 64, 'batch size')
    ids = set()
    results = []
    for row in rows:
        ident = row['id']
        require(isinstance(ident,str) and ident and ident not in ids, 'source identity')
        ids.add(ident)
        result = {'id':ident,'status':'BLOCKED_ASSET'}
        try:
            for k in ('creator','source_url','source_version','attribution'):
                require(isinstance(row[k],str) and row[k].strip(), 'missing provenance: '+k)
            licenses = row['license_ids']
            require(isinstance(licenses,list) and licenses and set(licenses)<=ALLOWED_LICENSES,
                    'license requires manual review')
            require(row.get('rights_review') == 'recorded_for_adaptation', 'rights review missing')
            read_pinned(root,row['license_file'],row['license_sha256'])
            raw = read_pinned(root,row['source_file'],row['source_sha256'])
            result.update(inspect_glb(raw))
            required = row['required_route']
            require(required in ('static','articulated','skinned'), 'unknown route')
            require(required != 'skinned' or result['skinned_nodes'], 'missing bound skin')
            require(required != 'static' or not (result['skins'] or result['animations']), 'static route would lose motion')
            require(required != 'articulated' or (not result['skins'] and len(result['mesh_nodes']) >= 2),
                    'missing separate mesh nodes for rigid articulation')
            if required == 'articulated':
                moving = row['moving_mesh_nodes']
                require(isinstance(moving,list) and moving and len(set(moving))==len(moving) and
                        all(type(i) is int and i in result['mesh_nodes'] for i in moving) and
                        len(moving)<len(result['mesh_nodes']), 'explicit moving-node selection required')
                result['moving_mesh_nodes'] = moving
            result.update(route=required,status='INTAKE_CANDIDATE',source_sha256=sha(raw),license_sha256=row['license_sha256'],
                          next_step='offline_authoring_and_prepared_contract_check')
        except (ValueError, KeyError, TypeError, AttributeError, OSError, struct.error) as exc:
            result['reason'] = str(exc)
        results.append(result)
    return {'schema':1,'scope':'source_intake_only','release_authorized':False,
            'art_accepted':False,'runtime_verified':False,'pivot_verified':False,'license_authenticated':False,'results':results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    a = p.parse_args()
    doc = intake(a.manifest.parent,json.loads(a.manifest.read_text()))
    print(json.dumps(doc,indent=2,sort_keys=True))
    return int(any(x['status']!='INTAKE_CANDIDATE' for x in doc['results']))


if __name__ == '__main__':
    raise SystemExit(main())
