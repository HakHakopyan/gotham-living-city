"""Synthetic independent capture-scope regressions; no rendered evidence."""
import copy
import math
import unittest
import json
import hashlib
import tempfile
from pathlib import Path
from verify_tonal_ab import validate_profile, review_modes
from verify_mobile_tonal_scope import (check_scope, passage, load_review_matrix,
                                       matrix_evidence, check_matrix_layout,
                                       expected_weather_snapshot)


def fixture(side="north", turn=True):
    layout = {"views": [{"id":"a", "position":[0,2,0], "target":[1,2,0], "fov":64}],
              "conditions":[{"id":"dusk", "hour":18.5,"wetness":.16,"fog_strength":.12}, {"id":"rain","hour":0,"precipitation":"rain","weather_intensity":.78,"wetness":1.,"rain_rate_mm_s":.0035,"cloud_cover":.88,"wind_mps":[2.4,0.,.7]}], "alleyways":[{"id":"lane", "side":side,"center_x":7,"width_m":12,"through":True}],
              "road_width_m":12,"sidewalk_width_m":3,"roots":["r"],"factory":{"residual_glbs":{"r":"a"},"resources":{"p":{"glb_sha256":"b"}}}}
    views = layout["views"] + (passage(layout,"lane") if turn else [])
    meta = {"views":views,"conditions":layout["conditions"],"assets":{"r":"a","p":"b"},"weather_states":{c["id"]:expected_weather_snapshot(c) for c in layout["conditions"]},
            **{k:{} for k in ("frames","camera_frames","post_step_weather","actor_frames")}}
    clock=0.
    for c in meta["conditions"]:
        for v in views:
            n=f'{c["id"]}_{v["id"]}.png'
            d=[a-b for a,b in zip(v["position"],v["target"])]
            mag=math.sqrt(sum(x*x for x in d))
            meta["frames"][n]="hash"
            meta["actor_frames"][n]=[]
            x,y,z=[a/mag for a in d]
            h=math.hypot(x,z)
            meta["camera_frames"][n]={"position":v["position"],"basis":[[z/h,0.,-x/h],[-y*x/h,h,-y*z/h],[x,y,z]],"fov":v["fov"]}
            clock+=v.get("weather_step_seconds",1.)
            meta["post_step_weather"][n]={"weather":copy.deepcopy(meta["weather_states"][c["id"]]),"precipitation_clock_seconds":clock}
    return layout, copy.deepcopy(meta)


