"""Fit a bounded lighting candidate against real Blender material sample frames.
Do not alter source materials or claim artistic equivalence from numerical fit.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
from PIL import Image,ImageStat,ImageDraw

FACTORS=(0.0,0.2,0.35,0.5,0.7,1.0)
CHANNELS=("ambient","key","fill","combined")
PROFILES=("neutral","warm","night")
POLICY_PATH=Path(__file__).with_name("lighting_policy.json")

def validate_policy(policy):
    assert policy["schema"]==1 and isinstance(policy["policy_id"],str) and policy["policy_id"].strip()
    roles=policy["sample_roles"]
    assert set(roles)=={"fit","holdout","emissive"}
    assert all(isinstance(v,list) and all(isinstance(x,str) and x for x in v) for v in roles.values())
    assert roles["fit"] and roles["holdout"]
    ids=roles["fit"]+roles["holdout"]+roles["emissive"]
    assert len(set(ids))==len(ids), "overlapping material roles"
    assert policy["metric"]=="mean_absolute_srgb_equivalent_of_linear_roi_means"
    assert tuple(policy["search_factors"])==FACTORS
    for key in ("fit_min_improvement","holdout_max_regression_rgb","material_max_regression_rgb","emissive_max_regression_rgb","emissive_max_clip_growth","balance_penalty"):
        assert type(policy[key]) in (int,float) and math.isfinite(policy[key]) and policy[key]>=0, key
    assert 0<policy["fit_min_improvement"]<1 and 0<=policy["emissive_max_clip_growth"]<=1
    assert type(policy["clip_threshold_rgb"]) is int and 0<=policy["clip_threshold_rgb"]<=255

def policy_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_policy(path):
    policy=json.loads(path.read_text())
    validate_policy(policy)
    return policy

def guard_violations(fit_before,fit_after,held_before,held_after,material_errors,clip_growth,policy):
    violations=[]
    if not fit_after<fit_before*(1-policy["fit_min_improvement"]): violations.append("fit_improvement")
    if held_after>held_before+policy["holdout_max_regression_rgb"]: violations.append("holdout_mean")
    for mid,v in material_errors.items():
        limit=policy["emissive_max_regression_rgb"] if mid in policy["sample_roles"]["emissive"] else policy["material_max_regression_rgb"]
        if v["after"]>v["before"]+limit+1e-8: violations.append("material:"+mid)
    if any(v>policy["emissive_max_clip_growth"]+1e-8 for v in clip_growth): violations.append("emissive_clip_growth")
    return violations


def check_profile(meta,profile):
    assert profile in PROFILES and meta["schema"]==2 and meta["profile"]==profile, "Lighting profile mismatch"
    assert meta["profile_settings"]==meta["spec"]["profiles"][profile], "Lighting settings mismatch"
    return meta["profile_settings"]

def candidate_state(fit_before,fit_after,held_before,held_after,emissive_errors,clip_growth,policy):
    improved=fit_after<fit_before*(1-policy["fit_min_improvement"]) and held_after<=held_before+policy["holdout_max_regression_rgb"]
    emission_preserved=all(after<=before+policy["emissive_max_regression_rgb"] for before,after in emissive_errors) and all(v<=policy["emissive_max_clip_growth"] for v in clip_growth)
    return "CANDIDATE" if improved and emission_preserved else "REWORK"

def clipped(path,meta,policy):
    with Image.open(path) as im:
        rgb=im.convert("RGB")
        result={}
        for mid in policy["sample_roles"]["emissive"]:
            crop=rgb.crop(regions(meta)[mid]);hist=crop.histogram();n=crop.width*crop.height
            result[mid]=[sum(hist[c*256+policy["clip_threshold_rgb"]:c*256+256])/n for c in range(3)]
        return result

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

def choose_candidate(target,base,responses,policy):
    """Prefer feasible candidates; otherwise explicitly flag the least-regressive diagnostic."""
    validate_policy(policy)
    baseline=responses["combined"][1.0]
    ids=tuple(base)
    expected=set(sum(policy["sample_roles"].values(),[]))
    assert set(target)==set(base)==set(baseline)==expected, "material sample coverage mismatch"
    before={mid:error(target,baseline,[mid]) for mid in ids}
    fit_before=error(target,baseline,policy["sample_roles"]["fit"])
    held_before=error(target,baseline,policy["sample_roles"]["holdout"])
    options=[]
    for factors in itertools.product(FACTORS,repeat=3):
        if max(factors)==0: continue
        result=predict(base,responses,factors)
        score=error(target,result,policy["sample_roles"]["fit"])
        held=error(target,result,policy["sample_roles"]["holdout"])
        material_errors={mid:{"before":before[mid],"after":error(target,result,[mid])} for mid in ids}
        violations=guard_violations(fit_before,score,held_before,held,material_errors,[],policy)
        regressions=[max(0.0,v["after"]-v["before"]-(policy["emissive_max_regression_rgb"] if mid in policy["sample_roles"]["emissive"] else policy["material_max_regression_rgb"])) for mid,v in material_errors.items()]
        balance=policy["balance_penalty"]*(max(factors)-min(factors))
        # Never trade a failing material for a better mean without reporting it.
        # If all candidates fail, favor average improvement, then worst material.
        rank=(bool(violations), "fit_improvement" in violations, max(regressions,default=0), sum(regressions), max(0,held-held_before-policy["holdout_max_regression_rgb"]), score+balance, factors)
        options.append((rank,factors,score,held,material_errors,violations))
    selected=min(options,key=lambda item:item[0])
    _,factors,score,held,material_errors,violations=selected
    return {"factors":factors,"fit_error":score,"holdout_error":held,"material_errors":material_errors,"violations":violations,"evaluated_candidates":len(options),"feasible_candidates":sum(not item[5] for item in options)}

def fit(target,base,responses,policy):
    choice=choose_candidate(target,base,responses,policy)
    factors=choice["factors"];score=choice["fit_error"]
    return score+policy["balance_penalty"]*(max(factors)-min(factors)),factors,score,choice["holdout_error"]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(blender,sweep,out,profile,policy_path):
    policy=load_policy(policy_path)
    b=json.loads((blender/"metadata.json").read_text())
    m=json.loads((sweep/"metadata.json").read_text())
    for k in ("glb_sha256","catalog_sha256","spec_sha256","spec","samples"):
        assert m[k]==b[k],f"Lighting inputs differ: {k}"
    assert m["renderer"]=="mobile" and m["driver"]=="vulkan"
    settings=check_profile(m,profile)
    assert len(m["frames"])==24
    responses={ch:{} for ch in CHANNELS}
    hashes={}
    for f in m["frames"]:
        ch=f["channel"];factor=float(f["factor"])
        assert ch in CHANNELS and factor in FACTORS and factor not in responses[ch]
        name=f"{ch}_{round(factor*100):03}.png"
        assert f["name"]==name
        for key in CHANNELS[:3]:
            expected=settings[key+"_energy"]*factor if ch in (key,"combined") else 0.0
            assert abs(float(f[key])-expected)<1e-5, f"Sweep energy mismatch {name}/{key}"
        p=sweep/name
        responses[ch][factor]=measure(p,m)
        hashes[name]=sha(p)
    assert all(set(r)==set(FACTORS) for r in responses.values())
    target=measure(blender/(profile+".png"),m)
    base=responses["combined"][0.0]
    assert set(target)==set(policy["sample_roles"]["fit"]+policy["sample_roles"]["holdout"]+policy["sample_roles"]["emissive"])==set(base), "Unexpected material sample IDs"
    choice=choose_candidate(target,base,responses,policy)
    factors,fit_error,holdout_error=choice["factors"],choice["fit_error"],choice["holdout_error"]
    baseline=error(target,responses["combined"][1.0],policy["sample_roles"]["fit"])
    baseline_holdout=error(target,responses["combined"][1.0],policy["sample_roles"]["holdout"])
    residuals={str(x):error(responses["combined"][x],predict(base,responses,(x,x,x)),policy["sample_roles"]["fit"]) for x in FACTORS}
    report={"schema":2,"profile":profile,"state":"EXPERIMENTAL","policy_sha256":policy_sha(policy_path),"policy_id":policy["policy_id"],"selection":choice,"catalog_sha256":m["catalog_sha256"],"glb_sha256":m["glb_sha256"],"spec_sha256":m["spec_sha256"],"reference_sha256":sha(blender/(profile+".png")),"frame_hashes":hashes,"factors":dict(zip(CHANNELS[:3],factors)),"baseline_fit_error":baseline,"predicted_fit_error":fit_error,"baseline_holdout_error":baseline_holdout,"predicted_holdout_error":holdout_error,"additive_model_residuals":residuals,"fit_materials":policy["sample_roles"]["fit"],"holdout_materials":policy["sample_roles"]["holdout"],"note":"Predicted factors require actual rerender; not approved lighting or physical colorimetry."}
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

def verify_actual(blender,sweep,candidate_dir,actual,out,profile,policy_path):
    policy=load_policy(policy_path)
    reference=json.loads((blender/"metadata.json").read_text())
    sweep_meta=json.loads((sweep/"metadata.json").read_text())
    actual_meta=json.loads((actual/"metadata.json").read_text())
    candidate=json.loads((candidate_dir/"lighting-candidate.json").read_text())
    settings=check_profile(sweep_meta,profile)
    assert check_profile(actual_meta,profile)==settings
    assert candidate["schema"]==2 and candidate["profile"]==profile
    assert candidate["policy_sha256"]==policy_sha(policy_path) and candidate["policy_id"]==policy["policy_id"]
    assert actual_meta["candidate_sha256"]==sha(candidate_dir/"lighting-candidate.json"), "Candidate file mismatch"
    for k in ("glb_sha256","catalog_sha256","spec_sha256"):
        assert reference[k]==sweep_meta[k]==actual_meta[k]==candidate[k],f"Different evidence {k}"
    for k in ("spec","samples"):
        assert reference[k]==sweep_meta[k]==actual_meta[k],f"Different lab inputs {k}"
    for k in ("renderer","driver","gpu","gpu_api","engine"):
        assert sweep_meta[k]==actual_meta[k],f"Different rendering environment {k}"
    assert actual_meta["renderer"]=="mobile" and actual_meta["driver"]=="vulkan"
    assert sha(blender/(profile+".png"))==candidate["reference_sha256"]
    expected_names={f"{ch}_{round(factor*100):03}.png" for ch in CHANNELS for factor in FACTORS}
    assert set(candidate["frame_hashes"])==expected_names
    for name in expected_names:
        assert sha(sweep/name)==candidate["frame_hashes"][name], f"Sweep frame hash mismatch {name}"
    assert len(actual_meta["frames"])==1
    frame=actual_meta["frames"][0]
    assert frame["name"]=="candidate_100.png"
    for channel in CHANNELS[:3]:
        assert abs(frame[channel]-candidate["factors"][channel]*settings[channel+"_energy"])<1e-5
    target=measure(blender/(profile+".png"),reference)
    baseline=measure(sweep/"combined_100.png",reference)
    rendered=measure(actual/frame["name"],reference)
    fit_before,fit_after=error(target,baseline,policy["sample_roles"]["fit"]),error(target,rendered,policy["sample_roles"]["fit"])
    held_before,held_after=error(target,baseline,policy["sample_roles"]["holdout"]),error(target,rendered,policy["sample_roles"]["holdout"])
    emissive={mid:{"before":error(target,baseline,[mid]),"after":error(target,rendered,[mid])} for mid in policy["sample_roles"]["emissive"]}
    clip_before=clipped(sweep/"combined_100.png",reference,policy)
    clip_after=clipped(actual/frame["name"],reference,policy)
    growth=[b-a for mid in policy["sample_roles"]["emissive"] for a,b in zip(clip_before[mid],clip_after[mid])]
    material_errors={mid:{"before":error(target,baseline,[mid]),"after":error(target,rendered,[mid])} for mid in target}
    violations=guard_violations(fit_before,fit_after,held_before,held_after,material_errors,growth,policy)
    state="CANDIDATE" if not violations else "REWORK"
    report={"schema":2,"profile":profile,"state":state,"policy_sha256":policy_sha(policy_path),"policy_id":policy["policy_id"],"candidate_sha256":sha(candidate_dir/"lighting-candidate.json"),"violations":violations,"preexisting_emissive_clipping":{mid:values for mid,values in clip_before.items() if max(values)>.02},"emissive_errors":emissive,"emissive_clip_before":clip_before,"emissive_clip_after":clip_after,"factors":candidate["factors"],"reference_sha256":candidate["reference_sha256"],"baseline_sha256":sha(sweep/"combined_100.png"),"actual_sha256":sha(actual/frame["name"]),"catalog_sha256":candidate["catalog_sha256"],"glb_sha256":candidate["glb_sha256"],"fit_before":fit_before,"fit_after":fit_after,"holdout_before":held_before,"holdout_after":held_after,"predicted_fit_error":candidate["predicted_fit_error"],"prediction_actual_gap":abs(candidate["predicted_fit_error"]-fit_after),"material_errors":material_errors,"note":"Profile-specific laboratory experiment only; not art, runtime lighting or Android approval."}
    out.mkdir(parents=True,exist_ok=True)
    (out/"lighting-validation.json").write_text(json.dumps(report,indent=2)+"\n")
    sheet=Image.new("RGB",(1440,3*920),"#20242a")
    draw=ImageDraw.Draw(sheet)
    for i,(label,path) in enumerate((("Blender "+profile+" reference",blender/(profile+".png")),("Godot baseline",sweep/"combined_100.png"),("Godot fitted lighting (actual render)",actual/frame["name"]))):
        with Image.open(path) as im: sheet.paste(im.convert("RGB"),(0,i*920+40))
        draw.text((10,i*920+10),label,fill="white")
    sheet.save(out/"lighting-before-after.png")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("blender",type=Path);p.add_argument("sweep",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--actual",type=Path)
    p.add_argument("--candidate",type=Path)
    p.add_argument("--profile",choices=PROFILES,default="neutral")
    p.add_argument("--policy",type=Path,default=POLICY_PATH)
    a=p.parse_args()
    if a.actual:
        if not a.candidate: p.error("--actual requires --candidate")
        verify_actual(a.blender,a.sweep,a.candidate,a.actual,a.out,a.profile,a.policy)
    else:
        analyze(a.blender,a.sweep,a.out,a.profile,a.policy)
