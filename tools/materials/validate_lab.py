"""Material Lab validation and contact sheets. Metrics diagnose, not approve, art."""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"assets/generated/material_lab"
CATALOG=ROOT/"assets/materials/catalog.json"
SPEC=ROOT/"tools/materials/lab_spec.json"
MODES=("neutral","warm","night")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_asset():
    m=json.loads((LAB/"manifest.json").read_text())
    spec=json.loads(SPEC.read_text())
    catalog=json.loads(CATALOG.read_text())
    assert m["schema"]==1 and m["spec"]==spec
    assert m["spec_sha256"]==sha(SPEC) and m["catalog_sha256"]==sha(CATALOG)
    assert m["material_studio_sha256"]==sha(ROOT/"assets/generated/material-studio.json")
    assert m["glb_sha256"]==sha(LAB/"lab.glb")
    raw=(LAB/"lab.glb").read_bytes()
    magic,version,size=struct.unpack_from("<4sII",raw)
    assert magic==b"glTF" and version==2 and size==len(raw)<16*1024*1024
    length,kind=struct.unpack_from("<I4s",raw,12)
    assert kind==b"JSON" and length<=len(raw)-20
    gltf=json.loads(raw[20:20+length])
    assert not gltf.get("cameras") and not gltf.get("animations")
    assert all("uri" not in v for v in gltf["buffers"])
    assert all("bufferView" in v and "uri" not in v for v in gltf.get("images",[]))
    assert len(gltf.get("images",[]))<=9
    assert len(gltf["meshes"])==2*len(catalog["materials"])
    names={n["name"]:n for n in gltf["nodes"]}
    ids=list(catalog["materials"])
    assert [s["id"] for s in m["samples"]]==ids
    assert len({s[k] for s in m["samples"] for k in ("plate","sphere")})==2*len(ids)
    for sample in m["samples"]:
        for kind in ("plate","sphere"):
            node=names[sample[kind]]
            primitives=gltf["meshes"][node["mesh"]]["primitives"]
            assert len(primitives)==1
            assert gltf["materials"][primitives[0]["material"]]["name"]==sample["id"]
    print(f"Validated material lab: {len(ids)} IDs, {2*len(ids)} meshes")
    return m

def review(blender,godot,output):
    from PIL import Image,ImageChops,ImageDraw,ImageStat
    m=validate_asset()
    b=json.loads((blender/"metadata.json").read_text())
    g=json.loads((godot/"metadata.json").read_text())
    for key in ("spec_sha256","catalog_sha256","material_studio_sha256","glb_sha256","spec","samples"):
        assert b[key]==g[key]==m[key],f"Different lab evidence: {key}"
    assert g["renderer"]=="mobile" and g["driver"]=="vulkan"
    output.mkdir(parents=True,exist_ok=True)
    spec=m["spec"]
    width,height=spec["resolution"]
    px=width/spec["camera"]["width"]
    report={"schema":1,"catalog_sha256":m["catalog_sha256"],"glb_sha256":m["glb_sha256"],"renderer_note":"Different lighting models and BRDFs; not a colorimetry certification.","modes":{}}
    for mode in MODES:
        imgs=[]
        for folder in (blender,godot):
            with Image.open(folder/(mode+".png")) as im:
                im.load()
                assert im.format=="PNG" and im.size==(width,height)
                rgb=im.convert("RGB")
                assert ImageStat.Stat(rgb.convert("L")).stddev[0]>3.0
                imgs.append(rgb)
        sheet=Image.new("RGB",(2*width,height+50),"#20242a")
        draw=ImageDraw.Draw(sheet)
        sheet.paste(imgs[0],(0,40));sheet.paste(imgs[1],(width,40))
        draw.text((10,12),"Blender Cycles / "+mode,fill="white")
        draw.text((width+10,12),"Godot Mobile / "+mode,fill="white")
        rows={}
        for sample in m["samples"]:
            x,z=sample["center"]
            # Central crop of the flat sample avoids sphere highlights and edges.
            cx=width/2+(x+.76)*px
            cy=height/2-z*px
            half=spec["layout"]["plate_width"]*px*.30
            box=tuple(round(v) for v in (cx-half,cy-half,cx+half,cy+half))
            assert 0<=box[0]<box[2]<=width and 0<=box[1]<box[3]<=height
            a,b=(im.crop(box) for im in imgs)
            d=ImageStat.Stat(ImageChops.difference(a,b)).mean
            rows[sample["id"]]={"plate_rgb_blender":ImageStat.Stat(a).mean,"plate_rgb_godot":ImageStat.Stat(b).mean,"mean_absolute_rgb_difference":sum(d)/3}
            for offset in (0,width):
                draw.text((round(width/2+x*px-150)+offset,round(cy+85)+40),sample["id"],fill="white")
        sheet.save(output/(mode+"-comparison.png"))
        report["modes"][mode]={"blender_sha256":sha(blender/(mode+".png")),"godot_sha256":sha(godot/(mode+".png")),"materials":rows}
    (output/"material-lab-metrics.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Validated six lab frames and paired evidence; visual approval still required")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--review",nargs=3,type=Path,metavar=("BLENDER","GODOT","OUTPUT"))
    a=p.parse_args()
    if a.review: review(*a.review)
    else: validate_asset()
