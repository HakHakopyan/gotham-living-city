"""Fit a bounded lighting candidate against real Blender neutral sample frames.
Do not alter source materials or claim artistic equivalence from numerical fit.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
from PIL import Image,ImageStat,ImageDraw

FACTORS=(0.0,0.2,0.35,0.5,0.7,1.0)
CHANNELS=("ambient","key","fill","combined")
FIT=("brick_weathered_01","limestone_neutral_01","slate_dark_01","asphalt_reference_01")
HOLDOUT=("bronze_patinated_01","glass_dark_01")

def linear(v):
    v=v/255.0
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def srgb(v):
    v=max(0,min(1,v))
    return 255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055)

def regions(meta):
    w,h=meta["spec"]["resolution"]
    px=w/meta["spec"]["camera"]["width"]
    half=meta["spec"]["layout"]["plate_width"]*px*.30
    return {s["id"]:tuple(round(v) for v in (w/2+(s["center"][0]+.76)*px-half,h/2-s["center"][1]*px-half,w/2+(s["center"][0]+.76)*px+half,h/2-s["center"][1]*px+half)) for s in meta["samples"]}

def measure(path,meta):
    with Image.open(path) as im:
        im.load()
        assert im.format=="PNG" and list(im.size)==meta["spec"]["resolution"]
        rgb=im.convert("RGB")
        table={}
        for mid,box in regions(meta).items():
            crop=rgb.crop(box)
            hist=crop.histogram()
            n=crop.width*crop.height
            table[mid]=[sum(linear(i)*hist[c*256+i] for i in range(256))/n for c in range(3)]
        return table

def error(a,b,ids):
    return sum(abs(srgb(a[mid][c])-srgb(b[mid][c])) for mid in ids for c in range(3))/(3*len(ids))

def predict(base,responses,factors):
    return {mid:[max(0,base[mid][c]+sum(responses[ch][factor][mid][c]-base[mid][c] for ch,factor in zip(CHANNELS[:3],factors))) for c in range(3)] for mid in base}

def fit(target,base,responses):
    # Discrete grid with conservative tie-break: preserve ambient/direct ratios.
    candidates=[]
    for factors in itertools.product(FACTORS,repeat=3):
        if max(factors)==0: continue
        result=predict(base,responses,factors)
        score=error(target,result,FIT)
        balance=.25*(max(factors)-min(factors))
        candidates.append((score+balance,factors,score,error(target,result,HOLDOUT)))
    return min(candidates)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(blender,sweep,out):
    b=json.loads((blender/"metadata.json").read_text())
    m=json.loads((sweep/"metadata.json").read_text())
    for k in ("glb_sha256","catalog_sha256","spec_sha256","spec","samples"):
        assert m[k]==b[k],f"Lighting inputs differ: {k}"
    assert m["renderer"]=="mobile" and m["driver"]=="vulkan"
    assert len(m["frames"])==24
    responses={ch:{} for ch in CHANNELS}
    hashes={}
    for f in m["frames"]:
        ch=f["channel"];factor=float(f["factor"])
        assert ch in CHANNELS and factor in FACTORS and factor not in responses[ch]
        name=f"{ch}_{round(factor*100):03}.png"
        assert f["name"]==name
        p=sweep/name
        responses[ch][factor]=measure(p,m)
        hashes[name]=sha(p)
    assert all(set(r)==set(FACTORS) for r in responses.values())
    target=measure(blender/"neutral.png",m)
    base=responses["combined"][0.0]
    _,factors,fit_error,holdout_error=fit(target,base,responses)
    baseline=error(target,responses["combined"][1.0],FIT)
    baseline_holdout=error(target,responses["combined"][1.0],HOLDOUT)
    residuals={str(x):error(responses["combined"][x],predict(base,responses,(x,x,x)),FIT) for x in FACTORS}
    report={"schema":1,"state":"EXPERIMENTAL","catalog_sha256":m["catalog_sha256"],"glb_sha256":m["glb_sha256"],"spec_sha256":m["spec_sha256"],"reference_sha256":sha(blender/"neutral.png"),"frame_hashes":hashes,"factors":dict(zip(CHANNELS[:3],factors)),"baseline_fit_error":baseline,"predicted_fit_error":fit_error,"baseline_holdout_error":baseline_holdout,"predicted_holdout_error":holdout_error,"additive_model_residuals":residuals,"fit_materials":FIT,"holdout_materials":HOLDOUT,"note":"Predicted factors require actual rerender; not approved lighting or physical colorimetry."}
    out.mkdir(parents=True,exist_ok=True)
    (out/"lighting-candidate.json").write_text(json.dumps(report,indent=2)+"\n")
    sheet=Image.new("RGB",(6*360,4*250),"#20242a")
    draw=ImageDraw.Draw(sheet)
    for row,ch in enumerate(CHANNELS):
        for col,factor in enumerate(FACTORS):
            name=f"{ch}_{round(factor*100):03}.png"
            with Image.open(sweep/name) as im:
                thumb=im.convert("RGB");thumb.thumbnail((350,220))
                sheet.paste(thumb,(col*360+5,row*250+25))
            draw.text((col*360+6,row*250+5),f"{ch} {factor:.2f}",fill="white")
    sheet.save(out/"lighting-sweep.png")
    print(json.dumps({k:v for k,v in report.items() if k!="frame_hashes"},indent=2))

def verify_actual(blender,sweep,candidate_dir,actual,out):
    reference=json.loads((blender/"metadata.json").read_text())
    sweep_meta=json.loads((sweep/"metadata.json").read_text())
    actual_meta=json.loads((actual/"metadata.json").read_text())
    candidate=json.loads((candidate_dir/"lighting-candidate.json").read_text())
    for k in ("glb_sha256","catalog_sha256","spec_sha256"):
        assert reference[k]==sweep_meta[k]==actual_meta[k]==candidate[k],f"Different evidence {k}"
    for k in ("spec","samples"):
        assert reference[k]==sweep_meta[k]==actual_meta[k],f"Different lab inputs {k}"
    for k in ("renderer","driver","gpu","gpu_api","engine"):
        assert sweep_meta[k]==actual_meta[k],f"Different rendering environment {k}"
    assert actual_meta["renderer"]=="mobile" and actual_meta["driver"]=="vulkan"
    assert sha(blender/"neutral.png")==candidate["reference_sha256"]
    assert sha(sweep/"combined_100.png")==candidate["frame_hashes"]["combined_100.png"]
    assert len(actual_meta["frames"])==1
    frame=actual_meta["frames"][0]
    assert frame["name"]=="candidate_100.png"
    for channel,energy in zip(CHANNELS[:3],(.42,1.6,.55)):
        assert abs(frame[channel]-candidate["factors"][channel]*energy)<1e-5
    target=measure(blender/"neutral.png",reference)
    baseline=measure(sweep/"combined_100.png",reference)
    rendered=measure(actual/frame["name"],reference)
    fit_before,fit_after=error(target,baseline,FIT),error(target,rendered,FIT)
    held_before,held_after=error(target,baseline,HOLDOUT),error(target,rendered,HOLDOUT)
    # Technical candidate, not art approval. A worse holdout prevents transfer.
    state="CANDIDATE" if fit_after<fit_before*.85 and held_after<=held_before+2 else "REWORK"
    report={"schema":1,"state":state,"factors":candidate["factors"],"reference_sha256":candidate["reference_sha256"],"baseline_sha256":sha(sweep/"combined_100.png"),"actual_sha256":sha(actual/frame["name"]),"catalog_sha256":candidate["catalog_sha256"],"glb_sha256":candidate["glb_sha256"],"fit_before":fit_before,"fit_after":fit_after,"holdout_before":held_before,"holdout_after":held_after,"predicted_fit_error":candidate["predicted_fit_error"],"prediction_actual_gap":abs(candidate["predicted_fit_error"]-fit_after),"material_errors":{mid:{"before":error(target,baseline,[mid]),"after":error(target,rendered,[mid])} for mid in target},"note":"Neutral reflected-light experiment only. Does not approve art, warm/night lighting or an Android build."}
    out.mkdir(parents=True,exist_ok=True)
    (out/"lighting-validation.json").write_text(json.dumps(report,indent=2)+"\n")
    sheet=Image.new("RGB",(1440,3*920),"#20242a")
    draw=ImageDraw.Draw(sheet)
    for i,(label,path) in enumerate((("Blender neutral reference",blender/"neutral.png"),("Godot baseline",sweep/"combined_100.png"),("Godot fitted lighting (actual render)",actual/frame["name"]))):
        with Image.open(path) as im: sheet.paste(im.convert("RGB"),(0,i*920+40))
        draw.text((10,i*920+10),label,fill="white")
    sheet.save(out/"lighting-before-after.png")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("blender",type=Path);p.add_argument("sweep",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--actual",type=Path)
    p.add_argument("--candidate",type=Path)
    a=p.parse_args()
    if a.actual:
        if not a.candidate: p.error("--actual requires --candidate")
        verify_actual(a.blender,a.sweep,a.candidate,a.actual,a.out)
    else:
        analyze(a.blender,a.sweep,a.out)
