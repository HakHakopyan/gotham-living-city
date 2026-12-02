"""Validate actual engine frames and create a review contact sheet."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageStat, ImageOps, ImageDraw

p=argparse.ArgumentParser()
p.add_argument("blender",type=Path)
p.add_argument("godot",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True)
report={}
sheet=Image.new("RGB",(720, 3*2*260),"#20242a")
draw=ImageDraw.Draw(sheet)
for row,mode in enumerate(("night","day")):
    for view in range(1,4):
        name=mode+("" if view==1 else f"_{view}")+".png"
        for col,(label,folder) in enumerate((("Blender",a.blender),("Godot Mobile",a.godot))):
            path=folder/name
            with Image.open(path) as im:
                im.load()
                assert im.format=="PNG" and im.size==(720,960), (str(path),im.size,im.format)
                rgb=im.convert("RGB")
                gray=rgb.convert("L")
                stat=ImageStat.Stat(gray)
                hist=gray.histogram()
                total=720*960
                assert stat.stddev[0]>3.0 and max(hist)<total*.99, f"Blank/flat frame: {path}"
                report[label+"/"+name]={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"size":list(im.size),"mean_luma":stat.mean[0],"luma_stddev":stat.stddev[0],"black_fraction":sum(hist[:5])/total,"white_fraction":sum(hist[251:])/total}
                thumb=ImageOps.contain(rgb,(350,234))
                y=(row*3+view-1)*260
                sheet.paste(thumb,(col*360+(360-thumb.width)//2,y+22))
                draw.text((col*360+8,y+5),label+" "+name,fill="white")
sheet.save(a.output/"contact-sheet.png")
(a.output/"visual-metrics.json").write_text(json.dumps(report,indent=2)+"\n")
print("Validated 12 real frames; artistic review still required.")

# Independent reference-only composition: keep the original 12-frame report intact.
# The same manifest is pinned by central evidence; verify the extra PNG bytes against it.
import math
shot = json.loads((a.blender/"manifest.json").read_text())["reference_render"]["photographic_shot"]
assert shot["schema"] == 1 and shot["offline_only"] is True and shot["matched_control"] is False
pos, target = shot["position"], shot["target"]
assert len(pos) == len(target) == 3 and all(math.isfinite(x) for x in pos + target)
assert 1.4 <= pos[2] <= 2.0 and 24 <= shot["lens_mm"] <= 50 and 24 <= shot["sensor_height_mm"] <= 36
distance = math.hypot(target[0]-pos[0],target[1]-pos[1])
pitch = math.degrees(math.atan2(target[2]-pos[2],distance))
fov = math.degrees(2*math.atan(shot["sensor_height_mm"]/(2*shot["lens_mm"])))
assert 5 <= distance <= 80 and 0 <= pitch <= 30
assert math.isclose(pitch,shot["pitch_degrees"],abs_tol=1e-8)
assert math.isclose(fov,shot["vertical_fov_degrees"],abs_tol=1e-8)
assert set(shot["frames"]) == {"day","night"}
extra = {}
for mode in ("day","night"):
    name = f"street_{mode}.png"
    entry = shot["frames"][mode]
    assert entry["filename"] == name
    path = a.blender/name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == entry["sha256"], f"Street shot hash mismatch: {path}"
    assert digest not in {v["sha256"] for v in report.values()}, "Duplicated control frame"
    with Image.open(path) as im:
        im.load()
        assert im.format == "PNG" and im.size == (720,960)
        gray = im.convert("L")
        stat = ImageStat.Stat(gray)
        assert stat.stddev[0] > 3 and max(gray.histogram()) < 720*960*.99
        extra[mode] = {"sha256":digest,"size":list(im.size),"mean_luma":stat.mean[0],"luma_stddev":stat.stddev[0]}
assert extra["day"]["sha256"] != extra["night"]["sha256"], "Duplicated photographic states"
(a.output/"street-shot-metrics.json").write_text(json.dumps({"status":"DIAGNOSTIC_ONLY","camera":shot,"frames":extra},indent=2)+"\n")
print("Validated 2 additional offline photographic shots; no matched-camera or art approval.")

# R32: actual Cycles runoff A/B, unchanged control camera and lighting.
from PIL import ImageChops
runoff=json.loads((a.blender/"manifest.json").read_text())["reference_render"]["sill_runoff"]
assert runoff["schema"]==1 and runoff["offline_only"] is True
assert runoff["original_material_uv_preserved"] is True
assert isinstance(runoff["openings"],int) and runoff["openings"]>0
assert 8<=runoff["pixels_per_m"]<=64
mask_path=a.blender/"runoff-mask.png"
assert hashlib.sha256(mask_path.read_bytes()).hexdigest()==runoff["mask_png_sha256"]
with Image.open(mask_path) as im:
    im.load(); assert im.mode=="L" and list(im.size)==runoff["atlas_size"]
    assert 0<im.width*im.height<=8_000_000 and 0<im.getextrema()[1]<=102
    assert hashlib.sha256(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()).hexdigest()==runoff["mask_sha256"]
assert set(runoff["cases"])=={"day","night"}
result={"status":"DIAGNOSTIC_ONLY","mask_sha256":runoff["mask_sha256"],"cases":{}}
comparison=Image.new("RGB",(900,840),"#20242a"); draw=ImageDraw.Draw(comparison)
for row,mode in enumerate(("day","night")):
    case=runoff["cases"][mode];assert case["view"]==2 and set(case["frames"])=={"before","candidate","recheck"}
    frames={}
    for col,label in enumerate(("before","candidate","recheck")):
        record=case["frames"][label];name=mode+"_2.png" if label=="candidate" else f"runoff_{mode}_{label}.png"
        assert record["filename"]==name
        path=a.blender/name;assert hashlib.sha256(path.read_bytes()).hexdigest()==record["sha256"]
        with Image.open(path) as im:
            im.load();assert im.format=="PNG" and im.size==(720,960)
            rgb=im.convert("RGB");frames[label]=rgb
            assert ImageStat.Stat(rgb.convert("L")).stddev[0]>3
        thumb=ImageOps.contain(rgb,(300,394));comparison.paste(thumb,(col*300+(300-thumb.width)//2,row*420+22))
        draw.text((col*300+8,row*420+5),f"Cycles {mode} {label}",fill="white")
    restore=ImageChops.difference(frames["candidate"],frames["recheck"])
    assert restore.getbbox() is None,"runoff restoration not RGB-identical"
    change=ImageChops.difference(frames["candidate"],frames["before"])
    assert change.getbbox() is not None,"runoff has no visible pixel change"
    result["cases"][mode]={"rgb_mae":sum(ImageStat.Stat(change).mean)/3,"restored_rgb_mae":0.0,"frames":case["frames"]}
comparison.save(a.output/"runoff-ab.png")
result["sheet_sha256"]=hashlib.sha256((a.output/"runoff-ab.png").read_bytes()).hexdigest()
(a.output/"runoff-metrics.json").write_text(json.dumps(result,indent=2)+"\n")
