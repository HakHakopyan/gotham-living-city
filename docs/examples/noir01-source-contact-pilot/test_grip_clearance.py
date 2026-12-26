"""Synthetic ray controls plus independent VTK cross-check on pinned v2 snapshots."""
import argparse
from pathlib import Path
import unittest
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from grip_clearance import GLB,POSES,SKIN,frame,hits


def locator(tri):
    p=vtk.vtkPoints();p.SetData(numpy_to_vtk(tri.reshape(-1,3),deep=True))
    cells=vtk.vtkCellArray();n=3*len(tri)
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,n+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(np.arange(n,dtype=np.int64),deep=True))
    poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(cells)
    loc=vtk.vtkCellLocator();loc.SetDataSet(poly);loc.BuildLocator();return loc


def vtk_hits(loc,o,d,length):
    # Query exact cells along line; unlike vtkOBBTree, this works on open surfaces.
    points=vtk.vtkPoints();points.SetDataTypeToDouble();ids=vtk.vtkIdList()
    loc.IntersectWithLine(o,o+d*length,0.,points,ids,vtk.vtkGenericCell())
    return sorted(float((np.array(points.GetPoint(i))-o)@d) for i in range(points.GetNumberOfPoints()) if (np.array(points.GetPoint(i))-o)@d>1e-8)


class RayTest(unittest.TestCase):
    def test_controls(self):
        q=np.array([[[.02,-.1,-.1],[.02,.1,-.1],[.02,0,.1]]]);o=np.zeros(3);d=np.array([1.,0,0])
        np.testing.assert_allclose(hits(q,o,d),[.02]);np.testing.assert_allclose(hits(q[:,::-1],o,d),[.02]);self.assertEqual(len(hits(q,o,-d)),0);self.assertEqual(len(hits(q,o,d,.01)),0);self.assertEqual(len(hits(q,o,np.array([0.,1.,0.]))),0)
        two=np.concatenate([q,q+[.01,0,0]]);np.testing.assert_allclose(hits(two,o,d),[.02,.03])
        self.assertEqual(len(hits(q,np.array([0.,1.,0.]),d)),0)


def crosscheck(fixed):
    gs=[GLB(fixed/f'fit-static-{label}.glb') for label,_,_ in POSES];assert all(g.sha==p[2] for g,p in zip(gs,POSES,strict=True))
    n=0;worst=0.
    for side in (-1,1):
        c,axis,up,across,rubber,_=frame(gs[1],side);rlo=locator(rubber)
        for g in gs:
            t=g.world['Fork'];h=g.world[SKIN];p=np.concatenate([a['POSITION'] for _,a in g.surfaces(SKIN).values()]);skin=(p@h[:3,:3].T+h[:3,3]-t[:3,3])@t[:3,:3];slo=locator(skin)
            for axial in (-40,-20,0,20,40):
                for deg in range(5,360,30):
                    a=np.deg2rad(deg);d=np.cos(a)*up+np.sin(a)*across;o=c+axial*.001*axis
                    for tri,loc,length in ((rubber,rlo,.04),(skin,slo,.1)):
                        ours=hits(tri,o,d,length);ref=vtk_hits(loc,o,d,length)
                        assert bool(len(ours))==bool(len(ref)),(side,g.sha,axial,deg,'missing hit')
                        if len(ours):
                            error=max(abs(ours[0]-ref[0]),abs(ours[-1]-ref[-1]));worst=max(worst,error);assert error<2e-6,(side,g.sha,axial,deg,error)
                        n+=1
    print(f'Independent VTK {vtk.vtkVersion.GetVTKVersion()}: {n} ray/mesh comparisons, maximum endpoint difference {worst:.9g} m')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('fixed',type=Path);a=ap.parse_args()
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(RayTest));assert result.wasSuccessful();crosscheck(a.fixed)
