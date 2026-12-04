"""Offline evaluation of actual licensed glTF skin; diagnostic, not runtime importer."""
import argparse, copy, json, struct, hashlib, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from audit import GLB,require
from recompose import encode
RIG_SHA='d6f3b64cab629f6ddca9ba063811aeffd3663a8a4e49ade47cd9505dc2bbd70f'
POSES={'left':(-15,'78dd6dc198032cadffaee4e54f29451fc900f8fea649be4875ed72c99602d350'),'centre':(0,'6f2e2f0dd6f46659e841e345a1550bbcf669d883ad47f0adb33a31dd6e73ee91'),'right':(15,'d47154c22cf00b9eff1fc86d82638ce7787db2cfca9465491164897706c0ab1a')}

def norm(v):
    n=np.linalg.norm(v);require(n>1e-10,'zero direction');return v/n

def align_matrix(a,b):
    a,b=norm(a),norm(b); axis=np.cross(a,b); angle=np.arctan2(np.linalg.norm(axis),np.dot(a,b))
    if np.linalg.norm(axis)<1e-10:
        require(np.dot(a,b)>0,'antiparallel direction');return np.eye(3)
    return Rotation.from_rotvec(norm(axis)*angle).as_matrix()

class Rig:
    def __init__(self,path):
        raw=Path(path).read_bytes();require(hashlib.sha256(raw).hexdigest()==RIG_SHA,'rig source identity');n=struct.unpack_from('<I',raw,12)[0];self.d=json.loads(raw[20:20+n]);self.b=raw[28+n:];d=self.d
        self.nodes=d['nodes'];self.names={n['name']:i for i,n in enumerate(self.nodes)};self.parent={c:i for i,n in enumerate(self.nodes) for c in n.get('children',[])};self.rest=[]
        for n in self.nodes:
            t=np.eye(4);t[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));t[:3,3]=n.get('translation',[0,0,0]);self.rest.append(t)
        self.joints=d['skins'][0]['joints'];require(len(self.joints)==65,'rig joints');self.ibm=self.acc(d['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);self.reset()
    def acc(self,i):
        a=self.d['accessors'][i];v=self.d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];stride=v.get('byteStride',w*dt.itemsize);off=v.get('byteOffset',0)+a.get('byteOffset',0);end=off+(a['count']-1)*stride+w*dt.itemsize;require(v['buffer']==0 and end<=len(self.b) and end<=v.get('byteOffset',0)+v['byteLength'],'accessor bounds');x=np.ndarray((a['count'],w),dtype=dt,buffer=self.b,offset=off,strides=(stride,dt.itemsize));return x.astype(float)/np.iinfo(dt).max if a.get('normalized') else x
    def update(self):
        self.world={}
        def visit(i):
            if i not in self.world:self.world[i]=visit(self.parent[i])@self.local[i] if i in self.parent else self.local[i]
            return self.world[i]
        for i in range(len(self.nodes)):visit(i)
    def reset(self):self.local=[x.copy() for x in self.rest];self.update()
    def pos(self,n):return self.world[self.names[n]][:3,3]
    def rotate(self,n,r):
        i=self.names[n];m=self.world[i].copy();m[:3,:3]=r@m[:3,:3];self.local[i]=np.linalg.inv(self.world[self.parent[i]])@m;self.update()
    def align(self,n,c,v):self.rotate(n,align_matrix(self.pos(c)-self.pos(n),v))
    def reach(self,a,b,c,target,pole):
        p=self.pos(a);l=np.linalg.norm(self.pos(b)-p);m=np.linalg.norm(self.pos(c)-self.pos(b));delta=target-p;d=np.linalg.norm(delta);require(abs(l-m)<d<l+m,'unreachable '+a);v=norm(delta);w=norm(pole-v*np.dot(pole,v));u=(l*l+d*d-m*m)/(2*d);e=p+u*v+np.sqrt(max(0,l*l-u*u))*w;self.align(a,b,e-p);self.align(b,c,target-self.pos(b));return np.linalg.norm(self.pos(c)-target)
    def skin(self,n):
        p=self.d['meshes'][self.nodes[self.names[n]]['mesh']]['primitives'][0];a=p['attributes'];pos=self.acc(a['POSITION']);js=self.acc(a['JOINTS_0']);ws=self.acc(a['WEIGHTS_0']);require(np.max(js)<len(self.joints) and np.allclose(ws.sum(axis=1),1,atol=1e-5),'weights');m=np.array([self.world[j] for j in self.joints])@self.ibm;v=np.c_[pos,np.ones(len(pos))];out=np.einsum('nk,nkij,nj->ni',ws,m[js],v)[:,:3];return out,self.acc(p['indices']).reshape(-1,3)
    def pose(self,neutral,angle):
        self.reset();seat=np.array([0,.7855394326,-.255]);pegs={s:np.array([sign*.219,.2379200015,.1]) for s,sign in [('l',1),('r',-1)]};root=self.names['Armature'];self.local[root][:3,3]+=seat+np.array([0,.056,-.030])-self.pos('pelvis');self.update();self.rotate('pelvis',Rotation.from_rotvec([np.deg2rad(17),0,0]).as_matrix());fork=neutral.world['Fork'].copy();fork[:3,:3]=fork[:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix();forward=norm(fork[:3,:3]@np.array([0,0,1.]));forward[1]=0;forward=norm(forward);res=[]
        for s,sign in [('l',1),('r',-1)]:
            grip=fork[:3,:3]@np.array([sign*.3427734077,.3370372355,-.1471425593])+fork[:3,3]
            foot=pegs[s]+[sign*.03,.093,-.145];res.append(self.reach('thigh_'+s,'calf_'+s,'foot_'+s,foot,[sign*.50,.10,1]));self.align('foot_'+s,'ball_'+s,pegs[s]+[0,.022,0]-self.pos('foot_'+s));wrist=grip-forward*.085+[sign*-.012,.038,0];res.append(self.reach('upperarm_'+s,'lowerarm_'+s,'hand_'+s,wrist,[sign*.55,-1,0]));self.align('hand_'+s,'middle_01_'+s,grip+[0,.008,0]-self.pos('hand_'+s));
            for f in ('index','middle','ring','pinky'):
                n1,n2,n3=[f'{f}_0{k}_{s}' for k in (1,2,3)];self.align(n1,n2,norm(self.pos(n2)-self.pos(n1))*.76+[0,-.55,0]);self.align(n2,n3,norm(self.pos(n3)-self.pos(n2))*.63+[0,-.60,0])
        return max(res)


def accessor(d,b,arr,kind):
    arr=np.asarray(arr,dtype='<f4');offset=len(b);require(offset%4==0,'alignment');b.extend(arr.tobytes());v=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':arr.nbytes});a=len(d['accessors']);row={'bufferView':v,'componentType':5126,'count':len(arr),'type':kind};
    if kind=='SCALAR':row.update(min=[float(arr.min())],max=[float(arr.max())])
    d['accessors'].append(row);return a

def export_animation(d,raw,rotations,times):
    d=copy.deepcopy(d);b=bytearray(raw);ta=accessor(d,b,times,'SCALAR');anim={'name':'steering','channels':[],'samplers':[]}
    for i,rs in sorted(rotations.items()):
        q=np.array(rs);require(np.isfinite(q).all() and np.allclose(np.linalg.norm(q,axis=1),1,atol=1e-6),'quaternions')
        for k in range(1,len(q)):
            if q[k]@q[k-1]<0:q[k]*=-1
        d['nodes'][i]['rotation']=q[0].tolist()
        if np.max(np.abs(q-q[0]))<1e-7:continue
        out=accessor(d,b,q,'VEC4');sam=len(anim['samplers']);anim['samplers'].append({'input':ta,'output':out,'interpolation':'LINEAR'});anim['channels'].append({'sampler':sam,'target':{'node':i,'path':'rotation'}})
    require(anim['channels'],'empty clip');d['animations']=[anim];return encode(d,b)

def build(rig_path,bike_path,fixed,out):
    rig=Rig(rig_path);neutral=GLB(bike_path);require(neutral.sha=='a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134','bike identity');poses={}
    for label,(angle,h) in POSES.items():
        q=GLB(fixed/f'fit-static-{label}.glb');require(q.sha==h,'pose identity');rig.pose(neutral,angle);err={}
        for name in ['Eyebrows','Eyes','SuperHero_Male']:
            p,idx=rig.skin(name);name2='Fit_'+name;actual=np.concatenate([a['POSITION'].reshape(-1,3) for _,a in q.surfaces(name2).values()]);actual=actual@q.world[name2][:3,:3].T+q.world[name2][:3,3];d1=cKDTree(actual).query(p)[0];d2=cKDTree(p).query(actual)[0];err[name]=float(max(d1.max(),d2.max()));require(err[name]<2e-6,'v2 endpoint skin parity')
        poses[label]=err
    times=np.arange(121)/60;angles=-15*np.cos(np.pi*times);rs={i:[] for i in rig.joints};fork=[];rows=[];max_ik=0.;max_translation=0.;first=None
    names=['pelvis','hand_l','hand_r','middle_01_l','middle_01_r','foot_l','foot_r']
    for k,(time,angle) in enumerate(zip(times,angles)):
        max_ik=max(max_ik,rig.pose(neutral,float(angle)));local=np.array(rig.local)
        if first is None:first=local.copy()
        max_translation=max(max_translation,float(np.max(np.abs(local[:,:3,3]-first[:,:3,3]))));require(max_translation<1e-6,'animated local translation drift')
        for i in rs:
            scale=np.linalg.norm(local[i,:3,:3],axis=0);rs[i].append(Rotation.from_matrix(local[i,:3,:3]/scale).as_quat())
        fork.append(Rotation.from_matrix(neutral.local['Fork'][:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix()).as_quat())
        rows.append({'frame':k,'time':float(time),'angle_deg':float(angle),'bones':{n:rig.pos(n).tolist() for n in names},'fork_basis':(neutral.world['Fork'][:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix()).tolist()})
    d=copy.deepcopy(rig.d);d['nodes'][rig.names['Armature']]['translation']=first[rig.names['Armature'],:3,3].tolist();d['materials']=[copy.deepcopy(GLB(fixed/'fit-static-centre.glb').d['materials'][-1])]
    # The source mesh, skin weights and inverse bind matrices remain byte-identical.
    rider_raw=export_animation(d,rig.b,rs,times);bike_i=next(i for i,n in enumerate(neutral.d['nodes']) if n['name']=='Fork');bike_raw=export_animation(neutral.d,neutral.b,{bike_i:fork},times)
    out.mkdir(exist_ok=False);(out/'rider.glb').write_bytes(rider_raw);(out/'bike.glb').write_bytes(bike_raw)
    receipt={'scope':'isolated source rig motion; v2 grip REWORK, not production or device','source_rig_sha256':RIG_SHA,'source_bike_sha256':neutral.sha,'endpoint_nearest_vertex_max_m':poses,'frames':len(rows),'max_ik_residual_m':float(max_ik),'max_local_translation_drift_m':max_translation,'rider_sha256':hashlib.sha256(rider_raw).hexdigest(),'bike_sha256':hashlib.sha256(bike_raw).hexdigest(),'samples':rows}
    (out/'motion.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print({k:v for k,v in receipt.items() if k!='samples'})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('rig','bike','fixed','out'):p.add_argument(x,type=Path)
    a=p.parse_args();build(a.rig,a.bike,a.fixed,a.out)
