package main
import("os";"path/filepath";"testing";"strings")
func TestDiagnosticArtifactRoundtrip(t *testing.T){
 root:=t.TempDir();store:=t.TempDir();p:="build/a.bin";f:=filepath.Join(root,p)
 if e:=os.MkdirAll(filepath.Dir(f),0700);e!=nil{t.Fatal(e)}
 if e:=os.WriteFile(f,[]byte("original"),0600);e!=nil{t.Fatal(e)}
 task:=pipelineTask{ID:"fixture_task",ResumeSafe:true,Inputs:[]string{"source"},Outputs:[]string{p}}
 inputs:=map[string]string{"source":strings.Repeat("a",64)}
 key,e:=diagnosticKey(task,inputs,"env1");if e!=nil{t.Fatal(e)}
 other,e:=diagnosticKey(task,inputs,"env2");if e!=nil||other==key{t.Fatal("environment not keyed")}
 if e=saveDiagnostic(root,store,key,task.Outputs);e!=nil{t.Fatal(e)}
 if e=os.Remove(f);e!=nil{t.Fatal(e)}
 hit,e:=restoreDiagnostic(root,store,other,task.Outputs);if e!=nil||hit{t.Fatal("unexpected hit",e)}
 hit,e=restoreDiagnostic(root,store,key,task.Outputs);if e!=nil||!hit{t.Fatal("restore",e)}
 b,e:=os.ReadFile(f);if e!=nil||string(b)!="original"{t.Fatal("wrong bytes")}
 if e=os.Remove(f);e!=nil{t.Fatal(e)}
 if e=os.WriteFile(filepath.Join(store,key,"files",p),[]byte("tampered"),0600);e!=nil{t.Fatal(e)}
 hit,e=restoreDiagnostic(root,store,key,task.Outputs);if e!=nil||hit{t.Fatal("tampered hit",e)}
 if _,e=os.Stat(f);!os.IsNotExist(e){t.Fatal("partial output")}
}
func TestDiagnosticArtifactBadKey(t *testing.T){
 if _,e:=artifactDirectory(t.TempDir(),"../escape");e==nil{t.Fatal("traversal accepted")}
}
