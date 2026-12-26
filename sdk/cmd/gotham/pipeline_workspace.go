package main

import (
 "errors"
 "fmt"
 "io"
 "io/fs"
 "os"
 "path/filepath"
 "strings"
)

// C04b: a task may read only copied, declared project inputs. Blender and
// its system libraries remain external; this is not an OS security sandbox.
func workspaceFile(root, rel string) (string,error) {
 if !impactPath(rel) { return "",fmt.Errorf("unsafe workspace path: %q",rel) }
 p:=root
 for _,part:=range strings.Split(rel,"/") {
  p=filepath.Join(p,part)
  st,err:=os.Lstat(p);if err!=nil{return "",err}
  if st.Mode()&os.ModeSymlink!=0{return "",fmt.Errorf("symlink in workspace path %s",rel)}
 }
 st,err:=os.Lstat(p);if err!=nil{return "",err}
 if !st.Mode().IsRegular()||st.Size()==0{return "",fmt.Errorf("missing regular nonempty workspace file %s",rel)}
 return p,nil
}
func workspaceCopy(src,dst,want string)error{
 if err:=os.MkdirAll(filepath.Dir(dst),0755);err!=nil{return err}
 in,err:=os.Open(src);if err!=nil{return err};defer in.Close()
 out,err:=os.OpenFile(dst,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if err!=nil{return err}
 _,copyErr:=io.Copy(out,in);closeErr:=out.Close()
 if copyErr!=nil||closeErr!=nil{_ = os.Remove(dst);return errors.Join(copyErr,closeErr)}
 got,err:=digest(dst);if err!=nil||got!=want{_ = os.Remove(dst);return fmt.Errorf("workspace copy hash mismatch for %s: %v",filepath.Base(dst),err)}
 return nil
}
func workspaceHashes(root string,files []string)(map[string]string,error){
 result:=map[string]string{}
 for _,rel:=range files{
  if _,ok:=result[rel];ok{return nil,fmt.Errorf("duplicate workspace file %s",rel)}
  p,err:=workspaceFile(root,rel);if err!=nil{return nil,err}
  h,err:=digest(p);if err!=nil{return nil,err};result[rel]=h
 }
 return result,nil
}
func workspaceConflict(a,b string)bool{
 return a==b||strings.HasPrefix(a,b+"/")||strings.HasPrefix(b,a+"/")
}
func validateWorkspaceFiles(inputs,outputs []string)error{
 seen:=[]string{}
 for _,list:=range [][]string{inputs,outputs}{for _,p:=range list{
  if !impactPath(p){return fmt.Errorf("unsafe workspace path %q",p)}
  for _,q:=range seen{if workspaceConflict(p,q){return fmt.Errorf("workspace file conflict: %s / %s",p,q)}}
  seen=append(seen,p)
 }}
 if len(outputs)==0{return fmt.Errorf("workspace task has no outputs")};return nil
}
func checkWorkspaceFiles(root string,inputs,outputs map[string]string)error{
 seen:=map[string]bool{}
 err:=filepath.WalkDir(root,func(p string,d fs.DirEntry,err error)error{
  if err!=nil{return err};if p==root{return nil}
  if d.Type()&os.ModeSymlink!=0{return fmt.Errorf("unexpected symlink %s",d.Name())}
  if d.IsDir(){return nil}
  rel,e:=filepath.Rel(root,p);if e!=nil{return e};rel=filepath.ToSlash(rel)
  expected,ok:=inputs[rel];if !ok{expected,ok=outputs[rel]}
  if !ok{return fmt.Errorf("undeclared workspace file %s",rel)}
  f,e:=workspaceFile(root,rel);if e!=nil{return e};actual,e:=digest(f);if e!=nil{return e}
  if actual!=expected{return fmt.Errorf("changed workspace file %s",rel)}
  seen[rel]=true;return nil
 });if err!=nil{return err}
 if len(seen)!=len(inputs)+len(outputs){return fmt.Errorf("workspace files missing")};return nil
}

// Run in a new disposable directory. Publish only verified outputs; failure
// blocks all downstream tasks in the existing journal. No result cache.
func runIsolatedWorkspace(root string,inputs,outputs []string,action func(string,string)error)error{
 if err:=validateWorkspaceFiles(inputs,outputs);err!=nil{return err}
 before,err:=workspaceHashes(root,inputs);if err!=nil{return err}
 for _,rel:=range outputs{p,e:=outputPath(root,rel);if e!=nil{return e};if _,e=os.Lstat(p);!os.IsNotExist(e){return fmt.Errorf("isolated output must be absent: %s",rel)}}
 temp,err:=os.MkdirTemp("","gotham-blender-");if err!=nil{return err};defer os.RemoveAll(temp)
 stage:=filepath.Join(temp,"source");scratch:=filepath.Join(temp,"scratch")
 for _,p:=range []string{stage,scratch}{if err=os.Mkdir(p,0700);err!=nil{return err}}
 for _,rel:=range inputs{src,e:=workspaceFile(root,rel);if e!=nil{return e};if e=workspaceCopy(src,filepath.Join(stage,rel),before[rel]);e!=nil{return e}}
 if err=checkWorkspaceFiles(stage,before,nil);err!=nil{return err}
 if err=action(stage,scratch);err!=nil{return err}
 after,err:=workspaceHashes(root,inputs);if err!=nil{return err};if !sameHashes(before,after){return fmt.Errorf("parent workspace inputs changed")}
 result,err:=workspaceHashes(stage,outputs);if err!=nil{return err}
 if err=checkWorkspaceFiles(stage,before,result);err!=nil{return err}
 // Only these exclusively created files may be removed on partial failure.
 published:=[]string{};success:=false
 defer func(){if !success{for _,p:=range published{_ = os.Remove(p)}}}()
 for _,rel:=range outputs{
  src,e:=workspaceFile(stage,rel);if e!=nil{return e};dst,e:=outputPath(root,rel);if e!=nil{return e}
  if e=workspaceCopy(src,dst,result[rel]);e!=nil{return e};published=append(published,dst)
 }
 success=true;return nil
}

// Only the audited pair can overlap. Check write/write and read/write
// conflicts, including ancestor/descendant paths. All prior tasks must finish.
