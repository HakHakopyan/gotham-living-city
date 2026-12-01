package main

import (
 "errors"
 "os"
 "path/filepath"
 "testing"
)

func TestPipelineGraph(t *testing.T){
 noop:=func()error{return nil}
 tasks:=[]pipelineTask{{ID:"b",Deps:[]string{"a"},Inputs:[]string{"build/a"},Action:noop},{ID:"a",Outputs:[]string{"build/a"},Action:noop}}
 ordered,err:=sortTasks(tasks);if err!=nil||ordered[0].ID!="a"{t.Fatalf("bad ordering %v",err)}
 tasks[0].Deps=nil;if _,err=sortTasks(tasks);err==nil{t.Fatal("undeclared input dependency accepted")}
 tasks[0].Deps=[]string{"a"};tasks[1].Deps=[]string{"b"};if _,err=sortTasks(tasks);err==nil{t.Fatal("cycle accepted")}
 tasks[1].Deps=nil;tasks[0].Outputs=[]string{"build/a"};if _,err=sortTasks(tasks);err==nil{t.Fatal("duplicate producer accepted")}
}
func TestPipelineResume(t *testing.T){
 root:=t.TempDir();put(t,root,"source","v1")
 calls:=0;fail:=true
 a:=pipelineTask{ID:"a",Inputs:[]string{"source"},Outputs:[]string{"build/a"},ResumeSafe:true,Action:func()error{calls++;put(t,root,"build/a","artifact");return nil}}
 b:=pipelineTask{ID:"b",Deps:[]string{"a"},Inputs:[]string{"build/a"},Outputs:[]string{"build/b"},Action:func()error{if fail{return errors.New("injected failure")};put(t,root,"build/b","report");return nil}}
 c:=pipelineTask{ID:"c",Deps:[]string{"b"},Inputs:[]string{"build/b"},Action:func()error{return nil}}
 tasks:=[]pipelineTask{a,b,c}
 if err:=runPipeline(root,"fixture","test","source1",tasks,false);err==nil{t.Fatal("failure lost")}
 var j pipelineJournal;path:=filepath.Join(root,"build/pipeline/fixture-test.json")
 if err:=readJSON(path,&j);err!=nil{t.Fatal(err)}
 if j.State!="BLOCKED"||j.Tasks["a"].Status!="PASS"||j.Tasks["b"].Status!="FAIL"||j.Tasks["c"].Status!=""{t.Fatalf("invalid blocked state %+v",j)}
 fail=false
 if err:=runPipeline(root,"fixture","test","source1",tasks,true);err!=nil{t.Fatal(err)}
 if calls!=1{t.Fatal("valid checkpoint not reused")}
 if err:=readJSON(path,&j);err!=nil{t.Fatal(err)}
 if j.State!="TECHNICAL_PASS"||j.Review!="AWAITING_VISUAL_AND_REPEAT_VALIDATION"{t.Fatal("incorrect gate")}
 put(t,root,"build/a","tampered")
 if err:=runPipeline(root,"fixture","test","source1",tasks,true);err!=nil{t.Fatal(err)}
 if calls!=2{t.Fatal("tampered checkpoint reused")}
 if err:=runPipeline(root,"fixture","test","changed",tasks,true);err==nil{t.Fatal("changed source accepted")}
}
func TestPipelineStaleOutputAndLock(t *testing.T){
 root:=t.TempDir();put(t,root,"build/out","stale")
 tasks:=[]pipelineTask{{ID:"silent",Outputs:[]string{"build/out"},Action:func()error{return nil}}}
 if err:=runPipeline(root,"fixture","test","source",tasks,false);err==nil{t.Fatal("stale output accepted")}
 lock:=filepath.Join(root,"build/pipeline/active.lock")
 if err:=os.Mkdir(lock,0700);err!=nil{t.Fatal(err)}
 if err:=runPipeline(root,"fixture","test","source",tasks,false);err==nil{t.Fatal("concurrent workspace accepted")}
}
func TestPipelineOutputSafety(t *testing.T){
 root:=t.TempDir();outside:=t.TempDir();put(t,outside,"keep","safe")
 if err:=os.Symlink(outside,filepath.Join(root,"build"));err!=nil{t.Fatal(err)}
 if err:=clearOutputs(root,[]string{"build/keep"});err==nil{t.Fatal("symlink accepted")}
 if _,err:=os.Stat(filepath.Join(outside,"keep"));err!=nil{t.Fatal("outside file deleted")}
}
func TestRealPipelineModes(t *testing.T){
 a:=Asset{ID:"old_01",Builder:"tools/blender/grac_bridge.py"}
 for _,mode:=range []string{"fast","art","engine","review","lighting"}{
  tasks,err:=pipelineTasks(t.TempDir(),mode,a);if err!=nil{t.Fatal(err)}
  if _,err:=sortTasks(tasks);err!=nil{t.Fatalf("%s: %v",mode,err)}
 }
}

