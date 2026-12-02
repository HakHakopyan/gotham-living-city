"""Offline profile and reusable adapter tests without bpy."""
import unittest
from reference_studio import profile, apply_glazing, apply_quality, inset_face, GLASS, QUALITY
from types import SimpleNamespace
from reference_studio import FINISHES, finish_assignments

class ReferenceStudioTests(unittest.TestCase):
    def test_environment_is_directional_and_distinct(self):
        day, night = profile("day"), profile("night")
        for p in (day, night):
            self.assertTrue(all(h > z for h, z in zip(p["horizon"], p["zenith"])))
        self.assertGreater(day["strength"], night["strength"])
        day["strength"] = 0
        self.assertEqual(profile("day")["strength"], .8)
        with self.assertRaises(KeyError):
            profile("unknown")

    def test_glazing_preserves_unrelated_inputs_on_multiple_objects(self):
        def material():
            inputs = {k: SimpleNamespace(default_value=v) for k,v in
                      {"Roughness": .28, "Metallic": .12, "IOR": 1.45, "Emission Strength": .6}.items()}
            return SimpleNamespace(node_tree=SimpleNamespace(nodes={"Principled BSDF":SimpleNamespace(inputs=inputs)}))
        items = [material(), material()]
        apply_glazing(items)
        for m in items:
            p = m.node_tree.nodes["Principled BSDF"].inputs
            self.assertEqual(p["Metallic"].default_value, 0)
            self.assertEqual(p["Roughness"].default_value, GLASS["roughness"])
            self.assertEqual(p["IOR"].default_value, 1.5)
            self.assertEqual(p["Emission Strength"].default_value, .6)

    def test_quality_profile(self):
        scene=SimpleNamespace(cycles=SimpleNamespace(),view_settings=SimpleNamespace())
        apply_quality(scene)
        self.assertEqual(scene.cycles.samples, QUALITY["samples"])
        self.assertTrue(scene.cycles.use_adaptive_sampling)
        self.assertEqual(scene.view_settings.view_transform, "AgX")

    def test_inset_face_all_outward_directions(self):
        for normal in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            # Local vertical plane in arbitrary world position.
            tangent=(-normal[1],normal[0],0)
            origin=(5,7,9)
            points=[tuple(origin[i]+u*tangent[i]+(z if i==2 else 0) for i in range(3))
                    for u,z in ((0,0),(2,0),(2,3),(0,3))]
            moved=inset_face(points,normal,.18,.34)
            for a,b in zip(points,moved):
                self.assertAlmostEqual(sum((a[i]-b[i])*normal[i] for i in range(3)),.18)
                self.assertEqual(a[2],b[2])
            self.assertEqual(len(moved),len(points))

    def test_inset_rejects_bad_clearance_normal_and_polygon(self):
        points=[(0,0,0),(0,1,0),(0,1,1)]
        for normal,depth,clearance in (((2,0,0),.18,.34),((1,0,0),.34,.34),
                                       ((1,0,0),.001,.34),((1,0,0),float("nan"),.34)):
            with self.assertRaises(ValueError):
                inset_face(points,normal,depth,clearance)
        with self.assertRaises(ValueError):
            inset_face([(0,0,0),(0,1,0),(1,1,1)],(1,0,0),.18,.34)


class ReferenceFinishTests(unittest.TestCase):
    def test_curated_profiles_are_bounded(self):
        for variants in FINISHES.values():
            self.assertEqual([v[0] for v in variants], ["base", "aged", "soiled"])
            self.assertEqual(sum(v[3] for v in variants), 100)
            self.assertGreater(variants[0][3], 50)
            for _, tint, roughness, weight in variants:
                self.assertTrue(all(.60 <= x <= 1 for x in tint))
                self.assertTrue(1 <= roughness <= 1.2)
                self.assertGreater(weight, 0)

    def test_element_coherence_repeat_and_reorder(self):
        vertices, faces = [], []
        for i in range(100):
            n = len(vertices)
            vertices.extend([(i*2,0,0),(i*2+1,0,0),(i*2+1,0,1),(i*2,0,1)])
            faces.extend([(n,n+1,n+2),(n,n+2,n+3)])
        for family in FINISHES:
            choices, counts = finish_assignments(vertices, faces, family)
            self.assertEqual(sum(counts.values()),100)
            self.assertTrue(all(n > 0 for n in counts.values()))
            self.assertTrue(all(choices[i] == choices[i+1] for i in range(0,len(choices),2)))
            self.assertEqual((choices, counts), finish_assignments(vertices, faces, family))
            self.assertEqual((choices[::-1], counts), finish_assignments(vertices, faces[::-1], family))
            reversed_vertices = vertices[::-1]
            remapped_faces = [tuple(len(vertices)-1-v for v in f) for f in faces]
            self.assertEqual((choices, counts), finish_assignments(reversed_vertices, remapped_faces, family))

    def test_long_trim_and_invalid_inputs(self):
        vertices = [(0,0,0),(10,0,0),(10,0,1),(0,0,1)]
        faces = [(0,1,2,3)]
        self.assertEqual(finish_assignments(vertices, faces, "brick")[0], ["base"])
        for bad in ([(0,1,9)], [(0,0,1)], []):
            with self.assertRaises(ValueError):
                finish_assignments(vertices, bad, "brick")
        with self.assertRaises(ValueError):
            finish_assignments(vertices, faces, "unknown")
        with self.assertRaises(ValueError):
            finish_assignments(vertices, faces, "brick", span_limit_m=float("nan"))


