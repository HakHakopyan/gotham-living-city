package main

import (
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "os/exec"
 "path/filepath"
 "reflect"
 "regexp"
 "strconv"
 "strings"
)

type moduleUnit struct {
 ID string `json:"id"`
 Owner string `json:"owner"`
 Version string `json:"version"`
 Files []string `json:"files"`
 Dependencies map[string]string `json:"dependencies"`
 Task string `json:"task,omitempty"`
}
type moduleCatalog struct {
 Schema int `json:"schema"`
 Units []moduleUnit `json:"units"`
}
type moduleIdentity struct {
 Version string `json:"version"`
 Source map[string]string `json:"source_pins"`
 Dependencies map[string]string `json:"dependencies"`
 Task string `json:"task,omitempty"`
}
var moduleID=regexp.MustCompile(`^[a-z][a-z0-9_]*[.][a-z][a-z0-9_]*$`)
func moduleIdentities(lock ciLock, cat moduleCatalog, known map[string]bool)(map[string]moduleIdentity,error){
 if cat.Schema!=1||len(cat.Units)==0{return nil,fmt.Errorf("invalid module catalog")}
 owners:=map[string]ciLockComponent{}; all:=map[string]string{}
 for _,c:=range lock.Components{owners[c.ID]=c;for p:=range c.Files{if all[p]!=""{return nil,fmt.Errorf("duplicate canonical file %s",p)};all[p]=c.ID}}
 units:=map[string]moduleUnit{}; seen:=map[string]bool{}; out:=map[string]moduleIdentity{}
 for _,u:=range cat.Units{
  c,ok:=owners[u.Owner];if !ok||!moduleID.MatchString(u.ID)||!strings.HasPrefix(u.ID,u.Owner+".")||!ciVersion.MatchString(u.Version)||len(u.Files)==0||units[u.ID].ID!=""||u.Dependencies==nil{return nil,fmt.Errorf("invalid unit %s",u.ID)}
  if u.Task!=""&&known!=nil&&!known[u.Task]{return nil,fmt.Errorf("unknown DAG task %s",u.Task)}
  units[u.ID]=u; pins:=map[string]string{}
  for _,p:=range u.Files{if seen[p]||all[p]!=u.Owner{return nil,fmt.Errorf("invalid or duplicate unit file %s",p)};seen[p]=true;pins[p]=c.Files[p]}
  out[u.ID]=moduleIdentity{u.Version,pins,u.Dependencies,u.Task}
 }
 if len(seen)!=len(all){return nil,fmt.Errorf("incomplete unit file coverage")}
 visiting:=map[string]bool{};done:=map[string]bool{}
 var visit func(string)error
 visit=func(id string)error{
  if visiting[id]{return fmt.Errorf("unit cycle %s",id)};if done[id]{return nil};visiting[id]=true
  u:=units[id];for dep,v:=range u.Dependencies{d,ok:=units[dep];if !ok||d.Version!=v{return fmt.Errorf("invalid unit dependency %s -> %s",id,dep)}
   if d.Owner!=u.Owner&&owners[u.Owner].Dependencies[d.Owner]==""{return fmt.Errorf("undeclared parent dependency %s -> %s",id,dep)}
   if err:=visit(dep);err!=nil{return err}}
  visiting[id]=false;done[id]=true;return nil
 }
 for id:=range units{if err:=visit(id);err!=nil{return nil,err}}
 return out,nil
}
func versionGreater(a,b string)bool{
 if !ciVersion.MatchString(a)||!ciVersion.MatchString(b){return false}
 x,y:=strings.Split(a,"."),strings.Split(b,".")
 for i:=range x{av,e:=strconv.ParseUint(x[i],10,64);bv,f:=strconv.ParseUint(y[i],10,64);if e!=nil||f!=nil{return false};if av!=bv{return av>bv}}
 return false
}
func requireModuleBumps(before,after map[string]moduleIdentity)error{
 for id,a:=range before{b,ok:=after[id];if !ok{return fmt.Errorf("unit removed without migration: %s",id)}
  if a.Version!=b.Version&&!versionGreater(b.Version,a.Version){return fmt.Errorf("unit version regression: %s",id)}
  if !reflect.DeepEqual(a,b)&&!versionGreater(b.Version,a.Version){return fmt.Errorf("unit %s changed without version bump",id)}
 };return nil
}
func moduleKeys(units map[string]moduleIdentity)map[string]string{
 result:=map[string]string{}
 var key func(string)string
 key=func(id string)string{if result[id]!=""{return result[id]};u:=units[id];deps:=map[string]string{};for d:=range u.Dependencies{deps[d]=key(d)}
  raw,_:=json.Marshal(struct{Schema int;ID string;Unit moduleIdentity;DependencyKeys map[string]string}{1,id,u,deps});h:=sha256.Sum256(raw);result[id]=hex.EncodeToString(h[:]);return result[id]}
 for id:=range units{key(id)};return result
}
func modulePlan(root string,a Asset,base string)(any,error){
 var l ciLock;var c moduleCatalog
 if err:=readJSON(filepath.Join(root,"components.lock.json"),&l);err!=nil{return nil,err}
 if err:=readJSON(filepath.Join(root,"docs/examples/submodules.lock.json"),&c);err!=nil{return nil,err}
 known:=map[string]bool{};for _,p:=range []string{"fast","art","engine","review","lighting","definition"}{ts,e:=pipelineTasks(root,p,a);if e!=nil{return nil,e};for _,t:=range ts{known[t.ID]=true}}
 now,e:=moduleIdentities(l,c,known);if e!=nil{return nil,e}
 current:=moduleKeys(now);changed:=map[string]bool{};status:="bootstrap"
 if !exactCommit.MatchString(base){return nil,fmt.Errorf("exact baseline SHA required")}
 git:=func(args ...string)([]byte,error){cmd:=exec.Command("git",args...);cmd.Dir=root;return cmd.Output()}
 if _,e=git("merge-base","--is-ancestor",base,"HEAD");e!=nil{return nil,fmt.Errorf("missing/nonancestor baseline")}
 raw,e:=git("show",base+":components.lock.json");if e!=nil{return nil,e};var prev ciLock;if e=json.Unmarshal(raw,&prev);e!=nil{return nil,e}
 beforeOwners:=map[string]ciLockComponent{};for _,v:=range prev.Components{beforeOwners[v.ID]=v}
 for _,v:=range l.Components{if b,ok:=beforeOwners[v.ID];ok{
   if v.Version!=b.Version&&!versionGreater(v.Version,b.Version){return nil,fmt.Errorf("component version regression %s",v.ID)}
   if (!reflect.DeepEqual(v.Files,b.Files)||!reflect.DeepEqual(v.Dependencies,b.Dependencies)||v.Contract!=b.Contract)&&!versionGreater(v.Version,b.Version){return nil,fmt.Errorf("component %s changed without version bump",v.ID)}
 }}
 paths,e:=git("ls-tree","--name-only",base,"docs/examples/submodules.lock.json");if e!=nil{return nil,e}
 if strings.TrimSpace(string(paths))!=""{
   raw,e=git("show",base+":docs/examples/submodules.lock.json");if e!=nil{return nil,e};var prior moduleCatalog;if e=json.Unmarshal(raw,&prior);e!=nil{return nil,e}
   old,e:=moduleIdentities(prev,prior,nil);if e!=nil{return nil,e};if e=requireModuleBumps(old,now);e!=nil{return nil,e}
   oldKeys:=moduleKeys(old);for id,k:=range current{if oldKeys[id]!=k{changed[id]=true}}
   parent:=map[string]string{};for _,u:=range c.Units{parent[u.ID]=u.Owner}
   for _,v:=range l.Components{for id:=range changed{if parent[id]==v.ID{if b,ok:=beforeOwners[v.ID];ok&&!versionGreater(v.Version,b.Version){return nil,fmt.Errorf("parent %s changed through %s without version bump",v.ID,id)}}}}
   status="compared"
 }
 if status=="bootstrap"{for id:=range now{changed[id]=true}}
 return map[string]any{"schema":1,"scope":"diagnostic_only","execution_authorized":false,"full_clean_required":true,"baseline_status":status,"source_keys":current,"affected":ciSortedKeys(changed),"units":now},nil
}
