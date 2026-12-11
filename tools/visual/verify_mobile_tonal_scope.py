"""Independent exact-scope checks for the existing material and passage captures."""
import argparse
import hashlib
import json
import math
import re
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


def number(value, lo, hi, label):
    require(type(value) in (int, float) and lo <= value <= hi and math.isfinite(value),
            "invalid weather number: " + label)
    return float(value)


def expected_weather_snapshot(condition):
    """Independent diagnostic-reset contract of CityWeather, not a simulator.

    Capture invokes apply_condition with diagnostic/reset enabled. Its precipitation
    particles advance, but the representative exposed-ground store does not.
    """
    phase = condition.get("precipitation", "clear")
    if phase == "":
        phase = "clear"
    require(phase in ("clear", "rain", "snow"), "unsupported precipitation")
    intensity = number(condition.get("weather_intensity", 0.), 0, 1, "intensity")
    temp = number(condition.get("temperature_c", -5. if phase == "snow" else 12.), -50, 50, "temperature")
    rain = number(condition.get("rain_rate_mm_s", intensity * .004 if phase == "rain" else 0.), 0, 1, "rain")
    snow_rate = number(condition.get("snow_rate_mm_s", intensity * .002 if phase == "snow" else 0.), 0, 1, "snow")
    require((phase == "rain" or rain == 0) and (phase == "snow" or snow_rate == 0)
            and (phase != "clear" or intensity == 0), "inconsistent precipitation forcing")
    wind = condition.get("wind_mps", [.6, 0., .2])
    require(isinstance(wind, list) and len(wind) == 3, "invalid wind vector")
    wind = [number(v, -30, 30, "wind") for v in wind]
    require(math.hypot(*wind) <= 30, "invalid wind magnitude")
    wet = number(condition.get("wetness", 0.), 0, 1, "wetness")
    snow = number(condition.get("snow_cover", .64 if phase == "snow" else 0.), 0, 1, "snow cover")
    cloud = number(condition.get("cloud_cover", 0.), 0, 1, "cloud cover")
    fog = number(condition.get("fog_strength", intensity), 0, 1, "fog strength")
    return {"schema": 1, "surface_scope": "representative_exposed_ground", "precipitation": phase,
            "intensity": intensity, "wind_mps": wind, "temperature_c": temp,
            "rain_rate_mm_s": rain, "snow_rate_mm_s": snow_rate, "cloud_cover": cloud,
            "fog_strength": fog, "wetness": wet, "snow_cover": snow,
            "surface_memory": {"schema_version": 1, "snow_water_equivalent_mm": snow * 10.,
                               "surface_water_mm": wet, "removed_mm": 0., "received_mm": wet + snow * 10.}}


def match_weather(actual, expected, label):
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and set(actual) == set(expected), "wrong weather fields: " + label)
        for k, v in expected.items():
            match_weather(actual[k], v, label + "/" + k)
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), "wrong weather vector: " + label)
        for i, v in enumerate(expected):
            match_weather(actual[i], v, label + "/" + str(i))
    elif type(expected) is float:
        # Godot's Vector3 may round to float32. Never admit NaN, bool, or a
        # physically different snapshot under this serialization tolerance.
        require(type(actual) in (float, int) and abs(actual - expected) <= max(1e-8, abs(expected) * 1e-6)
                and math.isfinite(actual), "weather mismatch: " + label)
    else:
        require(type(actual) is type(expected) and actual == expected, "weather mismatch: " + label)


