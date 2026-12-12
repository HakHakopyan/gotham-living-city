"""Isolated source rig grip refinement; actual weighted geometry, not production admission."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from rig_motion import Rig, GLB, norm, require

FINGERS=('index','middle','ring','pinky')
BIKE_SHA='a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134'

from grip_clearance import frame

def grip_frame(bike,side):
    c,axis,up,across,p,_=frame(bike,side)
    return c,np.array([axis,up,across]).T,p

class HandFit:
    def __init__(self,rig,bike,side):
        self.side=side;self.s='l' if side==1 else 'r';self.rig=rig;self.c,self.basis,self.rubber=grip_frame(bike,side);self.fork=bike.world['Fork'];self.hand=rig.names['hand_'+self.s]
        rig.reset();self.order=[self.hand];self.order.extend(self.descendants(self.hand));self.jids=np.array(rig.joints);self.indices={j:i for i,j in enumerate(self.order)};self.rest=[rig.rest[j].copy() for j in self.order];self.parents=[self.indices[rig.parent[j]] for j in self.order[1:]]
        a=rig.d['meshes'][rig.nodes[rig.names['SuperHero_Male']]['mesh']]['primitives'][0]['attributes'];js=rig.acc(a['JOINTS_0']);ws=rig.acc(a['WEIGHTS_0']);ids=self.jids[js];pos=rig.acc(a['POSITION']);mask=(ws*np.isin(ids,self.order)).sum(1)>.99999
        self.weights=ws[mask];self.joint_index=np.array([[self.indices.get(j,0) for j in row] for row in ids[mask]]);self.weighted_rest=np.einsum('nkij,nj->nki',rig.ibm[js[mask]],np.c_[pos[mask],np.ones(mask.sum())]);self.groups=[];dominant=ids[mask][np.arange(mask.sum()),self.weights.argmax(1)]
        for name in ['hand_'+self.s]+[f'{f}_0{k}_{self.s}' for f in (*FINGERS,'thumb') for k in (1,2,3)]:
            m=dominant==rig.names[name]
            if m.sum()>=4:self.groups.append((name,m))
        rig.pose(bike,0);h=rig.world[self.hand];self.base_rot=self.fork[:3,:3].T@h[:3,:3];self.base_rot/=np.linalg.norm(self.base_rot,axis=0);self.base_pos=(h[:3,3]-self.fork[:3,3])@self.fork[:3,:3]
        self.curl_indices=[self.indices[rig.names[f'{f}_0{k}_{self.s}']] for f in FINGERS for k in (1,2,3)]
        self.thumb_indices=[self.indices[rig.names[f'thumb_0{k}_{self.s}']] for k in (1,2,3)]
    def descendants(self,j):
        for i in self.rig.nodes[j].get('children',[]):
            yield i;yield from self.descendants(i)
    def matrices(self,x):
        # Wrist position offsets are individual; finger flex is local anatomical +X,
        # since the source phalanx +Y points distally and +Z toward palm.
        mats=[np.eye(4)];mats[0][:3,3]=self.base_pos+self.basis@x[:3]*.01;mats[0][:3,:3]=Rotation.from_rotvec(self.basis@x[3:6]).as_matrix()@self.base_rot
        local=[m.copy() for m in self.rest]
        for i,k in zip(self.curl_indices,range(12)):
            local[i][:3,:3]=local[i][:3,:3]@Rotation.from_rotvec([x[6+k],0,0]).as_matrix()
        for i,k in zip(self.thumb_indices,range(3)):
            local[i][:3,:3]=local[i][:3,:3]@Rotation.from_rotvec([0,0,self.side*x[18+k]]).as_matrix()
        for k,p in enumerate(self.parents,1):mats.append(mats[p]@local[k])
        return np.array(mats),local
    def points(self,x):
        m,_=self.matrices(x);return np.einsum('nk,nkij,nkj->ni',self.weights,m[self.joint_index],self.weighted_rest)[:,:3]
    def residual(self,x):
        p=(self.points(x)-self.c)@self.basis;ax=p[:,0];rho=np.linalg.norm(p[:,1:],axis=1)
        # Conservative cylindrical proxy only for search. Actual source ray mesh is checked separately.
        central=np.clip((.060-np.abs(ax))/.012,0,1);inside=np.maximum(.018-rho,0)*1000*central
        res=[inside*2.0]
        for name,m in self.groups:
            # Nearest few actual weighted surface vertices, avoid single-point numerical fit.
            q=np.sqrt(np.maximum(np.abs(ax[m])-.042,0)**2+(rho[m]-.018)**2)*1000
            q=np.sort(q)[:max(3,len(q)//12)]
            res.append(np.array([np.mean(q)*(.8 if 'thumb' in name else 1.5)]))
        # Prefer moderate, continuous wrist and anatomical flex, not arbitrary joint deformation.
        res.append(x[:3]*1.3);res.append(x[3:6]*3);res.append((x[6:18]-np.tile([.65,.85,.55],4))*2);res.append((x[18:]-[.35,.35,.2])*2)
        return np.concatenate(res)
    def solve(self):
        lo=np.r_[[-3,-3,-3],[-.85]*3,[0]*12,[-.5]*3];hi=np.r_[[3,3,3],[.85]*3,[1.55]*12,[1.1]*3];start=np.r_[[0,0,0],[0,0,0],np.tile([.65,.85,.55],4),[.35,.35,.2]]
        results=[]
        for d in (0,-.55,.55):
            x=start.copy();x[3]=d;sol=least_squares(self.residual,x,bounds=(lo,hi),max_nfev=150,ftol=1e-5,xtol=1e-5);results.append(sol)
        sol=min(results,key=lambda s:s.cost);return sol.x,float(sol.cost)
    def apply(self,bike,angle,x):
        rig=self.rig;t=bike.world['Fork'].copy();t[:3,:3]=t[:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix();mats,local=self.matrices(x);s=self.s;wrist=t[:3,:3]@mats[0,:3,3]+t[:3,3];rig.reach('upperarm_'+s,'lowerarm_'+s,'hand_'+s,wrist,[self.side*.55,-1,0]);i=self.hand;desired=rig.world[i].copy();desired[:3,:3]=t[:3,:3]@mats[0,:3,:3]@np.diag(np.linalg.norm(desired[:3,:3],axis=0));rig.local[i]=np.linalg.inv(rig.world[rig.parent[i]])@desired
        for k,j in enumerate(self.order[1:],1):rig.local[j]=local[k].copy()
        rig.update()

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('rig',type=Path);ap.add_argument('bike',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args();r=Rig(a.rig);b=GLB(a.bike);require(b.sha==BIKE_SHA,'bike identity');fits=[HandFit(r,b,s) for s in (1,-1)];params=[]
    for f in fits:
        x,cost=f.solve();params.append(x);print(f.s,cost,x.tolist(),flush=True)
    result={'scope':'candidate grip fit; cylindrical search proxy, not actual clearance','rig_sha256':hashlib.sha256(a.rig.read_bytes()).hexdigest(),'bike_sha256':b.sha,'parameters':{f.s:x.tolist() for f,x in zip(fits,params)}}
    with a.out.open('x') as out:json.dump(result,out,sort_keys=True,indent=2)
