import argparse, json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from rig_motion import Rig,GLB,norm,require
from refine_grip import HandFit, BIKE_SHA
from grip_clearance import hits
from audit import contacts
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray

def poly(points,idx):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.asarray(points,dtype=np.float64),deep=True));cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,idx.size+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(idx.ravel().astype(np.int64),deep=True));out=vtk.vtkPolyData();out.SetPoints(p);out.SetPolys(cells);return out

def sample(f,skin):
    rows=[];axis,up,across=f.basis.T; c=f.c;delta=np.maximum(np.maximum(skin.min(1)-c,c-skin.max(1)),0);skin=skin[np.einsum('ij,ij->i',delta,delta)<=.12**2]
    for axial in range(-40,41,10):
        for deg in range(0,360,5):
            a=np.deg2rad(deg);ray=np.cos(a)*up+np.sin(a)*across;origin=c+axial*.001*axis;r=hits(f.rubber,origin,ray,.04);s=hits(skin,origin,ray,.1)
            if not len(r):gap=None;status='NO_RUBBER_HIT'
            elif not len(s):gap=None;status='NO_SKIN_HIT'
            else:gap=float((s[0]-r[-1])*1000);status='INSIDE_ENVELOPE' if gap < -1 else ('NEAR_SHELL' if gap<=1 else 'OUTSIDE_SHELL')
            rows.append([axial,deg,status,gap])
    counts={k:sum(r[2]==k for r in rows) for k in ('NO_RUBBER_HIT','NO_SKIN_HIT','INSIDE_ENVELOPE','NEAR_SHELL','OUTSIDE_SHELL')};gaps=[r[3] for r in rows if r[3] is not None];return {'counts':counts,'min_gap_mm':min(gaps) if gaps else None,'rows':rows}

def validate(r,b,params):
    fits=[HandFit(r,b,s) for s in (1,-1)];result=[];max_body=0.;max_wrist=0.;max_angle=0.
    for angle in range(-15,16):
        r.pose(b,angle);base={n:r.pos(n).copy() for n in ('pelvis','foot_l','foot_r','ball_l','ball_r','spine_03','Head')}
        for f in fits:f.apply(b,angle,np.array(params[f.s]));
        drift=max(np.linalg.norm(r.pos(n)-p) for n,p in base.items());require(drift<1e-8,'body anchors changed');max_body=max(max_body,drift)
        t=b.world['Fork'].copy();t[:3,:3]=t[:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix();points,idx=r.skin('SuperHero_Male');q=(points-t[:3,3])@t[:3,:3];row={'angle_deg':angle,'hands':{}}
        for f in fits:
            x=np.array(params[f.s]);m,_=f.matrices(x);err=np.linalg.norm(r.pos('hand_'+f.s)-(t[:3,:3]@m[0,:3,3]+t[:3,3]));max_wrist=max(max_wrist,err);v=norm(r.pos('hand_'+f.s)-r.pos('lowerarm_'+f.s));w=norm(r.pos('middle_01_'+f.s)-r.pos('hand_'+f.s));a=np.rad2deg(np.arccos(np.clip(v@w,-1,1)));max_angle=max(max_angle,a)
            row['hands'][f.s]={'wrist_error_m':err,'forearm_palm_angle_deg':a}
            if angle in (-15,0,15):row['hands'][f.s].update(sample(f,q[idx]))
        if angle in (-15,0,15):
            skin=poly(points,idx);coll={}
            for name in ('Body','Fork'):
                if name not in b.nodes:continue
                for label,(_,attrs) in b.surfaces(name).items():
                    world=t if name=='Fork' else b.world[name];p=attrs['POSITION'].reshape(-1,3)@world[:3,:3].T+world[:3,3];n,_=contacts(poly(p,np.arange(len(p)).reshape(-1,3)),skin);coll[name+':'+label]=n
            row['intersections']=coll
        result.append(row)
    return {'scope':'sampled radial differences, not volumetric penetration or closed grip acceptance; actual skinned vertices and actual rubber triangles; VTK triangle pair intersections','max_anchor_drift_m':max_body,'max_wrist_target_error_m':max_wrist,'max_forearm_palm_angle_deg':max_angle,'poses':result}

def parameters(raw,rig_path,bike):
    d=json.loads(raw);require(d['rig_sha256']==hashlib.sha256(rig_path.read_bytes()).hexdigest() and d['bike_sha256']==bike.sha==BIKE_SHA,'source binding');p=d['parameters'];require(set(p)=={'l','r'},'side set')
    lo=np.r_[[-3,-3,-3],[-.85]*3,[0]*12,[-.5]*3];hi=np.r_[[3,3,3],[.85]*3,[1.55]*12,[1.1]*3]
    for x in p.values():
        x=np.asarray(x);require(x.shape==(21,) and np.isfinite(x).all() and np.all(x>=lo) and np.all(x<=hi),'invalid fit parameters')
    return p

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Validate a specific offline grip candidate');
    for x in ('rig','bike','params','out'):ap.add_argument(x,type=Path)
    a=ap.parse_args();r=Rig(a.rig);b=GLB(a.bike);p=parameters(a.params.read_bytes(),a.rig,b);out=validate(r,b,p)
    with a.out.open('x') as f:json.dump(out,f,sort_keys=True,indent=2)
    print({k:v for k,v in out.items() if k!='poses'})
