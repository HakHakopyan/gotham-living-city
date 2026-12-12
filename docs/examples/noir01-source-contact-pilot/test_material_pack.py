"""Independent mutation checks against the actual pinned source and packed GLB."""
import copy
import sys
from pathlib import Path

from material_pack import encode, pack, parse, sha, verify


def main():
    source=Path(sys.argv[1]).read_bytes()
    packed=Path(sys.argv[2]).read_bytes()
    expected='a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134'
    assert sha(source)==expected
    info=verify(source,packed)
    assert (info['surfaces'],info['triangles'],info['generated_uv_surfaces'],info['materials'],info['images'])==(23,25091,2,8,16)
    d,b=parse(packed)
    def reject(label, mutate):
        doc=copy.deepcopy(d); data=bytearray(b); mutate(doc,data)
        try: verify(source,encode(doc,data))
        except (ValueError,OSError,KeyError,IndexError): print('PASS reject',label); return
        raise AssertionError('false accept: '+label)
    reject('geometry bytes',lambda d,b:b.__setitem__(0,b[0]^1))
    reject('node pivot',lambda d,b:d['nodes'][0]['translation'].__setitem__(0,1.))
    reject('material culling',lambda d,b:d['materials'][0].__setitem__('doubleSided',False))
    reject('source UV accessor',lambda d,b:d['meshes'][0]['primitives'][0]['attributes'].__setitem__('TEXCOORD_0',0))
    reject('missing generated UV',lambda d,b:d['meshes'][2]['primitives'][0]['attributes'].pop('TEXCOORD_0'))
    def change_uv(d,b):
        p=d['meshes'][2]['primitives'][0]; a=d['accessors'][p['attributes']['TEXCOORD_0']]; v=d['bufferViews'][a['bufferView']]; i=v['byteOffset']; b[i:i+8]=b'\0'*8
    reject('changed generated UV',change_uv)
    reject('material factor',lambda d,b:d['materials'][0]['pbrMetallicRoughness'].__setitem__('metallicFactor',0.))
    def bad_image(d,b):
        v=d['bufferViews'][d['images'][0]['bufferView']]; b[v['byteOffset']]=0
    reject('invalid PNG',bad_image)
    reject('wrong image binding',lambda d,b:d['textures'][0].__setitem__('source',2))
    try: pack(source,'0'*64)
    except ValueError: print('PASS reject wrong source digest')
    else: raise AssertionError('accepted wrong source')
    print('PASS exact source, packed positive and 10 negative cases')


if __name__=='__main__':
    main()
