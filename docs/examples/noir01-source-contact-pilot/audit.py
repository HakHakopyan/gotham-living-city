"""Offline source/posed snapshot diagnostic. No production admission or engine claim."""
import argparse, hashlib, json, struct
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy


def require(ok, message):
    if not ok: raise ValueError(message)


def sha(raw): return hashlib.sha256(raw).hexdigest()


class GLB:
    def __init__(self, path):
        raw=Path(path).read_bytes(); self.sha=sha(raw)
        require(len(raw)>=28 and len(raw)<=64*1024**2,'GLB size')
        magic,version,size,n,tag=struct.unpack_from('<4sIII4s',raw)
        require((magic,version,size,tag)==(b'glTF',2,len(raw),b'JSON') and 20+n+8<=len(raw),'GLB header')
        m,tag=struct.unpack_from('<I4s',raw,20+n)
        require(tag==b'BIN\0' and 28+n+m==len(raw),'BIN chunk')
        self.d=json.loads(raw[20:20+n]);self.b=raw[28+n:]
        d=self.d
        require(len(d['buffers'])==1 and not any('uri' in x for x in d['buffers']+d.get('images',[])),'external data')
        require(not d.get('extensionsRequired') and not d.get('skins') and not d.get('animations'),'unsupported dynamic input')
        self.nodes={x['name']:x for x in d['nodes']};require(len(self.nodes)==len(d['nodes']),'duplicate names')
        self.parent={};self.local={}
        for name,node in self.nodes.items():
            require('matrix' not in node and 'skin' not in node,'unsupported node')
            scale=np.array(node.get('scale',[1]*3));require(np.allclose(scale,1,rtol=0,atol=1e-6),'nonrigid transform')
            t=np.eye(4);t[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix();t[:3,3]=node.get('translation',[0]*3)
            self.local[name]=t
            for i in node.get('children',[]):
                child=d['nodes'][i]['name'];require(child not in self.parent,'multiple parents');self.parent[child]=name
        self.world={}
        def visit(name,active):
            require(name not in active,'cycle')
            if name not in self.world:
                self.world[name]=visit(self.parent[name],active|{name})@self.local[name] if name in self.parent else self.local[name]
            return self.world[name]
        for name in self.nodes:visit(name,set())

    def accessor(self,i):
        a=self.d['accessors'][i];v=self.d['bufferViews'][a['bufferView']]
        require(not a.get('sparse') and v['buffer']==0,'unsupported accessor')
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        stride=v.get('byteStride',width*dt.itemsize);offset=v.get('byteOffset',0)+a.get('byteOffset',0);count=a['count'];end=offset+(count-1)*stride+width*dt.itemsize
        require(count>0 and stride>=width*dt.itemsize and offset>=v.get('byteOffset',0) and end<=v.get('byteOffset',0)+v['byteLength']<=len(self.b),'accessor bounds')
        arr=np.ndarray((count,width),dtype=dt,buffer=self.b,offset=offset,strides=(stride,dt.itemsize))
        require(np.isfinite(arr).all(),'nonfinite accessor')
        if a.get('normalized'):
            require(dt.kind=='u','unsupported normalized accessor');arr=arr.astype('f8')/np.iinfo(dt).max
        return arr

    def surfaces(self,name):
        node=self.nodes[name];out={}
        for q in self.d['meshes'][node['mesh']]['primitives']:
            require(q.get('mode',4)==4 and 'targets' not in q and 'indices' in q,'unsupported primitive')
            mat=self.d['materials'][q['material']] if 'material' in q else {}
            label=mat.get('name','(default)');require(label not in out,'duplicate material surface')
            idx=self.accessor(q['indices']).reshape(-1);require(idx.dtype.kind=='u' and len(idx)%3==0,'indices')
            attrs={k:self.accessor(v) for k,v in q['attributes'].items()};require('POSITION' in attrs and 'NORMAL' in attrs and all(len(a)==len(attrs['POSITION']) for a in attrs.values()) and max(idx)<len(attrs['POSITION']),'attributes')
            out[label]=(mat,{k:a[idx].reshape(-1,3,a.shape[1]).astype('f8') for k,a in attrs.items()})
        return out

    def poly(self,name,attrs):
        p=attrs['POSITION'].reshape(-1,3);t=self.world[name];p=p@t[:3,:3].T+t[:3,3]
        points=vtk.vtkPoints();points.SetData(numpy_to_vtk(p,deep=True));cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,len(p)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(np.arange(len(p),dtype=np.int64),deep=True));out=vtk.vtkPolyData();out.SetPoints(points);out.SetPolys(cells);return out


