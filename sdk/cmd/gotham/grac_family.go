package main

// One bounded family scheduler: shared geometry DAG and independent
// material variants. The existing immutable producer remains the authority.
import (
 "context"
 "crypto/sha1"
 "encoding/json"
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "regexp"
 "runtime"
 "sort"
 "strconv"
 "strings"
 "sync"
 "sync/atomic"
 "time"

 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

type familyItem struct {
 Name string `json:"name"`
 Ref string `json:"ref"`
 Appearance string `json:"appearance"`
}
type familyRequest struct{
 Schema int `json:"schema"`
 Concept string `json:"concept"`
 Catalog string `json:"catalog"`
 Assets []familyItem `json:"assets"`
}
type familyPin struct{
 Path string `json:"path"`
 Ref string `json:"ref"`
 Blob string `json:"git_blob"`
}
type familyPassport struct{
 ID string `json:"id"`
 Kind string `json:"kind"`
 Concept string `json:"concept"`
 Status string `json:"status"`
 Definition familyPin `json:"definition"`
 Appearance familyPin `json:"appearance"`
}
var familyName=regexp.MustCompile("^[a-z][a-z0-9_-]{0,47}$")
func familyValidate(q familyRequest)error{
 if q.Schema!=1||q.Concept==""||q.Catalog==""||len(q.Assets)==0||len(q.Assets)>64{return fmt.Errorf("invalid family request")}
 names,refs:=map[string]bool{},map[string]bool{}
 for _,a:=range q.Assets{
  if !familyName.MatchString(a.Name)||names[a.Name]||a.Ref==""||refs[a.Ref]||a.Appearance==""{return fmt.Errorf("duplicate or invalid family item %s",a.Name)}
  names[a.Name]=true;refs[a.Ref]=true
 }
 return nil
}
func familyBlob(raw []byte)string{
 h:=sha1.New();fmt.Fprintf(h,"blob %d%c",len(raw),0);h.Write(raw);return fmt.Sprintf("%x",h.Sum(nil))
}
func familyRead(root,rel string,limit int64)([]byte,error){p,e:=inside(root,rel);if e!=nil{return nil,e};return nativeRead(p,limit)}
func familyLoad(root,path string)(familyRequest,error){
 return familyLoadWithRegistry(root,path,"docs/examples/concept-lock-v1.json","docs/examples/asset-art-passports.json")
}
func familyLoadWithRegistry(root,path,conceptPath,registryPath string)(familyRequest,error){
 var q familyRequest
 raw,e:=familyRead(root,path,1<<20);if e!=nil{return q,e}
 if e=json.Unmarshal(raw,&q);e!=nil{return q,e};if e=familyValidate(q);e!=nil{return q,e}
 c,e:=familyRead(root,conceptPath,1<<20);if e!=nil{return q,e}
 var concept struct{ID string `json:"id"`}
 if e=json.Unmarshal(c,&concept);e!=nil||concept.ID!=q.Concept{return q,fmt.Errorf("wrong family concept")}
 r,e:=familyRead(root,registryPath,2<<20);if e!=nil{return q,e}
 var registry struct{Concept string `json:"concept"`;Assets []familyPassport `json:"assets"`}
 if e=json.Unmarshal(r,&registry);e!=nil||registry.Concept!=q.Concept{return q,fmt.Errorf("wrong passport concept")}
 catalog,e:=familyRead(root,q.Catalog,8<<20);if e!=nil{return q,e};catalogHash:=familyBlob(catalog)
 passports:=map[string]familyPassport{};for _,p:=range registry.Assets{if _,ok:=passports[p.ID];ok{return q,fmt.Errorf("duplicate art passport")};passports[p.ID]=p}
 for _,a:=range q.Assets{
  p,ok:=passports[a.Ref]
  if !ok||p.Definition.Ref!=a.Ref||p.Concept!=q.Concept||p.Definition.Path!=q.Catalog||p.Definition.Blob!=catalogHash||p.Appearance.Path!=a.Appearance||(p.Status!="REWORK"&&p.Status!="ACCEPTED"){return q,fmt.Errorf("unregistered or stale family asset %s",a.Ref)}
  ap,e:=familyRead(root,a.Appearance,1<<20);if e!=nil{return q,e}
  if familyBlob(ap)!=p.Appearance.Blob{return q,fmt.Errorf("stale appearance %s",a.Ref)}
  var v struct{Ref string `json:"asset_ref"`}
  if e=json.Unmarshal(ap,&v);e!=nil||v.Ref!=a.Ref{return q,fmt.Errorf("appearance ref mismatch")}
 }
 return q,nil
}
type familyJob func(context.Context)error
// No nested pools: each material job uses one native worker. Stop scheduling
// on first failure; wait for every started worker before cleaning outputs.
func familyPool(ctx context.Context,workers int,jobs []familyJob)(int,error){
 if workers<1||workers>8{return 0,fmt.Errorf("family worker limit 1–8")}
 ctx,cancel:=context.WithCancel(ctx);defer cancel()
 var wg sync.WaitGroup;var once sync.Once;var first error;var active,peak int32
 queue:=make(chan familyJob)
 for i:=0;i<workers;i++{wg.Add(1);go func(){defer wg.Done();for job:=range queue{
  if ctx.Err()!=nil{return}
  n:=atomic.AddInt32(&active,1);for{old:=atomic.LoadInt32(&peak);if n<=old||atomic.CompareAndSwapInt32(&peak,old,n){break}}
  e:=job(ctx);atomic.AddInt32(&active,-1)
  if e!=nil{once.Do(func(){first=e;cancel()});return}
 }}()}
send:
 for _,job:=range jobs{select{case <-ctx.Done():break send;case queue<-job:}}
 close(queue);wg.Wait()
 if first!=nil{return int(peak),first};return int(peak),ctx.Err()
}
type familyGeometry struct{
 Digest string
 Key grac.Key
 Faces int
}
type familyVariant struct{
 Mode string
 WallMS int64
 Record nativeBakeRecord
 Cache json.RawMessage
}
type familyReceipt struct{
 Schema int `json:"schema"`
 Scope string `json:"scope"`
 Producer string `json:"producer"`
 MeshSHA string `json:"mesh_sha256"`
 AppearanceSHA string `json:"appearance_sha256"`
 Variants map[string]nativeBakeRecord `json:"variants"`
 Cache map[string]json.RawMessage `json:"cache"`
 Timing map[string]any `json:"timing"`
}
func familyMaterialJob(ctx context.Context,root,exe,cache,dir,ap,mode string)(familyVariant,error){
 result:=familyVariant{Mode:mode}
 started:=time.Now();task:=filepath.Join(dir,".task-"+mode)
 // Reuse the canonical command unchanged (including its producer identity).
 cmd:=exec.CommandContext(ctx,exe,"material-bake",filepath.Join(dir,"preview","mesh.json"),ap,cache,task,mode,"1")
 cmd.Dir=root
 for _,v:=range os.Environ(){if !strings.HasPrefix(v,"GOMAXPROCS="){cmd.Env=append(cmd.Env,v)}}
 cmd.Env=append(cmd.Env,"GOMAXPROCS=1")
 log,e:=cmd.CombinedOutput();if e!=nil{return result,fmt.Errorf("material %s/%s: %w: %s",filepath.Base(dir),mode,e,log)}
 raw,e:=nativeRead(filepath.Join(task,"receipt.json"),1<<20);if e!=nil{return result,e}
 var r familyReceipt
 if e=json.Unmarshal(raw,&r);e!=nil{return result,e}
 if r.Producer!="native-go-v1"||len(r.Variants)!=1||len(r.Cache)!=1{return result,fmt.Errorf("invalid single variant receipt")}
 v,ok:=r.Variants[mode];if !ok||v.PreparedSHA==""||v.Aged!=(mode=="aged")||len(r.Cache[mode])==0{return result,fmt.Errorf("missing variant receipt")}
 if !regexp.MustCompile("^[a-f0-9]{64}$").MatchString(v.PreparedSHA){return result,fmt.Errorf("invalid prepared digest")}
 leaf,e:=nativeRead(filepath.Join(task,"prepared-input",v.PreparedSHA+".json"),nativeBakeLimit);if e!=nil||nativeSHA(leaf)!=v.PreparedSHA{return result,fmt.Errorf("invalid prepared leaf")}
 baked:=filepath.Join(dir,"baked")
 if e=os.Rename(filepath.Join(task,mode),filepath.Join(baked,mode));e!=nil{return result,e}
 // Single-mode tasks publish disjoint files; merge prepared inputs after
 // the whole pool joins so identical leaves never race.
 if e=os.Rename(filepath.Join(task,"prepared-input"),filepath.Join(baked,".inputs-"+mode));e!=nil{return result,e}
 if e=os.RemoveAll(task);e!=nil{return result,e}
 result.WallMS=time.Since(started).Milliseconds();result.Record=v;result.Cache=r.Cache[mode];return result,nil
}
func familyCLI(root string,args []string)error{
 if len(args)!=6&&len(args)!=7{return fmt.Errorf("usage: gotham author-family REQUEST RAW_CAS BAKE_CAS NEW_OUT draft|aged|both WORKERS [NAME,NAME]")}
 requested,e:=strconv.Atoi(args[5]);if e!=nil||requested<1||requested>8{return fmt.Errorf("family workers must be 1–8")}
 mode:=args[4];modes:=[]string{};switch mode{case "draft":case "aged":modes=[]string{"aged"};case "both":modes=[]string{"aged","clean"};default:return fmt.Errorf("invalid family mode")}
 workers:=requested;if workers>runtime.GOMAXPROCS(0){workers=runtime.GOMAXPROCS(0)};if workers>4{workers=4} // memory bound for full-size atlases
 q,e:=familyLoad(root,args[0]);if e!=nil{return e}
 if len(args)==7{q,e=familySelect(q,args[6]);if e!=nil{return e}}
 plan,e:=authorPlan(root,q.Catalog);if e!=nil{return e};for _,a:=range q.Assets{if _,ok:=plan.Refs[worlddefinition.AssetRef(a.Ref)];!ok{return fmt.Errorf("unknown family root %s",a.Ref)}}
 rawCAS,e:=filepath.Abs(args[1]);if e!=nil{return e};store,e:=grac.OpenCAS(rawCAS);if e!=nil{return e}
 cache,e:=filepath.Abs(args[2]);if e!=nil{return e}
 out,e:=filepath.Abs(args[3]);if e!=nil{return e}
 for _,p:=range []string{rawCAS,cache}{rel,e:=filepath.Rel(p,out);if e!=nil||rel=="."||rel!=".."&&!strings.HasPrefix(rel,".."+string(os.PathSeparator)){return fmt.Errorf("family output must be outside CAS")}}
 if e=os.Mkdir(out,0700);e!=nil{return e};success:=false;defer func(){if !success{os.RemoveAll(out)}}()
 started:=time.Now();ctx:=context.Background();builder:=grac.NewBuilder(plan,store,authorCompilers(),workers)
 geometry:=make([]familyGeometry,len(q.Assets));jobs:=[]familyJob{}
 for i,a:=range q.Assets{i,a:=i,a;jobs=append(jobs,func(ctx context.Context)error{
  start:=time.Now();key:=plan.Refs[worlddefinition.AssetRef(a.Ref)];item,e:=builder.Resolve(ctx,key);if e!=nil{return e}
  m,e:=grac.DecodeMesh(item.Data);if e!=nil{return e};if len(m.Faces)>previewMaxFaces||len(m.Faces)>1024{return fmt.Errorf("family face budget")}
  dir:=filepath.Join(out,a.Name,"preview");if e=os.MkdirAll(dir,0700);e!=nil{return e}
  if e=os.WriteFile(filepath.Join(dir,"mesh.json"),item.Data,0600);e!=nil{return e}
  if _,e=pvSheet(m,dir,false);e!=nil{return e};if _,e=pvSheet(m,dir,true);e!=nil{return e}
  lo,hi:=pvBounds(m);receipt:=map[string]any{"schema":1,"scope":"authoring_v2","asset_ref":a.Ref,"recipe_key":key,"mesh_sha256":item.Record.Digest,"faces":len(m.Faces),"vertices":len(m.Vertices),"size_m":inspectSize(lo,hi),"elapsed_ms":time.Since(start).Milliseconds()}
  b,e:=nativeJSON(receipt);if e!=nil{return e};if e=os.WriteFile(filepath.Join(dir,"author.json"),b,0600);e!=nil{return e}
  geometry[i]=familyGeometry{item.Record.Digest,key,len(m.Faces)};return nil
 })}
 geometryPeak,e:=familyPool(ctx,workers,jobs);if e!=nil{return e};geometryMS:=time.Since(started).Milliseconds()
 results:=make([][]familyVariant,len(q.Assets));materialPeak:=0;materialMS:=int64(0)
 if len(modes)>0{
  exe,e:=os.Executable();if e!=nil{return e};exe,e=filepath.Abs(exe);if e!=nil{return e}
  type task struct{i,j,cost int};tasks:=[]task{}
  for i,a:=range q.Assets{dir:=filepath.Join(out,a.Name,"baked","prepared-input");if e=os.MkdirAll(dir,0700);e!=nil{return e};results[i]=make([]familyVariant,len(modes));for j,v:=range modes{cost:=geometry[i].Faces;if v=="aged"{cost*=2};tasks=append(tasks,task{i,j,cost})}}
  // Larger and aged resources first; deterministic tie order. Small work
  // fills remaining capacity instead of waiting behind a large family.
  sort.SliceStable(tasks,func(i,j int)bool{return tasks[i].cost>tasks[j].cost})
  jobs=nil
  for _,t:=range tasks{t:=t;jobs=append(jobs,func(ctx context.Context)error{
   a:=q.Assets[t.i];ap,e:=inside(root,a.Appearance);if e!=nil{return e}
   r,e:=familyMaterialJob(ctx,root,exe,cache,filepath.Join(out,a.Name),ap,modes[t.j]);if e!=nil{return e};results[t.i][t.j]=r;return nil
  })}
  start:=time.Now();materialPeak,e=familyPool(ctx,workers,jobs);if e!=nil{return e};materialMS=time.Since(start).Milliseconds()
  for i,a:=range q.Assets{
   ap,e:=familyRead(root,a.Appearance,1<<20);if e!=nil{return e}
   rec:=familyReceipt{Schema:1,Scope:"authoring_v2_offline",Producer:"native-go-v1",MeshSHA:geometry[i].Digest,AppearanceSHA:nativeSHA(ap),Variants:map[string]nativeBakeRecord{},Cache:map[string]json.RawMessage{},Timing:map[string]any{}}
   times:=map[string]int64{}
   for _,r:=range results[i]{
    rec.Variants[r.Mode]=r.Record;rec.Cache[r.Mode]=r.Cache;times[r.Mode]=r.WallMS
    baked:=filepath.Join(out,a.Name,"baked");from:=filepath.Join(baked,".inputs-"+r.Mode);name:=r.Record.PreparedSHA+".json"
    leaf,e:=nativeRead(filepath.Join(from,name),nativeBakeLimit);if e!=nil||nativeSHA(leaf)!=r.Record.PreparedSHA{return fmt.Errorf("invalid merged prepared leaf")}
    target:=filepath.Join(baked,"prepared-input",name)
    if old,e:=nativeRead(target,nativeBakeLimit);e==nil{if nativeSHA(old)!=r.Record.PreparedSHA{return fmt.Errorf("prepared identity conflict")}}else if os.IsNotExist(e){if e=os.WriteFile(target,leaf,0600);e!=nil{return e}}else{return e}
    if e=os.RemoveAll(from);e!=nil{return e}
   }
   rec.Timing["variant_ms"]=times;rec.Timing["family_worker_limit"]=workers
   b,e:=nativeJSON(rec);if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,a.Name,"baked","receipt.json"),b,0600);e!=nil{return e}
  }
 }
 inventory,e:=familyInventory(out,q,geometry,modes,results);if e!=nil{return e}
 if e=os.WriteFile(filepath.Join(out,"resources.json"),inventory,0600);e!=nil{return e}
 receipt:=map[string]any{"schema":1,"scope":"family_candidate_batch","mode":mode,"assets":q.Assets,"material_tasks":len(q.Assets)*len(modes),"requested_workers":requested,"worker_limit":workers,"geometry_peak":geometryPeak,"material_peak":materialPeak,"geometry_ms":geometryMS,"material_ms":materialMS,"wall_ms":time.Since(started).Milliseconds(),"geometry_stats":builder.Stats(),"release_authorized":false}
 b,e:=nativeJSON(receipt);if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,"family.json"),b,0600);e!=nil{return e};success=true;_,e=os.Stdout.Write(b);return e
}

 // Select only explicitly requested admitted assets, retaining canonical order.
