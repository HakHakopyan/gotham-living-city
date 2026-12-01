"""Material Studio: deterministic source verification and neutralized facade albedo."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageStat, ImageOps, ImageDraw
from architectural_surface import BINDINGS, PROFILES, TILE_M, tile

ROOT = Path(__file__).resolve().parents[2]
RECIPE = Path(__file__).with_name("recipe.json")
ROLES = ("albedo", "normal_gl", "roughness")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def calibrate(image, target, contrast, tint):
    """Art-directed sRGB remap, not measured physical reflectance."""
    gray = image.convert("L")
    mean = ImageStat.Stat(gray).mean[0]
    channels = [gray.point([max(0,min(255,round((target+(i-mean)*contrast)*factor))) for i in range(256)]) for factor in tint]
    return Image.merge("RGB", channels)

def build(source, output, report_path, recipe, architectural=False):
    output.mkdir(parents=True, exist_ok=True)
    records = {}
    for label, spec in recipe["materials"].items():
        record = {"source_asset": spec["asset"],"source_hashes":{},"size":spec["size"]}
        for role in ROLES:
            path = source/f"{label}_{role}.jpg"
            digest = sha(path)
            if digest != spec["hashes"][role]:
                raise ValueError(f"Unapproved source bytes: {path.name}")
            with Image.open(path) as im:
                im.load()
                if list(im.size) != spec["size"] or im.format != "JPEG":
                    raise ValueError(f"Unexpected image format or dimensions: {path.name}")
                if role=="normal_gl" and im.mode!="RGB":
                    raise ValueError("Normal map must be RGB")
                if role=="roughness" and im.mode!="L":
                    raise ValueError("Roughness map must be grayscale")
                record["source_hashes"][role]=digest
                if role=="albedo" and "albedo_target" in spec:
                    revised=calibrate(im,spec["albedo_target"],spec["contrast"],spec["tint"])
                    dest=output/f"{label}_albedo.png"
                    revised.save(dest,format="PNG",compress_level=6)
                    record["derived_albedo"]={"file":dest.name,"sha256":sha(dest),"mean_rgb":ImageStat.Stat(revised).mean,"source_mean_rgb":ImageStat.Stat(im.convert("RGB")).mean}
        if architectural and label in BINDINGS:
            profile = BINDINGS[label]
            with Image.open(source/f"{label}_albedo.jpg") as original:
                maps = tile(original, profile)
            variant = {"profile":profile,"parameters":PROFILES[profile],"tile_m":list(TILE_M),
                       "source_role":"albedo_fine_residual","maps":{}}
            for role, image in maps.items():
                dest=output/f"{label}_architectural_{role}.png"
                image.save(dest,format="PNG",compress_level=6)
                variant["maps"][role]={"file":dest.name,"sha256":sha(dest)}
            record["architectural_candidate"]=variant
        records[label]=record
    report={"schema":1,"recipe_sha256":sha(RECIPE),"pillow":Image.__version__,"materials":records}
    report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(report,indent=2)+"\n")
    # This is a texture swatch sheet, not a 3D render or art approval.
    labels=list(recipe["materials"])
    sheet=Image.new("RGB",(960,240*len(labels)),"#262b31")
    draw=ImageDraw.Draw(sheet)
    for row,label in enumerate(labels):
        y=row*240
        for col,(caption,path) in enumerate((
            ("Source albedo",source/f"{label}_albedo.jpg"),
            ("Calibrated albedo",output/f"{label}_albedo.png"),
            ("Normal GL",source/f"{label}_normal_gl.jpg"),
            ("Roughness",source/f"{label}_roughness.jpg"))):
            if col==1 and not path.exists():
                caption="Albedo unchanged"
                path=source/f"{label}_albedo.jpg"
            with Image.open(path) as im:
                thumb=ImageOps.contain(im.convert("RGB"),(228,196))
                sheet.paste(thumb,(col*240+(240-thumb.width)//2,y+36))
            draw.text((col*240+8,y+8),label+" / "+caption,fill="white")
    sheet.save(output/"material-swatches.png")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    build(ROOT/"assets/pbr_downloaded",ROOT/"build/material-studio",ROOT/"assets/generated/material-studio.json",json.loads(RECIPE.read_text()),architectural=True)
