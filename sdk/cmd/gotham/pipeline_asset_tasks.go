package main

import (
 "bytes"
 "encoding/json"
 "errors"
 "fmt"
 "os"
 "os/exec"
)

// The registry adapter is a transport for audited existing DAG tasks, not
// a second executor. A miss runs the existing Action; a failed cleanup blocks.
func assetTaskEligible(t pipelineTask)bool{
 return t.ParallelGroup==""&&(t.ID=="materials"||t.ID=="lab_blender"||t.ID=="hero_blender")
}
func restoreAssetTask(root string,t pipelineTask,inputs map[string]string)(bool,error){
 if !assetTaskEligible(t){return false,fmt.Errorf("task not eligible for asset reuse")}
 request,err:=json.Marshal(struct{Task pipelineTask `json:"task"`;Inputs map[string]string `json:"inputs"`}{t,inputs})
 if err!=nil{return false,err}
 cmd:=exec.Command(executable("GOTHAM_PYTHON","python3"),"tools/integration/asset_tasks.py","restore")
 cmd.Dir=root;cmd.Stdin=bytes.NewReader(request);cmd.Stdout=os.Stdout;cmd.Stderr=os.Stderr
 if err=cmd.Run();err!=nil{
  var e *exec.ExitError
  if errors.As(err,&e)&&e.ExitCode()==3{
   // A miss must leave no declared outputs. Never run on a partial restore.
   for _,rel:=range t.Outputs{p,e:=outputPath(root,rel);if e!=nil{return false,e};if _,e=os.Lstat(p);!os.IsNotExist(e){return false,fmt.Errorf("dirty asset miss: %s",rel)}}
   return false,nil
  }
  return false,fmt.Errorf("asset registry adapter failed: %w",err)
 }
 return true,nil
}
