package main

import (
 "fmt"
 "context"
 "gotham/sdk/cmd/gotham/grac"
 "encoding/json"
 "gotham/sdk/worlddefinition"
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
func heroABFrames(dir string)[]string{
 var out []string
 for i:=1;i<=3;i++{for _,sample:=range []string{"a1","b1","b2","a2"}{out=append(out,fmt.Sprintf("%s/ab_night_%d_%s.png",dir,i,sample))}}
 return out
}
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
 for _,k:=range []string{"GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT","VK_DRIVER_FILES","GOTHAM_CAPTURE_XVFB","GOTHAM_MATERIAL_SOURCE_SEED","GOTHAM_LIGHTING_PROFILE","GOTHAM_ART_WORKERS"}{ids=append(ids,k+"="+os.Getenv(k))}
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
 workers:=""
 if mode=="art"||mode=="review"{workers=os.Getenv("GOTHAM_ART_WORKERS");if workers==""{workers="1"};if workers!=""&&workers!="1"&&workers!="2"{return nil,fmt.Errorf("GOTHAM_ART_WORKERS must be empty, 1 or 2")}}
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
 calibrated:=paths("build/material-studio","brick_albedo.png","stone_albedo.png","material-swatches.png")
 materialOutputs:=combine(raw,calibrated,paths("assets/generated","material-studio.json"))
 labOutputs:=combine(paths("assets/generated/material_lab","lab.glb","manifest.json"),labFrames("build/artwork/material-lab"))
 heroOutputs:=combine(paths("assets/generated","old_01.glb","manifest.json"),paths("build/artwork","old_01.blend"),heroFrames("build/artwork"))
 reviewMeta:=paths("build/artwork","manifest.json","validation.json","material-studio.json","provenance.json","old_01.glb","source-commit.txt","materials/brick_albedo.png","materials/stone_albedo.png","materials/material-swatches.png")
 preflight:=pipelineTask{ID:"preflight",Inputs:catalog,Action:func()error{
  if err:=python("tools/materials/validate_catalog.py");err!=nil{return err}
  if err:=python("-m","unittest","discover","-s","tools/blender","-p","test_*.py");err!=nil{return err}
  return python("-m","unittest","discover","-s","tools/materials","-p","test_*.py")
 }}
 art:=[]pipelineTask{preflight,
  {ID:"materials",Deps:[]string{"preflight"},Inputs:materialInputs,Outputs:materialOutputs,ResumeSafe:true,Action:func()error{return python("tools/fetch_pbr_assets.py")}},
  {ID:"lab_blender",Deps:[]string{"materials"},Inputs:combine(materialOutputs,catalog),Outputs:labOutputs,Action:func()error{return runBlender("tools/blender/build_material_lab.py")}},
  {ID:"hero_blender",Deps:[]string{"materials","lab_blender"},Inputs:combine(materialOutputs,catalog),Outputs:heroOutputs,Action:func()error{return runBlender(a.Builder)}},
  {ID:"art_validate",Deps:[]string{"hero_blender"},Inputs:combine(generated,raw,catalog),Outputs:paths("assets/generated","validation.json"),Action:func()error{
   if err:=python("tools/blender/validate_asset.py");err!=nil{return err};if err:=python("tools/materials/validate_lab.py");err!=nil{return err};return verifyBudget(root,a)
  }},
  {ID:"art_package",Deps:[]string{"art_validate"},Inputs:combine(generated,raw,calibrated,paths("assets/generated","validation.json"),heroFrames("build/artwork"),labFrames("build/artwork/material-lab")),Outputs:reviewMeta,Action:func()error{
   for _,name:=range []string{"manifest.json","validation.json","material-studio.json","old_01.glb"}{if err:=copyOutput(root,"assets/generated/"+name,"build/artwork/"+name);err!=nil{return err}}
   if err:=copyOutput(root,"assets/pbr_downloaded/provenance.json","build/artwork/provenance.json");err!=nil{return err}
   for _,name:=range []string{"brick_albedo.png","stone_albedo.png","material-swatches.png"}{if err:=copyOutput(root,"build/material-studio/"+name,"build/artwork/materials/"+name);err!=nil{return err}}
   sha:=os.Getenv("GITHUB_SHA")
   if sha==""{cmd:=exec.Command("git","rev-parse","HEAD");cmd.Dir=root;b,err:=cmd.Output();if err!=nil{return err};sha=strings.TrimSpace(string(b))}
   p,err:=outputPath(root,"build/artwork/source-commit.txt");if err!=nil{return err};return os.WriteFile(p,[]byte(sha+"\n"),0644)
  }},
 }
 // C04b: only lab and hero are allowed to overlap, using separate
 // fresh source workspaces and a combined budget of four Blender threads.
 if workers!=""{
  labSource:="tools/blender/build_material_lab.py"
  labInputs:=combine(materialOutputs,catalog,[]string{labSource,"tools/blender/material_adapter.py","tools/materials/lab_spec.json"})
  heroInputs:=combine(materialOutputs,catalog,[]string{a.Builder,"tools/blender/material_adapter.py","tools/blender/build_old_01.py"},gracGeometryInputs())
  isolated:=func(script string,inputs,outputs []string)func()error{return func()error{
   tool,err:=exec.LookPath(blender);if err!=nil{return err};tool,err=filepath.Abs(tool);if err!=nil{return err}
   threads:="4";if workers=="2"{threads="2"}
   return runIsolatedWorkspace(root,inputs,outputs,func(stage,scratch string)error{
    // Always invoke the verified staged script, not the checkout's copy.
    // Relative --python may be resolved against the inherited PWD.
    stage,err=filepath.Abs(stage);if err!=nil{return err}
    stagedScript,err:=workspaceFile(stage,script);if err!=nil{return err}
    env:=[]string{"PWD="+stage,"BLENDER_USER_CONFIG="+filepath.Join(scratch,"config"),"BLENDER_USER_SCRIPTS="+filepath.Join(scratch,"scripts"),"BLENDER_USER_DATAFILES="+filepath.Join(scratch,"datafiles"),"TMPDIR="+scratch,"TEMP="+scratch,"TMP="+scratch}
    if script==a.Builder {
     mesh,e:=compileHeroMesh(stage,scratch);if e!=nil{return e}
     env=append(env,"GOTHAM_GRAC_PHASE=build","GOTHAM_GRAC_MESH="+mesh)
    }
    fmt.Printf("Isolated Blender: %s, threads=%s\n",stagedScript,threads)
    return executeEnv(stage,env,tool,"--background","--factory-startup","--threads",threads,"--python-exit-code","1","--python-expr","import sys; sys.dont_write_bytecode=True","--python",stagedScript)
   })
  }}
  for i:=range art{switch art[i].ID{
   case "lab_blender":art[i].Inputs=labInputs;art[i].Action=isolated(labSource,labInputs,labOutputs);if workers=="2"{art[i].ParallelGroup="blender_art"}
   case "hero_blender":art[i].Inputs=heroInputs;art[i].Deps=[]string{"materials"};art[i].Action=isolated(a.Builder,heroInputs,heroOutputs);if workers=="2"{art[i].ParallelGroup="blender_art"}
   case "art_validate":art[i].Deps=[]string{"lab_blender","hero_blender"}
  }}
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
  {ID:"lab_godot",Deps:[]string{"engine_tests"},Inputs:combine(generated,labFrames("build/artwork/material-lab")),Outputs:labFrames("build/material-lab-godot"),Action:func()error{return render("res://tools/visual/capture_material_lab.gd","GOTHAM_MATERIAL_CATALOG="+filepath.Join(root,catalog[0]))}},
  {ID:"lab_compare",Deps:[]string{"lab_godot"},Inputs:combine(generated,labFrames("build/artwork/material-lab"),labFrames("build/material-lab-godot")),Outputs:paths("build/material-lab-review","neutral-comparison.png","warm-comparison.png","night-comparison.png","material-lab-metrics.json"),Action:func()error{return python("tools/materials/validate_lab.py","--review","build/artwork/material-lab","build/material-lab-godot","build/material-lab-review")}},
  {ID:"hero_godot",Deps:[]string{"lab_compare"},Inputs:combine(generated,raw,[]string{"tools/visual/capture_hero.gd"}),Outputs:combine(heroFrames("build/godot-review"),heroABFrames("build/godot-review"),paths("build/godot-review","metadata.json")),Action:func()error{return render("res://tools/visual/capture_hero.gd")}},
  {ID:"hero_compare",Deps:[]string{"hero_godot"},Inputs:combine(heroFrames("build/artwork"),heroFrames("build/godot-review"),heroABFrames("build/godot-review"),paths("build/artwork","manifest.json"),paths("build/godot-review","metadata.json"),paths("assets/generated","manifest.json"),[]string{"tools/visual/check_frames.py","tools/visual/check_hero_lighting_ab.py"}),Outputs:paths("build/visual-review","contact-sheet.png","visual-metrics.json","hero-lighting-ab.png","hero-lighting-ab.json"),Action:func()error{
   h,err:=fileHashes(root,[]string{"build/artwork/manifest.json","assets/generated/manifest.json"});if err!=nil{return err}
   if h["build/artwork/manifest.json"]!=h["assets/generated/manifest.json"]{return fmt.Errorf("hero reference manifest mismatch")}
   if err=python("tools/visual/check_frames.py","build/artwork","build/godot-review","build/visual-review");err!=nil{return err}
   if err=verifyReview(filepath.Join(root,"build/artwork"),filepath.Join(root,"build/godot-review"),filepath.Join(root,"build/visual-review/visual-metrics.json"));err!=nil{return err}
   return python("tools/visual/check_hero_lighting_ab.py","build/godot-review","build/visual-review")
  }},
 }
 profile:=os.Getenv("GOTHAM_LIGHTING_PROFILE");if profile==""{profile="neutral"}
 if mode=="lighting"&&profile!="neutral"&&profile!="warm"&&profile!="night"{return nil,fmt.Errorf("unknown lighting profile %q",profile)}
 sweep:=paths("build/lighting-sweep","metadata.json")
 for _,ch:=range []string{"ambient","key","fill","combined"}{for _,factor:=range []int{0,20,35,50,70,100}{sweep=append(sweep,fmt.Sprintf("build/lighting-sweep/%s_%03d.png",ch,factor))}}
 lightingPolicy:="tools/materials/lighting_policy.json"
 reference:=combine(generated,raw,catalog,labFrames("build/artwork/material-lab"),paths("build/material-lab-review","material-lab-metrics.json"),[]string{lightingPolicy,"tools/materials/lighting_reference.lock.json","tools/materials/lab_spec.json"})
 fitFiles:=paths("build/lighting-fit","lighting-candidate.json","lighting-sweep.png")
 actual:=paths("build/lighting-actual","metadata.json","candidate_100.png")
 lighting:=[]pipelineTask{preflight,handoff,
  {ID:"lighting_reference",Deps:[]string{"preflight","handoff"},Inputs:reference,Action:func()error{return python("tools/materials/verify_lighting_reference.py")}},
  {ID:"lighting_import",Deps:[]string{"lighting_reference"},Inputs:generated,Action:importGodot},
  {ID:"lighting_sweep",Deps:[]string{"lighting_import"},Inputs:reference,Outputs:sweep,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE=","GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_fit",Deps:[]string{"lighting_sweep"},Inputs:combine(reference,sweep),Outputs:fitFiles,Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-fit","--profile",profile,"--policy",lightingPolicy)}},
  {ID:"lighting_actual",Deps:[]string{"lighting_fit"},Inputs:combine(reference,fitFiles),Outputs:actual,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE="+filepath.Join(root,"build/lighting-fit/lighting-candidate.json"),"GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_compare",Deps:[]string{"lighting_actual"},Inputs:combine(reference,sweep,fitFiles,actual),Outputs:paths("build/lighting-review","lighting-validation.json","lighting-before-after.png"),Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-review","--actual","build/lighting-actual","--candidate","build/lighting-fit","--profile",profile,"--policy",lightingPolicy)}},
 }
 switch mode{
 case "definition":return []pipelineTask{{ID:"world_definition",Inputs:[]string{"world-definition/catalog.json","world-definition/schema.json","docs/examples/world-definition-s01.json","city/district_layout.gd","sdk/registry.json"},Outputs:[]string{"build/world-definition/resolved.json"},Action:func()error{
  if err:=python("tools/integration/verify_world_definition.py");err!=nil{return err}
  var catalog worlddefinition.Catalog
  if err:=readJSON(filepath.Join(root,"world-definition/catalog.json"),&catalog);err!=nil{return err}
  result,err:=worlddefinition.Compile(catalog);if err!=nil{return err}
  data,err:=json.MarshalIndent(result,"","  ");if err!=nil{return err}
  p,err:=outputPath(root,"build/world-definition/resolved.json");if err!=nil{return err}
  if err=os.MkdirAll(filepath.Dir(p),0755);err!=nil{return err}
  return os.WriteFile(p,append(data,'\n'),0644)
 }}},nil
 case "fast":return []pipelineTask{preflight},nil
 case "art":return art,nil
 case "engine":return append([]pipelineTask{handoff},engine...),nil
 case "review":return append(art,engine...),nil
 case "lighting":return lighting,nil
 default:return nil,fmt.Errorf("unknown pipeline mode %q (fast/art/engine/review/lighting)",mode)
 }
}

 // The same compiler and key algorithm as the SDK diagnostic CLI. The store
 // is disposable for a fresh FULL run; shared subnodes are still compiled once.
func gracGeometryInputs()[]string{return []string{"world-definition/old_01.assets.json","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"}}
func compileHeroMesh(stage,scratch string)(string,error){
 p,e:=gracPlan(stage,"world-definition/old_01.assets.json");if e!=nil{return "",e}
 if len(p.Roots)!=1{return "",fmt.Errorf("expected one S01 root")}
 s,e:=grac.OpenCAS(filepath.Join(scratch,"grac-cas"));if e!=nil{return "",e}
 b:=grac.NewBuilder(p,s,gracCompilers(),4)
 a,e:=b.Resolve(context.Background(),p.Roots[0]);if e!=nil{return "",e}
 if _,e=grac.DecodeMesh(a.Data);e!=nil{return "",e}
 path:=filepath.Join(scratch,"old_01.mesh.json")
 if e=os.WriteFile(path,a.Data,0600);e!=nil{return "",e}
 fmt.Printf("GRAC production geometry: %+v, root=%s, content=%s\n",b.Stats(),p.Roots[0],a.Record.Digest)
 return path,nil
}
