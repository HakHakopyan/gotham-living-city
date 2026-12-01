package main

import (
 "errors"
 "os"
 "path/filepath"
 "strings"
 "testing"
 "time"
)

func workspaceFixture(t *testing.T)(string,[]string,[]string){
 t.Helper();root:=t.TempDir();put(t,root,"source/input","locked input");put(t,root,"source/hidden","not declared");return root,[]string{"source/input"},[]string{"build/result"}
}
func TestIsolatedWorkspacePublish(t *testing.T){
 root,in,out:=workspaceFixture(t)
 err:=runIsolatedWorkspace(root,in,out,func(stage,scratch string)error{
  if _,err:=os.Stat(filepath.Join(stage,"source/hidden"));!os.IsNotExist(err){return errors.New("hidden source present")}
  put(t,stage,"build/result","fresh result");put(t,scratch,"ephemeral","scratch");return nil
 })
 if err!=nil{t.Fatal(err)};data,err:=os.ReadFile(filepath.Join(root,out[0]));if err!=nil||string(data)!="fresh result"{t.Fatal("wrong published output",err)}
}
func TestIsolatedWorkspaceRejectsBadResults(t *testing.T){
 for _,mode:=range []string{"missing","undeclared","mutated","symlink","failure","parent_mutation"}{t.Run(mode,func(t *testing.T){
  root,in,out:=workspaceFixture(t)
  err:=runIsolatedWorkspace(root,in,out,func(stage,scratch string)error{
   if mode!="missing"{put(t,stage,"build/result","result")}
   switch mode{
   case "undeclared":put(t,stage,"build/extra","unexpected")
   case "mutated":put(t,stage,"source/input","changed")
   case "symlink":if e:=os.Symlink(filepath.Join(root,"source/hidden"),filepath.Join(stage,"extra"));e!=nil{return e}
   case "failure":return errors.New("renderer failed")
   case "parent_mutation":put(t,root,"source/input","changed parent")
   };return nil
  })
  if err==nil{t.Fatal("bad result accepted")};if _,err=os.Stat(filepath.Join(root,out[0]));!os.IsNotExist(err){t.Fatal("bad result published")}
 })}
}
func TestIsolatedWorkspaceRejectsInputSymlinkAndStaleOutput(t *testing.T){
 root,in,out:=workspaceFixture(t)
 if err:=os.Remove(filepath.Join(root,in[0]));err!=nil{t.Fatal(err)}
 if err:=os.Symlink(filepath.Join(root,"source/hidden"),filepath.Join(root,in[0]));err!=nil{t.Fatal(err)}
 never:=func(string,string)error{t.Fatal("action executed");return nil}
 if err:=runIsolatedWorkspace(root,in,out,never);err==nil{t.Fatal("input symlink accepted")}
 if err:=os.Remove(filepath.Join(root,in[0]));err!=nil{t.Fatal(err)};put(t,root,in[0],"input");put(t,root,out[0],"stale")
 if err:=runIsolatedWorkspace(root,in,out,never);err==nil{t.Fatal("stale output accepted")}
}
func TestIsolatedWorkspaceRejectsPathConflicts(t *testing.T){
 for _,p:=range []string{"source/input","source","source/input/child","../outside"}{if err:=validateWorkspaceFiles([]string{"source/input"},[]string{p});err==nil{t.Fatal("accepted",p)}}
}
func artPairFixture(root string,actA,actB func()error)(pipelineTask,pipelineTask){
 return pipelineTask{ID:"lab_blender",Deps:[]string{"materials"},Inputs:[]string{"source/input"},Outputs:[]string{"build/lab"},Action:actA,ParallelGroup:"blender_art"},pipelineTask{ID:"hero_blender",Deps:[]string{"materials"},Inputs:[]string{"source/input"},Outputs:[]string{"build/hero"},Action:actB,ParallelGroup:"blender_art"}
}
func TestArtPairConflictAndPrerequisites(t *testing.T){
 a,b:=artPairFixture("",func()error{return nil},func()error{return nil})
 if err:=validateArtPair(a,b,map[string]bool{});err==nil{t.Fatal("unfinished dependency accepted")}
 done:=map[string]bool{"materials":true};if err:=validateArtPair(a,b,done);err!=nil{t.Fatal(err)}
 for _,p:=range []string{"build/lab","build/lab/child","build"}{b.Outputs=[]string{p};if err:=validateArtPair(a,b,done);err==nil{t.Fatal("conflict accepted",p)}}
 b.Outputs=[]string{"build/hero"};b.Inputs=append(b.Inputs,"build/lab");if err:=validateArtPair(a,b,done);err==nil{t.Fatal("read/write conflict accepted")}
}
func TestArtPairOverlapsAndRecordsFailure(t *testing.T){
 for _,fail:=range []bool{false,true}{t.Run(map[bool]string{true:"failure",false:"success"}[fail],func(t *testing.T){
  root:=t.TempDir();put(t,root,"source/input","data");put(t,root,"build/pipeline/.marker","test")
  readyA,readyB:=make(chan struct{}),make(chan struct{})
  act:=func(ready,peer chan struct{},out string,bad bool)func()error{return func()error{
   close(ready);select{case <-peer:case <-time.After(3*time.Second):return errors.New("not concurrent")}
   if bad{return errors.New("injected failure")};return os.WriteFile(filepath.Join(root,out),[]byte("new"),0600)
  }}
  a,b:=artPairFixture(root,act(readyA,readyB,"build/lab",false),act(readyB,readyA,"build/hero",fail))
  j:=pipelineJournal{State:"RUNNING",Tasks:map[string]taskRecord{}};done:=map[string]bool{"materials":true}
  path:=filepath.Join(root,"build/pipeline/journal.json");err:=runArtPair(root,path,&j,nil,done,a,b)
  if j.Tasks[a.ID].Status!="PASS"{t.Fatal(j)}
  if fail{if err==nil||!strings.Contains(err.Error(),"injected failure")||j.State!="BLOCKED"||done[b.ID]{t.Fatal(j,err)}}else{if err!=nil||!done[b.ID]||j.Tasks[b.ID].Status!="PASS"{t.Fatal(j,err)}}
  var disk pipelineJournal;if err:=readJSON(path,&disk);err!=nil||disk.Tasks[b.ID].Status!=j.Tasks[b.ID].Status{t.Fatal("journal mismatch",err)}
 })}
}

