"""Independent exact-scope checks for the existing material and passage captures."""
import argparse
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def select(rows, ids):
    require(ids and len(set(ids)) == len(ids), "duplicate or empty requested IDs")
    selected = [row for row in rows if row["id"] in ids]
    require(len(selected) == len(ids), "missing or duplicate layout ID")
    return selected


def passage(layout, passage_id):
    a, = select(layout["alleyways"], [passage_id])
    require(a["through"] is True and a["side"] in ("north", "south"), "not a through passage")
    c, r = float(a["center_x"]), min(3.8, float(a["width_m"]) / 3)
    z = float(layout["road_width_m"]) / 2 + float(layout["sidewalk_width_m"]) * .55
    require(r >= 1 and all(map(math.isfinite, (c, r, z))), "invalid passage geometry")
    side = -1 if a["side"] == "north" else 1
    arc = math.pi * r / 2
    length = 9 + arc

    def position(d, h):
        if d <= 4:
            return [c-r-4+d, h, side*z]
        if d <= 4+arc:
            angle = (d-4)/r
            return [c-r+r*math.sin(angle), h, side*(z+r*(1-math.cos(angle)))]
        return [c, h, side*(z+r+d-4-arc)]

    return [{"id": f"passage_{i:03d}", "position": position(min(i*3/8, length), 2.1),
             "target": position(min(i*3/8, length)+2, 2.3), "fov": 64.,
             "time_seconds": i/8, "passage_sample": i, "weather_step_seconds": 1. if i == 0 else .125}
            for i in range(math.ceil(length/3*8)+1)]


def near(a, b, tol=1e-4):
    return len(a) == len(b) and all(math.isfinite(x) for x in a) and math.dist(a, b) <= tol


def check_scope(layout, meta, view_ids, condition_ids, passage_id=None):
    views, conditions = select(layout["views"], view_ids), select(layout["conditions"], condition_ids)
    require(not any("route_distance_m" in row for row in views), "fixed views only")
    route = passage(layout, passage_id) if passage_id else []
    actual = meta["views"]
    require(len(actual) == len(views)+len(route) and actual[:len(views)] == views, "wrong fixed view inventory")
    require(meta["conditions"] == conditions, "wrong weather inventory")
    for got, want in zip(actual[len(views):], route):
        require(set(got) == set(want), "wrong passage fields")
        for k in ("position", "target"):
            require(near(got[k], want[k]), "wrong independently derived passage " + k)
        for k in set(want)-{"position", "target"}:
            require(got[k] == want[k], "wrong passage " + k)
    factory = layout["factory"]
    assets = dict(factory["residual_glbs"])
    require(set(assets) == set(layout["roots"]), "wrong residual inventory")
    require(not set(assets) & set(factory["resources"]), "duplicate resource ID")
    assets.update({k: v["glb_sha256"] for k,v in factory["resources"].items()})
    require(assets and meta["assets"] == assets, "incomplete or incorrect actual GLB inventory")
    expected = {f'{c["id"]}_{v["id"]}.png' for c in conditions for v in views+route}
    require(len(expected) == len(conditions)*len(views+route), "duplicate frame ID")
    for key in ("frames", "camera_frames", "post_step_weather", "actor_frames"):
        require(set(meta[key]) == expected, "wrong frame inventory: " + key)
    require(set(meta["weather_states"]) == {c["id"] for c in conditions}, "wrong weather snapshots")
    clock = 0.
    for c in conditions:
        for v in views+route:
            name = f'{c["id"]}_{v["id"]}.png'
            p = meta["camera_frames"][name]
            require(near(p["position"], v["position"]), "wrong actual position: " + name)
            forward = [b-a for a,b in zip(v["position"], v["target"])]
            mag = math.sqrt(sum(x*x for x in forward))
            require(mag > 0 and len(p["basis"]) == 3, "wrong actual basis: " + name)
            back = [-x/mag for x in forward]
            horizontal = math.hypot(back[0], back[2])
            require(horizontal > 0, "degenerate look-at: " + name)
            right = [back[2]/horizontal, 0., -back[0]/horizontal]
            up = [back[1]*right[2]-back[2]*right[1], back[2]*right[0]-back[0]*right[2], back[0]*right[1]-back[1]*right[0]]
            require(all(near(got, want) for got,want in zip(p["basis"], [right,up,back])), "wrong actual aim: " + name)
            require(abs(p["fov"]-v["fov"]) <= 1e-4, "wrong actual FOV: " + name)
            clock += v.get("weather_step_seconds", 1.)
            state = meta["post_step_weather"][name]
            require(math.isfinite(state["precipitation_clock_seconds"]) and abs(state["precipitation_clock_seconds"]-clock) <= 1e-4 and isinstance(state["weather"], dict) and state["weather"], "wrong post-step clock/weather: " + name)
    return {"views": [v["id"] for v in views], "conditions": [c["id"] for c in conditions],
            "passage": passage_id, "passage_samples": len(route), "frames_per_variant": len(expected)}


def main():
    from verify_tonal_ab import verify, review_modes, validate_profile
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("review", type=Path)
    p.add_argument("style", type=Path)
    p.add_argument("--views", required=True)
    p.add_argument("--conditions", required=True)
    p.add_argument("--passage")
    p.add_argument("--authoring-profile", type=Path)
    p.add_argument("--presentation-profile", type=Path)
    p.add_argument("--validate-profile-only", action="store_true")
    args = p.parse_args()
    require((args.authoring_profile is None) == (args.presentation_profile is None), "both profile inputs required")
    if args.validate_profile_only:
        require(args.presentation_profile is not None, "explicit profiles required")
        print(json.dumps(validate_profile(args.authoring_profile, args.presentation_profile), sort_keys=True))
        return
    layout = json.loads((args.root / "runtime-layout.json").read_text())
    modes = review_modes(bool(args.passage), args.presentation_profile is not None)
    scopes = [check_scope(layout, json.loads((args.review / mode / "metadata.json").read_text()),
                          args.views.split(","), args.conditions.split(","), args.passage) for mode in modes]
    require(all(s == scopes[0] for s in scopes), "scope mismatch")
    receipt = verify(args.root, args.review, args.style, passage=bool(args.passage), authoring=args.authoring_profile, presentation=args.presentation_profile)
    if args.presentation_profile and not args.passage:
        # The complete supported condition inventory is required. Target-only
        # conditions are explicitly unproven in the selected Definition.
        require(set(args.conditions.split(",")) == {c["id"] for c in layout["conditions"]}, "missing supported condition")
        receipt["condition_evidence"] = {c["id"]: "CAPTURED_NOT_ART_ACCEPTED" for c in layout["conditions"]}
    receipt["exact_scope"] = scopes[0]
    (args.review / "comparison.json").write_text(json.dumps(receipt, indent=2, sort_keys=True)+"\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
