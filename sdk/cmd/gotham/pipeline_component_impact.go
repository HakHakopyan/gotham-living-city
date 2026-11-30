package main

// Component impact augments the existing diagnostic task DAG; it is not an
// executor, cache key, or authorization to skip any workflow.
import (
 "fmt"
 "os"
 "path/filepath"
 "regexp"
 "sort"
 "strings"
)
type ciLockComponent struct {
 ID string `json:"id"`
 Version string `json:"version"`
 Contract int `json:"contract"`
 Source struct { Kind string `json:"kind"`; BaseCommit string `json:"base_commit"` } `json:"source"`
 Dependencies map[string]string `json:"dependencies"`
 Files map[string]string `json:"files"`
}
type ciLock struct {
 Schema int `json:"schema"`
 Layout string `json:"layout"`
 Components []ciLockComponent `json:"components"`
}
type ciComponent struct {
 ID string `json:"id"`
 Workflows []string `json:"workflows"`
 Tasks []string `json:"tasks"`
}
type ciResearch struct {
 ID string `json:"id"`
 PathPrefix string `json:"path_prefix"`
 Workflow string `json:"workflow"`
}
type ciContract struct {
 Schema int `json:"schema"`
 Scope string `json:"scope"`
 ExecutionAuthorized *bool `json:"execution_authorized"`
 FullCleanRequired *bool `json:"full_clean_required"`
 OwnershipSource string `json:"ownership_source"`
 UnknownChange string `json:"unknown_change"`
 FullWorkflows []string `json:"full_workflows"`
 Components []ciComponent `json:"components"`
 Research ciResearch `json:"research"`
}
type ciImpactComponent struct {
 ID string `json:"id"`
 Version string `json:"version"`
 Direct bool `json:"direct"`
 Dependencies map[string]string `json:"dependencies"`
}
type ciComponentImpact struct {
 ContractValid bool `json:"contract_valid"`
 Error string `json:"error,omitempty"`
 Recommendation string `json:"recommendation"`
 FullWorkflows []string `json:"full_workflows"`
 ChangedOwners map[string]string `json:"changed_owners"`
 AffectedComponents []ciImpactComponent `json:"affected_components"`
 ResearchAffected bool `json:"research_affected"`
 UnknownPaths []string `json:"unknown_paths"`
 SharedPaths []string `json:"shared_paths"`
 KnownWorkflowHints []string `json:"known_workflow_hints"`
 KnownTaskHints []string `json:"known_task_hints"`
}
func emptyCIImpact() ciComponentImpact {
 return ciComponentImpact{Recommendation:"FULL", FullWorkflows:[]string{}, ChangedOwners:map[string]string{}, AffectedComponents:[]ciImpactComponent{}, UnknownPaths:[]string{}, SharedPaths:[]string{}, KnownWorkflowHints:[]string{}, KnownTaskHints:[]string{}}
}
var ciVersion = regexp.MustCompile(`^[0-9]+\.[0-9]+\.[0-9]+$`)
func ciSortedKeys(m map[string]bool) []string {
 a:=[]string{};for k:=range m{a=append(a,k)};sort.Strings(a);return a
}
func ciSet(items []string, allowed map[string]bool) (map[string]bool,error) {
 if len(items)==0{return nil,fmt.Errorf("empty contract reference list")}
 m:=map[string]bool{}
 for _,v:=range items {if !allowed[v]||m[v]{return nil,fmt.Errorf("unknown or duplicate contract reference %q",v)};m[v]=true}
 return m,nil
}
// The central verify_components.py still verifies actual blob bytes and source
// coverage. This report resolves ownership and graph from that canonical lock.
func ciResolve(lock ciLock,c ciContract, workflows map[string]bool, plans map[string][]pipelineTask)(map[string]ciLockComponent,map[string]string,map[string]ciComponent,error){
 if lock.Schema!=1||lock.Layout!="local_snapshot"||len(lock.Components)==0{return nil,nil,nil,fmt.Errorf("invalid canonical component lock")}
 if c.Schema!=1||c.Scope!="diagnostic_only"||c.ExecutionAuthorized==nil||*c.ExecutionAuthorized||c.FullCleanRequired==nil||!*c.FullCleanRequired||c.OwnershipSource!="components.lock.json"||c.UnknownChange!="full"{return nil,nil,nil,fmt.Errorf("unsafe component CI contract policy")}
 full,err:=ciSet(c.FullWorkflows,workflows);if err!=nil||len(full)!=len(workflows){return nil,nil,nil,fmt.Errorf("full workflow inventory must match repository workflows")}
 components:=map[string]ciLockComponent{};owners:=map[string]string{}
 for _,v:=range lock.Components {
  if !identifier.MatchString(v.ID)||!ciVersion.MatchString(v.Version)||v.Contract!=1||v.Source.Kind!="local"||!exactCommit.MatchString(v.Source.BaseCommit)||len(v.Files)==0{return nil,nil,nil,fmt.Errorf("invalid component %q",v.ID)}
  if _,ok:=components[v.ID];ok{return nil,nil,nil,fmt.Errorf("duplicate component %q",v.ID)}
  components[v.ID]=v
  for p,sha:=range v.Files {if !impactPath(p)||!exactCommit.MatchString(sha)||owners[p]!=""{return nil,nil,nil,fmt.Errorf("invalid or duplicate owner for %q",p)};owners[p]=v.ID}
 }
 visiting:=map[string]bool{};done:=map[string]bool{}
 var visit func(string)error
 visit=func(id string)error{
  if visiting[id]{return fmt.Errorf("component cycle at %s",id)}
  if done[id]{return nil}
  v,ok:=components[id];if !ok{return fmt.Errorf("unknown component %s",id)}
  visiting[id]=true
  for dep,version:=range v.Dependencies{
   d,ok:=components[dep];if !ok||d.Version!=version{return fmt.Errorf("unknown or incompatible dependency %s -> %s@%s",id,dep,version)}
   if err:=visit(dep);err!=nil{return err}
  }
  visiting[id]=false;done[id]=true;return nil
 }
 for id:=range components{if err:=visit(id);err!=nil{return nil,nil,nil,err}}
 knownTasks:=map[string]bool{}
 for _,tasks:=range plans {ordered,err:=sortTasks(tasks);if err!=nil{return nil,nil,nil,err};for _,t:=range ordered{knownTasks[t.ID]=true}}
 byID:=map[string]ciComponent{};covered:=map[string]bool{}
 for _,v:=range c.Components {
  if _,ok:=components[v.ID];!ok{return nil,nil,nil,fmt.Errorf("unknown production owner %s",v.ID)}
  if _,ok:=byID[v.ID];ok{return nil,nil,nil,fmt.Errorf("duplicate CI component %s",v.ID)}
  if _,err:=ciSet(v.Workflows,full);err!=nil{return nil,nil,nil,err}
  if _,err:=ciSet(v.Tasks,knownTasks);err!=nil{return nil,nil,nil,err}
  for _,id:=range v.Tasks{covered[id]=true};byID[v.ID]=v
 }
 if len(byID)!=len(components)||len(covered)!=len(knownTasks){return nil,nil,nil,fmt.Errorf("incomplete component or DAG task inventory")}
 if c.Research.ID!="weather"||c.Research.PathPrefix!="weather-studio/"||c.Research.Workflow!="weather-studio.yml"||!full[c.Research.Workflow]{return nil,nil,nil,fmt.Errorf("invalid isolated research contract")}
 if _,ok:=components[c.Research.ID];ok{return nil,nil,nil,fmt.Errorf("research cannot be a production lock component")}
 for p:=range owners{if strings.HasPrefix(p,c.Research.PathPrefix){return nil,nil,nil,fmt.Errorf("research source owned by production lock: %s",p)}}
 return components,owners,byID,nil
}
func ciBuildImpact(lock ciLock,c ciContract,workflows map[string]bool,plans map[string][]pipelineTask,profile string,changed []string)(ciComponentImpact,error){
 r:=emptyCIImpact()
 r.FullWorkflows=ciSortedKeys(workflows)
 components,owners,byID,err:=ciResolve(lock,c,workflows,plans);if err!=nil{return r,err}
 current,ok:=plans[profile];if !ok{return r,fmt.Errorf("unknown current task profile %q",profile)}
 direct:=map[string]bool{};affected:=map[string]bool{};hints:=map[string]bool{};tasks:=map[string]bool{}
 for _,p:=range changed{
  if !impactPath(p){return r,fmt.Errorf("invalid changed path %q",p)}
  if id,ok:=owners[p];ok{r.ChangedOwners[p]=id;direct[id]=true;affected[id]=true}
  if impactGlobal(p)||p=="docs/examples/component-ci-contract.json"{r.SharedPaths=append(r.SharedPaths,p);continue}
  if owners[p]!=""{continue}
  if strings.HasPrefix(p,c.Research.PathPrefix){r.ResearchAffected=true;hints[c.Research.Workflow]=true;continue}
  r.UnknownPaths=append(r.UnknownPaths,p)
 }
 // Reverse transitive closure: a consumer is impacted by any changed supplier.
 for again:=true;again; {
  again=false
  for id,v:=range components{if affected[id]{continue};for dep:=range v.Dependencies{if affected[dep]{affected[id]=true;again=true;break}}}
 }
 for _,id:=range ciSortedKeys(affected){
  v:=components[id]
  r.AffectedComponents=append(r.AffectedComponents,ciImpactComponent{ID:id,Version:v.Version,Direct:direct[id],Dependencies:v.Dependencies})
  for _,w:=range byID[id].Workflows{hints[w]=true}
  for _,task:=range byID[id].Tasks{tasks[task]=true}
 }
 r.KnownWorkflowHints=ciSortedKeys(hints)
 // Hints only; authoritative task dependencies, inputs and outputs come from
 // pipeline plan, and its affected report still requires full clean execution.
 for _,t:=range current{if tasks[t.ID]{r.KnownTaskHints=append(r.KnownTaskHints,t.ID)}}
 sort.Strings(r.UnknownPaths);sort.Strings(r.SharedPaths)
 r.ContractValid=true
 return r,nil
}
func componentImpact(root string,a Asset,profile string,changed []string) ciComponentImpact {
 r:=emptyCIImpact()
 // Enumerate the actual workflow files; a newly added workflow invalidates an
 // outdated contract instead of silently vanishing from the full inventory.
 dir:=filepath.Join(root,".github/workflows")
 entries,err:=os.ReadDir(dir);if err!=nil{r.Error=err.Error();return r}
 workflows:=map[string]bool{}
 for _,e:=range entries{
  if strings.HasSuffix(e.Name(),".yml")||strings.HasSuffix(e.Name(),".yaml"){
   if _,err:=inside(root,".github/workflows/"+e.Name());err!=nil{r.Error=err.Error();return r}
   workflows[e.Name()]=true
  }
 }
 r.FullWorkflows=ciSortedKeys(workflows)
 var lock ciLock;var c ciContract
 if err:=readJSON(filepath.Join(root,"components.lock.json"),&lock);err!=nil{r.Error=err.Error();return r}
 if err:=readJSON(filepath.Join(root,"docs/examples/component-ci-contract.json"),&c);err!=nil{r.Error=err.Error();return r}
 plans:=map[string][]pipelineTask{}
 for _,mode:=range []string{"fast","art","engine","review","lighting","definition"}{
  ts,err:=pipelineTasks(root,mode,a);if err!=nil{r.Error=err.Error();return r}
  ts,err=sortTasks(ts);if err!=nil{r.Error=err.Error();return r}
  plans[mode]=ts
 }
 r,err=ciBuildImpact(lock,c,workflows,plans,profile,changed)
 if err!=nil{r.ContractValid=false;r.Error=err.Error()}
 return r
}
