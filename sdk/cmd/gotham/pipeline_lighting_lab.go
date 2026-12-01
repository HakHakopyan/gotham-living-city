package main

// Portable material/lighting laboratory. Reuse the exact existing lighting
// adapters and Pipeline Core; the legacy building handoff is not a dependency.
import (
 "encoding/json"
 "fmt"
 "os"
 "strings"
)

type lightingLabJob struct {
 Schema int `json:"schema"`
 ID string `json:"id"`
 Catalog string `json:"catalog"`
 Inputs []string `json:"inputs"`
}
func lightingLabTasks(root,manifest string,spec lightingLabJob)([]pipelineTask,error){
 if spec.Schema!=1||!identifier.MatchString(spec.ID)||!jobPath(manifest)||!jobPath(spec.Catalog)||len(spec.Inputs)<1||len(spec.Inputs)>128{return nil,fmt.Errorf("invalid lighting job")}
 seen:=map[string]bool{}
 for _,p:=range spec.Inputs{
  if !jobPath(p)||seen[p]||p==manifest||p=="project.godot"{return nil,fmt.Errorf("invalid/duplicate lighting input %s",p)}
  seen[p]=true
 }
 if !seen[spec.Catalog]{return nil,fmt.Errorf("lighting catalog must be declared")}
 // Use only the shared laboratory tasks. Reference validation checks the
 // sample GLB, catalog, spec and image hashes against the selected lock.
 old,e:=pipelineTasks(root,"lighting",Asset{});if e!=nil{return nil,e}
 generated:=map[string]bool{}
 for _,t:=range old{if strings.HasPrefix(t.ID,"lighting_"){for _,p:=range t.Outputs{generated[p]=true}}}
 for _,p:=range spec.Inputs{if generated[p]{return nil,fmt.Errorf("lighting input overlaps output %s",p)}}
 tasks:=[]pipelineTask{}
 for _,t:=range old{
  if !strings.HasPrefix(t.ID,"lighting_"){continue}
  inputs:=combine([]string{manifest,"project.godot"},spec.Inputs)
  for _,p:=range t.Inputs{if generated[p]{inputs=combine(inputs,[]string{p})}}
  t.Inputs=inputs
  if t.ID=="lighting_reference"{t.Deps=nil}
  tasks=append(tasks,t)
 }
 if len(tasks)!=6{return nil,fmt.Errorf("incomplete laboratory adapter")}
 return sortTasks(tasks)
}
func lightingLabCLI(root string,args []string)error{
 if len(args)!=2||(args[0]!="plan"&&args[0]!="run"){return fmt.Errorf("usage: gotham pipeline lighting-lab plan|run MANIFEST")}
 path,e:=inside(root,args[1]);if e!=nil{return e}
 var spec lightingLabJob
 if e=readJSON(path,&spec);e!=nil{return e}
 tasks,e:=lightingLabTasks(root,args[1],spec);if e!=nil{return e}
 if args[0]=="plan"{return json.NewEncoder(os.Stdout).Encode(map[string]any{"schema":1,"job":spec.ID,"tasks":tasks,"scope":"portable_lighting_lab","release_authorized":false})}
 catalog,e:=inside(root,spec.Catalog);if e!=nil{return e}
 // Explicit catalog is passed to the existing Godot sweep adapter.
 previous,had:=os.LookupEnv("GOTHAM_MATERIAL_CATALOG")
 if e=os.Setenv("GOTHAM_MATERIAL_CATALOG",catalog);e!=nil{return e}
 defer func(){if had{os.Setenv("GOTHAM_MATERIAL_CATALOG",previous)}else{os.Unsetenv("GOTHAM_MATERIAL_CATALOG")}}()
 external:=combine([]string{args[1],"project.godot"},spec.Inputs)
 hashes,e:=fileHashes(root,external);if e!=nil{return e}
 ids,e:=toolIdentities("lighting");if e!=nil{return e}
 for p,h:=range hashes{ids=append(ids,p+":"+h)}
 key,e:=pipelineSource(root,hashes[args[1]],tasks,ids);if e!=nil{return e}
 return runPipeline(root,spec.ID,"lighting",key,tasks,false)
}
