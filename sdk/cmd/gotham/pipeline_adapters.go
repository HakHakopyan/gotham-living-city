package main

import (
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "runtime"
 "strings"
)

func paths(prefix string,names ...string)[]string{
 out:=make([]string,0,len(names));for _,name:=range names{out=append(out,prefix+"/"+name)};return out
}
func combine(lists ...[]string)[]string{
 var out []string;seen:=map[string]bool{}
 for _,list:=range lists{for _,p:=range list{if !seen[p]{out=append(out,p);seen[p]=true}}};return out
}
func heroFrames(dir string)[]string{return paths(dir,"day.png","day_2.png","day_3.png","night.png","night_2.png","night_3.png")}
func streetShots(dir string)[]string{return paths(dir,"street_day.png","street_night.png")}
func runoffFrames(dir string)[]string{return paths(dir,"runoff-mask.png","runoff_day_before.png","runoff_day_recheck.png","runoff_night_before.png","runoff_night_recheck.png")}
func layerFrames(dir string)[]string{return combine(heroFrames(dir),paths(dir,"a_geometry.png","a_geometry_2.png","a_geometry_3.png","b_materials.png","b_materials_2.png","b_materials_3.png"))}
func practicalFrames(dir string)[]string{return paths(dir,"practical_before.png","practical_recheck.png")}
func lightProbeFrames(dir string)[]string{return paths(dir,"light_probe_key_off.png","light_probe_shadow_off.png","light_probe_rim_off.png","light_probe_restore.png")}
func glazingFrames(dir string)[]string{return paths(dir,"glazing_mask.png","glazing_candidate.png","glazing_recheck.png","depth_day_candidate.png","depth_day_canonical.png","depth_day_shared.png","depth_day_shop.png","depth_day_shared_recheck.png","depth_day_recheck.png","depth_night_candidate.png","depth_night_canonical.png","depth_night_shared.png","depth_night_shop.png","depth_night_shared_recheck.png","depth_night_recheck.png")}
func labFrames(dir string)[]string{return paths(dir,"neutral.png","warm.png","night.png","metadata.json")}
func sourceMaps()[]string{
 out:=paths("assets/pbr_downloaded","provenance.json")
 for _,label:=range []string{"brick","stone","road"}{for _,role:=range []string{"albedo","normal_gl","roughness"}{out=append(out,"assets/pbr_downloaded/"+label+"_"+role+".jpg")}}
 return out
}
func copyOutput(root,from,to string)error{
 p,err:=inside(root,from);if err!=nil{return err}
 dest,err:=outputPath(root,to);if err!=nil{return err}
 data,err:=os.ReadFile(p);if err!=nil{return err};if err=os.MkdirAll(filepath.Dir(dest),0755);err!=nil{return err}
 return os.WriteFile(dest,data,0644)
}
func toolIdentities(mode string)([]string,error){
 tools:=[]string{executable("GOTHAM_PYTHON","python3")}
 if mode=="art"||mode=="review"{tools=append(tools,executable("GOTHAM_BLENDER","blender"))}
 if mode=="engine"||mode=="review"||mode=="lighting"{tools=append(tools,executable("GOTHAM_GODOT","godot"))}
 ids:=[]string{runtime.GOOS,runtime.GOARCH}
 for _,tool:=range tools{
  p,err:=exec.LookPath(tool);if err!=nil{return nil,err}
  p,err=filepath.EvalSymlinks(p);if err!=nil{return nil,err}
  sum,err:=digest(p);if err!=nil{return nil,err}
  ids=append(ids,p+":"+sum)
 }
 py:=exec.Command(tools[0],"-c","import sys,PIL; print(sys.version); print(PIL.__version__)")
 b,err:=py.Output();if err!=nil{return nil,fmt.Errorf("Python/Pillow identity: %w",err)};ids=append(ids,string(b))
 for _,k:=range []string{"GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT","VK_DRIVER_FILES","GOTHAM_CAPTURE_XVFB","GOTHAM_MATERIAL_SOURCE_SEED","GOTHAM_LIGHTING_PROFILE"}{ids=append(ids,k+"="+os.Getenv(k))}
 return ids,nil
}
// The build directory contains offline evidence, not importable runtime assets.
// Godot scans res:// independently of .gitignore. Do not feed review .blend
// files, duplicate GLBs or PNGs to its editor importer.
func prepareGodotImport(root string)error{
 p,err:=outputPath(root,"build/.gdignore");if err!=nil{return err}
 if err=os.MkdirAll(filepath.Dir(p),0755);err!=nil{return err}
 st,err:=os.Lstat(p)
 if err==nil{if !st.Mode().IsRegular(){return fmt.Errorf("invalid Godot import exclusion marker: %s",p)};return nil}
 if !os.IsNotExist(err){return err}
 f,err:=os.OpenFile(p,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0644);if err!=nil{return err}
 return f.Close()
}
func pipelineTasks(root,mode string,a Asset)([]pipelineTask,error){
 py:=executable("GOTHAM_PYTHON","python3")
 blender:=executable("GOTHAM_BLENDER","blender")
 godot:=executable("GOTHAM_GODOT","godot")
 python:=func(args ...string)error{return executeEnv(root,[]string{"PYTHONOPTIMIZE=0"},append([]string{py},args...)...)}
 render:=func(script string,env ...string)error{
  args:=[]string{godot,"--rendering-method","mobile","--rendering-driver","vulkan","--audio-driver","Dummy","--render-thread","safe","--path",".","--script",script}
  if os.Getenv("GOTHAM_CAPTURE_XVFB")=="1"{args=append([]string{"xvfb-run","-a",godot,"--display-driver","x11"},args[1:]...)}
  return executeEnv(root,env,args...)
 }
 importGodot:=func()error{if err:=prepareGodotImport(root);err!=nil{return err};return execute(root,godot,"--headless","--render-thread","safe","--path",".","--editor","--import")}
 runBlender:=func(script string)error{return execute(root,blender,"--background","--factory-startup","--threads","4","--python-exit-code","1","--python",script)}
 catalog:=[]string{"assets/materials/catalog.json","tools/materials/recipe.json"}
 generated:=paths("assets/generated","old_01.glb","manifest.json","material-studio.json","material_lab/lab.glb","material_lab/manifest.json")
 raw:=sourceMaps()
 materialInputs:=append([]string{},catalog...)
 if os.Getenv("GOTHAM_MATERIAL_SOURCE_SEED")=="1"{for _,p:=range raw{materialInputs=append(materialInputs,strings.Replace(p,"assets/","build/material-source-seed/",1))}}
 calibrated:=paths("build/material-studio","brick_albedo.png","stone_albedo.png","material-swatches.png","brick_architectural_albedo.png","brick_architectural_normal_gl.png","brick_architectural_roughness.png","stone_architectural_albedo.png","stone_architectural_normal_gl.png","stone_architectural_roughness.png")
 materialOutputs:=combine(raw,calibrated,paths("assets/generated","material-studio.json"))
 labOutputs:=combine(paths("assets/generated/material_lab","lab.glb","manifest.json"),labFrames("build/artwork/material-lab"))
 heroOutputs:=combine(paths("assets/generated","old_01.glb","manifest.json"),paths("build/artwork","old_01.blend"),heroFrames("build/artwork"),streetShots("build/artwork"),runoffFrames("build/artwork"))
 reviewMeta:=paths("build/artwork","manifest.json","validation.json","material-studio.json","provenance.json","old_01.glb","source-commit.txt","materials/brick_albedo.png","materials/stone_albedo.png","materials/material-swatches.png","materials/brick_architectural_albedo.png","materials/brick_architectural_normal_gl.png","materials/brick_architectural_roughness.png","materials/stone_architectural_albedo.png","materials/stone_architectural_normal_gl.png","materials/stone_architectural_roughness.png")
 preflight:=pipelineTask{ID:"preflight",Inputs:catalog,Action:func()error{
  if err:=python("tools/materials/validate_catalog.py");err!=nil{return err}
  if err:=python("-m","unittest","discover","-s","tools/blender","-p","test_*.py");err!=nil{return err}
  if err:=python("-m","unittest","discover","-s","tools/materials","-p","test_*.py");err!=nil{return err}
  return python("-m","unittest","discover","-s","tools/visual","-p","test_*.py")
 }}
 art:=[]pipelineTask{preflight,
  {ID:"materials",Deps:[]string{"preflight"},Inputs:materialInputs,Outputs:materialOutputs,ResumeSafe:true,Action:func()error{return python("tools/fetch_pbr_assets.py")}},
  {ID:"lab_blender",Deps:[]string{"materials"},Inputs:combine(materialOutputs,catalog),Outputs:labOutputs,Action:func()error{return runBlender("tools/blender/build_material_lab.py")}},
  {ID:"hero_blender",Deps:[]string{"materials","lab_blender"},Inputs:combine(materialOutputs,catalog),Outputs:heroOutputs,Action:func()error{return runBlender(a.Builder)}},
  {ID:"art_validate",Deps:[]string{"hero_blender"},Inputs:combine(generated,raw,catalog),Outputs:paths("assets/generated","validation.json"),Action:func()error{
   if err:=python("tools/blender/validate_asset.py");err!=nil{return err};if err:=python("tools/materials/validate_lab.py");err!=nil{return err};return verifyBudget(root,a)
  }},
  {ID:"art_package",Deps:[]string{"art_validate"},Inputs:combine(generated,raw,calibrated,paths("assets/generated","validation.json"),heroFrames("build/artwork"),streetShots("build/artwork"),runoffFrames("build/artwork"),labFrames("build/artwork/material-lab")),Outputs:reviewMeta,Action:func()error{
   for _,name:=range []string{"manifest.json","validation.json","material-studio.json","old_01.glb"}{if err:=copyOutput(root,"assets/generated/"+name,"build/artwork/"+name);err!=nil{return err}}
   if err:=copyOutput(root,"assets/pbr_downloaded/provenance.json","build/artwork/provenance.json");err!=nil{return err}
   for _,name:=range []string{"brick_albedo.png","stone_albedo.png","material-swatches.png","brick_architectural_albedo.png","brick_architectural_normal_gl.png","brick_architectural_roughness.png","stone_architectural_albedo.png","stone_architectural_normal_gl.png","stone_architectural_roughness.png"}{if err:=copyOutput(root,"build/material-studio/"+name,"build/artwork/materials/"+name);err!=nil{return err}}
   sha:=os.Getenv("GITHUB_SHA")
   if sha==""{cmd:=exec.Command("git","rev-parse","HEAD");cmd.Dir=root;b,err:=cmd.Output();if err!=nil{return err};sha=strings.TrimSpace(string(b))}
   p,err:=outputPath(root,"build/artwork/source-commit.txt");if err!=nil{return err};return os.WriteFile(p,[]byte(sha+"\n"),0644)
  }},
 }
 handoff:=pipelineTask{ID:"handoff",Inputs:combine(generated,raw,catalog),Outputs:paths("assets/generated","validation.json"),Action:func()error{
  if err:=python("tools/blender/validate_asset.py");err!=nil{return err};if err:=python("tools/materials/validate_lab.py");err!=nil{return err};return verifyBudget(root,a)
 }}
 engineDep:="handoff";if mode=="review"{engineDep="art_package"}
 engine:=[]pipelineTask{
  {ID:"engine_import",Deps:[]string{engineDep},Inputs:combine(generated,raw),Action:importGodot},
  {ID:"engine_tests",Deps:[]string{"engine_import"},Inputs:generated,Action:func()error{
   if err:=executeEnv(root,[]string{"GOTHAM_REQUIRE_PBR=1","GOTHAM_REQUIRE_BLENDER=1"},godot,"--headless","--path",".","--script","res://tests/preview_checks.gd");err!=nil{return err}
   return execute(root,godot,"--headless","--path",".","--quit-after","120")
  }},
  {ID:"lab_godot",Deps:[]string{"engine_tests"},Inputs:combine(generated,labFrames("build/artwork/material-lab")),Outputs:labFrames("build/material-lab-godot"),Action:func()error{return render("res://tools/visual/capture_material_lab.gd")}},
  {ID:"lab_compare",Deps:[]string{"lab_godot"},Inputs:combine(generated,labFrames("build/artwork/material-lab"),labFrames("build/material-lab-godot")),Outputs:paths("build/material-lab-review","neutral-comparison.png","warm-comparison.png","night-comparison.png","material-lab-metrics.json"),Action:func()error{return python("tools/materials/validate_lab.py","--review","build/artwork/material-lab","build/material-lab-godot","build/material-lab-review")}},
  {ID:"hero_godot",Deps:[]string{"lab_compare"},Inputs:combine(generated,raw,paths("build/artwork","source-commit.txt")),Outputs:combine(layerFrames("build/godot-review"),practicalFrames("build/godot-review"),glazingFrames("build/godot-review"),lightProbeFrames("build/godot-review"),paths("build/godot-review","metadata.json")),Action:func()error{return render("res://tools/visual/capture_hero.gd")}},
  {ID:"hero_compare",Deps:[]string{"hero_godot"},Inputs:combine(heroFrames("build/artwork"),streetShots("build/artwork"),runoffFrames("build/artwork"),layerFrames("build/godot-review"),practicalFrames("build/godot-review"),glazingFrames("build/godot-review"),lightProbeFrames("build/godot-review"),paths("build/artwork","manifest.json","old_01.glb","source-commit.txt"),paths("build/godot-review","metadata.json"),paths("assets/generated","manifest.json"),[]string{"tools/visual/check_layers.py"}),Outputs:paths("build/visual-review","contact-sheet.png","visual-metrics.json","layer-contact-sheet.png","layer-metrics.json","practical-ab.png","glazing-ab.png","depth-ab.png","street-shot-metrics.json","runoff-ab.png","runoff-metrics.json","light-probe.png"),Action:func()error{
   h,err:=fileHashes(root,[]string{"build/artwork/manifest.json","assets/generated/manifest.json"});if err!=nil{return err}
   if h["build/artwork/manifest.json"]!=h["assets/generated/manifest.json"]{return fmt.Errorf("hero reference manifest mismatch")}
   if err=python("tools/visual/check_frames.py","build/artwork","build/godot-review","build/visual-review");err!=nil{return err}
   if err:=verifyReview(filepath.Join(root,"build/artwork"),filepath.Join(root,"build/godot-review"),filepath.Join(root,"build/visual-review/visual-metrics.json"));err!=nil{return err}
   return python("tools/visual/check_layers.py","build/artwork","build/godot-review","build/visual-review")
  }},
 }
 profile:=os.Getenv("GOTHAM_LIGHTING_PROFILE");if profile==""{profile="neutral"}
 if mode=="lighting"&&profile!="neutral"&&profile!="warm"&&profile!="night"{return nil,fmt.Errorf("unknown lighting profile %q",profile)}
 sweep:=paths("build/lighting-sweep","metadata.json")
 for _,ch:=range []string{"ambient","key","fill","combined"}{for _,factor:=range []int{0,20,35,50,70,100}{sweep=append(sweep,fmt.Sprintf("build/lighting-sweep/%s_%03d.png",ch,factor))}}
 reference:=combine(generated,raw,catalog,labFrames("build/artwork/material-lab"),paths("build/material-lab-review","material-lab-metrics.json"),[]string{"tools/materials/lighting_policy.json","tools/materials/lighting_reference.lock.json","tools/materials/lab_spec.json"})
 fitFiles:=paths("build/lighting-fit","lighting-candidate.json","lighting-sweep.png")
 actual:=paths("build/lighting-actual","metadata.json","candidate_100.png")
 lighting:=[]pipelineTask{preflight,handoff,
  {ID:"lighting_reference",Deps:[]string{"preflight","handoff"},Inputs:reference,Action:func()error{return python("tools/materials/verify_lighting_reference.py")}},
  {ID:"lighting_import",Deps:[]string{"lighting_reference"},Inputs:generated,Action:importGodot},
  {ID:"lighting_sweep",Deps:[]string{"lighting_import"},Inputs:reference,Outputs:sweep,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE=","GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_fit",Deps:[]string{"lighting_sweep"},Inputs:combine(reference,sweep),Outputs:fitFiles,Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-fit","--profile",profile)}},
  {ID:"lighting_actual",Deps:[]string{"lighting_fit"},Inputs:combine(reference,fitFiles),Outputs:actual,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE="+filepath.Join(root,"build/lighting-fit/lighting-candidate.json"),"GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_compare",Deps:[]string{"lighting_actual"},Inputs:combine(reference,sweep,fitFiles,actual),Outputs:paths("build/lighting-review","lighting-validation.json","lighting-before-after.png"),Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-review","--actual","build/lighting-actual","--candidate","build/lighting-fit","--profile",profile)}},
 }
 switch mode{
 case "fast":return []pipelineTask{preflight},nil
 case "art":return art,nil
 case "engine":return append([]pipelineTask{handoff},engine...),nil
 case "review":return append(art,engine...),nil
 case "lighting":return lighting,nil
 default:return nil,fmt.Errorf("unknown pipeline mode %q (fast/art/engine/review/lighting)",mode)
 }
}
