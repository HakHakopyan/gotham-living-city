"""Synthetic independent capture-scope regressions; no rendered evidence."""
import copy
import math
import unittest
from verify_mobile_tonal_scope import check_scope, passage


def fixture(side="north", turn=True):
    layout = {"views": [{"id":"a", "position":[0,2,0], "target":[1,2,0], "fov":64}],
              "conditions":[{"id":"dusk"}, {"id":"rain"}], "alleyways":[{"id":"lane", "side":side,"center_x":7,"width_m":12,"through":True}],
              "road_width_m":12,"sidewalk_width_m":3,"roots":["r"],"factory":{"residual_glbs":{"r":"a"},"resources":{"p":{"glb_sha256":"b"}}}}
    views = layout["views"] + (passage(layout,"lane") if turn else [])
    meta = {"views":views,"conditions":layout["conditions"],"assets":{"r":"a","p":"b"},"weather_states":{"dusk":{},"rain":{}},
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
            meta["post_step_weather"][n]={"weather":{"valid":True},"precipitation_clock_seconds":clock}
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


if __name__ == "__main__":
    unittest.main()
