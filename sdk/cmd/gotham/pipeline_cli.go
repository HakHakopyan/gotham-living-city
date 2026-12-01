package main

import (
 "encoding/json"
 "fmt"
 "os"
 "os/exec"
 "strings"
)

func pipelineCLI(root string,args []string)error{
 if len(args)>0&&args[0]=="job"{return pipelineJobCLI(root,args[1:])}
 if len(args)>0&&args[0]=="lighting-lab"{return lightingLabCLI(root,args[1:])}
 // The remaining path is the explicitly retained S01 compatibility adapter.
 if len(args)<2{return fmt.Errorf("usage: gotham pipeline job plan|run|resume MANIFEST; legacy pipeline plan|run|incremental|assets|resume|status|diagnose|modules ID [MODE]; affected ID PROFILE BASE_SHA")}
 op,id:=args[0],args[1];mode:="review"
 if op=="affected"||op=="modules"{if len(args)!=4{return fmt.Errorf("usage: gotham pipeline affected old_01 PROFILE BASE_SHA")}}else if len(args)>3{return fmt.Errorf("too many pipeline arguments")}
 if len(args)>=3{mode=args[2]}
 r,assets,err:=loadRegistry(root);if err!=nil{return err}
 a,ok:=assets[id];if !ok||id!="old_01"||len(a.Dependencies)!=0{return fmt.Errorf("pipeline v1 supports old_01 only")}
 tasks,err:=pipelineTasks(root,mode,a);if err!=nil{return err}
 tasks,err=sortTasks(tasks);if err!=nil{return err}
 e:=json.NewEncoder(os.Stdout);e.SetIndent("","  ")
 switch op{
 case "modules":
  report,err:=modulePlan(root,a,args[3]);if err!=nil{return err};return e.Encode(report)
 case "affected":
  report,err:=affectedFromGit(root,args[3],id,mode,tasks);if err!=nil{return err};ci:=componentImpact(root,a,mode,report.ChangedPaths);report.ComponentImpact=&ci;return e.Encode(report)
 case "plan":return e.Encode(struct{Stage string `json:"stage"`;Asset string `json:"asset"`;Mode string `json:"mode"`;Tasks []pipelineTask `json:"tasks"`;Gate string `json:"remaining_gate"`}{r.Stage,id,mode,tasks,"visual review, clean repeat validation and physical acceptance remain external"})
 case "status","diagnose":
  path,err:=outputPath(root,"build/pipeline/"+id+"-"+mode+".json");if err!=nil{return err}
  var j pipelineJournal;if err=readJSON(path,&j);err!=nil{return err}
  if op=="status"{return e.Encode(j)}
  type result struct{ID string `json:"id"`;Status string `json:"status"`;Issue string `json:"issue,omitempty"`}
  rows:=[]result{}; healthy:=map[string]bool{}
  for _,t:=range tasks{
   rec,ok:=j.Tasks[t.ID];row:=result{ID:t.ID,Status:"NOT_RUN"}
   if ok{
    row.Status=rec.Status;row.Issue=rec.Error
    if rec.Status=="PASS"{
     inputs,ie:=fileHashes(root,t.Inputs);outputs,oe:=fileHashes(root,t.Outputs)
     if ie!=nil||oe!=nil||!sameHashes(inputs,rec.Inputs)||!sameHashes(outputs,rec.Outputs){row.Status="STALE";row.Issue="declared inputs or outputs changed or missing"}
    }
   }
   if row.Status=="PASS"{for _,dep:=range t.Deps{if !healthy[dep]{row.Status="STALE";row.Issue="dependency not verified: "+dep;break}}}
   healthy[t.ID]=row.Status=="PASS";rows=append(rows,row)
  }
  return e.Encode(rows)
 case "run","resume","incremental","assets":
  if op=="assets"&&(mode!="art"||os.Getenv("GOTHAM_ART_WORKERS")!="1"||os.Getenv("GOTHAM_ASSET_TASKS")!="1"){return fmt.Errorf("assets requires explicit serial art diagnostic opt-in")}
  p,err:=plan(root,r,assets,id,"full");if err!=nil{return err}
  ids,err:=toolIdentities(mode);if err!=nil{return err}
  if op=="incremental"{
   if mode!="art"||os.Getenv("GOTHAM_ART_WORKERS")!="1" {return fmt.Errorf("incremental diagnostic requires art and GOTHAM_ART_WORKERS=1")}
   store:=os.Getenv("GOTHAM_DIAGNOSTIC_STORE");if store==""{return fmt.Errorf("GOTHAM_DIAGNOSTIC_STORE required")}
   // Conservative same-checkout/environment identity, not a cross-run cache authorization.
   // Run identity intentionally remains included in CI; local experiments only.
   for _,rel:=range []string{"toolchain.lock.json","components.lock.json"}{f,e:=inside(root,rel);if e!=nil{return e};h,e:=digest(f);if e!=nil{return e};ids=append(ids,rel+":"+h)}
   self,err:=os.Executable();if err!=nil{return err};h,err:=digest(self);if err!=nil{return err};ids=append(ids,h)
   // All tracked sources remain in the identity until environment closure is proven.
  }
  // Pin exact checked-out sources, including scripts not in the asset registry.
  cmd:=exec.Command("git","ls-files","-z");cmd.Dir=root
  raw,err:=cmd.Output();if err!=nil{return err}
  for _,rel:=range strings.Split(string(raw),"\x00"){
   if rel==""{continue};f,err:=inside(root,rel);if err!=nil{return err};sum,err:=digest(f);if err!=nil{return err};ids=append(ids,rel+":"+sum)
  }
  source,err:=pipelineSource(root,p[0].SourceKey,tasks,ids);if err!=nil{return err}
  if op=="assets"{return runPipelineWithAssetTasks(root,id,"art-assets",source,tasks,false,"","",true)}
  if op=="incremental"{return runPipelineDiagnostic(root,id,mode+"-incremental",source,tasks,false,os.Getenv("GOTHAM_DIAGNOSTIC_STORE"),source)}
  return runPipeline(root,id,mode,source,tasks,op=="resume")
 default:return fmt.Errorf("unknown pipeline operation %s",op)
 }
}

