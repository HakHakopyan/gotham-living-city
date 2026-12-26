package main

import (
 "errors"
 "os"
 "path/filepath"
 "testing"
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
