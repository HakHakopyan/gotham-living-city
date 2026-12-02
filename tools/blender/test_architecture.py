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

    def test_rectangular_row_glass_normals(self):
        from old_01_geometry import rectangular_row
        for side,expected in enumerate([(0,-1,0),(0,1,0),(-1,0,0),(1,0,0)]):
            groups={}
            rectangular_row(Architecture(23,25,groups),side,0,4,[(0,.5,1.8,2.4,"WarmWindows")])
            verts,faces=groups["WarmWindows"]
            self.assertEqual(len(faces),1)
            self.assertEqual(len(faces[0]),4)
            points=[verts[i] for i in faces[0]]
            n=[0.,0.,0.]
            for p,q in zip(points,points[1:]+points[:1]):
                n[0]+=(p[1]-q[1])*(p[2]+q[2])
                n[1]+=(p[2]-q[2])*(p[0]+q[0])
                n[2]+=(p[0]-q[0])*(p[1]+q[1])
            self.assertGreater(sum(x*y for x,y in zip(n,expected)),0)

    def test_n01_building_uses_rectangular_windows_and_flat_roof(self):
        from old_01_geometry import build_geometry
        groups=build_geometry()
        for name in ("WarmWindows","CoolWindows","UnlitWindows"):
            verts,faces=groups[name]
            self.assertTrue(faces)
            self.assertTrue(all(len(face)==4 for face in faces))
        roof_verts,_=groups["Roof"]
        self.assertAlmostEqual(max(p[2] for p in roof_verts),31.0)
        self.assertTrue(all(abs(p[0])<11.5 and abs(p[1])<12.5 for p in roof_verts))
        # Roof consists only of flat slab and flat mechanical cap.
        self.assertEqual(len(roof_verts),16)

    def test_n02_office_occupancy(self):
        from old_01_geometry import OFFICE_OCCUPANCY, PANE_STATES, build_geometry
        rows = [row for side in OFFICE_OCCUPANCY for row in side]
        cells = "".join(rows)
        self.assertEqual(len(cells),156)
        self.assertTrue(set(cells)<=set(PANE_STATES))
        lit = len(cells)-cells.count(".")
        self.assertTrue(.20 <= lit/len(cells) <= .30)
        self.assertLess(cells.count("c")/len(cells),.05)
        self.assertTrue(any(set(row)=={"."} for row in rows))
        self.assertTrue(any("wW" in row or "rW" in row for row in rows))
        self.assertEqual(cells.count("B"),5)
        self.assertEqual(cells.count("s"),3)
        self.assertEqual(build_geometry(),build_geometry())

    def test_n02_partition_glazing(self):
        from old_01_geometry import glazing_faces, PANE_STATES
        for side,expected in enumerate([(0,-1,0),(0,1,0),(-1,0,0),(1,0,0)]):
            for code in ("w","r","W","c","B","s"):
                groups={}
                glazing_faces(Architecture(23,25,groups),side,-1,1,1,3,PANE_STATES[code])
                rects=[]
                lit_area=0.0
                for label,(verts,faces) in groups.items():
                    for face in faces:
                        pts=[verts[i] for i in face]
                        n=[0.,0.,0.]
                        for p,q in zip(pts,pts[1:]+pts[:1]):
                            n[0]+=(p[1]-q[1])*(p[2]+q[2])
                            n[1]+=(p[2]-q[2])*(p[0]+q[0])
                            n[2]+=(p[0]-q[0])*(p[1]+q[1])
                        self.assertGreater(sum(x*y for x,y in zip(n,expected)),0)
                        axis=0 if side<2 else 1
                        l,r=min(p[axis] for p in pts),max(p[axis] for p in pts)
                        b,t=min(p[2] for p in pts),max(p[2] for p in pts)
                        rects.append((l,r,b,t))
                        self.assertTrue(-1<=l<r<=1 and 1<=b<t<=3)
                        if label!="UnlitWindows":
                            lit_area+=(r-l)*(t-b)
                self.assertEqual(len(rects),4 if code in ("B","s") else 3)
                if code in ("B","s"):
                    expected_area = 4*(1-PANE_STATES[code][2]-PANE_STATES[code][3])*(.5 if code=="s" else 1)
                    self.assertAlmostEqual(lit_area,expected_area)
                self.assertAlmostEqual(sum((r-l)*(t-b) for l,r,b,t in rects),4.0)
                self.assertGreater(lit_area,0)
                self.assertLess(lit_area,3.0)
                for i,(l,r,b,t) in enumerate(rects):
                    for L,R,B,T in rects[i+1:]:
                        if min(t,T)>max(b,B):
                            self.assertLessEqual(min(r,R)-max(l,L),0)
        with self.assertRaises(ValueError):
            glazing_faces(Architecture(23,25,{}),0,-1,1,1,3,("WarmWindows","WarmWindows",1))
        for lower in (-.1,.5,.8):
            with self.assertRaises(ValueError):
                glazing_faces(Architecture(23,25,{}),0,-1,1,1,3,("WarmWindows","WarmWindows",.5,lower))

    def test_commercial_joinery(self):
        from old_01_geometry import commercial_joinery
        for side in (0,3):
            for width,entrance,metal in ((2.65,True,36),(2.0,False,12),(4.5,False,18)):
                groups={}
                commercial_joinery(Architecture(23,25,groups),side,0,.3,width,3.8,entrance)
                self.assertEqual(set(groups),{"Metal","Stone"})
                self.assertEqual(len(groups["Metal"][1]),metal)
                self.assertEqual(len(groups["Stone"][1]),6)
                for verts,faces in groups.values():
                    for x,y,z in verts:
                        u,dep=(-x,-y-12.5) if side==0 else (-y,x-11.5)
                        self.assertLessEqual(abs(u),width/2)
                        self.assertTrue(-.56-1e-8<=dep<0)
                        self.assertTrue(.3-1e-8<=z<=4.1)
                    self.assertTrue(all(0<=idx<len(verts) for face in faces for idx in face))
        with self.assertRaises(ValueError):
            commercial_joinery(Architecture(23,25,{}),0,0,.3,1.0,3.8)

    def test_ground_composition_and_glazing(self):
        from old_01_geometry import (commercial_glazing, commercial_transom,
            public_ground_openings, public_ground_piers, public_office_columns, rectangular_row)
        for side in (0,3):
            openings=public_ground_openings(side)
            self.assertEqual(len(openings),5 if side==0 else 4)
            self.assertGreater(max(x[2] for x in openings),4.4)
            self.assertEqual(sum(u==0 for u,*_ in openings),1 if side==0 else 0)
            cols=public_office_columns(side)
            groups={}
            public_ground_piers(Architecture(23,25,groups),side,cols,openings)
            self.assertEqual(len(groups["Stone"][1]),36)
            for x,y,z in groups["Stone"][0]:
                u=-x if side==0 else -y
                self.assertTrue(all(abs(u-c)>=width/2-1e-8 for c,_,width,_,_ in openings))
            rectangular_row(Architecture(23,25,{}),side,.30,4.68,openings,"Stone",
                            commercial=True,entrance_u=0 if side==0 else None)
            for u,b,w,h,state in openings:
                entrance=side==0 and u==0
                rise,split=commercial_transom(w,h,entrance)
                groups={}
                commercial_glazing(Architecture(23,25,groups),side,u,b,w,h,state,entrance)
                rects=[]
                for label,(verts,faces) in groups.items():
                    for face in faces:
                        points=[verts[i] for i in face]
                        us=[-x if side==0 else -y for x,y,z in points]
                        zs=[z for x,y,z in points]
                        rect=(min(us),max(us),min(zs),max(zs));rects.append(rect)
                        if rect[2]>=b+rise-1e-8:
                            self.assertEqual(label,"UnlitWindows")
                        self.assertTrue(all(abs((-y-12.5 if side==0 else x-11.5)+.56)<1e-8 for x,y,z in points))
                self.assertEqual(len(rects),3 if split else 2)
                self.assertAlmostEqual(sum((r-l)*(t-b0) for l,r,b0,t in rects),w*h)
                for i,(l,r,b0,t) in enumerate(rects):
                    for L,R,B,T in rects[i+1:]:
                        if min(t,T)>max(b0,B)+1e-8:
                            self.assertLessEqual(min(r,R)-max(l,L),1e-8)
        with self.assertRaises(ValueError):
            public_ground_openings(2)
        with self.assertRaises(ValueError):
            public_ground_piers(Architecture(23,25,{}),0,[-4,4],[(0,.45,4.5,3.6,"UnlitWindows")])

    def test_restrained_piers(self):
        from old_01_geometry import restrained_piers
        for side in range(4):
            groups={}
            restrained_piers(Architecture(23,25,groups),side,[-3,0,3],public=side in (0,3))
            if side in (0,3):
                self.assertEqual(set(groups),{"Masonry"})
                verts,faces=groups["Masonry"]
                self.assertEqual(len(faces),12)
                for x,y,z in verts:
                    depth=-y-12.5 if side==0 else x-11.5
                    self.assertLessEqual(depth,.131)
                    self.assertGreaterEqual(depth,-.051)
            else:
                self.assertFalse(groups)
        with self.assertRaises(ValueError):
            restrained_piers(Architecture(23,25,{}),0,[1,0],public=True)

    def test_public_bay_hierarchy(self):
        from old_01_geometry import public_office_columns, public_office_opening, restrained_piers
        for side in (0,3):
            cols=public_office_columns(side)
            gaps=[b-a for a,b in zip(cols,cols[1:])]
            self.assertEqual(len(cols),7)
            self.assertEqual(cols,[-u for u in reversed(cols)])
            self.assertEqual([i for i,g in enumerate(gaps) if g>=3.25],[1,4])
            for floor in range(6):
                dims=[public_office_opening(floor,bay) for bay in range(7)]
                for sill,width,height in dims:
                    self.assertGreater(sill,0)
                    self.assertLess(sill+height,3.34)
                for i,gap in enumerate(gaps):
                    self.assertGreater(gap-(dims[i][1]+dims[i+1][1])/2,.50)
                groups={}
                restrained_piers(Architecture(23,25,groups),side,cols,True,3.25,.84)
                self.assertEqual(len(groups["Masonry"][1]),12)
                for i in (1,4):
                    self.assertGreater(gaps[i]-(dims[i][1]+dims[i+1][1])/2,.84)
            self.assertGreater(public_office_opening(0,0)[2],public_office_opening(3,0)[2])
            self.assertGreater(public_office_opening(3,0)[2],public_office_opening(5,0)[2])
        with self.assertRaises(ValueError):
            public_office_columns(2)
        with self.assertRaises(ValueError):
            public_office_opening(6,0)

    def test_articulated_public_piers_and_entrance(self):
        from old_01_geometry import restrained_piers, public_office_columns, entrance_steps
        for side in range(4):
            groups={}
            cols=public_office_columns(side) if side in (0,3) else [-8,-4,0,4,8]
            restrained_piers(Architecture(23,25,groups),side,cols,
                             public=side in (0,3),min_gap=3.25,pier_width=.94,stepped=True)
            if side not in (0,3):
                self.assertFalse(groups)
                continue
            self.assertEqual(len(groups["Masonry"][1]),12)
            self.assertEqual(len(groups["Stone"][1]),24)
            for label,(verts,_) in groups.items():
                for x,y,z in verts:
                    u,dep=(-x,-y-12.5) if side==0 else (-y,x-11.5)
                    self.assertTrue(-.041<=dep<=.381)
                    self.assertTrue(5.25-1e-8<=z<=25.31+1e-8)
                    # No projected element intrudes into even the widest office opening.
                    self.assertGreater(min(abs(u-c) for c in cols),.90)
                self.assertAlmostEqual(max((-y-12.5 if side==0 else x-11.5)
                                           for x,y,z in verts),.38 if label=="Stone" else .28)
        groups={}
        entrance_steps(Architecture(23,25,groups),0,0,2.65)
        verts,faces=groups["Stone"]
        self.assertEqual(len(faces),12)
        self.assertEqual(len(verts),16)
        for part,top,lo,hi in ((verts[:8],.30,.05,.37),(verts[8:],.15,.37,.69)):
            self.assertAlmostEqual(min(z for x,y,z in part),0)
            self.assertAlmostEqual(max(z for x,y,z in part),top)
            self.assertAlmostEqual(min(-y-12.5 for x,y,z in part),lo)
            self.assertAlmostEqual(max(-y-12.5 for x,y,z in part),hi)
            self.assertTrue(all(abs(x)<=1.325+1e-8 for x,y,z in part))
        with self.assertRaises(ValueError):
            entrance_steps(Architecture(23,25,{}),0,0,2.65,.50)

    def test_recessed_attic_is_four_sided(self):
        from old_01_geometry import build_geometry, recessed_attic, ATTIC_SETBACK_M, ATTIC_BASE_Z, public_office_columns
        self.assertAlmostEqual(ATTIC_SETBACK_M,1.25)
        for side in range(4):
            groups={}
            cols=public_office_columns(side) if side in (0,3) else [-8,-4.8,-1.6,1.6,4.8,8]
            arch=Architecture(23-2*ATTIC_SETBACK_M,25-2*ATTIC_SETBACK_M,groups)
            recessed_attic(arch,side,cols)
            verts,faces=groups["UnlitWindows"]
            self.assertEqual(len(faces),len(cols))
            for x,y,z in verts:
                depth=(-y-12.5,y-12.5,-x-11.5,x-11.5)[side]
                self.assertAlmostEqual(depth,-ATTIC_SETBACK_M-.56)
                self.assertTrue(26.06-1e-8<=z<=27.91+1e-8)
            self.assertEqual(set(groups),{"Stone","Metal","UnlitWindows"})
        groups=build_geometry()
        # First masonry box remains the identifiable lower opaque core;
        # the upper core is separately recessed and supports the upper shell.
        masonry=groups["Masonry"][0]
        for points, half_x, half_y, low, high in (
            (masonry[:8],10.6,11.6,.30,ATTIC_BASE_Z),
            (masonry[8:16],9.35,10.35,ATTIC_BASE_Z,28.70)):
            self.assertAlmostEqual(max(abs(x) for x,y,z in points),half_x)
            self.assertAlmostEqual(max(abs(y) for x,y,z in points),half_y)
            self.assertAlmostEqual(min(z for x,y,z in points),low)
            self.assertAlmostEqual(max(z for x,y,z in points),high)
        # No unrecessed masonry or glazing at the upper storey.
        for label in ("Masonry","UnlitWindows","WarmWindows","CoolWindows"):
            for x,y,z in groups[label][0]:
                if z>ATTIC_BASE_Z+1e-8:
                    self.assertLessEqual(abs(x),11.5-ATTIC_SETBACK_M+1e-8)
                    self.assertLessEqual(abs(y),12.5-ATTIC_SETBACK_M+1e-8)
        roof=groups["Roof"][0][:8]
        self.assertAlmostEqual(max(abs(x) for x,y,z in roof),9.75)
        self.assertAlmostEqual(max(abs(y) for x,y,z in roof),10.75)
        self.assertEqual(set(groups),{"Masonry","Stone","Roof","Metal","WarmWindows","CoolWindows","UnlitWindows"})

    def test_rectangular_row_corner_ownership(self):
        from old_01_geometry import rectangular_row
        for side in range(4):
            groups={}
            rectangular_row(Architecture(23,25,groups),side,0,3,[])
            verts,faces=groups["Masonry"]
            axis=0 if side<2 else 1
            half=11.5 if side<2 else 12.5
            self.assertEqual(len(faces),6)
            self.assertAlmostEqual(min(p[axis] for p in verts),-half+.90)
            self.assertAlmostEqual(max(p[axis] for p in verts),half-.90)
            with self.assertRaises(ValueError):
                rectangular_row(Architecture(23,25,{}),side,0,3,
                                [(half-.95,.5,.5,1.5,"UnlitWindows")])
        for bad in (0,-1,12,float("nan")):
            with self.assertRaises(ValueError):
                rectangular_row(Architecture(23,25,{}),0,0,3,[],corner_width=bad)

if __name__=="__main__":
    unittest.main()