class ReferenceBackingLightTests(unittest.TestCase):
    def test_pane_local_vertical_uv(self):
        from reference_studio import backing_uv, BACKING_LIGHT
        for n in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            tangent=(-n[1],n[0],0)
            for origin,width,height in (((5,7,9),2,3),((-12,4,0.2),.7,1.1)):
                points=[tuple(origin[i]+u*tangent[i]+(z if i==2 else 0)
                              for i in range(3))
                        for u,z in ((0,0),(width,0),(width,height),(0,height))]
                uv=backing_uv(points,n)
                self.assertEqual(uv,[(0,0),(1,0),(1,1),(0,1)])
                self.assertEqual(backing_uv(points[::-1],n),uv[::-1])
        self.assertTrue(0 < BACKING_LIGHT["bottom"] < BACKING_LIGHT["middle"] < BACKING_LIGHT["top"] == 1)
        self.assertTrue(0 < BACKING_LIGHT["middle_v"] < 1)

    def test_bad_backing_uv(self):
        from reference_studio import backing_uv
        for points,normal in (([(0,0,0),(0,0,1),(0,0,2)],(1,0,0)),
                              ([(0,0,0),(1,0,0),(1,1,0)],(0,0,1)),
                              ([(0,0,0),(0,1,0),(0,1,float("nan"))],(1,0,0))):
            with self.assertRaises(ValueError):
                backing_uv(points,normal)


class LocalPracticalTests(unittest.TestCase):
    def test_bounded_local_light(self):
        from reference_studio import local_practical
        p=local_practical((0,-13.6,3.55),(0,-15,0.5),180,(1,.72,.48),.32)
        self.assertEqual(p["watts"],180)
        self.assertEqual(p["diameter_m"],.32)
        self.assertEqual(p["position"],(0,-13.6,3.55))
        self.assertLess(p["target"][2],p["position"][2])
        for watts,size,target in ((7500,.32,(0,0,1)),(180,7,(0,0,1)),
                                  (180,.32,(0,0,20)),(180,.32,(0,0,0))):
            with self.assertRaises(ValueError):
                local_practical((0,0,0),target,watts,(1,.72,.48),size)
        for value in (float("nan"),float("inf"),0,-1):
            with self.assertRaises(ValueError):
                local_practical((0,0,2),(0,0,0),value,(1,.72,.48),.32)


class ReferenceDepthTests(unittest.TestCase):
    def test_reference_backing_depth_fits_shell_and_preserves_pane(self):
        from reference_studio import GLASS, inset_face, backing_uv
        depth = GLASS["backing_depth_m"]
        self.assertAlmostEqual(depth, .28)
        self.assertGreaterEqual(.34-depth, .05)
        for normal in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            tangent=(-normal[1],normal[0],0)
            points=[tuple(7+u*tangent[i]+(z if i==2 else 0) for i in range(3))
                    for u,z in ((0,0),(.7,0),(.7,1.1),(0,1.1))]
            moved=inset_face(points,normal,depth,.34)
            for p,q in zip(points,moved):
                self.assertAlmostEqual(sum((p[i]-q[i])*normal[i] for i in range(3)),depth)
            for uv_a,uv_b in zip(backing_uv(points,normal),backing_uv(moved,normal)):
                for a,b in zip(uv_a,uv_b):
                    self.assertAlmostEqual(a,b)
            with self.assertRaises(ValueError):
                inset_face(points,normal,depth,.27)


