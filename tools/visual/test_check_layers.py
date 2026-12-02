"""Fixture tests: no Blender/Godot or artistic claims."""
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw
from check_layers import validate, sha, MODES, CONTRACT

class LayerTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.b,self.g,self.o=(root/n for n in ("blender","godot","out"))
        self.b.mkdir();self.g.mkdir()
        (self.b/"old_01.glb").write_bytes(b"fixture")
        glb=sha(self.b/"old_01.glb")
        views=[{"position":[i,1,2],"target":[0,0,0]} for i in range(3)]
        source="a"*40
        manifest={"glb_sha256":glb,"revision":"fixture","views":views,"vertical_fov_degrees":49}
        manifest["reference_render"]={"backing_pane_counts":{"WarmWindows":2,"CoolWindows":1,"UnlitWindows":3}}
        (self.b/"manifest.json").write_text(json.dumps(manifest))
        (self.b/"source-commit.txt").write_text(source+"\n")
        self.meta={"layer_contract":CONTRACT.copy(),"renderer":"mobile","driver":"vulkan","tonemap":"filmic","resolution":[720,960],"views":views,"vertical_fov_degrees":49,"asset_sha256":glb,"actual_glb_sha256":glb,"manifest_sha256":sha(self.b/"manifest.json"),"asset_revision":"fixture","source_sha":source,"lighting":{m:{"key_energy":1,"emission_daylight":0.0 if m=="night" else 1.0} for m in MODES},"frame_hashes":{},"within_run_stability":{},"stability_limit_rgb_255":0.5}
        im=Image.new("RGB",(720,960),"#303030")
        ImageDraw.Draw(im).rectangle((100,100,500,700),fill="#bbbbbb")
        for mode in MODES:
            for i in range(1,4):
                name=mode+("" if i==1 else f"_{i}")+".png"
                im.save(self.g/name)
                self.meta["frame_hashes"][name]=sha(self.g/name)
                self.meta["within_run_stability"][name[:-4]]=0.0
        self.meta["lighting"]["night"]["entry_practical"]={"rotation":[-110.0,0.0,0.0]}
        samples={}
        for name,angle in (("practical_before",-65.0),("practical_recheck",-110.0)):
            im.save(self.g/(name+".png"))
            samples[name]={"sha256":sha(self.g/(name+".png")),"rotation":[angle,0.0,0.0],"stability":0.0}
        samples["restoration_drift"]=0.0
        self.meta["practical_ab"]={"schema":1,"view":1,"mode":"night","candidate_file":"night.png","candidate_sha256":self.meta["frame_hashes"]["night.png"],"samples":samples}
        surface_samples={}
        for name,wetness in (("surface_dry",0.0),("surface_recheck",0.65)):
            im.save(self.g/(name+".png"))
            surface_samples[name]={"sha256":sha(self.g/(name+".png")),"wetness":wetness,"stability":0.0}
        surface_samples["restoration_drift"]=0.0
        self.meta["surface_response"]={"schema":1,"groups":["Stone","Metal"],"wetness":0.65}
        self.meta["surface_ab"]={"schema":1,"view":1,"mode":"night","wet_sha256":self.meta["frame_hashes"]["night.png"],"samples":surface_samples}
        import math
        mask=Image.new("RGB",(64,64))
        for y in range(64):
            for x in range(64):
                u=math.tau*x/64;v=math.tau*y/64
                c=round(255*(.64+.20*math.cos(v)+.10*math.cos(u+v)+.06*math.cos(2*u-v)))
                mask.putpixel((x,y),(c,c,c))
        mask.save(self.g/"glazing_mask.png")
        candidate=im.copy()
        ImageDraw.Draw(candidate).rectangle((220,230,260,300),fill="#8c8c8c")
        candidate.save(self.g/"glazing_candidate.png")
        im.save(self.g/"glazing_recheck.png")
        self.meta["glazing_ab"]={"schema":1,"view":2,"mode":"night","baseline_sha256":self.meta["frame_hashes"]["night_2.png"],"mask_sha256":sha(self.g/"glazing_mask.png"),"mask_size":[64,64],"groups":["WarmWindows","CoolWindows"],"uv":"existing_metric_tiled","samples":{"glazing_candidate":{"sha256":sha(self.g/"glazing_candidate.png"),"mask_enabled":True,"stability":0.0},"glazing_recheck":{"sha256":sha(self.g/"glazing_recheck.png"),"mask_enabled":False,"stability":0.0},"restoration_drift":0.0}}
        cases={}
        for mode in ("day","night"):
            states=("candidate","canonical","shared","shop","shared_recheck","recheck")
            depth_samples={}
            for state in states:
                name="depth_"+mode+"_"+state
                frame=im.copy() if state=="recheck" else candidate.copy()
                if state=="canonical":
                    ImageDraw.Draw(frame).rectangle((220,230,260,300),fill="#969696")
                if state in ("shared","shared_recheck"):
                    ImageDraw.Draw(frame).rectangle((220,230,260,300),fill="#a0a0a0")
                if state=="shop":
                    ImageDraw.Draw(frame).rectangle((220,230,260,300),fill="#b08060")
                frame.save(self.g/(name+".png"))
                depth_samples[name]={"active":state!="recheck","canonical":state in ("canonical","shared","shop","shared_recheck"),"shared_lighting":state in ("shared","shop","shared_recheck"),"shop_furnishing":state=="shop","stability":0.0,"sha256":sha(self.g/(name+".png"))}
            depth_samples["restoration_drift"]=0.0
            depth_samples["shop_restoration_drift"]=0.0
            cases[mode]={"baseline_sha256":self.meta["frame_hashes"][mode+"_2.png"],"samples":depth_samples}
        self.meta["depth_ab"]={"schema":4,"view":2,"method":"metric_canonical_aperture_shared_radiance","groups":manifest["reference_render"]["backing_pane_counts"],"aperture_count":sum(manifest["reference_render"]["backing_pane_counts"].values()),"multi_aperture_count":0,"canonical_aperture_count":5,"canonical_multi_aperture_count":1,"source_glb_sha256":glb,"dark_transmission":0.25,"cases":cases}
        for mode in ("a_geometry","b_materials"):
            self.meta["lighting"][mode]["rim_energy"]=0.45
        samples={}
        for name,key,rim,shadow in (("key_off",0.0,0.45,True),("shadow_off",1,0.45,False),("rim_off",1,0.0,True),("restore",1,0.45,True)):
            name="light_probe_"+name
            im.save(self.g/(name+".png"))
            samples[name]={"sha256":sha(self.g/(name+".png")),"key_energy":key,"rim_energy":rim,"key_shadow":shadow,"stability":0.0}
        self.meta["light_probe"]={"schema":1,"view":2,"mode":"a_geometry","baseline_sha256":self.meta["frame_hashes"]["a_geometry_2.png"],"samples":samples,"restoration_drift":0.0}
        self.save()
    def test_light_probe_hash(self):
        self.meta["light_probe"]["samples"]["light_probe_key_off"]["sha256"]="0"*64
        self.save()
        with self.assertRaisesRegex(AssertionError,"Light probe hash mismatch"): validate(self.b,self.g,self.o)
    def test_light_probe_wrong_state(self):
        self.meta["light_probe"]["samples"]["light_probe_shadow_off"]["key_shadow"]=True
        self.save()
        with self.assertRaisesRegex(AssertionError,"Light probe state mismatch"): validate(self.b,self.g,self.o)
    def test_light_probe_unstable(self):
        self.meta["light_probe"]["samples"]["light_probe_key_off"]["stability"]=0.7
        self.save()
        with self.assertRaisesRegex(AssertionError,"Light probe unstable"): validate(self.b,self.g,self.o)
    def test_light_probe_restore(self):
        path=self.g/"light_probe_restore.png"
        Image.new("RGB",(720,960),"white").save(path)
        self.meta["light_probe"]["samples"]["light_probe_restore"]["sha256"]=sha(path)
        self.save()
        with self.assertRaisesRegex(AssertionError,"Light probe restoration failed"): validate(self.b,self.g,self.o)
    def test_aperture_counts_invalid(self):
        self.meta["depth_ab"]["aperture_count"]=sum(self.meta["depth_ab"]["groups"].values())+1
        self.save()
        with self.assertRaisesRegex(AssertionError,"Aperture count bounds"): validate(self.b,self.g,self.o)
    def test_aperture_grouping_inconsistent(self):
        self.meta["depth_ab"]["aperture_count"]-=1
        self.save()
        with self.assertRaisesRegex(AssertionError,"Aperture grouping inconsistent"): validate(self.b,self.g,self.o)
    def test_canonical_source_hash(self):
        self.meta["depth_ab"]["source_glb_sha256"]="0"*64
        self.save()
        with self.assertRaisesRegex(AssertionError,"Canonical glazing source hash"): validate(self.b,self.g,self.o)
    def test_canonical_counts(self):
        self.meta["depth_ab"]["canonical_multi_aperture_count"]=2
        self.save()
        with self.assertRaisesRegex(AssertionError,"Canonical aperture count bounds"): validate(self.b,self.g,self.o)
    def test_shared_state(self):
        self.meta["depth_ab"]["cases"]["night"]["samples"]["depth_night_shared"]["shared_lighting"]=False
        self.save()
        with self.assertRaisesRegex(AssertionError,"Depth comparison state"): validate(self.b,self.g,self.o)
    def test_shared_identical(self):
        name="depth_night_shared"
        (self.g/(name+".png")).write_bytes((self.g/"depth_night_canonical.png").read_bytes())
        self.meta["depth_ab"]["cases"]["night"]["samples"][name]["sha256"]=sha(self.g/(name+".png"))
        self.save()
        with self.assertRaisesRegex(AssertionError,"Shared radiance candidate identical"): validate(self.b,self.g,self.o)
    def test_shop_state(self):
        self.meta["depth_ab"]["cases"]["night"]["samples"]["depth_night_shop"]["shop_furnishing"]=False
        self.save()
        with self.assertRaisesRegex(AssertionError,"Shop comparison state"): validate(self.b,self.g,self.o)
    def test_shop_identical(self):
        name="depth_day_shop"
        (self.g/(name+".png")).write_bytes((self.g/"depth_day_shared.png").read_bytes())
        self.meta["depth_ab"]["cases"]["day"]["samples"][name]["sha256"]=sha(self.g/(name+".png"))
        self.save()
        with self.assertRaisesRegex(AssertionError,"Shop furnishing candidate identical"): validate(self.b,self.g,self.o)
    def test_shop_restore(self):
        name="depth_night_shared_recheck"
        path=self.g/(name+".png")
        with Image.open(path) as im: frame=im.convert("RGB")
        ImageDraw.Draw(frame).rectangle((0,0,350,400),fill="#ffffff")
        frame.save(path)
        self.meta["depth_ab"]["cases"]["night"]["samples"][name]["sha256"]=sha(path)
        self.save()
        with self.assertRaisesRegex(AssertionError,"Shop full-resolution restoration drift"): validate(self.b,self.g,self.o)
    def test_depth_hash(self):
        with (self.g/"depth_day_candidate.png").open("ab") as f: f.write(b"x")
        with self.assertRaisesRegex(AssertionError,"Depth frame hash"): validate(self.b,self.g,self.o)
    def test_depth_restore(self):
        name="depth_night_recheck"
        im=Image.new("RGB",(720,960),"#dddddd")
        ImageDraw.Draw(im).rectangle((100,100,500,700),fill="#333333")
        im.save(self.g/(name+".png"))
        self.meta["depth_ab"]["cases"]["night"]["samples"][name]["sha256"]=sha(self.g/(name+".png"))
        self.save()
        with self.assertRaisesRegex(AssertionError,"Depth full-resolution restoration drift"): validate(self.b,self.g,self.o)
    def test_depth_identical(self):
        name="depth_day_candidate"
        (self.g/(name+".png")).write_bytes((self.g/"day_2.png").read_bytes())
        self.meta["depth_ab"]["cases"]["day"]["samples"][name]["sha256"]=sha(self.g/(name+".png"))
        self.save()
        with self.assertRaisesRegex(AssertionError,"Depth candidate identical"): validate(self.b,self.g,self.o)
    def save(self):
        (self.g/"metadata.json").write_text(json.dumps(self.meta))
    def test_complete(self):
        report=validate(self.b,self.g,self.o)
        self.assertEqual(len(report["frames"]),12)
        self.assertEqual(report["layers"]["D"],"NOT_IMPLEMENTED")
        self.assertEqual(report["contact_sheet_sha256"],sha(self.o/"layer-contact-sheet.png"))
    def test_glazing_mask_hash(self):
        with (self.g/"glazing_mask.png").open("ab") as f: f.write(b"x")
        with self.assertRaisesRegex(AssertionError,"Glazing mask hash"): validate(self.b,self.g,self.o)
    def test_glazing_identical_candidate(self):
        name="glazing_candidate.png"
        (self.g/name).write_bytes((self.g/"night_2.png").read_bytes())
        self.meta["glazing_ab"]["samples"]["glazing_candidate"]["sha256"]=sha(self.g/name)
        self.save()
        with self.assertRaisesRegex(AssertionError,"identical frame"): validate(self.b,self.g,self.o)
    def test_glazing_restore_rejected(self):
        name="glazing_recheck.png"
        changed=Image.new("RGB",(720,960),"#dddddd")
        ImageDraw.Draw(changed).rectangle((100,100,500,700),fill="#333333")
        changed.save(self.g/name)
        self.meta["glazing_ab"]["samples"]["glazing_recheck"]["sha256"]=sha(self.g/name)
        self.save()
        with self.assertRaisesRegex(AssertionError,"Glazing full-resolution restoration drift"): validate(self.b,self.g,self.o)
    def test_surface_hash(self):
        with (self.g/"surface_dry.png").open("ab") as f: f.write(b"x")
        with self.assertRaisesRegex(AssertionError,"Surface frame hash"): validate(self.b,self.g,self.o)
    def test_surface_restore_rejected(self):
        name="surface_recheck.png"
        changed=Image.new("RGB",(720,960),"#dddddd")
        ImageDraw.Draw(changed).rectangle((100,100,500,700),fill="#333333")
        changed.save(self.g/name)
        self.meta["surface_ab"]["samples"]["surface_recheck"]["sha256"]=sha(self.g/name)
        self.save()
        with self.assertRaisesRegex(AssertionError,"Surface full-resolution restoration drift"): validate(self.b,self.g,self.o)
    def test_practical_mismatch(self):
        self.meta["practical_ab"]["samples"]["practical_before"]["rotation"]=[-110.0,0.0,0.0]
        self.save()
        with self.assertRaisesRegex(AssertionError,"Practical comparison state"): validate(self.b,self.g,self.o)
    def test_practical_restore_rejected(self):
        name="practical_recheck.png"
        changed=Image.new("RGB",(720,960),"#dddddd")
        ImageDraw.Draw(changed).rectangle((100,100,500,700),fill="#333333")
        changed.save(self.g/name)
        self.meta["practical_ab"]["samples"]["practical_recheck"]["sha256"]=sha(self.g/name)
        self.save()
        with self.assertRaisesRegex(AssertionError,"full-resolution restoration drift"): validate(self.b,self.g,self.o)
    def test_practical_hash(self):
        with (self.g/"practical_before.png").open("ab") as f: f.write(b"x")
        with self.assertRaisesRegex(AssertionError,"Practical frame hash"): validate(self.b,self.g,self.o)
    def test_changed_lighting(self):
        self.meta["lighting"]["b_materials"]["key_energy"]=2
        self.save()
        with self.assertRaisesRegex(AssertionError,"A/B lighting"): validate(self.b,self.g,self.o)
    def test_tampered_frame(self):
        with (self.g/"a_geometry.png").open("ab") as f: f.write(b"x")
        with self.assertRaisesRegex(AssertionError,"Frame hash"): validate(self.b,self.g,self.o)
    def test_missing_frame(self):
        (self.g/"b_materials_2.png").unlink()
        with self.assertRaises(FileNotFoundError): validate(self.b,self.g,self.o)
    def test_fake_future_layer(self):
        self.meta["layer_contract"]["D"]="DONE"
        self.save()
        with self.assertRaisesRegex(AssertionError,"layer contract"): validate(self.b,self.g,self.o)
    def test_flat_clay_closeup_rejected_even_with_matching_hash(self):
        name="a_geometry_2.png"
        Image.new("RGB",(720,960),"#999999").save(self.g/name)
        self.meta["frame_hashes"][name]=sha(self.g/name)
        self.save()
        with self.assertRaisesRegex(AssertionError,"Flat frame: a_geometry_2.png"):
            validate(self.b,self.g,self.o)
        self.assertFalse((self.o/"layer-metrics.json").exists())
    def test_wrong_asset(self):
        self.meta["actual_glb_sha256"]="0"*64
        self.save()
        with self.assertRaises(AssertionError): validate(self.b,self.g,self.o)

if __name__=="__main__":
    unittest.main()
