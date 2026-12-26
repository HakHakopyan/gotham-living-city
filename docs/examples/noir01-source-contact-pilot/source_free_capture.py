"""Source-free reconstruction of the existing prepared/contact diagnostic.

This is a private capture-input receipt, NOT a new runtime or city package schema.
Authoring uses the existing verified GRAC binding; restore uses only pinned leaves,
pose suffixes and metadata. No Blender, Godot or original source needed at restore.
"""
import argparse
import copy
import json
from pathlib import Path
from recompose import encode, read, require, sha

PART_RECEIPT = '254f68ff782495b43654bf87fbd0cf4781360bbe41d4a26fe896ef56f0924801'
BOUND = '8490c51326c91ebdd69cc05d9629a9551f95121f5be1806b70d049d1aa5d421c'
POSES = {
    'left': '78dd6dc198032cadffaee4e54f29451fc900f8fea649be4875ed72c99602d350',
    'centre': '6f2e2f0dd6f46659e841e345a1550bbcf669d883ad47f0adb33a31dd6e73ee91',
    'right': 'd47154c22cf00b9eff1fc86d82638ce7787db2cfca9465491164897706c0ab1a',
}
LIMIT = 64 * 1024**2


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def is_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def raw_checked(path, digest, length=None):
    require(is_sha(digest) and not path.is_symlink() and path.is_file(), 'invalid resource identity/path')
    size = path.stat().st_size
    require(0 < size <= LIMIT and (length is None or size == length), 'resource length')
    raw = path.read_bytes()
    require(sha(raw) == digest, 'resource digest')
    return raw


def append_pose(base, binary, src, src_bin, posed, posed_bin):
    # The previously corrected pose snapshots contain the exact original bike prefix.
    require(posed_bin.startswith(src_bin), 'source geometry prefix changed')
    keys = ('meshes', 'materials', 'accessors', 'bufferViews')
    require(all(posed[k][:len(src[k])] == src[k] for k in keys), 'source metadata prefix changed')
    require(set(posed) == set(src) == set(base), 'unsupported snapshot fields')
    d = copy.deepcopy(base)
    delta = {k: len(base[k]) - len(src[k]) for k in keys}
    for i, node in enumerate(src['nodes']):
        target = posed['nodes'][i]
        require({k:v for k,v in target.items() if k != 'rotation'} == {k:v for k,v in node.items() if k != 'rotation'}, 'pose hierarchy changed')
        if 'rotation' in target:
            d['nodes'][i]['rotation'] = copy.deepcopy(target['rotation'])
        else:
            d['nodes'][i].pop('rotation', None)
    suffix = posed_bin[len(src_bin):]
    for view in copy.deepcopy(posed['bufferViews'][len(src['bufferViews']):]):
        off = view.get('byteOffset', 0)
        require(view['buffer'] == 0 and len(src_bin) <= off <= off + view['byteLength'] <= len(posed_bin), 'rider view outside suffix')
        view['byteOffset'] = off + len(binary) - len(src_bin)
        d['bufferViews'].append(view)
    for a in copy.deepcopy(posed['accessors'][len(src['accessors']):]):
        require('sparse' not in a and a['bufferView'] >= len(src['bufferViews']), 'cross-resource accessor')
        a['bufferView'] += delta['bufferViews']; d['accessors'].append(a)
    d['materials'].extend(copy.deepcopy(posed['materials'][len(src['materials']):]))
    for mesh in copy.deepcopy(posed['meshes'][len(src['meshes']):]):
        for p in mesh['primitives']:
            require(set(p) <= {'attributes','indices','material','mode'} and p.get('mode',4) == 4, 'unsupported rider primitive')
            require(min([p['indices'], *p['attributes'].values()]) >= len(src['accessors']) and p['material'] >= len(src['materials']), 'cross-resource primitive')
            p['attributes'] = {k:v+delta['accessors'] for k,v in p['attributes'].items()}
            p['indices'] += delta['accessors']; p['material'] += delta['materials']
        d['meshes'].append(mesh)
    riders = copy.deepcopy(posed['nodes'][len(src['nodes']):])
    require({n['name'] for n in riders} == {'Fit_Eyebrows','Fit_Eyes','Fit_SuperHero_Male'} and len(riders) == 3, 'rider inventory')
    for node in riders:
        require(set(node) <= {'name','mesh','rotation','translation','scale','extras'} and node['mesh'] >= len(src['meshes']), 'rider node semantics')
        node['mesh'] += delta['meshes']
        d['scenes'][d['scene']]['nodes'].append(len(d['nodes'])); d['nodes'].append(node)
    return d, suffix


