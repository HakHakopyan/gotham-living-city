package main

// Pipeline Core executes a small, explicit DAG of trusted adapters. Journal records
// technical work only. It never grants artistic approval or authorizes deployment.
import (
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "errors"
 "fmt"
 "os"
 "path/filepath"
 "sort"
 "strings"
 "time"
)

type pipelineTask struct {
 ID string `json:"id"`
 Deps []string `json:"dependencies"`
 Inputs []string `json:"inputs"`
 Outputs []string `json:"outputs"`
 Action func() error `json:"-"`
 // Resume only pure file-producing stages. Import, tests and captures rerun.
 ResumeSafe bool `json:"resume_safe"`
 ParallelGroup string `json:"parallel_group,omitempty"`
}
type taskRecord struct {
 Status string `json:"status"`
 Started string `json:"started,omitempty"`
 Finished string `json:"finished,omitempty"`
 Inputs map[string]string `json:"inputs,omitempty"`
 Outputs map[string]string `json:"outputs,omitempty"`
 Error string `json:"error,omitempty"`
 Attempts int `json:"attempts"`
}
type pipelineJournal struct {
 Schema int `json:"schema"`
 Asset string `json:"asset"`
 Mode string `json:"mode"`
 Source string `json:"source_fingerprint"`
 State string `json:"state"`
 Review string `json:"review"`
 Tasks map[string]taskRecord `json:"tasks"`
}
func sortTasks(tasks []pipelineTask)([]pipelineTask,error){
 index:=map[string]pipelineTask{};owners:=map[string]string{}
 for _,t:=range tasks{
  if !identifier.MatchString(t.ID)||t.Action==nil{return nil,fmt.Errorf("invalid pipeline task %q",t.ID)}
  if _,ok:=index[t.ID];ok{return nil,fmt.Errorf("duplicate task %s",t.ID)}
  index[t.ID]=t
  for _,p:=range t.Outputs{if prior,ok:=owners[p];ok{return nil,fmt.Errorf("output %s owned by %s and %s",p,prior,t.ID)};owners[p]=t.ID}
 }
 var ordered []pipelineTask;visiting:=map[string]bool{};done:=map[string]bool{}
 var visit func(string)error
 visit=func(id string)error{
  if visiting[id]{return fmt.Errorf("pipeline cycle at %s",id)}
  if done[id]{return nil}
  t,ok:=index[id];if !ok{return fmt.Errorf("missing task %s",id)}
  visiting[id]=true
  for _,dep:=range t.Deps{if err:=visit(dep);err!=nil{return err}}
  visiting[id]=false;done[id]=true;ordered=append(ordered,t);return nil
 }
 for _,t:=range tasks{if err:=visit(t.ID);err!=nil{return nil,err}}
 // A generated input must have a declared transitive dependency on its producer.
 var depends func(string,string)bool
 depends=func(id,want string)bool{for _,d:=range index[id].Deps{if d==want||depends(d,want){return true}};return false}
 for _,t:=range tasks{for _,p:=range t.Inputs{if owner,ok:=owners[p];ok&&!depends(t.ID,owner){return nil,fmt.Errorf("%s reads %s without dependency on %s",t.ID,p,owner)}}}
 return ordered,nil
}
func fileHashes(root string,paths []string)(map[string]string,error){
 out:=map[string]string{}
 for _,p:=range paths{f,err:=inside(root,p);if err!=nil{return nil,fmt.Errorf("required file %s: %w",p,err)};st,err:=os.Stat(f);if err!=nil{return nil,err};if st.Size()==0{return nil,fmt.Errorf("empty required file %s",p)};h,err:=digest(f);if err!=nil{return nil,err};out[p]=h}
 return out,nil
}
func sameHashes(a,b map[string]string)bool{
 if len(a)!=len(b){return false};for k,v:=range a{if b[k]!=v{return false}};return true
}
// Only code-declared generated paths may be cleared. Reject symlinks at every
// path component; do not recursively remove directories.
func outputPath(root,rel string)(string,error){
 if !strings.HasPrefix(rel,"build/")&&!strings.HasPrefix(rel,"assets/generated/")&&!strings.HasPrefix(rel,"assets/pbr_downloaded/"){return "",fmt.Errorf("not a generated path %s",rel)}
 if filepath.Clean(rel)!=rel||filepath.IsAbs(rel)||strings.Contains(rel,"\\"){return "",fmt.Errorf("unsafe generated path %s",rel)}
 p:=root
 for _,part:=range strings.Split(rel,"/"){
  p=filepath.Join(p,part);st,err:=os.Lstat(p);if os.IsNotExist(err){continue};if err!=nil{return "",err};if st.Mode()&os.ModeSymlink!=0{return "",fmt.Errorf("symlink in generated path %s",rel)}
 }
 return p,nil
}
func clearOutputs(root string,paths []string)error{
 for _,rel:=range paths{
  p,err:=outputPath(root,rel);if err!=nil{return err}
  st,err:=os.Lstat(p);if os.IsNotExist(err){continue};if err!=nil{return err}
  if !st.Mode().IsRegular(){return fmt.Errorf("output is not regular: %s",rel)}
  if err=os.Remove(p);err!=nil{return err}
 };return nil
}
func atomicJSON(path string,value any)error{
 raw,err:=json.MarshalIndent(value,"","  ");if err!=nil{return err}
 f,err:=os.CreateTemp(filepath.Dir(path),".journal-*");if err!=nil{return err}
 name:=f.Name();defer os.Remove(name)
 if _,err=f.Write(append(raw,'\n'));err!=nil{f.Close();return err}
 if err=f.Sync();err!=nil{f.Close();return err};if err=f.Close();err!=nil{return err}
 return os.Rename(name,path)
}
func utc()string{return time.Now().UTC().Format(time.RFC3339Nano)}
func runPipeline(root,asset,mode,source string,tasks []pipelineTask,resume bool)error{
 return runPipelineDiagnostic(root,asset,mode,source,tasks,resume,"","")
}
func runPipelineDiagnostic(root,asset,mode,source string,tasks []pipelineTask,resume bool,store,environment string)error{
 return runPipelineWithAssetTasks(root,asset,mode,source,tasks,resume,store,environment,false)
}
func runPipelineWithAssetTasks(root,asset,mode,source string,tasks []pipelineTask,resume bool,store,environment string,assetTasks bool)error{
 if assetTasks&&(resume||store!=""||mode!="art-assets"){return fmt.Errorf("invalid asset diagnostic mode")}
 ordered,err:=sortTasks(tasks);if err!=nil{return err}
 dir,err:=outputPath(root,"build/pipeline");if err!=nil{return err};if err=os.MkdirAll(dir,0755);err!=nil{return err}
 lock:=filepath.Join(dir,"active.lock")
 if err=os.Mkdir(lock,0700);err!=nil{return fmt.Errorf("pipeline workspace locked (check running process before clearing %s): %w",lock,err)}
 defer os.Remove(lock)
 path:=filepath.Join(dir,asset+"-"+mode+".json")
 journal:=pipelineJournal{1,asset,mode,source,"RUNNING","NOT_REVIEWED",map[string]taskRecord{}}
 if resume{
  if err=readJSON(path,&journal);err!=nil{return fmt.Errorf("resume journal: %w",err)}
  if journal.Schema!=1||journal.Asset!=asset||journal.Mode!=mode||journal.Source!=source||journal.Tasks==nil{return errors.New("resume inputs changed; start a fresh run")}
  journal.State="RUNNING";journal.Review="NOT_REVIEWED"
 }
 prior:=journal.Tasks
 journal.Tasks=map[string]taskRecord{}
 if err=atomicJSON(path,journal);err!=nil{return err}
 completed:=map[string]bool{}
 for i:=0;i<len(ordered);i++{
  t:=ordered[i]
  if t.ParallelGroup!=""{
   var batchErr error
   if i+1>=len(ordered){batchErr=fmt.Errorf("missing parallel partner for %s",t.ID)}else{batchErr=runArtPair(root,path,&journal,prior,completed,t,ordered[i+1])}
   if batchErr!=nil{journal.State="BLOCKED";if _,ok:=journal.Tasks[t.ID];!ok{journal.Tasks[t.ID]=taskRecord{Status:"FAIL",Finished:utc(),Error:batchErr.Error(),Attempts:prior[t.ID].Attempts+1}};return errors.Join(batchErr,atomicJSON(path,journal))}
   i++;continue
  }
  for _,dep:=range t.Deps{if !completed[dep]{return fmt.Errorf("dependency not completed %s",dep)}}
  before,err:=fileHashes(root,t.Inputs)
  prev:=prior[t.ID]
  if err==nil&&resume&&t.ResumeSafe&&len(t.Outputs)>0&&prev.Status=="PASS"&&sameHashes(before,prev.Inputs){
   existing,e:=fileHashes(root,t.Outputs)
   if e==nil&&sameHashes(existing,prev.Outputs){fmt.Println("REUSE verified local checkpoint",t.ID);journal.Tasks[t.ID]=prev;completed[t.ID]=true;if e:=atomicJSON(path,journal);e!=nil{return e};continue}
  }
  rec:=taskRecord{Status:"RUNNING",Started:utc(),Inputs:before,Attempts:prev.Attempts+1}
  journal.Tasks[t.ID]=rec
  // Only current verified tasks appear in the new journal; prior checkpoints
  // are separately considered when their inputs and outputs still match.
  if e:=atomicJSON(path,journal);e!=nil{return e}
  fmt.Println("RUN",t.ID)
  if err==nil{err=clearOutputs(root,t.Outputs)}
  key:="";hit:=false
  if err==nil&&store!=""&&diagnosticEligible(t){
   key,err=diagnosticKey(t,before,environment)
   if err==nil{hit,err=restoreDiagnostic(root,store,key,t.Outputs)}
   if err!=nil{fmt.Println("Diagnostic cache unavailable; rebuild",t.ID,err);err=clearOutputs(root,t.Outputs);key=""}
  }
  assetHit:=false
  if err==nil&&assetTasks&&assetTaskEligible(t){assetHit,err=restoreAssetTask(root,t,before)}
  if err==nil&&!hit&&!assetHit{err=t.Action()}
  if hit{fmt.Println("DIAGNOSTIC_REUSE",t.ID,key)}
  if assetHit{fmt.Println("ASSET_REUSED_VERIFIED",t.ID)}
  if err==nil{
   after,e:=fileHashes(root,t.Inputs)
   if e!=nil{err=e}else if !sameHashes(before,after){err=errors.New("task modified declared input")}
  }
  if err==nil{rec.Outputs,err=fileHashes(root,t.Outputs)}
  if err==nil&&key!=""&&!hit{if e:=saveDiagnostic(root,store,key,t.Outputs);e!=nil{fmt.Println("Diagnostic cache save failed",e)}}
  rec.Finished=utc()
  if err!=nil{rec.Status="FAIL";rec.Error=err.Error();journal.State="BLOCKED"}else{rec.Status="PASS";if assetHit{rec.Status="REUSED_VERIFIED"};completed[t.ID]=true}
  journal.Tasks[t.ID]=rec
  if e:=atomicJSON(path,journal);e!=nil{return e}
  if err!=nil{return fmt.Errorf("task %s: %w",t.ID,err)}
 }
 journal.State="TECHNICAL_PASS"
 if store!=""||assetTasks{journal.State="DIAGNOSTIC_PASS"}
 journal.Review="AWAITING_VISUAL_AND_REPEAT_VALIDATION"
 return atomicJSON(path,journal)
}
func pipelineSource(root,assetKey string,ordered []pipelineTask,toolIDs []string)(string,error){
 h:=sha256.New();fmt.Fprintln(h,assetKey)
 // Include the orchestrator binary, exact source/config files and declared
 // external tool identities. This is a local checkpoint, not a shared cache key.
 self,err:=os.Executable();if err!=nil{return "",err};selfHash,err:=digest(self);if err!=nil{return "",err};fmt.Fprintln(h,selfHash)
 data,err:=json.Marshal(ordered);if err!=nil{return "",err};h.Write(data)
 sort.Strings(toolIDs);for _,v:=range toolIDs{fmt.Fprintln(h,v)}
 return hex.EncodeToString(h.Sum(nil)),nil
}
