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
