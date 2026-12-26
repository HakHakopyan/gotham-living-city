"""Export the verified v3 grip parameters into a bounded diagnostic steering clip.
No production importer, new fit, or art/device acceptance.
"""
import argparse, copy, hashlib, json, struct
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from rig_motion import Rig, GLB, require, export_animation, RIG_SHA
from refine_grip import HandFit, BIKE_SHA

PARAM_SHA = 'a5c547ba86688959f39d6821ec0cbd56ed8261ae828a7f2ba02304b991a87139'
FIXED_SHA = '6f2e2f0dd6f46659e841e345a1550bbcf669d883ad47f0adb33a31dd6e73ee91'
BONES = ('pelvis','hand_l','hand_r','middle_01_l','middle_01_r','foot_l','foot_r')
ANCHORS = ('pelvis','foot_l','foot_r','ball_l','ball_r','spine_03','Head')
MESHES = ('Eyebrows','Eyes','SuperHero_Male')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_params(path):
    raw = Path(path).read_bytes()
    require(digest(raw)==PARAM_SHA, 'exact reviewed candidate parameters required')
    p = json.loads(raw)
    require(p['rig_sha256']==RIG_SHA and p['bike_sha256']==BIKE_SHA, 'parameter source mismatch')
    require(set(p['parameters'])=={'l','r'}, 'side inventory')
    out = {k:np.asarray(v,dtype=float) for k,v in p['parameters'].items()}
    require(all(v.shape==(21,) and np.isfinite(v).all() for v in out.values()), 'invalid parameters')
    return out


def pose(rig,bike,fits,params,angle):
    rig.pose(bike,angle)
    base = {n:rig.pos(n).copy() for n in ANCHORS}
    for f in fits:
        f.apply(bike,angle,params[f.s])
    require(max(np.linalg.norm(rig.pos(n)-p) for n,p in base.items())<1e-8, 'body anchors changed')
    return np.array(rig.local)


def unpack(raw):
    magic,ver,total,n,tag = struct.unpack_from('<4sIII4s',raw)
    require((magic,ver,total,tag)==(b'glTF',2,len(raw),b'JSON'), 'GLB header')
    size,tag = struct.unpack_from('<I4s',raw,20+n)
    require(tag==b'BIN\0' and size==len(raw)-28-n, 'GLB buffer')
    return json.loads(raw[20:20+n]),raw[28+n:]


def tracks(raw,source,times,allowed,expected_nodes):
    """Independent read of serialized channel data, not in-memory exporter arrays."""
    d,b=unpack(raw);orig,orig_b=unpack(source)
    require(b[:len(orig_b)]==orig_b,'source binary changed')
    for key in ('meshes','skins','images','textures','samplers','scenes'):
        require(d.get(key)==orig.get(key), 'source '+key+' changed')
    require(d['nodes']==expected_nodes, 'node inventory/rest transform changed unexpectedly')
    for key in ('accessors','bufferViews'):
        require(d[key][:len(orig[key])]==orig[key], 'source '+key+' changed')
    require(len(d['animations'])==1 and d['animations'][0]['name']=='steering','clip identity')
    a=d['animations'][0];out={}
    def acc(i,width):
        x=d['accessors'][i];v=d['bufferViews'][x['bufferView']]
        require(x['componentType']==5126 and x['count']==len(times) and x['type']==('SCALAR' if width==1 else 'VEC4'),'clip accessor')
        off=v.get('byteOffset',0)+x.get('byteOffset',0);size=len(times)*width*4
        require(v['buffer']==0 and off>=len(orig_b) and off+size<=len(b) and off+size<=v['byteOffset']+v['byteLength'],'clip bounds')
        return np.frombuffer(b,dtype='<f4',count=len(times)*width,offset=off).reshape(-1,width).astype(float)
    for c in a['channels']:
        i=c['target']['node'];s=a['samplers'][c['sampler']]
        require(i in allowed and i not in out and c['target']['path']=='rotation' and s['interpolation']=='LINEAR','clip target')
        t=acc(s['input'],1).ravel();q=acc(s['output'],4)
        require(np.array_equal(t,times.astype('<f4')) and np.all(np.diff(t)>0),'clock')
        require(np.isfinite(q).all() and np.max(np.abs(np.linalg.norm(q,axis=1)-1))<2e-7,'rotation normalization')
        require(np.min(np.sum(q[1:]*q[:-1],axis=1))>0,'rotation discontinuity')
        out[i]=Slerp(t,Rotation.from_quat(q))
    require(set(out)==allowed,'animated node inventory')
    return d,out


def sample_local(d,tracks,t):
    local=[]
    for i,n in enumerate(d['nodes']):
        m=np.eye(4);r=tracks[i](t) if i in tracks else Rotation.from_quat(n.get('rotation',[0,0,0,1]));m[:3,:3]=r.as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);local.append(m)
    return local