func familySelect(q familyRequest, selection string)(familyRequest,error){
 wanted:=map[string]bool{}
 for _,name:=range strings.Split(selection,","){
  if !familyName.MatchString(name)||wanted[name]{return q,fmt.Errorf("invalid or duplicate family selection %q",name)}
  wanted[name]=true
 }
 selected:=[]familyItem{}
 for _,a:=range q.Assets{if wanted[a.Name]{selected=append(selected,a);delete(wanted,a.Name)}}
 if len(wanted)!=0||len(selected)==0{return q,fmt.Errorf("unknown or empty family selection")}
 q.Assets=selected
 return q,nil
}

// Stable resource inventory excludes timing, cache hit status and absolute paths.
// Each resource is pinned by actual bytes; no acceptance or transport claim.
func familyInventory(out string,q familyRequest,geometry []familyGeometry,modes []string,results [][]familyVariant)([]byte,error){
 assets:=map[string]any{}
 for i,a:=range q.Assets{
  dir:=filepath.Join(out,a.Name)
  mesh,e:=nativeRead(filepath.Join(dir,"preview","mesh.json"),nativeBakeLimit)
  if e!=nil||nativeSHA(mesh)!=geometry[i].Digest{return nil,fmt.Errorf("family mesh digest mismatch: %s",a.Name)}
  variants:=map[string]any{}
  for j,mode:=range modes{
   r:=results[i][j]
   if r.Mode!=mode{return nil,fmt.Errorf("family variant mode mismatch")}
   hashes:=map[string]string{}
   for _,name:=range []string{"albedo.png","normal.png","orm.png","weather_masks.png","prepared.json","catalog.json"}{
    raw,e:=nativeRead(filepath.Join(dir,"baked",mode,name),nativeBakeLimit)
    if e!=nil{return nil,e}
    hashes[name]=nativeSHA(raw)
   }
   if hashes["prepared.json"]!=r.Record.PreparedSHA{return nil,fmt.Errorf("family prepared digest mismatch")}
   variants[mode]=map[string]any{"prepared_sha256":r.Record.PreparedSHA,"files":hashes}
  }
  assets[a.Name]=map[string]any{"ref":a.Ref,"appearance":a.Appearance,"recipe_key":geometry[i].Key,"mesh_sha256":geometry[i].Digest,"variants":variants}
 }
 return nativeJSON(map[string]any{"schema":1,"scope":"candidate_resources","concept":q.Concept,"catalog":q.Catalog,"assets":assets,"release_authorized":false})
}
