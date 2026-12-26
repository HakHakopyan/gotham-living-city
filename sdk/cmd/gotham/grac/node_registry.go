package grac

import(
 "bytes"
 "context"
 "encoding/json"
 "errors"
 "fmt"
 "io"
 "os"
 "os/exec"
 "path/filepath"
 "reflect"
 "regexp"
 "strings"
 "sync"
 "time"
)

// NodeRegistry is an immutable per-recipe transport. ErrMiss alone permits
// local compilation; corrupt or unavailable remote state blocks reuse.
type NodeRegistry interface{
 Pull(Key)(Artifact,error)
 Publish(Artifact)error
}
type RegistryStore struct{
 local Store
 plan Plan
 remote NodeRegistry
 mu sync.Mutex
 misses map[Key]bool
}
func NewRegistryStore(local Store,p Plan,remote NodeRegistry)*RegistryStore{
 return &RegistryStore{local:local,plan:p,remote:remote,misses:map[Key]bool{}}
}
func validateNode(p Plan,a Artifact,k Key)error{
 r:=a.Record;recipe,ok:=p.Nodes[k]
 if !ok||!recordOK(r)||r.Key!=k||r.Output!=recipe.Output||r.Size!=len(a.Data)||digest(a.Data)!=r.Digest||len(r.Dependencies)!=len(recipe.Edges){return fmt.Errorf("invalid registry node")}
 computed,e:=RecipeKey(recipe);if e!=nil||computed!=k{return fmt.Errorf("registry recipe mismatch")}
 for i,d:=range r.Dependencies{if d.Key!=recipe.Edges[i].Key{return fmt.Errorf("registry dependency mismatch")}}
 if r.Output=="prepared"{if _,e=decodePrepared(a.Data);e!=nil{return e}}
 if r.Output=="mesh"{if _,e=DecodeMesh(a.Data);e!=nil{return e}}
 return nil
}
func (s *RegistryStore) Lookup(k Key)(Record,error){
 s.mu.Lock();defer s.mu.Unlock()
 return s.lookup(k,map[Key]bool{},0)
}
func (s *RegistryStore) lookup(k Key,active map[Key]bool,depth int)(Record,error){
 if depth>256||active[k]{return Record{},errors.Join(ErrQuarantine,fmt.Errorf("registry cycle/depth"))}
 if r,e:=s.local.Lookup(k);e==nil{return r,nil}else if !errors.Is(e,ErrMiss){return r,errors.Join(ErrQuarantine,e)}
 if s.misses[k]{return Record{},ErrMiss}
 a,e:=s.remote.Pull(k);if errors.Is(e,ErrMiss){s.misses[k]=true;return Record{},ErrMiss}
 if e!=nil{return Record{},errors.Join(ErrQuarantine,e)}
 if e=validateNode(s.plan,a,k);e!=nil{return Record{},errors.Join(ErrQuarantine,e)}
 active[k]=true;defer delete(active,k)
 for _,d:=range a.Record.Dependencies{
  child,e:=s.lookup(d.Key,active,depth+1)
  if e!=nil||child.Digest!=d.Digest{return Record{},errors.Join(ErrQuarantine,fmt.Errorf("registry closure missing or inconsistent: %s",d.Key),e)}
 }
 if e=s.local.Commit(a);e!=nil{return Record{},errors.Join(ErrQuarantine,e)}
 return a.Record,nil
}
func (s *RegistryStore) Load(r Record)([]byte,error){return s.local.Load(r)}
func (s *RegistryStore) Commit(a Artifact)error{return s.local.Commit(a)}

