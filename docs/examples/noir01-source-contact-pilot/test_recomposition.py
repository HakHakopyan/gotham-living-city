"""Independent byte/semantic checks for the exact private source-fit diagnostic."""
import argparse
import copy
import json
from pathlib import Path
import unittest
import numpy as np
import recompose as r
import audit


def require(ok, message):
    if not ok: raise ValueError(message)


def accessor(d,b,i):
    a=copy.deepcopy(d['accessors'][i]);v=copy.deepcopy(d['bufferViews'][a.pop('bufferView')]);off=v.pop('byteOffset',0)
    return a,v,bytes(b[off:off+v['byteLength']])


def mesh(d,b,n):
    out=copy.deepcopy(d['meshes'][n['mesh']]);rows=[]
    for p in out.pop('primitives'):
        mat=d['materials'][p.pop('material')] if 'material' in p else None
        attrs={k:accessor(d,b,i) for k,i in p.pop('attributes').items()}
        rows.append((p.pop('mode',4),p,mat,attrs,accessor(d,b,p.pop('indices'))))
    return out,rows


def verify(base,b,rig,pose,pb,d,db,angle):
    for key in ('materials','meshes','accessors','bufferViews'):
        require(d[key][:len(base[key])]==base[key],key+' source prefix changed')
    require(db[:len(b)]==b,'source binary changed')
    bn,pn,dn=map(r.names,(base,pose,d))
    skins={'Fit_'+n['name'] for n in rig['nodes'] if 'mesh' in n and 'skin' in n}
    require(set(dn)==set(bn)|skins and len(skins)==3,'extra/missing node')
    for name in bn:
        expected=copy.deepcopy(bn[name]);actual=copy.deepcopy(dn[name])
        if name=='Fork':
            q=np.array(expected.pop('rotation'));q2=np.array(actual.pop('rotation'));from scipy.spatial.transform import Rotation
            diff=Rotation.from_quat(q).inv()*Rotation.from_quat(q2)
            require(np.max(np.abs(diff.as_rotvec()-np.array([0,np.radians(angle),0])))<1e-6,'fork angle changed')
        require(expected==actual,'source node changed')
    expected_roots={base['nodes'][i]['name'] for i in base['scenes'][base['scene']]['nodes']}|skins
    require({d['nodes'][i]['name'] for i in d['scenes'][d['scene']]['nodes']}==expected_roots,'roots changed')
    for name in skins:
        a=copy.deepcopy(pn[name]);c=copy.deepcopy(dn[name]);a.pop('mesh');c.pop('mesh')
        require(a==c,'rider transform/extras changed')
        require(mesh(pose,pb,pn[name])==mesh(d,db,dn[name]),'rider mesh changed')
    require('images' not in d and 'textures' not in d,'invented textures')


class Verification(unittest.TestCase):
    def test_exact_three_and_deterministic(self):
        for label,angle in zip(r.POSES,(-15,0,15)):
            pose,pb=r.read(self.rider/f'fit-static-{label}.glb',r.POSES[label]);p=self.fixed/f'fit-static-{label}.glb';d,db=r.read(p)
            verify(self.base,self.b,self.rig,pose,pb,d,db,angle)
            self.assertEqual(p.read_bytes(),r.recompose(self.base,self.b,self.rig,pose,pb,angle))
    def test_negative_mutations(self):
        pose,pb=r.read(self.rider/'fit-static-centre.glb',r.POSES['centre']);d,db=r.read(self.fixed/'fit-static-centre.glb')
        mutations=[lambda x:x['materials'][0].update(doubleSided=False),lambda x:x['meshes'][0]['primitives'][0]['attributes'].pop('TEXCOORD_0'),lambda x:x['nodes'].append({'name':'Fit_Icosphere'}),lambda x:r.names(x)['Fork'].update(rotation=[0,0,0,1]),lambda x:r.names(x)['Fit_Eyes'].update(translation=[0,0,0])]
        for mutate in mutations:
            bad=copy.deepcopy(d);mutate(bad)
            with self.assertRaises(ValueError):verify(self.base,self.b,self.rig,pose,pb,bad,db,0)
        for pos in (0,len(db)-1):
            bad=bytearray(db);bad[pos]^=1
            with self.assertRaises(ValueError):verify(self.base,self.b,self.rig,pose,pb,d,bad,0)
    def test_triangle_contact_control(self):
        # Distinguish true surface intersection from non-overlapping geometry.
        import vtk
        def tri(coords):
            p=vtk.vtkPoints();[p.InsertNextPoint(*x) for x in coords];c=vtk.vtkCellArray();c.InsertNextCell(3);[c.InsertCellPoint(i) for i in range(3)];m=vtk.vtkPolyData();m.SetPoints(p);m.SetPolys(c);return m
        a=tri([(0,0,0),(1,0,0),(0,1,0)])
        b=tri([(.2,.2,-1),(.2,.2,1),(.4,.2,0)])
        c=tri([(3,3,-1),(3,3,1),(4,3,0)])
        self.assertEqual(audit.contacts(a,b)[0],1);self.assertEqual(audit.contacts(a,c)[0],0)
    def test_oriented_face_control(self):
        a={'POSITION':np.array([[[0.,0,0],[1,0,0],[0,1,0]]]),'NORMAL':np.array([[[0.,0,1]]*3])}
        self.assertTrue(audit.compare_faces(a,{k:np.roll(v,1,axis=1) for k,v in a.items()})['parity'])
        self.assertFalse(audit.compare_faces(a,{k:v[:,::-1] for k,v in a.items()})['parity'])
        b=copy.deepcopy(a);b['NORMAL'][0,0,0]=.1;self.assertFalse(audit.compare_faces(a,b)['parity'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('bike');ap.add_argument('rider',type=Path);ap.add_argument('fixed',type=Path);args=ap.parse_args()
    Verification.rider=args.rider;Verification.fixed=args.fixed;Verification.base,Verification.b=r.read(args.bike,r.BIKE);Verification.rig,_=r.read(args.rider/'rider-neutral.glb',r.RIG)
    unittest.main(argv=[__file__],verbosity=2)
