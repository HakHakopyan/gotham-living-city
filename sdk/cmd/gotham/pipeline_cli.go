package main
import("encoding/json";"fmt";"os")
func pipelineCLI(root string,args []string)error{
 if len(args)>0&&args[0]=="job"{return pipelineJobCLI(root,args[1:])}
 if len(args)>0&&args[0]=="lighting-lab"{return lightingLabCLI(root,args[1:])}
 if len(args)==2&&args[0]=="modules"{report,e:=modulePlan(root,Asset{},args[1]);if e!=nil{return e};return json.NewEncoder(os.Stdout).Encode(report)}
 return fmt.Errorf("usage: gotham pipeline job plan|run|resume MANIFEST | lighting-lab plan|run MANIFEST | modules BASE_SHA")
}
