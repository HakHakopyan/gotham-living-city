package main
import("testing";"strings")
func TestPortableLightingPlanWithoutProductRegistry(t *testing.T){
 spec:=lightingLabJob{Schema:1,ID:"fixture",Catalog:"testdata/catalog.json",Inputs:[]string{"testdata/catalog.json","testdata/reference.json"}}
 tasks,e:=lightingLabTasks(t.TempDir(),"job.json",spec);if e!=nil{t.Fatal(e)}
 if len(tasks)!=6||tasks[0].ID!="lighting_reference"||len(tasks[0].Deps)!=0||tasks[len(tasks)-1].ID!="lighting_compare"{t.Fatal(tasks)}
 for _,task:=range tasks{for _,p:=range task.Inputs{
  if !strings.HasPrefix(p,"testdata/")&&p!="job.json"&&p!="project.godot"&&!strings.HasPrefix(p,"build/lighting-"){t.Fatal("undeclared input",p)}
 }}
 for _,bad:=range []lightingLabJob{
  {Schema:1,ID:"../bad",Catalog:"testdata/catalog.json",Inputs:spec.Inputs},
  {Schema:1,ID:"fixture",Catalog:"missing.json",Inputs:spec.Inputs},
  {Schema:1,ID:"fixture",Catalog:"testdata/catalog.json",Inputs:append(append([]string{},spec.Inputs...), "../outside")},
  {Schema:1,ID:"fixture",Catalog:"testdata/catalog.json",Inputs:append(append([]string{},spec.Inputs...), "build/lighting-fit/lighting-candidate.json")},
 }{if _,e=lightingLabTasks(t.TempDir(),"job.json",bad);e==nil{t.Fatal("invalid job accepted",bad)}}
}
