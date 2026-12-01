package main

import (
 "os"
 "os/exec"
 "path/filepath"
 "reflect"
 "strings"
 "testing"
)

func impactFixture() []pipelineTask {
 never:=func()error{panic("diagnostic must not execute a task")}
 return []pipelineTask{
  {ID:"materials",Inputs:[]string{"testdata/materials.json"},Outputs:[]string{"build/maps"},Action:never},
  {ID:"hero_blender",Deps:[]string{"materials"},Inputs:[]string{"build/maps","testdata/geometry.json"},Outputs:[]string{"build/hero"},Action:never},
  {ID:"hero_godot",Deps:[]string{"hero_blender"},Inputs:[]string{"build/hero"},Outputs:[]string{"build/frames"},Action:never},
  {ID:"hero_compare",Deps:[]string{"hero_godot"},Inputs:[]string{"build/frames"},Action:never},
  {ID:"lighting_reference",Action:never},
 }
}
func impactIDs(rows []impactTask)[]string{ids:=[]string{};for _,r:=range rows{ids=append(ids,r.ID)};return ids}
func TestImpactSourceAndDownstream(t *testing.T){
 r,err:=makeImpactReport(impactFixture(),[]string{"testdata/geometry.json"});if err!=nil{t.Fatal(err)}
 if !reflect.DeepEqual(impactIDs(r.Affected),[]string{"hero_blender","hero_godot","hero_compare"}){t.Fatalf("affected: %+v",r)}
 if !reflect.DeepEqual(r.Prerequisites,[]string{"materials"})||r.ExecutionAuthorized||!r.FullCleanRequired||len(r.FullTasks)!=5{t.Fatalf("unsafe plan: %+v",r)}
}
func TestImpactDeclaredInputsAndOutputs(t *testing.T){
 for _,p:=range []string{"testdata/materials.json","build/maps"}{
  r,err:=makeImpactReport(impactFixture(),[]string{p,p});if err!=nil{t.Fatal(err)}
  if len(r.Affected)!=4||len(r.ChangedPaths)!=1{t.Fatalf("missing dependent: %+v",r)}
 }
}
func TestImpactGlobalAndUnknown(t *testing.T){
 r,err:=makeImpactReport(impactFixture(),[]string{"components.lock.json","toolchain.lock.json","new_source.py"});if err!=nil{t.Fatal(err)}
 if len(r.GlobalPaths)!=2||len(r.UnmappedPaths)!=1||len(r.FullTasks)!=5||r.ExecutionAuthorized||!r.FullCleanRequired{t.Fatalf("unsafe fallback: %+v",r)}
}
func TestImpactNoChangesStillRequiresFreshBuild(t *testing.T){
 r,err:=makeImpactReport(impactFixture(),nil);if err!=nil{t.Fatal(err)}
 if len(r.Affected)!=0||len(r.Reasons)==0||r.ExecutionAuthorized||!r.FullCleanRequired{t.Fatal(r)}
}
func TestImpactInvalidPaths(t *testing.T){
 for _,p:=range []string{"../outside","a/../b","/etc/passwd","a\\b","a\x00b",""}{if _,err:=makeImpactReport(impactFixture(),[]string{p});err==nil{t.Fatalf("accepted %q",p)}}
}
func TestImpactInvalidDAG(t *testing.T){
 tasks:=impactFixture();tasks[0].Deps=[]string{"hero_compare"}
 if _,err:=makeImpactReport(tasks,nil);err==nil{t.Fatal("cycle accepted")}
}
func gitFixture(t *testing.T,root string,args ...string)string{
 t.Helper();cmd:=exec.Command("git",args...);cmd.Dir=root;raw,err:=cmd.CombinedOutput();if err!=nil{t.Fatalf("git %v: %s (%v)",args,raw,err)};return strings.TrimSpace(string(raw))
}
func TestImpactGitSnapshots(t *testing.T){
 root:=t.TempDir();gitFixture(t,root,"init","-q");gitFixture(t,root,"config","user.email","fixture@example.invalid");gitFixture(t,root,"config","user.name","Fixture")
 p:=filepath.Join(root,"file with spaces");if err:=os.WriteFile(p,[]byte("old"),0600);err!=nil{t.Fatal(err)}
 gitFixture(t,root,"add",".");gitFixture(t,root,"commit","-qm","base");base:=gitFixture(t,root,"rev-parse","HEAD")
 if err:=os.Remove(p);err!=nil{t.Fatal(err)};if err:=os.WriteFile(filepath.Join(root,"new file"),[]byte("new"),0600);err!=nil{t.Fatal(err)}
 gitFixture(t,root,"add","-A");gitFixture(t,root,"commit","-qm","change");want:=gitFixture(t,root,"rev-parse","HEAD")
 head,paths,reasons,err:=changedForImpact(root,base);if err!=nil||head!=want||len(reasons)!=0||!reflect.DeepEqual(paths,[]string{"file with spaces","new file"}){t.Fatalf("%q %v %v %v",head,paths,reasons,err)}
 if err:=os.WriteFile(filepath.Join(root,"dirty"),[]byte("dirty"),0600);err!=nil{t.Fatal(err)}
 r,err:=affectedFromGit(root,base,"fixture_job","review",impactFixture());if err!=nil||r.ExecutionAuthorized||!r.FullCleanRequired||!strings.Contains(strings.Join(r.Reasons," "),"dirty"){t.Fatalf("%+v %v",r,err)}
 r,err=affectedFromGit(root,strings.Repeat("0",40),"fixture_job","review",impactFixture());if err!=nil||!strings.Contains(strings.Join(r.Reasons," "),"unavailable")||r.ExecutionAuthorized{t.Fatalf("%+v %v",r,err)}
 if _,_,_,err:=changedForImpact(root,"--help");err==nil{t.Fatal("invalid base accepted")}
}
