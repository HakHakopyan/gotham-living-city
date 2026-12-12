import copy
import unittest
from factory_world import split, transform, batch_surfaces, validate_geography


class FactoryWorldTests(unittest.TestCase):
    def fixture(self):
        box={"id":"unit.box","version":"1.0.0","kind":"element","compiler":"box/v1","output":"mesh","parameters":{"width_cm":10,"depth_cm":10,"height_cm":10}}
        window={"id":"unit.window","version":"1.0.0","kind":"window","compiler":"assembly/v1","output":"mesh","parameters":{},"parts":[{"role":"pane","ref":"unit.box@1.0.0","transform":{"translation_cm":[0,0,0]},"slots":{"surface":"unlit_windows"}}]}
        floor={"id":"unit.floor","version":"1.0.0","kind":"floor","compiler":"assembly/v1","output":"mesh","parameters":{},"parts":[{"role":"window","ref":"unit.window@1.0.0","transform":{"translation_cm":[100,200,300],"quarter_turns":1},"repeat":{"count":2,"step_cm":[100,0,0]},"slots":{"unlit_windows":"warm_windows"}},{"role":"wall","ref":"unit.box@1.0.0","transform":{"translation_cm":[0,0,0]}}]}
        kit={"schema":2,"units":"cm","nodes":[box,window,floor],"roots":["unit.floor@1.0.0"]}
        layout={"schema":1,"units":"m","nodes":[],"roots":["unit.floor@1.0.0"],"entities":[{"id":"building","kind":"building","asset":"unit.floor@1.0.0","position":[10,0,20],"quarter_turns":2}],"lights":[]}
        policy={"schema":1,"required_kinds":["window","storefront","street_light"],"required_refs":[],"bindings":{"unit.window@1.0.0":{"family":"fixture.json","name":"window","ref":"unit.window.prepared@1.0.0"}},"lamp_variants":[]}
        return kit,layout,policy

    def test_exact_transforms_no_duplicate_window_geometry(self):
        k,l,p=self.fixture();residual,runtime,instances=split(k,l,p)
        self.assertEqual(len(instances),2)
        self.assertEqual(instances[0]["position"],[9,3,22]);self.assertEqual(instances[1]["position"],[8,3,22])
        self.assertEqual(instances[0]["quarter_turns"],3);self.assertEqual(instances[0]["lighting"],"warm")
        self.assertNotIn("unit.window@1.0.0",[n["id"]+"@"+n["version"] for n in residual["nodes"]])
        self.assertEqual(len(residual["nodes"]),2)

    def test_explicit_world_surfaces_pass_unchanged_to_runtime(self):
        kit,layout,policy=self.fixture()
        layout["views"]=[{"id":"landing","position":[0,3,-8],"target":[0,0,4],"fov":60}]
        surface={"id":"water","material":"canal","elevation_m":-1,
                 "points":[[-4,0],[4,0],[4,7],[1,7],[1,3],[-4,3]]}
        layout["geography"]={"schema":1,"surfaces":[surface]}
        layout["walk_route"]={"points":[[0,1.7,-8],[0,1.7,2],[5,1.7,2]],
                              "speed_mps":1.55,"look_ahead_m":3}
        policy["required_kinds"]=[]
        del layout["lights"]
        validate_geography(layout,{"materials":{"canal":{}}})
        _,runtime,_=split(kit,layout,policy)
        self.assertEqual(runtime["geography"],layout["geography"])
        self.assertEqual(runtime["views"],layout["views"])
        self.assertEqual(runtime["walk_route"],layout["walk_route"])
        self.assertNotIn("road_width_m",runtime)

        with self.assertRaisesRegex(ValueError,"must advance horizontally"):
            invalid=copy.deepcopy(layout)
            invalid["walk_route"]["points"][1]=[0,2.1,-8]
            split(kit,invalid,policy)

        with self.assertRaisesRegex(ValueError,"unknown geography material"):
            validate_geography(layout,{"materials":{}})
        layout["views"][0]["route_distance_m"]=2
        with self.assertRaisesRegex(ValueError,"requires fixed views"):
            split(kit,layout,policy)
        del layout["views"][0]["route_distance_m"]
        surface["points"]=[[0,0],[8,5],[0,5],[6,0]]
        with self.assertRaisesRegex(ValueError,"self-intersecting"):
            split(kit,layout,policy)

    def test_authored_bevel_family_is_bound_not_raw_residual(self):
        k,l,p=self.fixture()
        bevel=copy.deepcopy(k["nodes"][0]);bevel.update(id="unit.bevel",compiler="bevel-box/v1")
        bevel["parameters"]["bevel_cm"]=1
        k["nodes"].append(bevel)
        k["nodes"][1]["parts"][0].update(ref="unit.bevel@1.0.0",slots={"surface":"unlit_windows","edge":"trim"})
        residual,_,instances=split(k,l,p)
        self.assertEqual(len(instances),2)
        self.assertEqual(instances[0]["lighting"],"warm")
        self.assertNotIn("unit.bevel",[n["id"] for n in residual["nodes"]])
        # Raw residual compiler is still deliberately restricted.
        k["nodes"][2]["parts"][1]["ref"]="unit.bevel@1.0.0"
        with self.assertRaisesRegex(ValueError,"unexpected raw compiler"):
            split(k,l,p)

    def test_exact_placement_override_preserves_transform_and_fails_closed(self):
        k,l,p=self.fixture();base=split(k,l,p)[2];alt={"family":"fixture.json","name":"variant","ref":"unit.window.variant@1.0.0"}
        p["placement_bindings"]={base[0]["id"]:{"source_ref":base[0]["source_ref"],"binding":alt}}
        result=split(k,l,p)[2]
        self.assertEqual(result[0],{**base[0],"binding":alt})
        self.assertEqual(result[1],base[1])
        p["placement_bindings"][base[0]["id"]]["source_ref"]="unit.other@1.0.0"
        with self.assertRaisesRegex(ValueError,"source mismatch"):split(k,l,p)
        p["placement_bindings"]={"unknown":{"source_ref":base[0]["source_ref"],"binding":alt}}
        with self.assertRaisesRegex(ValueError,"unused placement override"):split(k,l,p)

    def test_display_semantics_preserved(self):
        names=["stone","display_interior_wall","display_interior_wood","display_glazing","display_luminaire"]
        prepared={"surfaces":[{"name":name,"material":"m","vertices":[1,2,3],"indices":[0,1,2]} for name in names]}
        rows=batch_surfaces(prepared)["surfaces"]
        self.assertEqual([x["name"] for x in rows],["opaque","display_interior","display_glazing","display_luminaire"])
        self.assertEqual(rows[1]["indices"],[0,1,2,3,4,5])

    def test_missing_binding_fails_closed(self):
        k,l,p=self.fixture();p["bindings"]={}
        with self.assertRaisesRegex(ValueError,"BLOCKED_ASSET unbound module"):split(k,l,p)

    def test_cannot_disable_required_kind(self):
        k,l,p=self.fixture();p["required_kinds"]=[]
        with self.assertRaisesRegex(ValueError,"protected factory kinds"):split(k,l,p)

    def test_missing_lamp_fails_closed(self):
        k,l,p=self.fixture();l["lights"]=[[0,0,0]]
        with self.assertRaisesRegex(ValueError,"BLOCKED_ASSET no prepared lamp"):split(k,l,p)

    def test_vehicle_lens_semantics_survive_batching(self):
        names=("paint_loft_smooth","glass_headlamp","tail_red","glass_headlamp")
        prepared={"surfaces":[{"name":name,"material":"m","vertices":[1,2,3],"indices":[0,1,2]} for name in names]}
        surfaces=batch_surfaces(prepared)["surfaces"]
        self.assertEqual([s["name"] for s in surfaces],["opaque","glass_headlamp","tail_red"])
        self.assertEqual(surfaces[1]["indices"],[0,1,2,3,4,5])

    def test_batch_keeps_exact_vertices_and_glass_separate(self):
        p={"surfaces":[{"name":"stone","material":"m","vertices":[1,2,3],"indices":[0,1,2]},{"name":"metal","material":"m","vertices":[4,5,6],"indices":[0,1,2]},{"name":"glass","material":"m","vertices":[7,8,9],"indices":[0,1,2]}]}
        s=batch_surfaces(p)["surfaces"];self.assertEqual(s[0]["vertices"],[1,2,3,4,5,6]);self.assertEqual(s[0]["indices"],[0,1,2,3,4,5]);self.assertEqual(s[1]["name"],"glass")

if __name__=="__main__":unittest.main()
