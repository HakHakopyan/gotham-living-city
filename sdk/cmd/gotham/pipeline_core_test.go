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

