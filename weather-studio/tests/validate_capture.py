import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageChops

root = Path(sys.argv[1])
passes = []
for name in ("first", "repeat"):
    folder = root / name
    meta = json.loads((folder / "metadata.json").read_text())
    if meta["schema"] != 1 or meta["frames"] != 90 or meta["fps"] != 30 or abs(meta["simulation_seconds"] - 3) > 1e-6:
        raise ValueError(f"{name}: invalid metadata")
    files = sorted(folder.glob("frame_*.png"))
    if [p.name for p in files] != [f"frame_{i:04d}.png" for i in range(90)]:
        raise ValueError(f"{name}: missing or extra frames")
    hashes = []
    for path in files:
        with Image.open(path) as im:
            im.load()
            if im.size != (720, 960) or im.convert("RGB").getextrema() == ((0,0),(0,0),(0,0)):
                raise ValueError(f"invalid frame {path}")
            hashes.append(hashlib.sha256(im.convert("RGB").tobytes()).hexdigest())
    if len(set(hashes)) < 60:
        raise ValueError(f"{name}: insufficient motion")
    passes.append(hashes)
report = {"frames_per_pass": 90, "pixel_identical": sum(a == b for a,b in zip(*passes)), "first_unique": len(set(passes[0])), "repeat_unique": len(set(passes[1])), "art_status": "AWAITING_REVIEW"}
(root / "validation.json").write_text(json.dumps(report, indent=2))
print(report)