func TestPipelineParallelDispatchAndGate(t *testing.T){
 for _,fail:=range []bool{false,true}{t.Run(map[bool]string{true:"blocked",false:"pass"}[fail],func(t *testing.T){
  root:=t.TempDir();put(t,root,"source/input","locked")
  arrivedA,arrivedB:=make(chan struct{}),make(chan struct{})
  action:=func(ready,peer chan struct{},out string,bad bool)func()error{return func()error{
   return runIsolatedWorkspace(root,[]string{"source/input"},[]string{out},func(stage,scratch string)error{
    close(ready);select{case <-peer:case <-time.After(3*time.Second):return errors.New("not concurrent")}
    if bad{return errors.New("failed render")};put(t,stage,out,"new");return nil
   })
  }}
  a,b:=artPairFixture(root,action(arrivedA,arrivedB,"build/lab",false),action(arrivedB,arrivedA,"build/hero",fail))
  checked:=false;tasks:=[]pipelineTask{{ID:"materials",Action:func()error{return nil}},a,b,{ID:"art_validate",Deps:[]string{a.ID,b.ID},Inputs:[]string{"build/lab","build/hero"},Action:func()error{checked=true;return nil}}}
  err:=runPipeline(root,"fixture_job","art","fixture",tasks,false)
  var j pipelineJournal;if e:=readJSON(filepath.Join(root,"build/pipeline/fixture_job-art.json"),&j);e!=nil{t.Fatal(e)}
  if fail{if err==nil||checked||j.State!="BLOCKED"||j.Tasks[b.ID].Status!="FAIL"{t.Fatal(j,err)}}else{if err!=nil||!checked||j.State!="TECHNICAL_PASS"||j.Review!="AWAITING_VISUAL_AND_REPEAT_VALIDATION"||len(j.Tasks)!=4{t.Fatal(j,err)}}
 })}
}
