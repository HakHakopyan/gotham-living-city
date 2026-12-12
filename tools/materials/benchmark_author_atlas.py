"""Bounded same-input native pixel-kernel benchmark; never promote automatically.
Use the actual compiled mesh, appearance and decoded reference PNGs. Python
reference includes UV setup; Go includes raw output IO but not PNG or UV export.
"""
import argparse
import base64
import math
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw
from bake_author_weathering import bake, inspector

MAPS=("albedo","normal","orm","weather_masks")

def compare(raw,expected):
    if len(raw)!=len(expected):
        raise ValueError("atlas byte length mismatch")
    maximum=0
    count=0
    total=0
    for a,b in zip(raw,expected):
        d=abs(a-b)
        maximum=max(maximum,d)
        total+=d
        count+=int(d!=0)
    return {"bytes":len(raw),"different":count,"max_delta":maximum,
            "mean_delta":total/max(1,len(raw))}

def verify_prepared(native,reference):
    p=json.loads((native/"prepared.json").read_bytes())
    r=json.loads((reference/"prepared.json").read_bytes())
    if p["schema"]!=r["schema"] or p["units"]!=r["units"]:
        raise ValueError("prepared contract drift")
    if len(p["surfaces"])!=len(r["surfaces"]):
        raise ValueError("surface count drift")
    for x,y in zip(p["surfaces"],r["surfaces"]):
        if x["name"]!=y["name"] or x["indices"]!=y["indices"] or len(x["vertices"])!=len(y["vertices"]):
            raise ValueError("surface layout drift")
        for u,v in zip(x["vertices"],y["vertices"]):
            for field in ("position_cm","normal","uv"):
                if len(u[field])!=len(v[field]) or any(not math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-12) for a,b in zip(u[field],v[field])):
                    raise ValueError("prepared vertex drift "+field)
    if len(p["materials"])!=1 or len(p["textures"])!=3:
        raise ValueError("native material inventory")
    mat=next(iter(p["materials"].values()))
    ref=next(iter(r["materials"].values()))
    for field,name in (("base_texture","albedo"),("normal_texture","normal"),("metallic_roughness_texture","orm")):
        tex=p["textures"][mat[field]]
        b=(native/(name+".png")).read_bytes()
        if tex["mime"]!="image/png" or base64.b64decode(tex["data"])!=b or mat[field]!="tex."+hashlib.sha256(b).hexdigest():
            raise ValueError("native texture link drift")
    for field in ("base_color_linear","metallic","roughness","normal_scale","emissive_linear"):
        if mat[field]!=ref[field]:
            raise ValueError("material factor drift")
    return {"surfaces":len(p["surfaces"]),"vertices":sum(len(s["vertices"]) for s in p["surfaces"]),"geometry_and_material_factors_match":True}

def review_native(mesh,out):
    sheet=Image.new("RGB",(1024,560),"#18243b")
    draw=ImageDraw.Draw(sheet)
    for i,mode in enumerate(("clean","aged")):
        draw.text((i*512+12,12),mode+" / native baked albedo",fill="white")
        with Image.open(out/mode/"albedo.png") as original:
            im=original.convert("RGB")
            im.thumbnail((500,500))
            sheet.paste(im,(i*512+6,34))
    sheet.save(out/"baked-comparison.png")
    inspector(mesh,out,{})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("gotham",type=Path)
    p.add_argument("mesh",type=Path)
    p.add_argument("appearance",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("--native-output",type=Path)
    a=p.parse_args()
    mesh=json.loads(a.mesh.read_bytes())
    appearance=json.loads(a.appearance.read_bytes())
    report={"scope":"native_atlas_candidate_only","mesh_sha256":hashlib.sha256(a.mesh.read_bytes()).hexdigest(),
            "appearance_sha256":hashlib.sha256(a.appearance.read_bytes()).hexdigest(),"faces":len(mesh["faces"]),
            "note":"Go times include process startup/raw output, Python raster includes UV setup. Single bounded runner comparison, not release benchmark.",
            "variants":{}}
    with tempfile.TemporaryDirectory(prefix="atlas-ab-") as directory:
        root=Path(directory)
        for variant in ("clean","aged"):
            t={}
            start=time.perf_counter()
            ref=root/(variant+"-python")
            r=bake(mesh,appearance,ref,variant=="aged",timing=t)
            t["total_ms"]=round((time.perf_counter()-start)*1000)
            expected={}
            for name in MAPS:
                with Image.open(ref/(name+".png")) as im:
                    expected[name]=im.tobytes()
            native={}
            if a.native_output:
                target=a.native_output/variant
                native["decoded_comparison"]={}
                for name in MAPS:
                    with Image.open(target/(name+".png")) as im:
                        if im.size!=(r["atlas_size"],r["atlas_size"]):
                            raise ValueError("native PNG dimensions drift")
                        native["decoded_comparison"][name]=compare(im.convert("RGBA" if name=="weather_masks" else "RGB").tobytes(),expected[name])
                native["prepared"]=verify_prepared(target,ref)
            runs={}
            first={}
            for workers in (1,2):
                out=root/(variant+"-go-"+str(workers))
                start=time.perf_counter()
                proc=subprocess.run([str(a.gotham.resolve()),"bake-atlas",str(a.mesh.resolve()),str(a.appearance.resolve()),str(out),variant,str(workers)],check=True,capture_output=True,text=True,timeout=120)
                elapsed=round((time.perf_counter()-start)*1000)
                receipt=json.loads(proc.stdout)
                if receipt["side"]!=r["atlas_size"] or receipt["faces"]!=r["faces"]:
                    raise ValueError("Go atlas dimensions differ")
                differences={}
                for name in MAPS:
                    raw=(out/(name+".raw")).read_bytes()
                    differences[name]=compare(raw,expected[name])
                    h=hashlib.sha256(raw).hexdigest()
                    if workers==1:
                        first[name]=h
                    elif first[name]!=h:
                        raise ValueError("native worker determinism failed")
                runs[str(workers)]={"wall_ms":elapsed,"decoded_comparison":differences}
            parity=all(v["different"]==0 for run in runs.values() for v in run["decoded_comparison"].values())
            if a.native_output:
                parity=parity and all(v["different"]==0 for v in native["decoded_comparison"].values())
            report["variants"][variant]={"python":t,"go":runs,"native_prepared":native,"exact_decoded_parity":parity}
    report["disposition"]="EXACT_DECODED_PARITY" if all(x["exact_decoded_parity"] for x in report["variants"].values()) else "REWORK"
    a.report.parent.mkdir(parents=True,exist_ok=True)
    with a.report.open("x") as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
    if a.native_output:
        review_native(mesh,a.native_output)
        if report["disposition"]!="EXACT_DECODED_PARITY":
            raise SystemExit("native producer differs from reference")
if __name__=="__main__":
    main()