func TestGodotImportWorkspace(t *testing.T){
 root:=t.TempDir()
 put(t,root,"build/artwork/fixture.blend","offline evidence")
 put(t,root,"assets/generated/fixture.glb","runtime asset")
 for i:=0;i<2;i++{if err:=prepareGodotImport(root);err!=nil{t.Fatal(err)}}
 if st,err:=os.Stat(filepath.Join(root,"build/.gdignore"));err!=nil||!st.Mode().IsRegular(){t.Fatalf("missing import exclusion: %v",err)}
 for _,p:=range []string{"build/artwork/fixture.blend","assets/generated/fixture.glb"}{if _,err:=os.Stat(filepath.Join(root,p));err!=nil{t.Fatal(err)}}
 if _,err:=os.Stat(filepath.Join(root,"assets/generated/.gdignore"));!os.IsNotExist(err){t.Fatal("runtime assets excluded")}
 other:=t.TempDir()
 if err:=os.Symlink(other,filepath.Join(other,"marker"));err!=nil{t.Fatal(err)}
 if err:=os.Remove(filepath.Join(root,"build/.gdignore"));err!=nil{t.Fatal(err)}
 if err:=os.Symlink(filepath.Join(other,"marker"),filepath.Join(root,"build/.gdignore"));err!=nil{t.Fatal(err)}
 if err:=prepareGodotImport(root);err==nil{t.Fatal("symlink marker accepted")}
}

func TestBlenderIsolationPlans(t *testing.T){
 a:=Asset{ID:"old_01",Builder:"tools/blender/grac_bridge.py"}
 for _,workers:=range []string{"","1","2"}{t.Run("workers_"+workers,func(t *testing.T){
  t.Setenv("GOTHAM_ART_WORKERS",workers)
  for _,mode:=range []string{"art","review","engine","fast","lighting"}{
   tasks,err:=pipelineTasks(t.TempDir(),mode,a);if err!=nil{t.Fatal(mode,err)}
   ordered,err:=sortTasks(tasks);if err!=nil{t.Fatal(mode,err)}
   byID:=map[string]pipelineTask{};for _,p:=range ordered{byID[p.ID]=p}
   if mode!="art"&&mode!="review"{for _,p:=range ordered{if p.ParallelGroup!=""{t.Fatal("unexpected parallel group",mode)}};continue}
   lab,hero:=byID["lab_blender"],byID["hero_blender"]
   if workers=="2"{if err:=validateArtPair(lab,hero,map[string]bool{"materials":true});err!=nil{t.Fatal(err)}}else if lab.ParallelGroup!=""||hero.ParallelGroup!=""{t.Fatal("parallel group enabled outside workers=2")}
   if workers!=""{
    for _,pair:=range []struct{task pipelineTask;input string}{{lab,"tools/materials/lab_spec.json"},{hero,"world-definition/old_01.assets.json"}}{
     found:=false;for _,p:=range pair.task.Inputs{if p==pair.input{found=true}};if !found{t.Fatal("missing source input",pair.input)}
    }
    deps:=byID["art_validate"].Deps;if len(deps)!=2||deps[0]!="lab_blender"||deps[1]!="hero_blender"{t.Fatal("validation must wait for both")}
   }
  }
 })}
 t.Setenv("GOTHAM_ART_WORKERS","3");if _,err:=pipelineTasks(t.TempDir(),"art",a);err==nil{t.Fatal("invalid worker count accepted")}
}

