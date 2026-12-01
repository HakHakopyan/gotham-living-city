package main

import (
 "encoding/json"
 "fmt"
)

func pipelineCLI(root string,args []string)error{
 if len(args)>0&&args[0]=="job"{return pipelineJobCLI(root,args[1:])}
 if len(args)>0&&args[0]=="lighting-lab"{return lightingLabCLI(root,args[1:])}
 // The remaining path is the explicitly retained S01 compatibility adapter.
 if len(args)<2{return fmt.Errorf("usage: gotham pipeline job plan|run|resume MANIFEST; legacy pipeline plan|run|incremental|assets|resume|status|diagnose|modules ID [MODE]; affected ID PROFILE BASE_SHA")}
 op,id:=args[0],args[1];mode:="review"
 if op=="affected"||op=="modules"{if len(args)!=4{return fmt.Errorf("usage: gotham pipeline affected old_01 PROFILE BASE_SHA")}}else if len(args)>3{return fmt.Errorf("too many pipeline arguments")}
 if len(args)>=3{mode=args[2]}
 if op=="run"||op=="resume"||op=="incremental"||op=="assets"{return fmt.Errorf("retired adapter execution blocked; use explicit job or lighting-lab manifest")}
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
 default:return fmt.Errorf("unknown pipeline operation %s",op)
 }
}

