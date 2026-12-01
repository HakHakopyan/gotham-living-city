package main
import("testing";"os";"path/filepath")
func TestAssetTaskEligibility(t *testing.T){
 for _,id:=range []string{"materials","lab_blender","hero_blender"}{if !assetTaskEligible(pipelineTask{ID:id}){t.Fatal(id)}}
 for _,id:=range []string{"preflight","art_validate","art_package","engine_tests"}{if assetTaskEligible(pipelineTask{ID:id}){t.Fatal(id)}}
 if assetTaskEligible(pipelineTask{ID:"hero_blender",ParallelGroup:"blender_art"}){t.Fatal("parallel task")}
}
func TestAssetModeKeepsFreshValidators(t *testing.T){
 root:=t.TempDir();called:=false
 task:=pipelineTask{ID:"art_validate",Outputs:[]string{"build/result"},Action:func()error{called=true;return os.WriteFile(filepath.Join(root,"build/result"),[]byte("fresh"),0600)}}
 if e:=runPipelineWithAssetTasks(root,"fixture_job","art-assets","fixture",[]pipelineTask{task},false,"","",true);e!=nil{t.Fatal(e)}
 if !called{t.Fatal("validator skipped")}
 var j pipelineJournal
 if e:=readJSON(filepath.Join(root,"build/pipeline/fixture_job-art-assets.json"),&j);e!=nil{t.Fatal(e)}
 if j.State!="DIAGNOSTIC_PASS"||j.Tasks["art_validate"].Status!="PASS"{t.Fatalf("%+v",j)}
}
