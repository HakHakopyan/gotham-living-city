"""Bake fixed world-space light cards and water coverage, not camera reflections.
Uses the prepared scene's actual lamp and shop positions; no per-frame baking.
The shader samples virtual emissive planes along reflected rays (approximation).
"""
import argparse, hashlib, json, math, struct, itertools
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prepared_cards(layout, directory):
    """Use actual hashed GLB semantic surface bounds, not product IDs or guessed shop positions."""
    roles = {"display_glazing", "sign_face"}
    bounds = {}
    for key, resource in layout["factory"]["resources"].items():
        path = directory / (key + ".glb")
        if digest(path) != resource["glb_sha256"]:
            raise ValueError("stale light-card GLB: " + key)
        raw = path.read_bytes()
        magic, version, size, n, kind = struct.unpack_from("<4sIIII", raw)
        if magic != b"glTF" or version != 2 or size != len(raw) or kind != 0x4e4f534a:
            raise ValueError("invalid light-card GLB")
        doc = json.loads(raw[20:20+n])
        result = []
        for mesh in doc["meshes"]:
            role = mesh["name"]
            if role not in roles:
                continue
            for primitive in mesh["primitives"]:
                a = doc["accessors"][primitive["attributes"]["POSITION"]]
                lo, hi = a["min"], a["max"]
                if len(lo) != 3 or len(hi) != 3 or not all(math.isfinite(v) for v in lo+hi) or any(x>y for x,y in zip(lo,hi)):
                    raise ValueError("invalid semantic bounds")
                result.append((role, list(itertools.product(*zip(lo, hi)))))
        bounds[key] = result
    cards = []
    for instance in layout["factory"]["instances"]:
        q = instance["quarter_turns"] % 4
        c, s = [(1,0),(0,1),(-1,0),(0,-1)][q]
        x,y,z = instance["position"]
        for role, corners in bounds[instance["asset"]]:
            if role == "display_glazing" and instance["lighting"] == "off":
                continue
            # Only facade-facing cards parallel to the street, not side-wall or roof projections.
            if q % 2:
                continue
            pos = [(x+c*u+s*w,y+v,z-s*u+c*w) for u,v,w in corners]
            lo,hi = [min(v[i] for v in pos) for i in range(3)], [max(v[i] for v in pos) for i in range(3)]
            if lo[2]*hi[2]<=0 or hi[0]-lo[0]<=0 or hi[1]-lo[1]<=0:
                continue
            cards.append((role,lo,hi))
    return cards