def compare_faces(a,b,tol=2e-6):
    require(set(a)==set(b),'attribute semantics changed')
    pa,pb=a['POSITION'],b['POSITION'];require(pa.shape==pb.shape,'triangle count changed')
    neighbors=cKDTree(pb.mean(1)).query_ball_point(pa.mean(1),tol);used=set();maxerr={k:0. for k in a};changed={k:0 for k in a}
    for i,ns in enumerate(neighbors):
        matches=[]
        for j in ns:
            if j in used:continue
            for shift in range(3):
                # Match oriented geometric triangles; compare every associated attribute.
                err={k:float(np.max(np.abs(a[k][i]-np.roll(b[k][j],shift,axis=0)))) for k in a}
                if err['POSITION']<=tol:matches.append((max(err.values()),j,err))
        if not matches:continue
        _,j,err=min(matches,key=lambda m:(m[0],m[1]));used.add(j)
        maxerr={k:max(maxerr[k],err[k]) for k in a};changed={k:changed[k]+int(err[k]>tol) for k in a}
    return {'matched':len(used),'triangles':len(pa),'parity':len(used)==len(pa) and not any(changed.values()),'max_error':maxerr,'changed_triangles':changed}


def contacts(a,b):
    f=vtk.vtkCollisionDetectionFilter();f.SetInputData(0,a);f.SetInputData(1,b)
    t0=vtk.vtkTransform();t1=vtk.vtkTransform();f.SetTransform(0,t0);f.SetTransform(1,t1)
    f.SetBoxTolerance(0);f.SetCellTolerance(0);f.SetNumberOfCellsPerNode(2);f.SetCollisionModeToAllContacts();f.Update()
    count=f.GetNumberOfContacts();p=f.GetContactsOutput().GetPoints()
    return count,vtk_to_numpy(p.GetData()).astype('f8') if count and p is not None else np.empty((0,3))


def audit(source,snapshot,turn_node,angle,rider_names,anchors):
    require(set(snapshot.nodes)==set(source.nodes)|set(rider_names),'unexpected node inventory')
    rows=[];transforms=[];intersections=[]
    for name in source.nodes:
        require(snapshot.parent.get(name)==source.parent.get(name),'parent changed')
        wanted=source.local[name].copy()
        if name==turn_node:wanted[:3,:3]=wanted[:3,:3]@Rotation.from_euler('y',angle,degrees=True).as_matrix()
        transforms.append({'node':name,'max_error':float(np.max(np.abs(wanted-snapshot.local[name])))})
        src,dst=source.surfaces(name),snapshot.surfaces(name);require(src.keys()==dst.keys(),'material slots changed')
        for label,(mat,a) in src.items():
            mat2,b=dst[label];row=compare_faces(a,b);row.update(node=name,material=label,material_exact=mat==mat2,double_sided=mat.get('doubleSided',False),uv='TEXCOORD_0' in a);rows.append(row)
            bike=snapshot.poly(name,b)
            for rider in rider_names:
                for _,(_,attrs) in snapshot.surfaces(rider).items():
                    count,pts=contacts(bike,snapshot.poly(rider,attrs))
                    if not count:continue
                    rec={'node':name,'material':label,'rider':rider,'triangle_contact_pairs':count}
                    if len(pts):
                        dist=np.stack([np.linalg.norm(pts-p,axis=1) for p in anchors.values()],axis=1);nearest=np.argmin(dist,axis=1);counts={key:int(np.sum((nearest==i)&(dist[:,i]<=.10))) for i,key in enumerate(anchors)}
                        rec.update(intersection_points=len(pts),within_100mm_of_nearest_socket=counts,outside_all_100mm=int(np.sum(np.min(dist,axis=1)>.10)),bounds_m=[pts.min(0).tolist(),pts.max(0).tolist()])
                    intersections.append(rec)
    return {'sha256':snapshot.sha,'angle_deg':angle,'surfaces':rows,'transforms':transforms,'contacts':intersections}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=Path);ap.add_argument('rider_dir',type=Path);ap.add_argument('out',type=Path);args=ap.parse_args()
    source=GLB(args.source);receipt=json.loads((args.rider_dir/'rider-fit-receipt.json').read_text());require(source.sha==receipt['bike_sha256'],'source identity')
    poses=[]
    for label,pose in zip(('left','centre','right'),receipt['poses'],strict=True):
        require(pose['angle_deg']=={'left':-15,'centre':0,'right':15}[label],'pose order')
        snap=GLB(args.rider_dir/f'fit-static-{label}.glb');riders=sorted(set(snap.nodes)-set(source.nodes));require(len(riders) in (3,4),'rider mesh count')
        anchors={k:np.array([v[0],v[2],-v[1]]) for k,v in pose['targets_m'].items()}
        poses.append(audit(source,snap,'Fork',pose['angle_deg'],riders,anchors))
    result={'scope':'offline triangle parity and surface intersections; no renderer, no penetration depth, no physical/art acceptance','source_sha256':source.sha,'receipt_sha256':sha((args.rider_dir/'rider-fit-receipt.json').read_bytes()),'vtk':vtk.vtkVersion.GetVTKVersion(),'poses':poses}
    with args.out.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')


if __name__=='__main__':main()
