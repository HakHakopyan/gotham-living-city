"""Verify isolated material-light and additive-wet treatments; not art acceptance."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageStat

MODES = ("baseline", "tones", "tones_wet")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(root, review, style, compatibility=False, passage=False):
    modes = ("baseline", "tones_wet") if passage else MODES
    records = {mode: read(review / mode / "metadata.json") for mode in modes}
    base = records["baseline"]
    renderer, driver, resolution = ("gl_compatibility", "opengl3", [768, 432]) if compatibility else ("mobile", "vulkan", [1280, 720])
    require(base["scope"] == "diagnostic_only" and base["selection"] == "quick" and base["cinematic"] and base["factory_mode"] and not base["noir_art_review"], "invalid review scope")
    require((base["renderer"], base["driver"], base["resolution"]) == (renderer, driver, resolution), "unexpected renderer or resolution")
    require(base["definition_sha256"] == digest(root / "runtime-layout.json") and base["style_sha256"] == digest(style), "wrong scene source")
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
            require(any(records["baseline"]["frames"][f'{c["id"]}_{v["id"]}.png'] != records["tones_wet"]["frames"][f'{c["id"]}_{v["id"]}.png'] for v in route), "no passage material delta")
    else:
        # Each weather must show at least one actual tone difference. Wet field
        # must independently change at least one wet frame; dry/dusk can be unchanged.
        for condition in base["conditions"]:
            names = {f'{condition["id"]}_{v["id"]}.png' for v in base["views"]}
            require(any(records["baseline"]["frames"][n] != records["tones"]["frames"][n] for n in names), "no tonal delta")
        wet = {f'{c["id"]}_{v["id"]}.png' for c in base["conditions"] if float(c["wetness"]) > 0.5 for v in base["views"]}
        require(wet and any(records["tones"]["frames"][n] != records["tones_wet"]["frames"][n] for n in wet), "no isolated wet-field delta")
    return {"scope": "diagnostic_only", "art_accepted": False, "renderer": renderer, "driver": driver, "frames_per_variant": len(expected), "metadata_sha256": {mode: digest(review / mode / "metadata.json") for mode in modes}, "geometry_signature": base["geometry_signature"], "passage_samples": sum("passage_sample" in v for v in base["views"])}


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