def pack(source, receipt, parts, poses, output):
    from bind_prepared import bind
    base, binary = bind(source, receipt, PART_RECEIPT, parts)
    require(sha(encode(base, binary)) == BOUND, 'prior bound receipt changed')
    src, src_bin = read(source)
    r = json.loads(receipt.read_bytes())
    by_name = {v['name']:v for v in r['groups']}
    keys = {v:k for k,v in r['cold']['roots'].items()}
    resources, blobs, variants, leaves = {}, {}, {}, []
    def add(raw, kind):
        digest = sha(raw)
        require(digest not in resources, 'duplicate resource')
        resources[digest] = {'kind':kind, 'bytes':len(raw)}; blobs[digest] = raw
        return digest
    reconstructed = bytearray()
    for n in base['nodes']:
        row = by_name[n['name']]; file = parts/(keys[row['prepared_sha256']]+'.glb')
        raw = raw_checked(file,row['glb_sha256']); _, part = read(file,row['glb_sha256'])
        leaves.append(add(raw,'glb')); reconstructed.extend(part); reconstructed.extend(b'\0'*(-len(reconstructed)%4))
    require(reconstructed == binary, 'prepared concatenation mismatch')
    def variant(name, header, chunks, payload):
        variants[name] = {'header':header, 'chunks':chunks, 'sha256':sha(encode(header,payload))}
    variant('bike',base,leaves,binary)
    for name,digest in POSES.items():
        d, pb = read(poses/f'fit-static-{name}.glb',digest)
        header, suffix = append_pose(base,binary,src,src_bin,d,pb)
        variant(name,header,leaves+[add(suffix,'suffix')],binary+suffix)
    manifest = canonical({'schema':1,'scope':'isolated-capture-input-only','release_authorized':False,'resources':resources,'variants':variants,'prepared_receipt_sha256':PART_RECEIPT,'prior_bound_sha256':BOUND,'pose_source_sha256':POSES})
    output.mkdir(exist_ok=False)
    for digest,raw in blobs.items(): (output/digest).write_bytes(raw)
    (output/'capture-input.json').write_bytes(manifest)
    return sha(manifest)


def restore(bundle, digest, output):
    # digest must come from an independently trusted receipt, not the bundle itself.
    m = json.loads(raw_checked(bundle/'capture-input.json',digest))
    require(set(m) == {'schema','scope','release_authorized','resources','variants','prepared_receipt_sha256','prior_bound_sha256','pose_source_sha256'} and m['schema']==1 and m['scope']=='isolated-capture-input-only' and m['release_authorized'] is False, 'capture scope')
    require(m['prepared_receipt_sha256']==PART_RECEIPT and m['prior_bound_sha256']==BOUND and m['pose_source_sha256']==POSES, 'receipt provenance')
    require(len(m['resources'])==8 and set(m['variants'])=={'bike',*POSES}, 'inventory')
    require({p.name for p in bundle.iterdir()} == {'capture-input.json',*m['resources']}, 'directory inventory')
    data = {}; kinds = {}
    for key,row in m['resources'].items():
        require(is_sha(key) and set(row)=={'kind','bytes'} and row['kind'] in ('glb','suffix') and type(row['bytes']) is int, 'resource schema')
        path = bundle/key; raw = raw_checked(path,key,row['bytes']); kinds[key]=row['kind']
        if row['kind']=='glb': _, raw=read(path,key)
        require(len(raw)%4==0,'unaligned chunk'); data[key]=raw
    require(sum(len(x) for x in data.values())<=LIMIT, 'capture budget')
    leaves = m['variants']['bike']['chunks']
    require(len(leaves)==5 and len(set(leaves))==5 and set(leaves)=={k for k in kinds if kinds[k]=='glb'}, 'leaf coverage')
    require(m['variants']['bike']['sha256']==BOUND, 'bound identity')
    outputs = {}; suffixes = set()
    for name,row in m['variants'].items():
        require(set(row)=={'header','chunks','sha256'} and is_sha(row['sha256']), 'variant schema')
        chunks = row['chunks']
        require(chunks[:5]==leaves and len(chunks)==(5 if name=='bike' else 6), 'variant chunk order')
        if name!='bike':
            require(kinds.get(chunks[-1])=='suffix' and chunks[-1] not in suffixes, 'pose suffix identity');suffixes.add(chunks[-1])
        payload=b''.join(data[k] for k in chunks)
        require(len(payload)<=LIMIT, 'variant budget')
        raw=encode(row['header'],payload)
        require(sha(raw)==row['sha256'], 'restored GLB digest');outputs[name]=raw
    require(suffixes=={k for k in kinds if kinds[k]=='suffix'}, 'suffix coverage')
    output.mkdir(exist_ok=False)
    for name,raw in outputs.items(): (output/(name+'.glb')).write_bytes(raw)
    return {name:sha(raw) for name,raw in outputs.items()}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('pack')
    for name in ('source','receipt','parts','poses','output'): p.add_argument(name,type=Path)
    p=sub.add_parser('restore'); p.add_argument('bundle',type=Path);p.add_argument('digest');p.add_argument('output',type=Path)
    a=parser.parse_args()
    print(pack(a.source,a.receipt,a.parts,a.poses,a.output) if a.command=='pack' else json.dumps(restore(a.bundle,a.digest,a.output),sort_keys=True))