class ScopeTests(unittest.TestCase):
    def test_exact_both_sides(self):
        for side in ("north","south"):
            layout,meta=fixture(side)
            self.assertEqual(check_scope(layout,meta,["a"],["dusk","rain"],"lane")["passage_samples"],41)
            self.assertEqual(math.copysign(1,meta["views"][-1]["position"][2]), -1 if side=="north" else 1)

    def test_fixed(self):
        layout,meta=fixture(turn=False)
        self.assertEqual(check_scope(layout,meta,["a"],["dusk","rain"])["frames_per_variant"],2)

    def test_negative_receipts(self):
        name="rain_passage_010.png"
        mutations=[lambda m:m["conditions"].pop(),lambda m:m["assets"].pop("p"),lambda m:m["frames"].pop(name),
                   lambda m:m["views"].pop(),lambda m:m["views"][10]["target"].__setitem__(0,400),
                   lambda m:m["camera_frames"][name].__setitem__("position",[0,0,0]),
                   lambda m:m["camera_frames"][name]["basis"].__setitem__(2,[0,0,0]),
                   lambda m:m["camera_frames"][name]["basis"].__setitem__(0,[0,0,0]),
                   lambda m:m["camera_frames"][name].__setitem__("fov",30),
                   lambda m:m["post_step_weather"][name].__setitem__("precipitation_clock_seconds",0)]
        for mutate in mutations:
            layout,meta=fixture()
            mutate(meta)
            with self.assertRaises(ValueError):
                check_scope(layout,meta,["a"],["dusk","rain"],"lane")

    def test_weather_identity_not_just_matched_dicts(self):
        n = "rain_a.png"
        mutations = {
            "missing initial":lambda m:m["weather_states"].__setitem__("rain", {}),
            "wrong initial phase":lambda m:m["weather_states"]["rain"].__setitem__("precipitation", "clear"),
            "wind ignored":lambda m:m["weather_states"]["rain"].__setitem__("wind_mps", [0,0,0]),
            "wrong initial store":lambda m:m["weather_states"]["rain"]["surface_memory"].__setitem__("received_mm", 0),
            "fake post snapshot":lambda m:m["post_step_weather"][n].__setitem__("weather", {"valid":True}),
            "wrong post wetness":lambda m:m["post_step_weather"][n]["weather"].__setitem__("wetness", 0),
            "both initial and post wrong":lambda m:[w.__setitem__("rain_rate_mm_s", 0) for w in (m["weather_states"]["rain"],m["post_step_weather"][n]["weather"])],
            "bool numeric":lambda m:m["weather_states"]["rain"].__setitem__("wetness", True),
            "nonfinite":lambda m:m["post_step_weather"][n]["weather"].__setitem__("temperature_c", float("nan")),
            "fake dynamic store":lambda m:m["post_step_weather"][n]["weather"]["surface_memory"].__setitem__("removed_mm", .1),
            "bool schema":lambda m:m["weather_states"]["rain"].__setitem__("schema", True),
        }
        for label, mutate in mutations.items():
            with self.subTest(label=label):
                layout, meta = fixture(turn=False)
                mutate(meta)
                with self.assertRaises(ValueError):
                    check_scope(layout, meta, ["a"], ["dusk", "rain"])
        # Actual Vector3 float32 rounding is legal; don't demand bit equality.
        layout, meta = fixture(turn=False)
        for w in (meta["weather_states"]["rain"], meta["post_step_weather"][n]["weather"]):
            w["wind_mps"] = [2.40000009536743,0.,0.699999988079071]
        self.assertEqual(check_scope(layout, meta, ["a"], ["dusk", "rain"])["frames_per_variant"],2)

    def test_snow_and_clear_defaults_and_invalid_forcing(self):
        snow = expected_weather_snapshot({"precipitation":"snow","weather_intensity":.5})
        self.assertEqual(snow["surface_memory"]["snow_water_equivalent_mm"],6.4)
        self.assertEqual(snow["snow_rate_mm_s"],.001)
        self.assertEqual(snow["temperature_c"],-5.)
        self.assertEqual(expected_weather_snapshot({})["surface_memory"]["received_mm"],0.)
        for condition in ({"precipitation":"storm"}, {"precipitation":"rain","snow_rate_mm_s":.1},
                          {"precipitation":"clear","weather_intensity":.5}, {"wetness":True},
                          {"wind_mps":[30,30,0]}, {"temperature_c":float("inf")},
                          {"rain_rate_mm_s":.01}, {"precipitation":False}):
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                expected_weather_snapshot(condition)


