"""Validate actual Godot diagnostic layers without declaring artistic approval."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from PIL import Image, ImageStat, ImageOps, ImageDraw

MODES=("a_geometry","b_materials","night","day")
CONTRACT={"schema":1,"A":"clay","B":"pbr_neutral","C":"day_night","D":"NOT_IMPLEMENTED","E":"NOT_IMPLEMENTED"}
LABELS=("A — geometry","B — materials","C — night","C — day")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(blender,godot,output):
    manifest=json.loads((blender/"manifest.json").read_text())
    meta_path=godot/"metadata.json"
    meta=json.loads(meta_path.read_text())
    assert meta["layer_contract"]==CONTRACT, "Unexpected layer contract"
    assert meta["renderer"]=="mobile" and meta["driver"]=="vulkan"
    assert meta["tonemap"]=="filmic" and meta["resolution"]==[720,960]
    assert len(meta["views"])==3 and meta["views"]==manifest["views"]
    assert abs(meta["vertical_fov_degrees"]-manifest["vertical_fov_degrees"])<1e-4
    assert meta["asset_sha256"]==meta["actual_glb_sha256"]==manifest["glb_sha256"]==sha(blender/"old_01.glb")
    assert meta["manifest_sha256"]==sha(blender/"manifest.json")
    assert meta["asset_revision"]==manifest["revision"]
    assert re.fullmatch(r"[a-f0-9]{40}",meta["source_sha"]) and meta["source_sha"]==(blender/"source-commit.txt").read_text().strip()
    assert set(meta["lighting"])==set(MODES)
    assert meta["lighting"]["a_geometry"]==meta["lighting"]["b_materials"], "A/B lighting changed"
    assert meta["lighting"]["a_geometry"]["emission_daylight"]==1.0
    assert meta["lighting"]["night"]["emission_daylight"]==0.0
    assert meta["lighting"]["day"]["emission_daylight"]==1.0
    names={mode+("" if i==1 else f"_{i}")+".png" for mode in MODES for i in range(1,4)}
    assert set(meta["frame_hashes"])==names
    assert set(meta["within_run_stability"])=={n[:-4] for n in names}
    assert meta["stability_limit_rgb_255"]==0.5
    assert all(type(v) in (float,int) and math.isfinite(v) and 0<=v<=0.5 for v in meta["within_run_stability"].values())
    sheet=Image.new("RGB",(4*320,3*426),"#20242a")
    draw=ImageDraw.Draw(sheet)
    frames={}
    for col,(mode,label) in enumerate(zip(MODES,LABELS)):
        for view in range(1,4):
            name=mode+("" if view==1 else f"_{view}")+".png"
            path=godot/name
            digest=sha(path)
            assert digest==meta["frame_hashes"][name], f"Frame hash mismatch: {name}"
            with Image.open(path) as im:
                im.load()
                assert im.format=="PNG" and im.size==(720,960), name
                rgb=im.convert("RGB"); gray=rgb.convert("L");hist=gray.histogram()
                assert ImageStat.Stat(gray).stddev[0]>3 and max(hist)<720*960*.99, f"Flat frame: {name}"
                thumb=ImageOps.contain(rgb,(304,398))
                x=col*320; y=(view-1)*426
                draw.text((x+8,y+5),label.replace("—","-")+f" / view {view}",fill="white")
                sheet.paste(thumb,(x+(320-thumb.width)//2,y+22))
                frames[name]={"sha256":digest,"view":view,"mode":mode}
    output.mkdir(parents=True,exist_ok=True)
    sheet_path=output/"layer-contact-sheet.png"
    sheet.save(sheet_path)
    report={"schema":1,"source_sha":meta["source_sha"],"asset_sha256":meta["asset_sha256"],"manifest_sha256":meta["manifest_sha256"],"metadata_sha256":sha(meta_path),"contact_sheet_sha256":sha(sheet_path),"layers":CONTRACT,"frames":frames,"status":"TECHNICAL_EVIDENCE_ONLY","note":"D/E not implemented; no artistic or device approval."}
    (output/"layer-metrics.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("blender",type=Path);p.add_argument("godot",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    validate(a.blender,a.godot,a.output)
    print("Validated 12 Godot A/B/C frames; D/E explicitly NOT_IMPLEMENTED.")