def load_review_matrix(path):
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- review-matrix:start -->", "<!-- review-matrix:end -->"
    require(text.count(start) == text.count(end) == 1, "missing or duplicate review matrix")
    _, _, b = text.partition(start)
    block, _, _ = b.partition(end)
    block = block.strip()
    require(block.startswith("```json\n") and block.endswith("\n```"), "invalid review matrix block")
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, "duplicate review matrix field")
            out[k] = v
        return out
    matrix = json.loads(block[8:-4], object_pairs_hook=unique)
    fields = {"schema", "required_views", "supported_conditions", "target_only_conditions", "required_transitions"}
    require(isinstance(matrix, dict) and set(matrix) == fields and type(matrix["schema"]) is int
            and matrix["schema"] == 1, "invalid review matrix schema")
    for key in fields - {"schema"}:
        ids = matrix[key]
        require(isinstance(ids, list) and all(isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", v) for v in ids)
                and len(set(ids)) == len(ids), "invalid review matrix IDs: " + key)
        require(bool(ids) or key == "target_only_conditions", "empty review matrix IDs: " + key)
    require(not set(matrix["supported_conditions"]) & set(matrix["target_only_conditions"]), "overlapping review conditions")
    return matrix


def check_matrix_layout(layout, matrix):
    # A new layout condition is not silently promoted from a target to supported.
    # Its actual effect and evidence contract must be validated explicitly first.
    ids = [row["id"] for row in layout["conditions"]]
    require(len(ids) == len(set(ids)) and set(ids) == set(matrix["supported_conditions"]),
            "layout condition inventory differs from selected review matrix")
    views = [row["id"] for row in layout["views"] if "route_distance_m" not in row]
    require(len(views) == len(set(views)) and set(matrix["required_views"]) <= set(views), "missing mandatory layout view")


def matrix_evidence(layout, scope, matrix):
    check_matrix_layout(layout, matrix)
    require(scope["passage"] is None and set(scope["conditions"]) == set(matrix["supported_conditions"])
            and set(matrix["required_views"]) <= set(scope["views"]), "incomplete fixed review matrix")
    return {"condition_evidence": {**{c: "CAPTURED_NOT_ART_ACCEPTED" for c in matrix["supported_conditions"]},
                                   **{c: "NOT_RUN" for c in matrix["target_only_conditions"]}},
            "transition_evidence": {t: "NOT_RUN" for t in matrix["required_transitions"]},
            "fixed_condition_matrix_complete": not matrix["target_only_conditions"],
            "full_weather_evidence_complete": False,
            "surface_weather_evidence": "DIAGNOSTIC_RESET_ONLY"}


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
        initial = expected_weather_snapshot(c)
        match_weather(meta["weather_states"][c["id"]], initial, c["id"] + "/initial")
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
            clock += number(v.get("weather_step_seconds", 1.), 1e-6, 60., "capture step")
            state = meta["post_step_weather"][name]
            require(type(state["precipitation_clock_seconds"]) in (int, float) and math.isfinite(state["precipitation_clock_seconds"]) and abs(state["precipitation_clock_seconds"]-clock) <= 1e-4, "wrong post-step precipitation clock: " + name)
            match_weather(state["weather"], initial, name + "/post-step")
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
    p.add_argument("--review-matrix", type=Path, help="pinned selected world visual rules")
    args = p.parse_args()
    require((args.authoring_profile is None) == (args.presentation_profile is None), "both profile inputs required")
    require(not args.review_matrix or (args.presentation_profile is not None and not args.passage), "review matrix is for fixed profiled captures")
    require(not args.presentation_profile or args.passage or args.review_matrix, "explicit selected world review matrix required")
    layout = json.loads((args.root / "runtime-layout.json").read_text())
    matrix = load_review_matrix(args.review_matrix) if args.review_matrix else None
    if matrix is not None:
        check_matrix_layout(layout, matrix)
    if args.validate_profile_only:
        require(args.presentation_profile is not None, "explicit profiles required")
        print(json.dumps(validate_profile(args.authoring_profile, args.presentation_profile), sort_keys=True))
        return
    modes = review_modes(bool(args.passage), args.presentation_profile is not None)
    scopes = [check_scope(layout, json.loads((args.review / mode / "metadata.json").read_text()),
                          args.views.split(","), args.conditions.split(","), args.passage) for mode in modes]
    require(all(s == scopes[0] for s in scopes), "scope mismatch")
    receipt = verify(args.root, args.review, args.style, passage=bool(args.passage), authoring=args.authoring_profile, presentation=args.presentation_profile)
    if args.presentation_profile and not args.passage:
        require(set(args.conditions.split(",")) == {c["id"] for c in layout["conditions"]}, "missing supported condition")
        receipt.update(matrix_evidence(layout, scopes[0], matrix))
        receipt["review_matrix_sha256"] = hashlib.sha256(args.review_matrix.read_bytes()).hexdigest()
    receipt["exact_scope"] = scopes[0]
    (args.review / "comparison.json").write_text(json.dumps(receipt, indent=2, sort_keys=True)+"\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