class MatrixTests(unittest.TestCase):
    def setUp(self):
        self.matrix = {"schema":1,"required_views":["a"],"supported_conditions":["dusk","rain"],
                       "target_only_conditions":["storm","fog"],"required_transitions":["drying","melt","storm_onset"]}

    def test_missing_targets_and_transitions_are_explicit(self):
        layout, meta = fixture(turn=False)
        scope = check_scope(layout, meta, ["a"], ["dusk","rain"])
        result = matrix_evidence(layout, scope, self.matrix)
        self.assertEqual(result["condition_evidence"],{"dusk":"CAPTURED_NOT_ART_ACCEPTED","rain":"CAPTURED_NOT_ART_ACCEPTED","storm":"NOT_RUN","fog":"NOT_RUN"})
        self.assertEqual(set(result["transition_evidence"].values()),{"NOT_RUN"})
        self.assertFalse(result["fixed_condition_matrix_complete"])
        self.assertFalse(result["full_weather_evidence_complete"])
        self.assertEqual(result["surface_weather_evidence"],"DIAGNOSTIC_RESET_ONLY")
        # Adding a new condition or naming ordinary rain 'storm' is not support.
        for added in ("storm","new_state"):
            bad = copy.deepcopy(layout)
            bad["conditions"].append({"id":added})
            with self.assertRaises(ValueError): check_matrix_layout(bad,self.matrix)
        for field,value in (("views",[]),("conditions",["rain"]),("passage","lane")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                matrix_evidence(layout,{**scope,field:value},self.matrix)

    def test_matrix_parser_strict_inventory(self):
        def wrap(raw):
            return "<!-- review-matrix:start -->\n```json\n"+raw+"\n```\n<!-- review-matrix:end -->\n"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"world.md"
            good=wrap(json.dumps(self.matrix));p.write_text(good)
            self.assertEqual(load_review_matrix(p),self.matrix)
            bad=["",good+good,wrap(json.dumps({**self.matrix,"schema":True})),
                 wrap(json.dumps({**self.matrix,"required_views":[]})),
                 wrap(json.dumps({**self.matrix,"supported_conditions":["rain","rain"]})),
                 wrap(json.dumps({**self.matrix,"target_only_conditions":["rain"]})),
                 wrap(json.dumps({**self.matrix,"required_transitions":["../bad"]})),
                 wrap(json.dumps({**self.matrix,"extra":True})),
                 wrap(json.dumps(self.matrix).replace('"schema": 1','"schema": 1,"schema": 1'))]
            for i,text in enumerate(bad):
                with self.subTest(case=i):
                    p.write_text(text)
                    with self.assertRaises(ValueError):load_review_matrix(p)


class PresentationTests(unittest.TestCase):
    def test_explicit_profile_and_negative_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, p = Path(tmp)/"art.json", Path(tmp)/"presentation.json"
            art={"schema":1,"view_independent":True,"material":{"palette":{"stone":"#47526F","stone_base":"#293246","metal":"#25405B"},"palette_mix":0.6},"road":{"color":"#303A55","cells":4}}
            a.write_text(json.dumps(art))
            c="#789ABC"
            row={"schema":1,"id":"presentation.fixture@1.0.0","art_profile_sha256":hashlib.sha256(a.read_bytes()).hexdigest(),"material":{"masonry_warm":c,"masonry_cool":c,"ground_cool":c,"prepared_mix":0.29,"mass_strength":0.7,"mass_size_m":1.5,"normal_scale":0.5,"specular_scale":0.6},"light":{**{k:c for k in ("shadow","half_tone","night_ambient","day_ambient","night_horizon","dusk_horizon","day_horizon","night_sky","dusk_sky","day_sky")},"night_fill":0.2,"day_fill":0.3,"night_fog_density":0.004,"day_fog_density":0.0025,"practical_energy_scale":0.8,"emission_scale":1.1},"wet":{"patch_size_m":0.7,"peak":0.6,"gap":0.1,"specular_scale":0.6,"roughness":0.5}}
            p.write_text(json.dumps(row))
            self.assertEqual(validate_profile(a,p)["authoring_profile_sha256"],row["art_profile_sha256"])
            for group,key,value in (("wet","peak",2),("light","shadow","bad"),("material","prepared_mix",1),("material","mass_size_m",0),("wet","gap",True)):
                bad=copy.deepcopy(row);bad[group][key]=value;p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):validate_profile(a,p)
            depth=copy.deepcopy(row)
            depth["light"].update(night_fog_color=c,dusk_fog_color=c,day_fog_color=c,practical_attenuation=1.65)
            p.write_text(json.dumps(depth))
            self.assertEqual(validate_profile(a,p)["presentation_profile_sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
            for k,value in (("night_fog_color",None),("day_fog_color","bad"),("practical_attenuation",0),("practical_attenuation",True)):
                bad=copy.deepcopy(depth)
                if value is None: del bad["light"][k]
                else: bad["light"][k]=value
                p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):validate_profile(a,p)
            p.write_text(json.dumps(row));a.write_text(json.dumps({**art,"view_independent":False}))
            with self.assertRaises(ValueError):validate_profile(a,p)
            self.assertEqual(review_modes(False,True),("baseline","profile_material","profile_lighting","profile_full"))
            self.assertEqual(review_modes(True,True),("baseline","profile_full"))
            self.assertEqual(review_modes(False,False),("baseline","tones","tones_wet"))


if __name__ == "__main__":
    unittest.main()