// PublishRegistry publishes dependencies first. The remote interface is called
// only by an explicit producer, never by ordinary builder cache misses.
func PublishRegistry(s Store,p Plan,remote NodeRegistry)error{
 done,active:=map[Key]bool{},map[Key]bool{}
 var visit func(Key,int)error
 visit=func(k Key,depth int)error{
  if depth>256||active[k]{return fmt.Errorf("registry publication cycle/depth")};if done[k]{return nil}
  active[k]=true;defer delete(active,k)
  r,e:=s.Lookup(k);if e!=nil{return e};b,e:=s.Load(r);if e!=nil{return e}
  a:=Artifact{r,b};if e=validateNode(p,a,k);e!=nil{return e}
  for _,d:=range r.Dependencies{if e=visit(d.Key,depth+1);e!=nil{return e};child,e:=s.Lookup(d.Key);if e!=nil||child.Digest!=d.Digest{return fmt.Errorf("publication dependency digest mismatch")}}
  if e=remote.Publish(a);e!=nil{return e};done[k]=true;return nil
 }
 for _,k:=range p.Roots{if e:=visit(k,0);e!=nil{return e}}
 return nil
}
// Pinned is an exact immutable closure for a strict restore, never an alias.
type OCIRegistry struct{}
type PinnedOCIRegistry struct{Pinned map[Key]string}
func ValidateRegistryPins(p Plan,pins map[Key]string)error{
 if len(p.Nodes)==0||len(pins)!=len(p.Nodes){return fmt.Errorf("registry pin closure mismatch")}
 for k:=range p.Nodes{if !valid(k)||!ociDigest.MatchString(pins[k]){return fmt.Errorf("missing or invalid registry digest: %s",k)}}
 return nil
}
type nodeManifest struct{Schema int `json:"schema"`;Producer Provenance `json:"producer"`;Record Record `json:"record"`}
const nodeRepository="ghcr.io/hakhakopyan/gotham-living-city-grac"
var ociDigest=regexp.MustCompile("^sha256:[0-9a-f]{64}$")
func trustedNode(p Provenance)bool{
 return p.Repository=="HakHakopyan/gotham-living-city"&&p.Ref=="refs/heads/feature/component-integration"&&regexp.MustCompile("^[0-9a-f]{40}$").MatchString(p.Checkout)&&regexp.MustCompile("^[1-9][0-9]*$").MatchString(p.Run)&&regexp.MustCompile("^[1-9][0-9]*$").MatchString(p.Attempt)
}
func oras(dir string,args ...string)(string,error){
 ctx,cancel:=context.WithTimeout(context.Background(),90*time.Second);defer cancel()
 cmd:=exec.CommandContext(ctx,"oras",args...);if dir!=""{cmd.Dir=dir}
 out,e:=cmd.CombinedOutput();if e!=nil{return "",fmt.Errorf("oras %s: %w: %s",args[0],e,strings.TrimSpace(string(out)))};return strings.TrimSpace(string(out)),nil
}
func resolveNode(ref string)(string,error){
 d,e:=oras("","resolve",ref)
 if e!=nil{
  msg:=strings.ToLower(e.Error())
  // Only explicit registry not-found responses are cache misses. Auth,
  // timeout and other transport errors are never hidden by a rebuild.
  if strings.Contains(msg,"manifest unknown")||strings.HasSuffix(msg,": not found")||strings.Contains(msg,"404 not found"){return "",ErrMiss}
  return "",e
 }
 if !ociDigest.MatchString(d){return "",fmt.Errorf("invalid OCI digest")};return d,nil
}
func pullNode(k Key,d string)(Artifact,error){
 if !valid(k)||!ociDigest.MatchString(d){return Artifact{},fmt.Errorf("invalid registry locator")}
 dir,e:=os.MkdirTemp("","grac-node-pull-");if e!=nil{return Artifact{},e};defer os.RemoveAll(dir)
 if _,e=oras("","pull",nodeRepository+"@"+d,"-o",dir);e!=nil{return Artifact{},e}
 entries,e:=os.ReadDir(dir);if e!=nil||len(entries)!=2{return Artifact{},fmt.Errorf("invalid node inventory")}
 for _,f:=range entries{if !f.Type().IsRegular()||f.Name()!="manifest.json"&&f.Name()!="payload.bin"{return Artifact{},fmt.Errorf("unsafe node inventory")}}
 b,e:=readRegular(filepath.Join(dir,"manifest.json"),16<<20);if e!=nil{return Artifact{},e}
 var m nodeManifest;dec:=json.NewDecoder(bytes.NewReader(b));dec.DisallowUnknownFields()
 if e=dec.Decode(&m);e!=nil{return Artifact{},e};if e=dec.Decode(new(any));e!=io.EOF{return Artifact{},fmt.Errorf("trailing node manifest")}
 if m.Schema!=1||!trustedNode(m.Producer)||!recordOK(m.Record)||m.Record.Key!=k{return Artifact{},fmt.Errorf("invalid registry node provenance/record")}
 data,e:=readRegular(filepath.Join(dir,"payload.bin"),MaxPayload);if e!=nil{return Artifact{},e}
 if len(data)!=m.Record.Size||digest(data)!=m.Record.Digest{return Artifact{},fmt.Errorf("registry payload hash mismatch")}
 return Artifact{m.Record,data},nil
}
func (r PinnedOCIRegistry) Pull(k Key)(Artifact,error){
 if !valid(k){return Artifact{},fmt.Errorf("invalid registry key")}
 d,ok:=r.Pinned[k];if !ok||!ociDigest.MatchString(d){return Artifact{},fmt.Errorf("missing or invalid immutable registry pin")}
 a,e:=pullNode(k,d);if e==nil{fmt.Fprintf(os.Stderr,"GRAC_NODE_PINNED key=%s digest=%s\n",k,d)};return a,e
}
func (PinnedOCIRegistry) Publish(Artifact)error{return fmt.Errorf("pinned registry is read-only")}
func (OCIRegistry) Pull(k Key)(Artifact,error){
 if !valid(k){return Artifact{},fmt.Errorf("invalid registry key")}
 d,e:=resolveNode(nodeRepository+":key-"+string(k));if e!=nil{return Artifact{},e};a,e:=pullNode(k,d);if e==nil{fmt.Fprintf(os.Stderr,"GRAC_NODE_REUSED key=%s digest=%s\n",k,d)};return a,e
}
func (r OCIRegistry) Publish(a Artifact)error{
 p:=Provenance{Repository:os.Getenv("GITHUB_REPOSITORY"),Ref:os.Getenv("GITHUB_REF"),Checkout:os.Getenv("GITHUB_SHA"),Run:os.Getenv("GITHUB_RUN_ID"),Attempt:os.Getenv("GITHUB_RUN_ATTEMPT")}
 if !trustedNode(p)||!recordOK(a.Record)||a.Record.Size!=len(a.Data)||digest(a.Data)!=a.Record.Digest{return fmt.Errorf("untrusted producer or invalid node")}
 k:=a.Record.Key
 if old,e:=r.Pull(k);e==nil{if !reflect.DeepEqual(old.Record,a.Record)||!bytes.Equal(old.Data,a.Data){return fmt.Errorf("immutable registry key conflict")};return nil}else if !errors.Is(e,ErrMiss){return e}
 dir,e:=os.MkdirTemp("","grac-node-publish-");if e!=nil{return e};defer os.RemoveAll(dir)
 b,e:=json.Marshal(nodeManifest{1,p,a.Record});if e!=nil{return e}
 if e=os.WriteFile(filepath.Join(dir,"manifest.json"),b,0600);e!=nil{return e}
 if e=os.WriteFile(filepath.Join(dir,"payload.bin"),a.Data,0600);e!=nil{return e}
 tag:="ci-"+p.Run+"-"+p.Attempt+"-"+string(k)
 if _,e=oras(dir,"push",nodeRepository+":"+tag,"--artifact-type","application/vnd.gotham.grac.node.v1","--annotation","org.opencontainers.image.source=https://github.com/"+p.Repository,"manifest.json:application/json","payload.bin:application/octet-stream");e!=nil{return e}
 d,e:=resolveNode(nodeRepository+":"+tag);if e!=nil{return e}
 restored,e:=pullNode(k,d);if e!=nil{return e}
 if !reflect.DeepEqual(restored.Record,a.Record)||!bytes.Equal(restored.Data,a.Data){return fmt.Errorf("registry roundtrip mismatch")}
 // Trusted publishers share a workflow concurrency group. Recheck alias
 // before publishing, never overwrite a conflicting immutable recipe.
 if old,e:=r.Pull(k);e==nil{if !reflect.DeepEqual(old.Record,a.Record)||!bytes.Equal(old.Data,a.Data){return fmt.Errorf("registry alias conflict")};return nil}else if !errors.Is(e,ErrMiss){return e}
 if _,e=oras("","tag",nodeRepository+"@"+d,"key-"+string(k));e!=nil{return e}
 actual,e:=resolveNode(nodeRepository+":key-"+string(k));if e!=nil||actual!=d{return fmt.Errorf("registry alias verification failed: %v",e)}
 return nil
}