class GroundSoilingTests(unittest.TestCase):
    def test_bounded_spatial_profile(self):
        from reference_studio import ground_soiling_profile
        p = ground_soiling_profile(0.0, 1.8, .65, .8)
        self.assertEqual(p, {"ground_z": 0.0, "height_m": 1.8,
                             "min_factor": .65, "noise_scale_per_m": .8})
        shifted = ground_soiling_profile(12.0, 1.8, .65, .8)
        self.assertEqual(shifted["ground_z"], 12.0)
        self.assertEqual(shifted["height_m"], p["height_m"])

    def test_rejects_nonphysical_or_nonfinite_profile(self):
        from reference_studio import ground_soiling_profile, apply_ground_soiling
        for args in ((0,0,.65,.8),(0,4,.65,.8),(0,1.8,.49,.8),
                     (0,1.8,1.1,.8),(0,1.8,.65,0),
                     (float("nan"),1.8,.65,.8),(0,1.8,.65,float("inf"))):
            with self.assertRaises(ValueError):
                ground_soiling_profile(*args)
        with self.assertRaises(ValueError):
            apply_ground_soiling([],0,1.8,.65,.8)

class InteriorBayTests(unittest.TestCase):
    def test_core_inset_preserves_height_and_rejects_wrong_box(self):
        from reference_studio import inset_core_corners
        pts=[(x,y,z) for x in (-10.6,10.6) for y in (-11.6,11.6) for z in (.3,28.7)]
        new=inset_core_corners(pts,10.6,11.6,.3,28.7,.8)
        for p,q in zip(pts,new):
            self.assertAlmostEqual(abs(q[0]),9.8)
            self.assertAlmostEqual(abs(q[1]),10.8)
            self.assertEqual(p[2],q[2])
        with self.assertRaises(ValueError):
            inset_core_corners(pts[:-1]+[pts[0]],10.6,11.6,.3,28.7,.8)

    def test_spatial_bay_all_directions_and_clearance(self):
        from reference_studio import interior_bay, INTERIOR
        for n in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            tangent=(-n[1],n[0],0)
            for w,h in ((.7,.8),(2.0,3.0)):
                points=[tuple(7+u*tangent[i]+(v if i==2 else 0) for i in range(3))
                        for u,v in ((0,0),(w,0),(w,h),(0,h))]
                walls,fixture=interior_bay(points,n,.35,1.04,1.14)
                self.assertEqual(len(walls),5)
                for q in [p for face in walls for p in face]+fixture:
                    d=sum((points[0][i]-q[i])*n[i] for i in range(3))
                    self.assertGreaterEqual(d,.35-1e-8)
                    self.assertLessEqual(d,1.04+1e-8)
                self.assertTrue(all(abs(p[2]-(7+.97*h)) < 1e-8 for p in fixture))
                with self.assertRaises(ValueError):
                    interior_bay(points,n,.35,1.04,1.0)

class RecessedInteriorTests(unittest.TestCase):
    def test_bulkhead_precedes_fixture_without_changing_emitting_area(self):
        from reference_studio import interior_bay, INTERIOR
        for n in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            tangent=(-n[1],n[0],0)
            for w,h in ((.7,.8),(2.,3.)):
                points=[tuple(7+u*tangent[i]+(v if i==2 else 0) for i in range(3))
                        for u,v in ((0,0),(w,0),(w,h),(0,h))]
                base,old=interior_bay(points,n,.35,1.04,1.14)
                walls,new=interior_bay(points,n,.35,1.04,1.14,INTERIOR["downstand_fraction"])
                self.assertEqual(walls[:5],base)
                self.assertEqual(len(walls),7)
                depth=lambda p: sum((points[0][i]-p[i])*n[i] for i in range(3))
                self.assertLess(max(map(depth,walls[5])),min(map(depth,new)))
                self.assertAlmostEqual(max(map(depth,old))-min(map(depth,old)),
                                       max(map(depth,new))-min(map(depth,new)))
                self.assertAlmostEqual(min(p[2] for p in walls[5]),7+(1-INTERIOR["downstand_fraction"])*h)
                self.assertTrue(all(.35-1e-8 <= depth(p) <= 1.04+1e-8 for face in walls for p in face))
                for invalid in (-.01,.25,float("nan")):
                    with self.assertRaises(ValueError):
                        interior_bay(points,n,.35,1.04,1.14,invalid)


