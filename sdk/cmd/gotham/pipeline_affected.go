package main

import (
 "fmt"
 "os/exec"
 "path"
 "regexp"
 "sort"
 "strings"
 "unicode/utf8"
)

// Impact annotations describe known source reads, not a proven complete task
// input closure. The existing DAG is authoritative for ordering and propagation.
// This diagnostic must never authorize cached outputs or skip acceptance checks.
var impactSources = map[string][]string{
 "preflight": {"tools/blender/old_01.baseline.json", "tools/blender/test_architecture.py", "tools/fetch_pbr_assets.py", "tools/materials/studio.py", "tools/materials/validate_catalog.py", "tools/materials/test_studio.py", "tools/materials/test_source_seed.py", "tools/materials/fit_lighting.py", "tools/materials/lighting_policy.json", "tools/materials/test_fit_lighting.py"},
 "materials": {"tools/fetch_pbr_assets.py", "tools/materials/studio.py"},
 "lab_blender": {"tools/blender/build_material_lab.py", "tools/blender/material_adapter.py", "tools/materials/lab_spec.json"},
 "hero_blender": {"tools/blender/build_old_01.py", "tools/blender/grac_bridge.py", "world-definition/old_01.assets.json", "sdk/cmd/gotham/grac/mesh.go", "sdk/cmd/gotham/grac/graph.go", "sdk/worlddefinition/assets.go", "tools/blender/material_adapter.py"},
 "art_validate": {"tools/blender/validate_asset.py", "tools/materials/validate_lab.py"},
 "art_package": {},
 "handoff": {"tools/blender/validate_asset.py", "tools/materials/validate_lab.py"},
 "engine_import": {"project.godot"},
 "engine_tests": {"tests/preview_checks.gd", "city/preview.tscn", "city/preview.gd"},
 "lab_godot": {"tools/visual/capture_material_lab.gd", "tools/materials/lab_spec.json"},
 "lab_compare": {"tools/materials/validate_lab.py"},
 "hero_godot": {"tools/visual/capture_hero.gd"},
 "hero_compare": {"tools/visual/check_frames.py","tools/visual/check_hero_lighting_ab.py","tools/visual/test_hero_lighting_ab.py"},
 "lighting_reference": {"tools/materials/verify_lighting_reference.py", "tools/materials/validate_lab.py"},
 "lighting_import": {"project.godot"},
 "lighting_sweep": {"tools/visual/capture_lighting_sweep.gd", "tools/materials/lab_spec.json"},
 "lighting_fit": {"tools/materials/fit_lighting.py", "tools/materials/validate_lab.py", "tools/materials/lighting_policy.json"},
 "lighting_actual": {"tools/visual/capture_lighting_sweep.gd", "tools/materials/lab_spec.json"},
 "lighting_compare": {"tools/materials/fit_lighting.py", "tools/materials/validate_lab.py", "tools/materials/lighting_policy.json"},
}

type impactTask struct {
 ID string `json:"id"`
 ChangedInputs []string `json:"changed_inputs"`
 AffectedDependencies []string `json:"affected_dependencies"`
}

type impactReport struct {
 Schema int `json:"schema"`
 Scope string `json:"scope"`
 Base string `json:"base"`
 Head string `json:"head"`
 Asset string `json:"asset"`
 Profile string `json:"profile"`
 ChangedPaths []string `json:"changed_paths"`
 UnmappedPaths []string `json:"unmapped_paths"`
 GlobalPaths []string `json:"global_paths"`
 Affected []impactTask `json:"affected_by_known_inputs"`
 Prerequisites []string `json:"additional_prerequisites"`
 FullTasks []string `json:"full_plan"`
 Reasons []string `json:"full_plan_reasons"`
 ExecutionAuthorized bool `json:"execution_authorized"`
 FullCleanRequired bool `json:"full_clean_required"`
 ComponentImpact *ciComponentImpact `json:"component_impact,omitempty"`
}

func impactGlobal(p string) bool {
 return p=="components.lock.json" || p=="toolchain.lock.json" || p=="project.godot" || p=="export_presets.cfg" || strings.HasPrefix(p,"sdk/") || strings.HasPrefix(p,".github/") || strings.HasPrefix(p,"tools/integration/")
}

func impactPath(p string) bool {
 return p!="" && p!="." && p!=".." && utf8.ValidString(p) && !strings.HasPrefix(p,"../") && !strings.HasPrefix(p,"/") && !strings.ContainsAny(p,"\\\x00") && path.Clean(p)==p
}