// Exercise the actual Blender adapter's subprocess boundary, not just its
// plan or workspace callback. The fake tool rejects a relative/checkout
// script even when the working directory is correct (run #80 regression).
func TestBlenderIsolatedAdapterExec(t *testing.T){
 a:=Asset{ID:"old_01",Builder:"tools/blender/grac_bridge.py"}
 for _,workers:=range []string{"1","2"}{t.Run("workers_"+workers,func(t *testing.T){
  root:=t.TempDir()
  tool:=filepath.Join(t.TempDir(),"fake-blender")
  program:="#!/bin/sh\nset -eu\n"+
   "test \"$4\" = \"$GOTHAM_TEST_THREADS\"\n"+
   "for last do :; done\n"+
   "case \"$last\" in /*) ;; *) echo 'relative script' >&2; exit 31;; esac\n"+
   "test -f \"$last\"\n"+
   "stage=$(dirname \"$(dirname \"$(dirname \"$last\")\")\")\n"+
   "test ! \"$stage\" -ef \"$GOTHAM_TEST_REPO\"\n"+
   "test . -ef \"$stage\"\n"+
   "test \"$PWD\" -ef \"$stage\"\n"+
   "exec /bin/sh \"$last\"\n"
  if err:=os.WriteFile(tool,[]byte(program),0700);err!=nil{t.Fatal(err)}
  t.Setenv("PWD",root)
  t.Setenv("GOTHAM_TEST_REPO",root)
  t.Setenv("GOTHAM_BLENDER",tool)
  t.Setenv("GOTHAM_ART_WORKERS",workers)
  threads:="4";if workers=="2"{threads="2"}
  t.Setenv("GOTHAM_TEST_THREADS",threads)
  tasks,err:=pipelineTasks(root,"art",a);if err!=nil{t.Fatal(err)}
  for _,task:=range tasks{
   builder:=""
   switch task.ID{
   case "lab_blender":builder="tools/blender/build_material_lab.py"
   case "hero_blender":builder=a.Builder
   default:continue
   }
   for _,p:=range task.Inputs{put(t,root,p,"locked fixture input")}
   script:="set -eu\n"
   for _,p:=range task.Outputs{
    script+="mkdir -p \"$(dirname '"+p+"')\"\nprintf '%s' 'fixture output' > '"+p+"'\n"
   }
   put(t,root,builder,script)
   if task.ID=="hero_blender"{put(t,root,"world-definition/old_01.assets.json",`{"schema":2,"units":"cm","nodes":[{"id":"fixture","version":"1.0.0","kind":"element","compiler":"box/v1","output":"mesh","parameters":{"width_cm":100,"depth_cm":100,"height_cm":100}}],"roots":["fixture@1.0.0"]}`)}
   if err:=task.Action();err!=nil{t.Fatal(task.ID,err)}
   for _,p:=range task.Outputs{
    got,e:=os.ReadFile(filepath.Join(root,p))
    if e!=nil||string(got)!="fixture output"{t.Fatal(task.ID,p,e)}
   }
  }
 })}
}

func TestHeroLightingDiagnosticContract(t *testing.T){
 a:=Asset{ID:"old_01",Builder:"tools/blender/grac_bridge.py"}
 contains:=func(files []string,want string)bool{for _,p:=range files{if p==want{return true}};return false}
 for _,mode:=range []string{"engine","review","art","fast","lighting"}{
  tasks,err:=pipelineTasks(t.TempDir(),mode,a);if err!=nil{t.Fatal(mode,err)}
  byID:=map[string]pipelineTask{};for _,p:=range tasks{byID[p.ID]=p}
  if mode!="engine"&&mode!="review"{if _,ok:=byID["hero_godot"];ok{t.Fatal("diagnostic in unrelated profile",mode)};continue}
  render,quality:=byID["hero_godot"],byID["hero_compare"]
  if len(heroABFrames("build/godot-review"))!=12{t.Fatal("expected 12 ABBA frames")}
  for _,p:=range heroABFrames("build/godot-review"){if !contains(render.Outputs,p)||!contains(quality.Inputs,p){t.Fatal("missing diagnostic handoff",p)}}
  if !contains(quality.Outputs,"build/visual-review/hero-lighting-ab.json")||!contains(quality.Outputs,"build/visual-review/hero-lighting-ab.png"){t.Fatal("missing diagnostic outputs")}
  if !contains(quality.Deps,"hero_godot")||render.ResumeSafe||quality.ResumeSafe{t.Fatal("diagnostic must be freshly validated")}
 }
}
