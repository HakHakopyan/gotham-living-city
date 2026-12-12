"""Private exact-source diagnostic using the existing GRAC prepared compiler.

The five local-space groups remain distinct. Node transforms are recorded only
as evidence, not a new runtime articulation or a production admission path.
"""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from audit import GLB, require, sha

SOURCE = 'a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134'


def run(source, sdk, root, output):
    root, output = root.resolve(), output.resolve()
    require(root in output.parents and not output.exists(), 'new diagnostic directory inside checkout required')
    m = GLB(source)
    require(m.sha == SOURCE and not m.d.get('textures') and not m.d.get('images'), 'unexpected source')
    output.mkdir(parents=True)
    inputs = output / 'inputs'; inputs.mkdir()
    nodes, groups = [], {}
    for node in m.d['nodes']:
        name = node['name']; surfaces = []; mats = {}
        for p in m.d['meshes'][node['mesh']]['primitives']:
            mat = m.d['materials'][p['material']]; label = mat['name']
            require(set(mat) == {'name','doubleSided','pbrMetallicRoughness'}, 'unsupported source material')
            factors = mat['pbrMetallicRoughness']
            require(set(factors) == {'baseColorFactor','metallicFactor','roughnessFactor'}, 'unsupported PBR factors')
            mats[label] = dict(base_color_linear=factors['baseColorFactor'], metallic=factors['metallicFactor'], roughness=factors['roughnessFactor'], emissive_linear=[0,0,0], double_sided=mat['doubleSided'])
            a = {k:m.accessor(v) for k,v in p['attributes'].items()}
            require(set(a) in ({'POSITION','NORMAL'},{'POSITION','NORMAL','TEXCOORD_0'}), 'unsupported attributes')
            pos = a['POSITION'].astype('f8'); norm = a['NORMAL'].astype('f8')
            # glTF metres/Y-up -> prepared centimetres/Z-up, local coordinates only.
            pos = pos[:,[0,2,1]] * [100,-100,100]; norm = norm[:,[0,2,1]] * [1,-1,1]
            absent = 'TEXCOORD_0' not in a; uv = a.get('TEXCOORD_0', np.zeros((len(pos),2)))
            s = dict(name=label,material=label,vertices=[dict(position_cm=x.tolist(),normal=y.tolist(),uv=z.tolist()) for x,y,z in zip(pos,norm,uv)],indices=m.accessor(p['indices']).reshape(-1).tolist())
            if absent: s['uv_absent'] = True
            surfaces.append(s)
        raw = json.dumps(dict(schema=2,units='cm',surfaces=surfaces,materials=mats),separators=(',',':'),allow_nan=False).encode()
        digest = sha(raw); (inputs/(digest+'.json')).write_bytes(raw)
        ident = 'diagnostic.'+name.lower(); nodes.append(dict(id=ident,version='1.0.0',kind='static-part',compiler='prepared/'+digest,output='prepared',parameters={}))
        groups[digest] = name
    catalog = output/'catalog.json'; catalog.write_text(json.dumps(dict(schema=2,units='cm',nodes=nodes,roots=[n['id']+'@1.0.0' for n in nodes])))
    def build(dest, source_dir):
        return json.loads(subprocess.check_output([str(sdk.resolve()),'prepared','build',str(catalog.relative_to(root)),str(source_dir),str(output/'cas'),str(dest)],cwd=root,text=True))
    cold = build(output/'cold',inputs)
    # The warm run must not need the original prepared input directory.
    warm = build(output/'warm',output/'absent-input')
    require(cold['stats']['built']==len(groups) and warm['stats']['reused']==len(groups) and warm['stats']['built']==0 and cold['roots']==warm['roots'],'CAS reuse mismatch')
    report = []
    for key,digest in cold['roots'].items():
        name=groups[digest]; filename=key+'.glb'; f=output/'cold'/filename
        require(f.read_bytes()==(output/'warm'/filename).read_bytes(),'cold/warm GLB mismatch')
        require((output/'cold'/(key+'.prepared.json')).read_bytes()==(inputs/(digest+'.json')).read_bytes(),'prepared payload changed')
        rebuilt=GLB(f); expected=m.surfaces(name); actual={}
        for n in rebuilt.nodes:
            for k,v in rebuilt.surfaces(n).items():
                require(k not in actual,'duplicate rebuilt surface'); actual[k]=v
        require(set(actual)==set(expected) and not rebuilt.d.get('images'),'surface or texture inventory changed')
        triangles=uv_absent=0
        for label,(mat,attrs) in expected.items():
            mat2,attrs2=actual[label]
            require(mat2['doubleSided']==mat['doubleSided'] and mat2['pbrMetallicRoughness']==mat['pbrMetallicRoughness'] and mat2.get('emissiveFactor',[0,0,0])==[0,0,0],'material changed')
            require(set(attrs)==set(attrs2) and all(np.array_equal(v,attrs2[k]) for k,v in attrs.items()),'triangle attributes changed')
            triangles+=len(attrs['POSITION']); uv_absent+=int('TEXCOORD_0' not in attrs)
        report.append(dict(name=name,triangles=triangles,surfaces=len(actual),uv_absent_surfaces=uv_absent,prepared_sha256=digest,glb_sha256=sha(f.read_bytes())))
    require(sum(x['triangles'] for x in report)==25091 and sum(x['surfaces'] for x in report)==23 and sum(x['uv_absent_surfaces'] for x in report)==2,'source totals differ')
    receipt=dict(source_sha256=m.sha,source_credit=m.nodes['Body']['extras'],groups=sorted(report,key=lambda r:r['name']),source_hierarchy=m.d['nodes'],cold=cold,warm=warm,material_and_triangle_parity=True,articulation_runtime='NOT_RUN',release_authorized=False)
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','sdk','root','output'): p.add_argument(arg,type=Path)
    a=p.parse_args(); print(json.dumps(run(a.source,a.sdk,a.root,a.output),indent=2))