// Compute known direct effects and downstream dependency propagation. Unknown
// source reads, tool identity and workspace state are NOT assumed unchanged.
func makeImpactReport(tasks []pipelineTask, changed []string) (impactReport,error) {
 r:=impactReport{Schema:1, Scope:"diagnostic_only", ChangedPaths:[]string{}, UnmappedPaths:[]string{}, GlobalPaths:[]string{}, Affected:[]impactTask{}, Prerequisites:[]string{}, FullTasks:[]string{}, Reasons:[]string{"task source/environment closure is not proven complete; no reuse authorized"}, FullCleanRequired:true}
 ordered,err:=sortTasks(tasks);if err!=nil{return r,err}
 set:=map[string]bool{}
 for _,p:=range changed {
  if !impactPath(p){return r,fmt.Errorf("invalid changed path %q",p)}
  set[p]=true
 }
 for p:=range set{r.ChangedPaths=append(r.ChangedPaths,p)};sort.Strings(r.ChangedPaths)
 index:=map[string]pipelineTask{};matched:=map[string]bool{};affected:=map[string]bool{}
 for _,t:=range ordered {
  index[t.ID]=t;r.FullTasks=append(r.FullTasks,t.ID)
  row:=impactTask{ID:t.ID,ChangedInputs:[]string{},AffectedDependencies:[]string{}}
  inputs:=map[string]bool{}
  for _,p:=range t.Inputs{inputs[p]=true}
  for _,p:=range t.Outputs{inputs[p]=true}
  sources,ok:=impactSources[t.ID]
  if !ok{r.Reasons=append(r.Reasons,"no source impact annotations for "+t.ID)}
  for _,p:=range sources{inputs[p]=true}
  for _,p:=range r.ChangedPaths{if inputs[p]{row.ChangedInputs=append(row.ChangedInputs,p);matched[p]=true}}
  for _,dep:=range t.Deps{if affected[dep]{row.AffectedDependencies=append(row.AffectedDependencies,dep)}}
  if len(row.ChangedInputs)>0||len(row.AffectedDependencies)>0{affected[t.ID]=true;r.Affected=append(r.Affected,row)}
 }
 for _,p:=range r.ChangedPaths {
  if impactGlobal(p){r.GlobalPaths=append(r.GlobalPaths,p)}else if !matched[p]{r.UnmappedPaths=append(r.UnmappedPaths,p)}
 }
 if len(r.GlobalPaths)>0{r.Reasons=append(r.Reasons,"global integration, toolchain or engine configuration changed")}
 if len(r.UnmappedPaths)>0{r.Reasons=append(r.Reasons,"changes without proven task mapping")}
 prerequisites:=map[string]bool{}
 var visit func(string)
 visit=func(id string){if prerequisites[id]{return};prerequisites[id]=true;for _,dep:=range index[id].Deps{visit(dep)}}
 for _,row:=range r.Affected{visit(row.ID)}
 for _,t:=range ordered{if prerequisites[t.ID]&&!affected[t.ID]{r.Prerequisites=append(r.Prerequisites,t.ID)}}
 return r,nil
}

var exactCommit = regexp.MustCompile(`^[0-9a-f]{40}$`)

func impactGit(root string,args ...string)([]byte,error){
 cmd:=exec.Command("git",append([]string{"--no-optional-locks"},args...)...);cmd.Dir=root
 return cmd.Output()
}

// Only exact committed snapshots are compared. Missing history, dirty checkout
// or non-ancestor base yields an explicit full-plan fallback, never a partial run.
func changedForImpact(root,base string)(head string,paths,reasons []string,err error){
 if !exactCommit.MatchString(base){return "",nil,nil,fmt.Errorf("affected requires an exact 40-character base commit SHA")}
 raw,e:=impactGit(root,"rev-parse","--verify","HEAD^{commit}");if e!=nil{return "",nil,[]string{"cannot resolve HEAD"},nil}
 head=strings.TrimSpace(string(raw));if !exactCommit.MatchString(head){return "",nil,[]string{"invalid HEAD identity"},nil}
 raw,e=impactGit(root,"cat-file","-t",base);if e!=nil||strings.TrimSpace(string(raw))!="commit"{return head,nil,[]string{"base commit unavailable"},nil}
 if _,e=impactGit(root,"merge-base","--is-ancestor",base,head);e!=nil{return head,nil,[]string{"base is not a verified ancestor"},nil}
 raw,e=impactGit(root,"diff","--no-ext-diff","--no-textconv","--no-renames","--name-only","-z",base,head,"--");if e!=nil{return head,nil,[]string{"cannot inspect committed diff"},nil}
 if len(raw)>0{if raw[len(raw)-1]!=0{return head,nil,[]string{"incomplete diff"},nil};paths=strings.Split(string(raw[:len(raw)-1]),"\x00")}
 status,e:=impactGit(root,"status","--porcelain=v1","-z","--untracked-files=all")
 if e!=nil||len(status)>0{reasons=append(reasons,"working tree is dirty or cannot be verified; committed diff is incomplete")}
 raw,e=impactGit(root,"rev-parse","--verify","HEAD^{commit}")
 if e!=nil||strings.TrimSpace(string(raw))!=head{reasons=append(reasons,"HEAD changed while computing plan")}
 return head,paths,reasons,nil
}

func affectedFromGit(root,base,asset,profile string,tasks []pipelineTask)(impactReport,error){
 head,paths,reasons,err:=changedForImpact(root,base);if err!=nil{return impactReport{},err}
 r,err:=makeImpactReport(tasks,paths);if err!=nil{return r,err}
 r.Base=base;r.Head=head;r.Asset=asset;r.Profile=profile;r.Reasons=append(r.Reasons,reasons...)
 return r,nil
}
