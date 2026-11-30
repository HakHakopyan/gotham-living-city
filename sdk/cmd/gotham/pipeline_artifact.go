package main

import (
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "regexp"
)

// Local diagnostic store. Only explicitly audited isolated tasks are eligible.
// An entry is not a trusted external artifact or an acceptance result.
type diagnosticArtifact struct {
 Schema int `json:"schema"`
 Key string `json:"key"`
 Outputs map[string]string `json:"outputs"`
}
var artifactHex = regexp.MustCompile(`^[0-9a-f]{64}$`)

func diagnosticKey(t pipelineTask, inputs map[string]string, environment string) (string,error) {
 if environment=="" || len(t.Outputs)==0 {return "",fmt.Errorf("incomplete diagnostic key")}
 if err:=validateWorkspaceFiles(t.Inputs,t.Outputs);err!=nil{return "",err}
 if len(inputs)!=len(t.Inputs){return "",fmt.Errorf("incomplete input hashes")}
 for _,p:=range t.Inputs{if !artifactHex.MatchString(inputs[p]){return "",fmt.Errorf("invalid input hash %s",p)}}
 b,err:=json.Marshal(struct{Schema int; Task pipelineTask; Inputs map[string]string; Environment string}{1,t,inputs,environment})
 if err!=nil{return "",err};h:=sha256.Sum256(b);return hex.EncodeToString(h[:]),nil
}
func diagnosticEligible(t pipelineTask)bool{
 return (t.ID=="lab_blender"||t.ID=="hero_blender")&&t.ParallelGroup==""&&os.Getenv("GOTHAM_ART_WORKERS")=="1"
}
func artifactDirectory(store,key string)(string,error){
 if !artifactHex.MatchString(key){return "",fmt.Errorf("invalid artifact key")}
 if !filepath.IsAbs(store){return "",fmt.Errorf("store must be absolute")}
 // Store is a private local directory, not downloaded or shared with untrusted writers.
 p:=filepath.Join(store,key);for _,v:=range []string{store,p}{st,e:=os.Lstat(v);if os.IsNotExist(e){continue};if e!=nil{return "",e};if !st.IsDir()||st.Mode()&os.ModeSymlink!=0{return "",fmt.Errorf("unsafe store directory")}}
 return p,nil
}
func restoreDiagnostic(root,store,key string,outputs []string)(bool,error){
 dir,err:=artifactDirectory(store,key);if err!=nil{return false,err}
 f,err:=workspaceFile(dir,"manifest.json");if err!=nil{return false,nil}
 var m diagnosticArtifact;if err=readJSON(f,&m);err!=nil||m.Schema!=1||m.Key!=key||len(m.Outputs)!=len(outputs){return false,nil}
 for _,p:=range outputs{if !artifactHex.MatchString(m.Outputs[p]){return false,nil}}
 files:=filepath.Join(dir,"files");st,err:=os.Lstat(files);if err!=nil||!st.IsDir()||st.Mode()&os.ModeSymlink!=0{return false,nil}
 if err=checkWorkspaceFiles(files,nil,m.Outputs);err!=nil{return false,nil}
 // Never overwrite an existing destination; caller clears only owned outputs.
 published:=[]string{};success:=false
 defer func(){if !success{for _,p:=range published{_ = os.Remove(p)}}}()
 for _,p:=range outputs{
  src,e:=workspaceFile(files,p);if e!=nil{return false,nil}
  dst,e:=outputPath(root,p);if e!=nil{return false,e}
  if e=workspaceCopy(src,dst,m.Outputs[p]);e!=nil{return false,e}
  published=append(published,dst)
 }
 success=true;return true,nil
}
func saveDiagnostic(root,store,key string,outputs []string)error{
 dir,err:=artifactDirectory(store,key);if err!=nil{return err}
 if _,err=os.Lstat(dir);err==nil{return nil}else if !os.IsNotExist(err){return err}
 if err=os.MkdirAll(store,0700);err!=nil{return err}
 stage,err:=os.MkdirTemp(store,".entry-");if err!=nil{return err};defer os.RemoveAll(stage)
 hashes,err:=workspaceHashes(root,outputs);if err!=nil{return err}
 for _,p:=range outputs{src,e:=workspaceFile(root,p);if e!=nil{return e};if e=workspaceCopy(src,filepath.Join(stage,"files",p),hashes[p]);e!=nil{return e}}
 if err=atomicJSON(filepath.Join(stage,"manifest.json"),diagnosticArtifact{1,key,hashes});err!=nil{return err}
 if err=os.Rename(stage,dir);err!=nil{if _,e:=os.Lstat(dir);e==nil{return nil};return err}
 return nil
}
