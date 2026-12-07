"""Verify the bounded optional atmosphere capture, not Mobile/art acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

VIEWS = ("street", "reverse", "alley", "sidewalk_detail")
FIXED = {f"{state}_{mode}_{view}.png" for state in ("fog", "storm") for mode in ("control", "candidate") for view in VIEWS}
PULSE = {"pulse_before.png", "pulse_peak.png", "pulse_after.png", "storm_clearance.png"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(receipt, directory, layout_sha, style_sha):
    require(receipt["scope"] == "optional_atmosphere_diagnostic_only", "scope")
    require(receipt["renderer"] in ("mobile", "gl_compatibility"), "renderer")
    require(receipt["layout_sha256"] == layout_sha and receipt["style_sha256"] == style_sha, "input identity")
    rows = {r["png"]: r for r in receipt["rows"]}
    require(len(receipt["rows"]) == len(rows) == 20 and set(rows) == FIXED | PULSE, "exact frame inventory")
    require({p.name for p in directory.glob("*.png")} == set(rows), "unexpected/missing PNG")
    require(len({r["geometry"] for r in rows.values()}) == 1, "geometry mismatch")
    images = {}
    for name, row in rows.items():
        path = directory / name
        require(path.is_file() and not path.is_symlink() and sha(path) == row["sha256"], "frame hash: " + name)
        with Image.open(path) as im:
            require(im.format == "PNG" and im.size == (640, 360), "frame format: " + name)
            im.load()
            images[name] = im.convert("RGB")
    for state in ("fog", "storm"):
        for mode in ("control", "candidate"):
            require(len({rows[f"{state}_{mode}_{v}.png"]["native_geometry"] for v in VIEWS}) == 1, "native geometry mismatch")
    def delta(a, b):
        return round(sum(ImageStat.Stat(ImageChops.difference(images[a], images[b])).mean)/3, 5)
    diffs = {}
    for state in ("fog", "storm"):
        for view in VIEWS:
            a = f"{state}_control_{view}.png"; b = f"{state}_candidate_{view}.png"
            x, y = rows[a], rows[b]
            require(all(x[k] == y[k] for k in ("camera", "fov", "actors", "geometry", "weather")), "changed A/B control")
            require(not x["cloud_shader"] and y["cloud_shader"] and not x["atmosphere"]["enabled"] and y["atmosphere"]["enabled"], "cloud binding")
            require(y["fog_density"] > x["fog_density"] and y["atmosphere"]["flash_energy"] == 0.0, "fog/pulse isolation")
            require(abs(y["sun_energy"]-x["sun_energy"]) < 1e-6, "static light changed")
            diffs[state+"_"+view] = delta(a,b)
            require(diffs[state+"_"+view] > 0.1, "no visible change")
    before, peak, after, clear = [rows[n] for n in ("pulse_before.png", "pulse_peak.png", "pulse_after.png", "storm_clearance.png")]
    require(all(before[k] == r[k] for r in (peak, after, clear) for k in ("geometry", "native_geometry", "camera", "fov", "actors")), "pulse control changed")
    require(before["weather"] == peak["weather"] == after["weather"], "physical state changed during diagnostic pulse")
    require(before["atmosphere"]["flash_energy"] == after["atmosphere"]["flash_energy"] == 0.0 and abs(peak["atmosphere"]["flash_energy"]-1.3)<1e-5, "pulse timing")
    require(abs(peak["sun_energy"]-before["sun_energy"]-1.3)<1e-5 and abs(after["sun_energy"]-before["sun_energy"])<1e-6, "light restoration")
    require(not clear["cloud_shader"] and not clear["atmosphere"]["enabled"] and clear["fog_density"]<after["fog_density"], "clearance restoration")
    require(clear["weather"]["surface_memory"] == after["weather"]["surface_memory"], "clearance reset stores")
    diffs["pulse_peak"] = delta("pulse_before.png", "pulse_peak.png")
    require(diffs["pulse_peak"] > 0.1, "no visible flash")
    return {"scope":receipt["scope"],"renderer":receipt["renderer"],"driver":receipt["driver"],"frame_count":len(rows),"geometry":before["geometry"],"mean_abs_rgb_8bit":diffs,"fog_density_control_candidate":{s:[rows[f"{s}_control_street.png"]["fog_density"],rows[f"{s}_candidate_street.png"]["fog_density"]] for s in ("fog","storm")},"sun_energy_before_peak_after":[r["sun_energy"] for r in (before,peak,after)],"frame_sha256":{n:r["sha256"] for n,r in sorted(rows.items())},"layout_sha256":layout_sha,"style_sha256":style_sha,"art_acceptance":False,"device_test":"NOT_RUN"}

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames",type=Path);p.add_argument("layout",type=Path);p.add_argument("style",type=Path)
    a=p.parse_args()
    print(json.dumps(validate(json.loads((a.frames/"receipt.json").read_text()),a.frames,sha(a.layout),sha(a.style)),indent=2,sort_keys=True))
