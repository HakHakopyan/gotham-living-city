"""Independent diagnostic of repeated night key-light A/B captures; not art approval."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ORDER = ("a1", "b1", "b2", "a2")
SIZE = (720, 960)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def frame(path):
    with Image.open(path) as im:
        require(im.format == "PNG" and im.size == SIZE, f"Invalid diagnostic PNG: {path}")
        rgb = im.convert("RGB")
    gray = rgb.convert("L")
    stat = ImageStat.Stat(gray)
    hist = gray.histogram()
    count = SIZE[0] * SIZE[1]
    require(stat.stddev[0] > 3 and max(hist) < count * .99, f"Flat diagnostic PNG: {path}")
    metrics = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "mean_luma": stat.mean[0], "black_fraction": sum(hist[:5]) / count,
               "white_fraction": sum(hist[251:]) / count}
    return rgb.resize((90, 120), Image.Resampling.BILINEAR), rgb.resize((180, 240)), metrics


def distance(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def review(folder, output):
    meta = json.loads((folder / "metadata.json").read_text())
    ab = meta["hero_lighting_ab"]
    require(ab["schema"] == 1 and ab["variable"] == "night.key_energy" and tuple(ab["order"]) == ORDER,
            "Unexpected A/B contract")
    require(meta["renderer"] == "mobile" and meta["driver"] == "vulkan" and meta["tonemap"] == "filmic",
            "Unexpected render environment")
    base, candidate = ab["baseline_key_energy"], ab["candidate_key_energy"]
    require(math.isclose(base, meta["lighting"]["night"]["key_energy"], abs_tol=1e-6)
            and math.isclose(base, .52, abs_tol=1e-6)
            and math.isclose(candidate, .78, abs_tol=1e-6), "Unexpected lighting change")
    require(len(meta["views"]) == 3 and meta["resolution"] == list(SIZE), "Unexpected camera contract")
    names = {f"ab_night_{view}_{sample}" for view in range(1, 4) for sample in ORDER}
    stability = ab["within_capture_stability"]
    require(set(stability) == names and all(math.isfinite(x) and 0 <= x <= .5 for x in stability.values()),
            "Missing or unstable diagnostic capture")
    report = {"schema": 1, "asset_sha256": meta["asset_sha256"], "variable": ab["variable"],
              "baseline_key_energy": base, "candidate_key_energy": candidate, "views": {},
              "note": "Within-process signal versus repeat noise only. Cross-run visual review required; no art approval."}
    sheet = Image.new("RGB", (4 * 200, 3 * 270), "#20242a")
    draw = ImageDraw.Draw(sheet)
    for view in range(1, 4):
        images, metrics = {}, {}
        for col, sample in enumerate(ORDER):
            name = f"ab_night_{view}_{sample}"
            images[sample], thumb, metrics[sample] = frame(folder / (name + ".png"))
            sheet.paste(thumb, (col * 200 + 10, (view - 1) * 270 + 24))
            draw.text((col * 200 + 10, (view - 1) * 270 + 5), f"View {view} / {sample.upper()}", fill="white")
        noise = max(distance(images["a1"], images["a2"]), distance(images["b1"], images["b2"]))
        signal = min(distance(images["a1"], images["b1"]), distance(images["a2"], images["b2"]))
        report["views"][str(view)] = {"frames": metrics, "repeat_noise_rgb255": noise,
                                     "min_effect_rgb255": signal,
                                     "result": "MEASURABLE" if signal > max(.5, 3 * noise) else "INCONCLUSIVE"}
    report["result"] = ("MEASURABLE" if all(v["result"] == "MEASURABLE" for v in report["views"].values())
                        else "INCONCLUSIVE")
    output.mkdir(parents=True, exist_ok=True)
    sheet.save(output / "hero-lighting-ab.png")
    (output / "hero-lighting-ab.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("Hero key-light diagnostic:", review(args.folder, args.output)["result"])