def build(rig_path,bike_path,params_path,fixed_path,out):
    rig=Rig(rig_path);bike=GLB(bike_path);require(bike.sha==BIKE_SHA,'bike identity')
    params=read_params(params_path);fixed=GLB(fixed_path);require(fixed.sha==FIXED_SHA,'material source identity')
    fits=[HandFit(rig,bike,s) for s in (1,-1)]
    times=np.arange(121)/60;angles=-15*np.cos(np.pi*times);rs={i:[] for i in rig.joints};fork=[];first=None;rows=[]
    bike_i=next(i for i,n in enumerate(bike.d['nodes']) if n['name']=='Fork')
    for k,(time,angle) in enumerate(zip(times,angles)):
        local=pose(rig,bike,fits,params,float(angle))
        if first is None:first=local.copy()
        require(np.max(np.abs(local[:,:3,3]-first[:,:3,3]))<1e-6,'translation drift')
        for i in rs:
            scale=np.linalg.norm(local[i,:3,:3],axis=0);rs[i].append(Rotation.from_matrix(local[i,:3,:3]/scale).as_quat())
        fk=bike.local['Fork'][:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix();fork.append(Rotation.from_matrix(fk).as_quat())
        rows.append({'frame':k,'time':float(time),'angle_deg':float(angle),'bones':{n:rig.pos(n).tolist() for n in BONES},'fork_basis':(bike.world['Fork'][:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix()).tolist()})
    d=copy.deepcopy(rig.d);d['nodes'][rig.names['Armature']]['translation']=first[rig.names['Armature'],:3,3].tolist();d['materials']=[copy.deepcopy(fixed.d['materials'][-1])]
    rr=export_animation(d,rig.b,rs,times);br=export_animation(bike.d,bike.b,{bike_i:fork},times)
    # Determine the expected node transforms and channel inventory independently from the fitted poses.
    def expected(src,rots):
        nodes=copy.deepcopy(src['nodes']);active=set()
        for i,rs in rots.items():
            q=np.array(rs);nodes[i]['rotation']=q[0].tolist()
            if np.max(np.minimum(np.linalg.norm(q-q[0],axis=1),np.linalg.norm(q+q[0],axis=1)))>1e-7:active.add(i)
        return nodes,active
    rn,ra=expected(d,rs);bn,ba=expected(bike.d,{bike_i:fork})
    rd,rt=tracks(rr,Path(rig_path).read_bytes(),times,ra,rn);bd,bt=tracks(br,Path(bike_path).read_bytes(),times,ba,bn)
    require(rd['materials']==d['materials'] and bd['materials']==bike.d['materials'],'material parity')
    max_bone=0.;max_skin=0.;max_mid_bone=0.;max_mid_skin=0.;max_fork=0.;max_mid_fork=0.
    for k,t in enumerate(np.arange(241)/120):
        angle=-15*np.cos(np.pi*t);pose(rig,bike,fits,params,float(angle));ref_bones=np.array([rig.pos(n) for n in BONES]);ref_skin={n:rig.skin(n)[0] for n in MESHES}
        rig.local=sample_local(rd,rt,t);rig.update();bone=float(np.max(np.linalg.norm(np.array([rig.pos(n) for n in BONES])-ref_bones,axis=1)))
        skin=max(float(np.max(np.linalg.norm(rig.skin(n)[0]-p,axis=1))) for n,p in ref_skin.items());fk=sample_local(bd,bt,t)[bike_i][:3,:3];want=bike.local['Fork'][:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix();fe=float(np.max(np.abs(fk-want)))
        if k%2:max_mid_bone=max(max_mid_bone,bone);max_mid_skin=max(max_mid_skin,skin);max_mid_fork=max(max_mid_fork,fe)
        else:max_bone=max(max_bone,bone);max_skin=max(max_skin,skin);max_fork=max(max_fork,fe)
    require(max(max_bone,max_skin,max_fork)<2e-6,'serialized keyframe parity')
    require(max(max_mid_bone,max_mid_skin,max_mid_fork)<.00025,'between-key interpolation error')
    # Exact loop closure; no invented geometric or contact acceptance.
    for tr in (rt,bt):
        require(all((s(0).inv()*s(2)).magnitude()<1e-6 for s in tr.values()),'loop discontinuity')
    report={'scope':'offline v3 clip serialization/interpolation only; grip REWORK, no Godot/Mobile/physical evidence','source_rig_sha256':RIG_SHA,'source_bike_sha256':BIKE_SHA,'params_sha256':PARAM_SHA,'frames':len(rows),'serialized_samples':241,'animated_rider_nodes':len(rt),'animated_bike_nodes':len(bt),'max_keyframe_bone_m':max_bone,'max_keyframe_skin_m':max_skin,'max_keyframe_fork_basis_error':max_fork,'max_midpoint_bone_m':max_mid_bone,'max_midpoint_skin_m':max_mid_skin,'max_midpoint_fork_basis_error':max_mid_fork,'rider_sha256':digest(rr),'bike_sha256':digest(br),'samples':rows}
    out.mkdir(exist_ok=False);(out/'rider.glb').write_bytes(rr);(out/'bike.glb').write_bytes(br);(out/'motion.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='samples'})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('rig','bike','params','fixed','out'):p.add_argument(name,type=Path)
    a=p.parse_args();build(a.rig,a.bike,a.params,a.fixed,a.out)
