"""Private isolated source-intake diagnostic; not a new compiler or art gate.
Requires the already adapted model, NumPy, and explicit source digest.
Coordinates: GLB/Godot metres, x right/y up/z forward for this source only.
"""
import argparse, hashlib, json, struct, pathlib
import numpy as np

CANDIDATE_SHA='a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134'

def sha(b): return hashlib.sha256(b).hexdigest()
def load(p):
 b=p.read_bytes();assert sha(b)==CANDIDATE_SHA
 magic,version,length,n,tag=struct.unpack_from('<4sIII4s',b);assert (magic,version,length,tag)==(b'glTF',2,len(b),b'JSON')
 d=json.loads(b[20:20+n]);nb,bt=struct.unpack_from('<I4s',b,20+n);assert bt==b'BIN\0' and 28+n+nb==len(b)
 return d,b[28+n:]

def accessor(d,bin,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];assert 'sparse' not in a and v['buffer']==0
 k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];typ=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);stride=v.get('byteStride',k*typ.itemsize)
 return np.ndarray((a['count'],k),dtype=typ,buffer=bin,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(stride,typ.itemsize)).copy()

def surface_height(tris,x,z):
 # Vertical intersection against original triangles, no inferred collision mesh.
 u=tris[:,1]-tris[:,0];v=tris[:,2]-tris[:,0];p=np.array([x,z])-tris[:,0][:,[0,2]]
 det=u[:,0]*v[:,2]-u[:,2]*v[:,0];ok=np.abs(det)>1e-10
 den=np.where(ok,det,1);a=(p[:,0]*v[:,2]-p[:,1]*v[:,0])/den; c=(u[:,0]*p[:,1]-u[:,2]*p[:,0])/den
 ok &= (a>=-1e-6)&(c>=-1e-6)&(a+c<=1+1e-6)
 assert ok.any(),('no surface',x,z)
 return float(np.max((tris[:,0,1]+a*u[:,1]+c*v[:,1])[ok]))

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('glb',type=pathlib.Path);ap.add_argument('out',type=pathlib.Path);args=ap.parse_args()
 d,bin=load(args.glb);meshes={m['name']:m for m in d['meshes']};nodes={n['name']:n for n in d['nodes']}
 def triangles(part,material):
  out=[]
  for p in meshes[part]['primitives']:
   if d['materials'][p['material']]['name']!=material:continue
   v=accessor(d,bin,p['attributes']['POSITION']);i=accessor(d,bin,p['indices']).reshape(-1,3);out.append(v[i])
  return np.concatenate(out)
 seat=triangles('Body','Noir | saddle leather');seat_y=surface_height(seat,0,-.255)
 peg=triangles('Body','Noir | ink rubber');peg=peg[(np.abs(peg[:,:,0])>.15).all(1)&(peg[:,:,1]<.26).all(1)]
 # Footpeg top at the chosen x/z sample. Sample near the end-cap rubber ring.
 foot={}
 for sign,key in [(1,'left'),(-1,'right')]:
  x=sign*.219;z=.100;foot[key]=[x,surface_height(peg,x,z),z]
 grip=triangles('Fork','Noir | ink rubber');grip=grip[(np.abs(grip[:,:,0])>.30).all(1)&(grip[:,:,1]>.28).all(1)&(grip[:,:,2]<-.09).all(1)]
 hands={}
 for sign,key in [(1,'left'),(-1,'right')]:
  # Select vertices at the middle of the actual ribbed grip (not the brake lever).
  sel=grip[(sign*grip[:,:,0]>.30).all(1)&(grip[:,:,2]>-.158).all(1)&(grip[:,:,2]<-.136).all(1)].reshape(-1,3)
  assert len(sel)>10
  center=(sel.min(0)+sel.max(0))/2;hands[key]=center.tolist()
 resources=[]
 for name,m in meshes.items():
  tris=sum(d['accessors'][p['indices']]['count']//3 for p in m['primitives']);resources.append({'part':name,'triangles':tris,'surfaces':len(m['primitives']),'missing_uv_surfaces':sum('TEXCOORD_0' not in p['attributes'] for p in m['primitives'])})
 result={'scope':'isolated source mesh contact candidates, not posed rider or art acceptance','source_sha256':CANDIDATE_SHA,'parts':resources,'material_count':len(d['materials']),'double_sided_materials':sum(m.get('doubleSided',False) for m in d['materials']),'embedded_images':len(d.get('images',[])),'anchors':{'seat':{'parent':'Body','local_m':[0,seat_y,-.255]},'foot_left':{'parent':'Body','local_m':foot['left']},'foot_right':{'parent':'Body','local_m':foot['right']},'grip_left':{'parent':'Fork','local_m':hands['left']},'grip_right':{'parent':'Fork','local_m':hands['right']}},'notes':['Seat and foot heights are triangle intersections; grip centers are local vertex-envelope estimates; left/right follows source x signs.','Exact current prepared exporter cannot represent doubleSided; stand has no authored UV; existing prepared runtime handoff requires embedded material images. No synthetic image/UV or silent culling change permitted.']}
 args.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
