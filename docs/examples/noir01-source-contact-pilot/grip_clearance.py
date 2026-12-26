"""Read-only radial gap sampling on exact v2 posed GLBs, not a penetration solver."""
import argparse
import json
from pathlib import Path
import numpy as np
from audit import GLB, require

POSES = (
    ('left', -15, '78dd6dc198032cadffaee4e54f29451fc900f8fea649be4875ed72c99602d350'),
    ('centre', 0, '6f2e2f0dd6f46659e841e345a1550bbcf669d883ad47f0adb33a31dd6e73ee91'),
    ('right', 15, 'd47154c22cf00b9eff1fc86d82638ce7787db2cfca9465491164897706c0ab1a'),
)
RUBBER = 'Noir | ink rubber'
SKIN = 'Fit_SuperHero_Male'


def hits(tri, origin, ray, limit=.1):
    """Two-sided Moller-Trumbore, actual triangles; distances along unit ray."""
    a = tri[:, 0]; e1 = tri[:, 1] - a; e2 = tri[:, 2] - a
    p = np.cross(ray, e2); det = np.einsum('ij,ij->i', e1, p)
    valid = np.abs(det) > 1e-12
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    s = origin - a; u = np.einsum('ij,ij->i', s, p) * inv
    q = np.cross(s, e1); v = (q @ ray) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    return np.sort(t[valid & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (t > 1e-8) & (t <= limit)])


def frame(neutral, side):
    # The previously measured source sockets, in world metres at neutral.
    anchor = np.array([side*.3427734076976776, 1.0424952507019043, .1126432865858078])
    t = neutral.world['Fork']; p = neutral.surfaces('Fork')[RUBBER][1]['POSITION']
    w = p @ t[:3,:3].T + t[:3,3]
    selected = np.all((np.linalg.norm(w-anchor, axis=-1)<.083) & (w[:,:,1]>.99), axis=1)
    vertices = np.unique(np.round(p[selected].reshape(-1,3),6),axis=0)
    require(len(vertices)>100,'grip selection')
    c = vertices.mean(0); _,s,vt = np.linalg.svd(vertices-c,full_matrices=False)
    require(s[0]>2*s[1],'ambiguous axis')
    axis = vt[0]; axis *= np.sign((t[:3,:3]@axis)[2])
    up = t[:3,:3].T @ np.array([0.,1.,0.]); up -= (up@axis)*axis; up /= np.linalg.norm(up)
    return c,axis,up,np.cross(axis,up),p[selected],len(vertices)


def measure(g, f):
    c,axis,up,across,rubber,n = f
    t = g.world['Fork']; h = g.world[SKIN]
    p = np.concatenate([a['POSITION'] for _,a in g.surfaces(SKIN).values()])
    skin = (p@h[:3,:3].T+h[:3,3]-t[:3,3])@t[:3,:3]
    require(np.isfinite(skin).all(),'skin')
    # Fixed interior stations avoid the uncertain fitted cylinder ends.
    rows=[]
    for axial in range(-40,41,10):
        for deg in range(0,360,5):
            a=np.deg2rad(deg); ray=np.cos(a)*up+np.sin(a)*across; origin=c+axial*.001*axis
            r=hits(rubber,origin,ray,.04); s=hits(skin,origin,ray,.1)
            if not len(r): gap=None; status='NO_RUBBER_HIT'
            elif not len(s): gap=None; status='NO_SKIN_HIT'
            else:
                gap=float((s[0]-r[-1])*1000); status='INSIDE_ENVELOPE' if gap < -1 else ('NEAR_SHELL' if gap<=1 else 'OUTSIDE_SHELL')
            rows.append([axial,deg,status,gap])
    counts={k:sum(r[2]==k for r in rows) for k in ('NO_RUBBER_HIT','NO_SKIN_HIT','INSIDE_ENVELOPE','NEAR_SHELL','OUTSIDE_SHELL')}
    gap=[r[3] for r in rows if r[3] is not None]
    return {'fit_vertices':n,'center_local_m':c.tolist(),'axis_local':axis.tolist(),'counts':counts,'min_gap_mm':min(gap) if gap else None,'rows':rows}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('fixed',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args()
    gs=[GLB(a.fixed/f'fit-static-{label}.glb') for label,_,_ in POSES]
    require(all(g.sha==p[2] for g,p in zip(gs,POSES,strict=True)),'pose hash mismatch')
    fs={k:frame(gs[1],s) for k,s in [('positive_x',1),('negative_x',-1)]}
    result={'scope':'Radial first skin hit minus outer rubber hit, mm; negative is inside sampled outer envelope, not penetration depth or collision-free grasp. Missing hits are unknown. 1mm reporting band, not acceptance. Exact static poses only.','poses':[]}
    for g,(_,angle,digest) in zip(gs,POSES,strict=True):
        result['poses'].append({'angle_deg':angle,'sha256':digest,'hands':{k:measure(g,f) for k,f in fs.items()}})
    with a.out.open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')


if __name__=='__main__':main()
