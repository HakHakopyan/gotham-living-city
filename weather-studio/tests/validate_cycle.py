import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageChops

folder = Path(sys.argv[1])
data = json.loads((folder/"cycle.json").read_text())
assert (data["schema"],data["fps"],data["frames"],data["physical_seconds"]) == (1,15,900,86400)
points = data["checkpoints"]
assert [p["frame"] for p in points] == [224,449,674,899]
for surface in ("ground","sample"):
    a,b,c,d = [p[surface] for p in points]
    assert a["snow_water_equivalent_mm"] > 0
    assert math.isclose(a["snow_water_equivalent_mm"],b["snow_water_equivalent_mm"],abs_tol=1e-8)
    assert c["snow_water_equivalent_mm"] < b["snow_water_equivalent_mm"]
    assert c["surface_water_mm"] > 0
    assert d["surface_water_mm"] < c["surface_water_mm"]
    for row in (a,b,c,d):
        assert math.isclose(row["snow_water_equivalent_mm"]+row["surface_water_mm"]+row["removed_mm"],row["received_mm"],abs_tol=1e-6)
files=sorted(folder.glob("frame_*.png"))
assert [p.name for p in files] == [f"frame_{i:04d}.png" for i in range(900)]
for path in files:
    with Image.open(path) as im:
        im.load()
        assert im.size == (720,960)
        assert any(lo != hi for lo,hi in im.convert("RGB").getextrema())
# Ignore overlay when checking that surface appearance actually changes.
with Image.open(files[449]) as a, Image.open(files[899]) as b:
    assert ImageChops.difference(a.convert("RGB").crop((0,160,720,960)),b.convert("RGB").crop((0,160,720,960))).getbbox()
print("Weather cycle validation PASS")