def bake(layout, output):
    layout=Path(layout); output=Path(output)
    d=json.loads(layout.read_text())
    if "geography" in d:
        raise ValueError("the straight-street light field requires a legacy street layout")
    output.mkdir(parents=True,exist_ok=True)
    half=float(d['length_m'])/2+4; z_plane=float(d['road_width_m'])/2+float(d['sidewalk_width_m'])/2
    sources=[]
    for e in d['factory']['instances']:
        for a in e.get('light_offsets_m',[]):
            q=e['quarter_turns']*math.pi/2; x,y,z=e['position']; dx,dy,dz=a
            sources.append((x+math.cos(q)*dx+math.sin(q)*dz,y+dy,z-math.sin(q)*dx+math.cos(q)*dz,1.0/len(e['light_offsets_m'])))
    cards=prepared_cards(d,layout.parent)
    x=np.linspace(-half,half,1536)[None,:]; y=np.linspace(0,8,128)[:,None]
    files={}
    def band(axis, lo, hi, feather):
        # Soft-edged rectangular apertures, bounded at actual facade dimensions.
        t=np.clip(np.minimum((axis-lo)/feather,(hi-axis)/feather),0,1)
        return t*t*(3-2*t)
    for side in (-1,1):
        a=np.zeros((128,1536,3),float)
        for px,py,pz,strength in sources:
            if pz*side<=0: continue
            peak=np.exp(-.5*((x-px)/.28)**2-.5*((y-py)/.38)**2)
            halo=np.exp(-.5*((x-px)/.8)**2-.5*((y-py)/.95)**2)
            a+=strength*(peak+.10*halo)[:,:,None]*np.array([1.0,.76,.39])
        for role,lo,hi in cards:
            if lo[2]*side<=0: continue
            pane=role=="display_glazing"
            card=band(x,lo[0]-.12,hi[0]+.12,.28)*band(y,lo[1]-.08,hi[1]+.08,.22)
            # A softly graded aperture with mullions is an emissive approximation,
            # not a literal reflected shop window. Keep signs subordinate to fixtures.
            if pane:
                u=np.clip((x-lo[0])/max(hi[0]-lo[0],.01),0,1)
                v=np.clip((y-lo[1])/max(hi[1]-lo[1],.01),0,1)
                mullions=1-.48*np.exp(-.5*((u-.5)/.045)**2)
                interior=(.48+.52*np.sin(np.pi*u))*(.60+.40*v)
                card*=mullions*interior
            a+=card[:,:,None]*np.array([.48,.29,.15] if pane else [.16,.095,.052])
        name='light_north' if side<0 else 'light_south'; path=output/(name+'.png'); Image.fromarray(np.uint8(np.clip(a,0,1)*255)).filter(ImageFilter.GaussianBlur(radius=2.2)).save(path); files[name]={'file':path.name,'sha256':digest(path)}
    rng=np.random.default_rng(20261201); n,m=1024,128
    # Long shallow films on the carriageway, small broken edges, no huge random islands.
    broad=np.asarray(Image.fromarray(np.uint8(rng.random((24,80))*255)).resize((n,m),Image.Resampling.BICUBIC)).astype(float)/255
    small=np.asarray(Image.fromarray(np.uint8(rng.random((64,512))*255)).resize((n,m),Image.Resampling.BILINEAR)).astype(float)/255
    lateral=np.abs(np.linspace(-z_plane-3,z_plane+3,m))[:,None]
    half_road=float(d['road_width_m'])/2
    edge=np.exp(-.5*((lateral-half_road)/.65)**2)
    # Traffic tracks interrupt the retained water/snow film; gutters retain more.
    # One shared coverage mask, not a physical drainage or snow simulation.
    tracks=(np.exp(-.5*((lateral-half_road*.27)/.32)**2)
            +np.exp(-.5*((lateral-half_road*.73)/.32)**2))
    puddle=np.clip(.14+.53*broad+.22*small+.25*edge-.14*tracks,.03,1.0)
    # Packed road-space mask: red wet coverage, green faded lane paint, blue gutter grime.
    xx=np.linspace(-half,half,n)[None,:]; zz=np.linspace(-z_plane-3,z_plane+3,m)[:,None]
    # Dashed centre marking is baked in world metres, not repeated in tile UVs.
    dash=np.clip((1.65-np.abs((xx+5)%10-5))/.25,0,1)
    center=np.exp(-.5*(zz/.085)**2)
    paint=dash*center*np.clip(.55+.55*small,0,1)
    grime=np.clip(edge*(.35+.55*broad),0,1)
    mask=np.stack([puddle,paint,grime],axis=-1)
    p=output/'wet-mask.png'; Image.fromarray(np.uint8(mask*255)).save(p); files['wet_mask']={'file':p.name,'sha256':digest(p)}
    manifest={'schema':1,'layout_sha256':digest(layout),'producer_sha256':digest(__file__),'half_length_m':half,'plane_z_m':z_plane,'height_m':8,'sources':len(sources)+len(cards),'fixture_sources':len(sources),'surface_cards':len(cards),'files':files,'scope':'stylized_virtual_emissive_plane_not_scene_reflection'}
    (output/'light-field.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('layout');p.add_argument('output');a=p.parse_args();print(json.dumps(bake(a.layout,a.output)))
