package main

import (
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "runtime"
)

func paths(prefix string,names ...string)[]string{
 out:=make([]string,0,len(names));for _,name:=range names{out=append(out,prefix+"/"+name)};return out
}
func combine(lists ...[]string)[]string{
 var out []string;seen:=map[string]bool{}
 for _,list:=range lists{for _,p:=range list{if !seen[p]{out=append(out,p);seen[p]=true}}};return out
}
func labFrames(dir string)[]string{return paths(dir,"neutral.png","warm.png","night.png","metadata.json")}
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
func lightingTasks(root string)([]pipelineTask,error){
 py:=executable("GOTHAM_PYTHON","python3")
 godot:=executable("GOTHAM_GODOT","godot")
 python:=func(args ...string)error{return executeEnv(root,[]string{"PYTHONOPTIMIZE=0"},append([]string{py},args...)...)}
 render:=func(script string,env ...string)error{
  args:=[]string{godot,"--rendering-method","mobile","--rendering-driver","vulkan","--audio-driver","Dummy","--render-thread","safe","--path",".","--script",script}
  if os.Getenv("GOTHAM_CAPTURE_XVFB")=="1"{args=append([]string{"xvfb-run","-a",godot,"--display-driver","x11"},args[1:]...)}
  return executeEnv(root,env,args...)
 }
 importGodot:=func()error{if err:=prepareGodotImport(root);err!=nil{return err};return execute(root,godot,"--headless","--render-thread","safe","--path",".","--editor","--import")}
 catalog:=[]string{"assets/materials/catalog.json"}
 generated:=paths("assets/generated","material-studio.json","material_lab/lab.glb","material_lab/manifest.json")
 profile:=os.Getenv("GOTHAM_LIGHTING_PROFILE");if profile==""{profile="neutral"}
 if profile!="neutral"&&profile!="warm"&&profile!="night"{return nil,fmt.Errorf("unknown lighting profile %q",profile)}
 sweep:=paths("build/lighting-sweep","metadata.json")
 for _,ch:=range []string{"ambient","key","fill","combined"}{for _,factor:=range []int{0,20,35,50,70,100}{sweep=append(sweep,fmt.Sprintf("build/lighting-sweep/%s_%03d.png",ch,factor))}}
 lightingPolicy:="tools/materials/lighting_policy.json"
 reference:=combine(generated,catalog,labFrames("build/artwork/material-lab"),paths("build/material-lab-review","material-lab-metrics.json"),[]string{lightingPolicy,"tools/materials/lighting_reference.lock.json","tools/materials/lab_spec.json"})
 fitFiles:=paths("build/lighting-fit","lighting-candidate.json","lighting-sweep.png")
 actual:=paths("build/lighting-actual","metadata.json","candidate_100.png")
 lighting:=[]pipelineTask{
  {ID:"lighting_reference",Inputs:reference,Action:func()error{return python("tools/materials/verify_lighting_reference.py")}},
  {ID:"lighting_import",Deps:[]string{"lighting_reference"},Inputs:generated,Action:importGodot},
  {ID:"lighting_sweep",Deps:[]string{"lighting_import"},Inputs:reference,Outputs:sweep,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE=","GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_fit",Deps:[]string{"lighting_sweep"},Inputs:combine(reference,sweep),Outputs:fitFiles,Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-fit","--profile",profile,"--policy",lightingPolicy)}},
  {ID:"lighting_actual",Deps:[]string{"lighting_fit"},Inputs:combine(reference,fitFiles),Outputs:actual,Action:func()error{return render("res://tools/visual/capture_lighting_sweep.gd","GOTHAM_LIGHTING_CANDIDATE="+filepath.Join(root,"build/lighting-fit/lighting-candidate.json"),"GOTHAM_LIGHTING_PROFILE="+profile)}},
  {ID:"lighting_compare",Deps:[]string{"lighting_actual"},Inputs:combine(reference,sweep,fitFiles,actual),Outputs:paths("build/lighting-review","lighting-validation.json","lighting-before-after.png"),Action:func()error{return python("tools/materials/fit_lighting.py","build/artwork/material-lab","build/lighting-sweep","build/lighting-review","--actual","build/lighting-actual","--candidate","build/lighting-fit","--profile",profile,"--policy",lightingPolicy)}},
 }
 return sortTasks(lighting)
}
