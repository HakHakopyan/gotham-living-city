"""Validate actual Godot diagnostic layers without declaring artistic approval."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from PIL import Image, ImageStat, ImageOps, ImageDraw, ImageChops

MODES=("a_geometry","b_materials","night","day")
CONTRACT={"schema":1,"A":"clay","B":"pbr_neutral","C":"day_night","D":"NOT_IMPLEMENTED","E":"NOT_IMPLEMENTED"}
LABELS=("A — geometry","B — materials","C — night","C — day")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def practical_comparison(godot,meta,output):
    """Same-process candidate/baseline/candidate; do not score artistic success."""
    ab=meta["practical_ab"]
    assert ab["schema"]==1 and ab["view"]==1 and ab["mode"]=="night"
    assert ab["candidate_file"]=="night.png" and ab["candidate_sha256"]==meta["frame_hashes"]["night.png"]
    samples=ab["samples"]
    assert set(samples)=={"practical_before","practical_recheck","restoration_drift"}
    def bounded(value):
        return type(value) in (float,int) and math.isfinite(value) and 0<=value<=.5
    assert bounded(samples["restoration_drift"]), "Practical restoration drift"
    def angle_matches(actual,expected):
        return len(actual)==3 and all(math.isclose(a,b,abs_tol=1e-4,rel_tol=0) for a,b in zip(actual,expected))
    assert angle_matches(meta["lighting"]["night"]["entry_practical"]["rotation"],[-110.0,0.0,0.0]), "Unexpected practical candidate angle"
    images={}
    for name,rotation in (("practical_before",[-65.0,0.0,0.0]),("practical_recheck",[-110.0,0.0,0.0])):
        sample=samples[name]; path=godot/(name+".png")
        assert angle_matches(sample["rotation"],rotation) and bounded(sample["stability"]), "Practical comparison state"
        assert sha(path)==sample["sha256"], "Practical frame hash mismatch"
        with Image.open(path) as im:
            im.load()
            assert im.format=="PNG" and im.size==(720,960)
            images[name]=im.convert("RGB")
            assert ImageStat.Stat(images[name].convert("L")).stddev[0]>3, "Flat practical frame"
    with Image.open(godot/"night.png") as im:
        candidate=im.convert("RGB")
    def mae(a,b):
        return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    restored=mae(candidate,images["practical_recheck"])
    assert restored<=1.0, "Practical full-resolution restoration drift"
    baseline=images["practical_before"]
    sheet=Image.new("RGB",(1440,994),"#20242a")
    draw=ImageDraw.Draw(sheet)
    draw.text((10,10),"Before: -65 deg",fill="white")
    draw.text((730,10),"Candidate: -110 deg",fill="white")
    sheet.paste(baseline,(0,34));sheet.paste(candidate,(720,34))
    path=output/"practical-ab.png"
    sheet.save(path)
    return {"schema":1,"view":1,"candidate_sha256":ab["candidate_sha256"],"samples":samples,
            "restored_full_rgb_mae":restored,"before_after_rgb_mae":mae(baseline,candidate),
            "sheet_sha256":sha(path),"status":"DIAGNOSTIC_ONLY"}

def surface_comparison(godot,meta,output):
    """Same-process optical diagnostic, not rain simulation or art approval."""
    ab=meta["surface_ab"]
    assert ab["schema"]==1 and ab["view"]==1 and ab["mode"]=="night"
    assert ab["wet_sha256"]==meta["frame_hashes"]["night.png"], "Wet baseline hash"
    state=meta["surface_response"]
    assert state["schema"]==1 and state["groups"]==["Stone","Metal"] and math.isclose(state["wetness"],0.65)
    samples=ab["samples"]
    assert set(samples)=={"surface_dry","surface_recheck","restoration_drift"}
    def bounded(v):
        return type(v) in (float,int) and math.isfinite(v) and 0<=v<=0.5
    assert bounded(samples["restoration_drift"]), "Surface restoration drift"
    images={}
    for name,wetness in (("surface_dry",0.0),("surface_recheck",0.65)):
        entry=samples[name]; path=godot/(name+".png")
        assert math.isclose(entry["wetness"],wetness,abs_tol=1e-6) and bounded(entry["stability"]), "Surface sample state"
        assert sha(path)==entry["sha256"], "Surface frame hash mismatch"
        with Image.open(path) as im:
            im.load()
            assert im.format=="PNG" and im.size==(720,960), "Invalid surface frame"
            images[name]=im.convert("RGB")
            assert ImageStat.Stat(images[name].convert("L")).stddev[0]>3, "Flat surface sample"
    with Image.open(godot/"night.png") as im:
        wet=im.convert("RGB")
    def mae(a,b):
        return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    restored=mae(wet,images["surface_recheck"])
    assert restored<=1.0, "Surface full-resolution restoration drift"
    sheet=Image.new("RGB",(1440,994),"#20242a")
    draw=ImageDraw.Draw(sheet)
    draw.text((10,10),"Dry: 0.0 wetness",fill="white")
    draw.text((730,10),"Rain test: 0.65 wetness",fill="white")
    sheet.paste(images["surface_dry"],(0,34));sheet.paste(wet,(720,34))
    target=output/"surface-ab.png";sheet.save(target)
    return {"schema":1,"samples":samples,"dry_wet_rgb_mae":mae(images["surface_dry"],wet),
            "restored_full_rgb_mae":restored,"sheet_sha256":sha(target),"status":"DIAGNOSTIC_ONLY"}

def glazing_comparison(godot,meta,output):
    """Fixed close-up: baseline, shared radiance mask, restored baseline."""
    ab=meta["glazing_ab"]
    assert ab["schema"]==1 and ab["view"]==2 and ab["mode"]=="night"
    assert ab["baseline_sha256"]==meta["frame_hashes"]["night_2.png"]
    assert ab["mask_size"]==[64,64] and ab["groups"]==["WarmWindows","CoolWindows"]
    assert ab["uv"]=="existing_metric_tiled"
    mask=godot/"glazing_mask.png"
    assert sha(mask)==ab["mask_sha256"], "Glazing mask hash mismatch"
    with Image.open(mask) as im:
        im.load()
        assert im.format=="PNG" and im.size==(64,64)
        rgb=im.convert("RGB")
        extrema=rgb.getextrema()
        assert extrema[0]==extrema[1]==extrema[2] and 60<=extrema[0][0]<160<extrema[0][1]<=255, "Glazing mask range"
        assert all(r==g==b for r,g,b in rgb.getdata()), "Non-neutral radiance mask"
        # Edge samples are adjacent on a periodic texture; reject discontinuities.
        assert max(abs(rgb.getpixel((0,i))[0]-rgb.getpixel((63,i))[0]) for i in range(64))<=12
        assert max(abs(rgb.getpixel((i,0))[0]-rgb.getpixel((i,63))[0]) for i in range(64))<=12
    samples=ab["samples"]
    assert set(samples)=={"glazing_candidate","glazing_recheck","restoration_drift"}
    def bounded(v): return type(v) in (float,int) and math.isfinite(v) and 0<=v<=.5
    assert bounded(samples["restoration_drift"])
    images={}
    for name,enabled in (("glazing_candidate",True),("glazing_recheck",False)):
        entry=samples[name]; path=godot/(name+".png")
        assert entry["mask_enabled"] is enabled and bounded(entry["stability"]), "Glazing sample state"
        assert sha(path)==entry["sha256"], "Glazing frame hash mismatch"
        with Image.open(path) as im:
            im.load()
            assert im.format=="PNG" and im.size==(720,960)
            images[name]=im.convert("RGB")
            assert ImageStat.Stat(images[name].convert("L")).stddev[0]>3
    with Image.open(godot/"night_2.png") as im:
        baseline=im.convert("RGB")
    def mae(a,b): return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    restored=mae(baseline,images["glazing_recheck"])
    assert restored<=1.0, "Glazing full-resolution restoration drift"
    difference=mae(baseline,images["glazing_candidate"])
    assert difference>0, "Glazing mask produced identical frame"
    sheet=Image.new("RGB",(1440,994),"#20242a")
    draw=ImageDraw.Draw(sheet)
    draw.text((10,10),"Baseline: uniform radiance",fill="white")
    draw.text((730,10),"Candidate: shared radiance texture",fill="white")
    sheet.paste(baseline,(0,34));sheet.paste(images["glazing_candidate"],(720,34))
    target=output/"glazing-ab.png";sheet.save(target)
    return {"schema":1,"view":2,"mask_sha256":ab["mask_sha256"],"samples":samples,
            "baseline_candidate_rgb_mae":difference,"restored_full_rgb_mae":restored,
            "sheet_sha256":sha(target),"status":"DIAGNOSTIC_ONLY"}

def depth_comparison(godot,meta,manifest,output):
    """Fixed view 2 A/B. Independent of old mask and A/B/C gates."""
    ab=meta["depth_ab"]
    assert ab["schema"]==4 and ab["view"]==2 and ab["method"]=="metric_canonical_aperture_shared_radiance"
    assert ab["source_glb_sha256"]==manifest["glb_sha256"], "Canonical glazing source hash"
    assert ab["dark_transmission"]==0.25, "Shared radiance transmission"
    assert ab["groups"]==manifest["reference_render"]["backing_pane_counts"]
    assert set(ab["groups"])=={"WarmWindows","CoolWindows","UnlitWindows"}
    # Godot JSON stores integral numeric values as numbers.
    assert all(type(v) in (int,float) and math.isfinite(v) and v>0 and int(v)==v for v in ab["groups"].values())
    panes=sum(ab["groups"].values())
    apertures,multi=ab["aperture_count"],ab["multi_aperture_count"]
    assert all(type(v) in (float,int) and math.isfinite(v) and int(v)==v for v in (apertures,multi)), "Aperture count type"
    assert 0<apertures<=panes and 0<=multi<=apertures and multi<=panes-apertures, "Aperture count bounds"
    assert (multi==0)==(apertures==panes), "Aperture grouping inconsistent"
    canonical,canonical_multi=ab["canonical_aperture_count"],ab["canonical_multi_aperture_count"]
    assert all(type(v) in (float,int) and math.isfinite(v) and int(v)==v for v in (canonical,canonical_multi)), "Canonical aperture count type"
    assert 0<canonical<=panes and 0<=canonical_multi<=canonical and canonical_multi<=panes-canonical, "Canonical aperture count bounds"
    assert (canonical_multi==0)==(canonical==panes), "Canonical aperture grouping inconsistent"
    assert set(ab["cases"])=={"day","night"}
    def bounded(v): return type(v) in (float,int) and math.isfinite(v) and 0<=v<=.5
    def mae(a,b): return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    sheet=Image.new("RGB",(3600,1988),"#20242a")
    draw=ImageDraw.Draw(sheet)
    cases={}
    for row,mode in enumerate(("day","night")):
        case=ab["cases"][mode]
        assert case["baseline_sha256"]==meta["frame_hashes"][mode+"_2.png"]
        states=("candidate","canonical","shared","shop","shared_recheck","recheck")
        names=tuple("depth_"+mode+"_"+state for state in states)
        samples=case["samples"]
        assert set(samples)==set(names)|{"restoration_drift","shop_restoration_drift"}
        assert bounded(samples["restoration_drift"]) and bounded(samples["shop_restoration_drift"])
        images={}
        for name,state in zip(names,states):
            entry=samples[name]; path=godot/(name+".png")
            assert entry["active"] is (state!="recheck") and bounded(entry["stability"])
            assert entry["canonical"] is (state in ("canonical","shared","shop","shared_recheck")) and entry["shared_lighting"] is (state in ("shared","shop","shared_recheck")), "Depth comparison state"
            assert entry["shop_furnishing"] is (state=="shop"), "Shop comparison state"
            assert sha(path)==entry["sha256"], "Depth frame hash mismatch"
            with Image.open(path) as im:
                im.load()
                assert im.format=="PNG" and im.size==(720,960)
                images[name]=im.convert("RGB")
                assert ImageStat.Stat(images[name].convert("L")).stddev[0]>3
        with Image.open(godot/(mode+"_2.png")) as im:
            baseline=im.convert("RGB")
        drift=mae(baseline,images[names[-1]])
        difference=mae(baseline,images[names[0]])
        geometry_delta=mae(images[names[0]],images[names[1]])
        shared_delta=mae(images[names[1]],images[names[2]]) if mode=="night" else None
        if mode=="night":
            assert shared_delta>0, "Shared radiance candidate identical frame"
        shop_delta=mae(images[names[2]],images[names[3]])
        shop_drift=mae(images[names[2]],images[names[4]])
        assert shop_delta>0, "Shop furnishing candidate identical frame"
        assert shop_drift<=1.0, "Shop full-resolution restoration drift"
        assert drift<=1.0, "Depth full-resolution restoration drift"
        assert difference>0, "Depth candidate identical frame"
        y=row*994
        draw.text((10,y+10),mode+" / baseline",fill="white")
        sheet.paste(baseline,(0,y+34))
        for col,state in enumerate(states[:4],1):
            draw.text((col*720+10,y+10),mode+" / "+state,fill="white")
            sheet.paste(images["depth_"+mode+"_"+state],(col*720,y+34))
        cases[mode]={"baseline_sha256":case["baseline_sha256"],"samples":samples,"rgb_mae":difference,"canonical_vs_compressed_rgb_mae":geometry_delta,"shared_vs_canonical_rgb_mae":shared_delta,"shop_vs_shared_rgb_mae":shop_delta,"shop_restored_full_rgb_mae":shop_drift,"restored_full_rgb_mae":drift}
    target=output/"depth-ab.png";sheet.save(target)
    return {"schema":4,"groups":ab["groups"],"aperture_count":apertures,"multi_aperture_count":multi,"canonical_aperture_count":canonical,"canonical_multi_aperture_count":canonical_multi,"source_glb_sha256":ab["source_glb_sha256"],"dark_transmission":ab["dark_transmission"],"cases":cases,"sheet_sha256":sha(target),"status":"DIAGNOSTIC_ONLY"}


def light_probe_comparison(godot, meta, output):
    """Diagnostic only: a zero direct-light response is meaningful, not success."""
    probe = meta['light_probe']
    assert probe['schema'] == 1 and probe['mode'] == 'a_geometry' and probe['view'] == 2
    baseline = 'a_geometry_2.png'
    assert probe['baseline_sha256'] == meta['frame_hashes'][baseline] == sha(godot / baseline)
    lighting = meta['lighting']['a_geometry']
    key, rim = lighting['key_energy'], lighting['rim_energy']
    expected = {'light_probe_key_off': (0.0, rim, True),
                'light_probe_shadow_off': (key, rim, False),
                'light_probe_rim_off': (key, 0.0, True),
                'light_probe_restore': (key, rim, True)}
    samples = probe['samples']
    assert set(samples) == set(expected), 'Unexpected light probe states'
    def bounded(x):
        return type(x) in (float, int) and math.isfinite(x) and 0 <= x <= 0.5
    def load(name, digest):
        path = godot / name
        assert sha(path) == digest, 'Light probe hash mismatch'
        with Image.open(path) as im:
            assert im.format == 'PNG' and im.size == (720, 960), 'Light probe dimensions'
            return im.convert('RGB')
    base = load(baseline, probe['baseline_sha256'])
    frames = {}
    metrics = {}
    for name, state in expected.items():
        sample = samples[name]
        assert (sample['key_energy'], sample['rim_energy'], sample['key_shadow']) == state, 'Light probe state mismatch'
        assert type(sample['key_shadow']) is bool and bounded(sample['stability']), 'Light probe unstable sample'
        frame = load(name + '.png', sample['sha256'])
        frames[name] = frame
        metrics[name] = {'sha256': sample['sha256'], 'rgb_mae': sum(ImageStat.Stat(ImageChops.difference(base, frame)).mean) / 3}
    assert bounded(probe['restoration_drift']), 'Light probe restoration drift'
    assert metrics['light_probe_restore']['rgb_mae'] <= 1, 'Light probe restoration failed'
    sheet = Image.new('RGB', (5*300, 424), '#20242a')
    draw = ImageDraw.Draw(sheet)
    for i, (name, frame) in enumerate([(baseline, base), *frames.items()]):
        draw.text((i*300+5, 5), name.replace('light_probe_', ''), fill='white')
        thumb = ImageOps.contain(frame, (294, 392))
        sheet.paste(thumb, (i*300+(300-thumb.width)//2, 24))
    path = output / 'light-probe.png'
    sheet.save(path)
    return {'schema': 1, 'baseline_sha256': probe['baseline_sha256'], 'frames': metrics,
            'sheet_sha256': sha(path), 'note': 'Zero response is diagnostic; no art or device acceptance.'}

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
    report["practical_ab"]=practical_comparison(godot,meta,output)
    report["surface_ab"]=surface_comparison(godot,meta,output)
    report["glazing_ab"]=glazing_comparison(godot,meta,output)
    report["depth_ab"]=depth_comparison(godot,meta,manifest,output)
    report["light_probe"]=light_probe_comparison(godot,meta,output)
    (output/"layer-metrics.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("blender",type=Path);p.add_argument("godot",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    validate(a.blender,a.godot,a.output)
    print("Validated 12 Godot A/B/C frames; D/E explicitly NOT_IMPLEMENTED.")
