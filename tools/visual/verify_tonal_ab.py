"""Verify isolated material-light and additive-wet treatments; not art acceptance."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from PIL import Image, ImageStat

MODES = ("baseline", "tones", "tones_wet")
PROFILE_MODES = ("baseline", "profile_material", "profile_lighting", "profile_full")


def review_modes(passage=False, presentation=False):
    if presentation:
        return ("baseline", "profile_full") if passage else PROFILE_MODES
    return ("baseline", "tones_wet") if passage else MODES


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_profile(authoring, presentation):
    a, p = read(authoring), read(presentation)
    require(a.get("schema") == 1 and a.get("view_independent") is True and p.get("schema") == 1, "invalid profile schema")
    require(p.get("art_profile_sha256") == digest(authoring), "stale authoring identity")
    require(set(p) == {"schema", "id", "art_profile_sha256", "material", "light", "wet"} and isinstance(p["id"], str) and p["id"], "invalid presentation identity")
    def color(value):
        require(isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value), "invalid presentation color")
    def bound(value, lo, hi):
        require(type(value) in (float, int) and math.isfinite(value) and lo <= value <= hi, "invalid presentation range")
    def fields(section, colors, ranges):
        require(isinstance(section, dict) and set(section) == set(colors) | set(ranges), "invalid presentation fields")
        for k in colors: color(section[k])
        for k, (lo, hi) in ranges.items(): bound(section[k], lo, hi)
    author = a["material"]
    for key in ("stone", "stone_base", "metal"): color(author["palette"][key])
    color(a["road"]["color"])
    require(a["road"]["cells"] in (4,8), "authoring road cells violate existing producer contract")
    bound(author["palette_mix"],0,1)
    fields(p["material"], ("masonry_warm", "masonry_cool", "ground_cool"), {"prepared_mix": (0,0.5), "mass_strength": (0,1), "mass_size_m": (0.25,8), "normal_scale": (0,1), "specular_scale": (0,1)})
    light_colors = ("shadow", "half_tone", "night_ambient", "day_ambient", "night_horizon", "dusk_horizon", "day_horizon", "night_sky", "dusk_sky", "day_sky")
    light_ranges = {"night_fill": (0,1), "day_fill": (0,1), "night_fog_density": (0,0.02), "day_fog_density": (0,0.02), "practical_energy_scale": (0.1,2), "emission_scale": (0.1,2)}
    # Optional complete depth palette; old profiles remain admissible.
    fog_colors = ("night_fog_color", "dusk_fog_color", "day_fog_color")
    light = p["light"]
    if any(k in light for k in fog_colors):
        light_colors += fog_colors
    if "practical_attenuation" in light:
        light_ranges["practical_attenuation"] = (0.5, 4.0)
    fields(light, light_colors, light_ranges)
    fields(p["wet"], (), {"patch_size_m": (0.1,4), "peak": (0.1,1), "gap": (0,0.5), "specular_scale": (0,1), "roughness": (0.1,1)})
    return {"presentation_profile_sha256":digest(presentation), "authoring_profile_sha256":digest(authoring)}


def verify(root, review, style, compatibility=False, passage=False, authoring=None, presentation=None):
    require((authoring is None) == (presentation is None), "both explicit profile inputs required")
    profiled = presentation is not None
    require(not profiled or not compatibility, "presentation proof requires Mobile/Vulkan")
    profile_identity = validate_profile(authoring, presentation) if profiled else None
    modes = review_modes(passage, profiled)
    records = {mode: read(review / mode / "metadata.json") for mode in modes}
    base = records["baseline"]
    renderer, driver, resolution = ("gl_compatibility", "opengl3", [768, 432]) if compatibility else ("mobile", "vulkan", [1280, 720])
    require(base["scope"] == "diagnostic_only" and base["selection"] == "quick" and base["cinematic"] and base["factory_mode"] and not base["noir_art_review"], "invalid review scope")
    require((base["renderer"], base["driver"], base["resolution"]) == (renderer, driver, resolution), "unexpected renderer or resolution")
    require(base["definition_sha256"] == digest(root / "runtime-layout.json") and base["style_sha256"] == digest(style), "wrong scene source")
    if profiled:
        require(all(base.get(k) == v for k,v in profile_identity.items()), "wrong profile identity")
    require(base["surface_pack_sha256"] == digest(root / "surface-pack/manifest.json") and base["light_field_sha256"] == digest(root / "light-field.json"), "wrong material/light field source")
    for asset, h in base["assets"].items():
        require(Path(asset).name == asset and digest(root / (asset + ".glb")) == h, "prepared geometry digest mismatch")
    expected = {f'{c["id"]}_{v["id"]}.png' for c in base["conditions"] for v in base["views"]}
    require(len(expected) == len(base["conditions"]) * len(base["views"]) and expected, "empty or duplicate frame inventory")
    control = {k: v for k, v in base.items() if k not in ("frames", "surface_treatment")}
    for mode, metadata in records.items():
        require(metadata["surface_treatment"] == mode and {k: v for k, v in metadata.items() if k not in ("frames", "surface_treatment")} == control, "unmatched material-only control: " + mode)
        for key in ("frames", "camera_frames", "post_step_weather", "actor_frames"):
            require(set(metadata[key]) == expected, "missing frame evidence: " + key)
        require({p.name for p in (review / mode).glob("*.png")} == expected, "unexpected/missing PNG")
        for name, h in metadata["frames"].items():
            require(Path(name).name == name and digest(review / mode / name) == h, "bad frame hash: " + name)
            with Image.open(review / mode / name) as im:
                require(im.format == "PNG" and list(im.size) == resolution and max(ImageStat.Stat(im.convert("RGB")).stddev) > 4, "bad frame content: " + name)
    if passage:
        route = [v for v in base["views"] if "passage_sample" in v]
        require(len(route) >= 36 and [v["passage_sample"] for v in route] == list(range(len(route))), "incomplete passage sequence")
        for c in base["conditions"]:
            poses = [base["camera_frames"][f'{c["id"]}_{v["id"]}.png'] for v in route]
            for i, pose in enumerate(poses):
                require(math.dist(pose["position"], route[i]["position"]) < 1e-4, "actual camera does not follow passage")
                if i:
                    require(math.dist(pose["position"], poses[i-1]["position"]) <= 0.376 and sum(a*b for a,b in zip(pose["basis"][2],poses[i-1]["basis"][2])) > 0.98, "camera motion discontinuity")
                    require(abs(route[i]["time_seconds"]-route[i-1]["time_seconds"]-0.125)<1e-6, "wrong passage cadence")
            require(math.dist(poses[0]["position"],poses[-1]["position"]) > 8.0, "static passage")
            require(any(records["baseline"]["frames"][f'{c["id"]}_{v["id"]}.png'] != records[modes[-1]]["frames"][f'{c["id"]}_{v["id"]}.png'] for v in route), "no passage material delta")
    elif profiled:
        # Independent material response, spatial illumination and wet treatment.
        for c in base["conditions"]:
            names = {f'{c["id"]}_{v["id"]}.png' for v in base["views"]}
            for left,right in zip(modes[:2],modes[1:3]):
                require(any(records[left]["frames"][n] != records[right]["frames"][n] for n in names), "missing isolated presentation delta: "+c["id"]+"/"+right)
        wet = {f'{c["id"]}_{v["id"]}.png' for c in base["conditions"] if float(c["wetness"]) > 0.5 for v in base["views"]}
        require(wet and any(records["profile_lighting"]["frames"][n] != records["profile_full"]["frames"][n] for n in wet), "no isolated profile wet-field delta")
    else:
        # Each weather must show at least one actual tone difference. Wet field
        # must independently change at least one wet frame; dry/dusk can be unchanged.
        for condition in base["conditions"]:
            names = {f'{condition["id"]}_{v["id"]}.png' for v in base["views"]}
            require(any(records["baseline"]["frames"][n] != records["tones"]["frames"][n] for n in names), "no tonal delta")
        wet = {f'{c["id"]}_{v["id"]}.png' for c in base["conditions"] if float(c["wetness"]) > 0.5 for v in base["views"]}
        require(wet and any(records["tones"]["frames"][n] != records["tones_wet"]["frames"][n] for n in wet), "no isolated wet-field delta")
    receipt = {"scope": "diagnostic_only", "art_accepted": False, "renderer": renderer, "driver": driver, "frames_per_variant": len(expected), "metadata_sha256": {mode: digest(review / mode / "metadata.json") for mode in modes}, "geometry_signature": base["geometry_signature"], "passage_samples": sum("passage_sample" in v for v in base["views"])}
    if profiled:
        receipt.update(profile_identity)
        receipt["embedded_maps_changed"] = False
        receipt["shared_maps_changed"] = False
        receipt["physical_device_test"] = "NOT_RUN"
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("review", type=Path)
    p.add_argument("style", type=Path)
    p.add_argument("--compatibility", action="store_true", help="local diagnostic only")
    p.add_argument("--passage", action="store_true", help="verify the sampled A/B turn")
    args = p.parse_args()
    receipt = verify(args.root, args.review, args.style, args.compatibility, args.passage)
    (args.review / "comparison.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