class RoadMacroTests(unittest.TestCase):
    def test_profile_bounds_and_shared_metric_scale(self):
        from reference_studio import road_macro_profile
        p = road_macro_profile(3.0, .60, .18, .60, .78)
        self.assertAlmostEqual(p["warp_m"] / p["tile_m"], .2)
        self.assertLessEqual(p["warp_m"] * p["scale_per_m"], .15)
        self.assertEqual(p["roughness_min_factor"], .78)
        self.assertEqual(road_macro_profile(3., 0., .18, 1., 1.)["warp_m"], 0.)

    def test_rejects_nonphysical_profiles(self):
        from reference_studio import road_macro_profile
        for args in ((3., .8, .18, .6, .78), (3., .6, .4, .6, .78),
                     (0., .1, .18, .6, .78), (3., .6, .18, .49, .78),
                     (3., .6, .18, .6, .34), (3., float("nan"), .18, .6, .78)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                road_macro_profile(*args)


class StreetCameraTests(unittest.TestCase):
    def test_pedestrian_profile(self):
        from reference_studio import street_camera_profile
        from math import degrees, atan
        p = street_camera_profile((22,-38,1.65),(0,-5,15),28,32)
        self.assertAlmostEqual(p["vertical_fov_degrees"], degrees(2*atan(16/28)))
        self.assertTrue(0 < p["pitch_degrees"] < 30)
        self.assertTrue(p["offline_only"])
        self.assertFalse(p["matched_control"])
        q = street_camera_profile((0,-20,1.8),(2,2,8),35,32)
        self.assertNotEqual(p["pitch_degrees"], q["pitch_degrees"])

    def test_invalid_profiles(self):
        from reference_studio import street_camera_profile
        for args in (((0,-20,5),(0,0,10),28,32),
                     ((0,-20,1.65),(0,-20,10),28,32),
                     ((0,-20,1.65),(0,0,30),28,32),
                     ((0,-20,1.65),(0,0,-1),28,32),
                     ((0,-20,1.65),(0,0,10),10,32),
                     ((0,-20,1.65),(0,0,10),28,float("nan"))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                street_camera_profile(*args)

class SillRunoffTests(unittest.TestCase):
    def test_partition_and_finite_mask(self):
        from reference_studio import runoff_openings, runoff_atlas, runoff_uv, runoff_png
        def pane(l,r,b,t,d=-8):
            return [(l,d,b),(r,d,b),(r,d,t),(l,d,t)],(0,-1,0)
        panes=[pane(0,1,2,3),pane(1,2,2,3),pane(0,2,3,4),pane(3,4,2,4),pane(0,2,2,4,-7)]
        apertures=runoff_openings(panes)
        self.assertEqual(len(apertures),3)
        self.assertIn((2,8,0,2,2,4),apertures)
        self.assertEqual(apertures,runoff_openings(reversed(panes)))
        layout,pixels=runoff_atlas(apertures)
        self.assertEqual((layout,pixels),runoff_atlas(list(reversed(apertures))))
        self.assertTrue(0<max(pixels)<=102)
        w,h,tw,th,u0,z0,ppm=layout
        for i,v in enumerate(pixels):
            if v:
                x,y=i%w,i//w
                self.assertLess(x,tw);self.assertGreaterEqual(y,th)
                self.assertLess(z0+(y-th+.5)/ppm,2-.14)
        u,v=runoff_uv((0,0,0),None,layout)
        self.assertEqual(pixels[int(v*h)*w+int(u*w)],0)
        self.assertTrue(runoff_png(layout,pixels).startswith(b'\x89PNG\r\n\x1a\n'))
    def test_invalid_and_separate_panes(self):
        from reference_studio import runoff_openings,runoff_atlas
        def pane(l,r,b,t): return [(l,-8,b),(r,-8,b),(r,-8,t),(l,-8,t)],(0,-1,0)
        self.assertEqual(len(runoff_openings([pane(0,1,1,2),pane(1.02,2,1,2),pane(1,2,2,3)])),3)
        with self.assertRaises(ValueError): runoff_openings([])
        with self.assertRaises(ValueError): runoff_openings([pane(0,0,1,2)])
        with self.assertRaises(ValueError): runoff_atlas(runoff_openings([pane(0,2,2,4)]),100)
