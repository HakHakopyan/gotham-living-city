"""Fast source-level tests independent of bpy."""
import unittest
from architecture import Architecture

class ArchitectureTests(unittest.TestCase):
    def test_outward_glass(self):
        for side,expected in enumerate([(0,-1,0),(0,1,0),(-1,0,0),(1,0,0)]):
            groups={}
            a=Architecture(23,25,groups)
            a.lancet(side,0,2,1.4,1.5,.7,"WarmWindows")
            verts,faces=groups["WarmWindows"]
            self.assertEqual(len(faces),1)
            n=[0.,0.,0.]
            points=[verts[i] for i in faces[0]]
            for p,q in zip(points,points[1:]+points[:1]):
                n[0]+=(p[1]-q[1])*(p[2]+q[2])
                n[1]+=(p[2]-q[2])*(p[0]+q[0])
                n[2]+=(p[0]-q[0])*(p[1]+q[1])
            self.assertGreater(sum(x*y for x,y in zip(n,expected)),0)
            self.assertEqual(len(verts)-2,7)
    def test_invalid_bays(self):
        a=Architecture(23,25,{})
        with self.assertRaises(ValueError):
            a.shell_row(0,0,2,[(0,1,1.4,1.5,.7,"WarmWindows")])
        with self.assertRaises(ValueError):
            a.shell_row(0,0,4,[(0,.3,1.4,1.5,.7,"WarmWindows"),(.2,.3,1.4,1.5,.7,"WarmWindows")])
    def test_valid_bay(self):
        groups={}
        a=Architecture(23,25,groups)
        a.shell_row(0,0,4,[(0,.3,1.4,1.5,.7,"WarmWindows")])
        self.assertIn("Masonry",groups)
        self.assertIn("Stone",groups)
        self.assertIn("Metal",groups)
        for verts,faces in groups.values():
            for face in faces:
                self.assertGreaterEqual(len(face),3)
                self.assertEqual(len(set(face)),len(face))
                self.assertTrue(all(0<=i<len(verts) for i in face))
    def test_complete_recipe_budget(self):
        from old_01_geometry import build_geometry
        groups=build_geometry()
        triangles=sum(len(face)-2 for _,faces in groups.values() for face in faces)
        print(f"Source triangle estimate: {triangles}")
        self.assertLess(triangles,48736)
        self.assertEqual(len(groups),7)
        for verts,faces in groups.values():
            self.assertTrue(all(0<=idx<len(verts) for face in faces for idx in face))
if __name__=="__main__":
    unittest.main()
