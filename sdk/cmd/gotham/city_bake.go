package main

// District authoring adapter. No city-name branches, no duplicate renderer,
// no changes to native bake identities or the canonical geometry compiler.
import (
 "bytes"
 "context"
 "encoding/json"
 "fmt"
 "io"
 "math"
 "os"
 "path/filepath"
 "regexp"
 "runtime"
 "sort"
 "strconv"
 "strings"
 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

type districtBakePolicy struct {
 Schema int `json:"schema"`
 ID string `json:"id"`
 AgeCap float64 `json:"age_cap_years"`
 WearMin float64 `json:"wear_min"`
 WearMax float64 `json:"wear_max"`
 RoughnessDelta float64 `json:"roughness_delta"`
 RoadMaterial string `json:"road_material"`
}
type districtBaked struct {
 Request worlddefinition.CityRequest `json:"request"`
 Ref worlddefinition.AssetRef `json:"ref"`
 ChoiceKey string `json:"choice_key"`
 MeshSHA string `json:"mesh_sha256"`
 AppearanceSHA string `json:"appearance_sha256"`
 BakeKey string `json:"bake_key"`
 PreparedSHA string `json:"prepared_sha256"`
 GLBSHA string `json:"glb_sha256"`
 Cache string `json:"cache"`
 Surface worlddefinition.CitySurface `json:"surface_policy"`
 RoadMaterial string `json:"road_material"`
 RoadKey string `json:"road_key"`
}
var districtPolicyID=regexp.MustCompile("^[a-z][a-z0-9_.-]{0,80}@[0-9]+\\.[0-9]+\\.[0-9]+$")
var districtSemanticName=regexp.MustCompile("^[a-z][a-z0-9_.-]{0,127}$")
func districtPolicyOK(p districtBakePolicy)bool{
 finite:=func(v float64)bool{return !math.IsNaN(v)&&!math.IsInf(v,0)}
 return p.Schema==1&&districtPolicyID.MatchString(p.ID)&&finite(p.AgeCap)&&p.AgeCap>0&&p.AgeCap<=200&&finite(p.WearMin)&&finite(p.WearMax)&&p.WearMin>=0&&p.WearMax>=p.WearMin&&p.WearMax<=2&&finite(p.RoughnessDelta)&&p.RoughnessDelta>=0&&p.RoughnessDelta<=.4&&familyName.MatchString(p.RoadMaterial)
}
func districtAppearance(raw []byte,ref worlddefinition.AssetRef,kind string,age float64,maintenance int,p districtBakePolicy)([]byte,atlasAppearance,error){
 var a atlasAppearance
 if !districtPolicyOK(p)||maintenance<0||maintenance>100||math.IsNaN(age)||math.IsInf(age,0)||age<0||age>500{return nil,a,fmt.Errorf("invalid district appearance policy/input")}
 var meta struct{Ref string `json:"asset_ref"`;Kind string `json:"kind"`}
 if e:=json.Unmarshal(raw,&meta);e!=nil{return nil,a,e}
 if meta.Ref!=string(ref)||(meta.Kind!=""&&meta.Kind!=kind)||!districtSemanticName.MatchString(kind){return nil,a,fmt.Errorf("appearance identity mismatch")}
 if e:=json.Unmarshal(raw,&a);e!=nil{return nil,a,e}
 if a.Schema!=1||a.Seed<0||a.Seed>2147483647||len(a.Materials)==0{return nil,a,fmt.Errorf("invalid base appearance")}
 a.Age=math.Min(age,p.AgeCap)
 stress:=float64(100-maintenance)/100
 factor:=p.WearMin+(p.WearMax-p.WearMin)*stress
 // Age is capped separately; scale only existing authored wear semantics.
 // Palette and geometry remain the original art-passport candidate.
 for slot,m:=range a.Materials{
  m.Wear=atlasClamp(m.Wear*factor);m.Touch=atlasClamp(m.Touch*factor)
  m.Dirt=atlasClamp(m.Dirt*factor);m.Patina=atlasClamp(m.Patina*factor)
  m.Contact=atlasClamp(m.Contact*factor);m.Scratch=atlasClamp(m.Scratch*factor)
  m.Chip=atlasClamp(m.Chip*factor);m.Runoff=atlasClamp(m.Runoff*factor)
  m.Rough=atlasClamp(m.Rough+p.RoughnessDelta*stress)
  a.Materials[slot]=m
 }
 // No city or request ID enters appearance bytes. Identical inputs share CAS.
 b,e:=nativeJSON(struct{
  Schema int `json:"schema"`
  Seed int `json:"seed"`
  Age float64 `json:"age_years"`
  Materials map[string]atlasMaterial `json:"materials"`
  Ref string `json:"asset_ref"`
  Kind string `json:"kind"`
  Policy string `json:"district_policy"`
 }{a.Schema,a.Seed,a.Age,a.Materials,string(ref),kind,p.ID})
 return b,a,e
}
func districtReadPolicy(root,path string)(districtBakePolicy,error){
 var p districtBakePolicy
 raw,e:=familyRead(root,path,1<<20);if e!=nil{return p,e}
 d:=json.NewDecoder(bytes.NewReader(raw));d.DisallowUnknownFields()
 if e=d.Decode(&p);e!=nil{return p,e}
 if e=d.Decode(new(any));e!=io.EOF{return p,fmt.Errorf("trailing district policy")}
 if !districtPolicyOK(p){return p,fmt.Errorf("invalid district policy")}
 // Road material remains an intent: resolve its actual versioned base catalog.
 return p,nil
}
func cityBakeCLI(root string,args []string)error{
 if len(args)!=10&&len(args)!=11{return fmt.Errorf("usage: gotham city bake CITY FAMILY CONCEPT PASSPORTS POLICY MATERIAL_CATALOG RAW_CAS BAKE_CAS NEW_OUT WORKERS [ART_PROFILE]")}
 req,e:=familyLoadWithRegistry(root,args[1],args[2],args[3]);if e!=nil{return e}
 raw,e:=familyRead(root,args[0],2<<20);if e!=nil{return e}
 city,e:=worlddefinition.DecodeCity(raw);if e!=nil{return e}
 if string(city.Concept)!=req.Concept{return fmt.Errorf("city/family concept mismatch")}
 var art *cityArtProfile;var artSHA string
 if len(args)==11{p,h,e:=readCityArt(root,args[10],req.Concept);if e!=nil{return e};art=&p;artSHA=h}
 catalog,e:=familyRead(root,req.Catalog,8<<20);if e!=nil{return e}
 cat,e:=worlddefinition.DecodeAssets(catalog);if e!=nil{return e}
 graph,e:=worlddefinition.ResolveAssets(cat);if e!=nil{return e}
 res,e:=worlddefinition.ResolveCity(city,graph);if e!=nil{return e}
 if len(res.Choices)==0||len(res.Choices)>64{return fmt.Errorf("bounded district bake 1–64 choices")}
 pol,e:=districtReadPolicy(root,args[4]);if e!=nil{return e}
 materialRaw,e:=familyRead(root,args[5],8<<20);if e!=nil{return e}
 var matCatalog struct{Schema int `json:"schema"`;Materials map[string]struct{Revision int `json:"revision"`} `json:"materials"`}
 if e=json.Unmarshal(materialRaw,&matCatalog);e!=nil||matCatalog.Schema!=1||matCatalog.Materials[pol.RoadMaterial].Revision<1{return fmt.Errorf("unresolved road base material")}
 roadRef:=fmt.Sprintf("%s@%d",pol.RoadMaterial,matCatalog.Materials[pol.RoadMaterial].Revision)
 workers,e:=strconv.Atoi(args[9]);if e!=nil||workers<1||workers>4{return fmt.Errorf("district workers 1–4")}
 if workers>runtime.GOMAXPROCS(0){workers=runtime.GOMAXPROCS(0)}
 plan,e:=authorPlan(root,req.Catalog);if e!=nil{return e}
 rawCAS,e:=filepath.Abs(args[6]);if e!=nil{return e}
 store,e:=grac.OpenCAS(rawCAS);if e!=nil{return e}
 bakeCAS,e:=filepath.Abs(args[7]);if e!=nil{return e}
 if e=os.MkdirAll(bakeCAS,0700);e!=nil{return e}
 if actual,e:=filepath.EvalSymlinks(bakeCAS);e!=nil||actual!=bakeCAS{return fmt.Errorf("unsafe bake CAS")}
 out,e:=filepath.Abs(args[8]);if e!=nil{return e}
 for _,p:=range []string{rawCAS,bakeCAS}{rel,e:=filepath.Rel(p,out);if e!=nil||rel=="."||rel!=".."&&!strings.HasPrefix(rel,".."+string(os.PathSeparator)){return fmt.Errorf("district output inside CAS")}}
 if e=os.Mkdir(out,0700);e!=nil{return e};success:=false;defer func(){if !success{os.RemoveAll(out)}}()
 profiles:=map[string]worlddefinition.Resolved{};for _,p:=range res.Profiles{profiles[p.ID]=p}
 admitted:=map[worlddefinition.AssetRef]familyItem{};for _,a:=range req.Assets{admitted[worlddefinition.AssetRef(a.Ref)]=a}
 builder:=grac.NewBuilder(plan,store,authorCompilers(),workers)
 // One resolved raw mesh per actual ref, not per district.
 type geometry struct{data []byte;mesh grac.Mesh;hash string}
 meshes:=map[worlddefinition.AssetRef]geometry{}
 for _,q:=range res.Choices{
  if _,ok:=admitted[q.Ref];!ok{return fmt.Errorf("district choice lacks pinned family passport: %s",q.Ref)}
  if _,ok:=meshes[q.Ref];ok{continue}
  key,ok:=plan.Refs[q.Ref];if !ok{return fmt.Errorf("missing geometry root")}
  a,e:=builder.Resolve(context.Background(),key);if e!=nil{return e}
  m,e:=grac.DecodeMesh(a.Data);if e!=nil{return e}
  if len(m.Faces)>1024{return fmt.Errorf("district geometry face budget")}
  meshes[q.Ref]=geometry{a.Data,m,a.Record.Digest}
 }
 // Three diagnostic road policies, deduplicate identical content without
 // introducing a separate road package or claiming cross-run road CAS reuse.
 roadRecords:=map[string]districtRoadRecord{};roadKeys:=map[worlddefinition.CitySurface]string{}
 if e=os.Mkdir(filepath.Join(out,"roads"),0700);e!=nil{return e}
 for _,q:=range res.Choices{
  if _,ok:=roadKeys[q.Surface];ok{continue}
  var files map[string][]byte;var r districtRoadRecord;var e error
  if art==nil{files,r,e=districtRoad(q.Surface,roadRef)}else{files,r,e=districtArtRoad(q.Surface,roadRef,*art)};if e!=nil{return e}
  if _,ok:=roadRecords[r.Key];!ok{
   dir:=filepath.Join(out,"roads",r.Key);if e=os.Mkdir(dir,0700);e!=nil{return e}
   for name,data:=range files{if e=os.WriteFile(filepath.Join(dir,name),data,0600);e!=nil{return e}}
   roadRecords[r.Key]=r
  }
  roadKeys[q.Surface]=r.Key
 }
 rows:=make([]districtBaked,len(res.Choices));jobs:=[]familyJob{}
 for i,q:=range res.Choices{i,q:=i,q;jobs=append(jobs,func(ctx context.Context)error{
  if e:=ctx.Err();e!=nil{return e}
  if !regexp.MustCompile("^[a-z][a-z0-9_.-]{0,127}$").MatchString(q.Request.ID){return fmt.Errorf("unsafe request")}
  g:=meshes[q.Ref];p:=profiles[q.Request.Profile]
  age,ok:=p.Properties["age_years"].(float64);if !ok{return fmt.Errorf("invalid resolved age")}
  raw,e:=familyRead(root,admitted[q.Ref].Appearance,1<<20);if e!=nil{return e}
  ap,a,e:=districtAppearance(raw,q.Ref,q.Request.Kind,age,q.Maintenance,pol);if e!=nil{return e}
  if art!=nil{ap,a,e=districtApplyArt(ap,a,*art);if e!=nil{return e}}
  if _,e=atlasPlan(g.mesh,a);e!=nil{return e}
  key,e:=nativeBakeKey(root,g.data,ap,"aged");if e!=nil{return e}
  files,r,status,e:=nativeCached(bakeCAS,key,"aged",g.mesh,a,1);if e!=nil{return e}
  glb,e:=grac.PreparedGLB(files["prepared.json"]);if e!=nil{return e}
  dir:=filepath.Join(out,q.Request.ID);if e=os.Mkdir(dir,0700);e!=nil{return e}
  for name,data:=range files{if e=os.WriteFile(filepath.Join(dir,name),data,0600);e!=nil{return e}}
  if e=os.WriteFile(filepath.Join(dir,"appearance.json"),ap,0600);e!=nil{return e}
  if e=os.WriteFile(filepath.Join(dir,"asset.glb"),glb,0600);e!=nil{return e}
  rows[i]=districtBaked{q.Request,q.Ref,q.ChoiceKey,g.hash,nativeSHA(ap),key,r.PreparedSHA,nativeSHA(glb),status,q.Surface,roadRef,roadKeys[q.Surface]}
  return nil
 })}
 peak,e:=familyPool(context.Background(),workers,jobs);if e!=nil{return e}
 sort.Slice(rows,func(i,j int)bool{return rows[i].Request.ID<rows[j].Request.ID})
 receipt:=map[string]any{"schema":1,"scope":"district_prepared_diagnostic","city":res.City,"concept":res.Concept,"climate":res.Climate,"geography":res.Geography,"policy":pol.ID,"rows":rows,"geometry_roots":len(meshes),"geometry_stats":builder.Stats(),"material_peak":peak,"release_authorized":false,"weather_state":"not_baked","road_status":"dry_procedural_candidate","roads":roadRecords,"registry_status":"local_prepared_only"}
 if art!=nil{receipt["art_profile"]=art.ID;receipt["art_profile_sha256"]=artSHA;receipt["road_status"]="illustrated_dry_candidate";receipt["lighting_intent"]=art.LightingIntent;receipt["atmosphere_intent"]=art.AtmosphereIntent}
 data,e:=nativeJSON(receipt);if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,"district.json"),data,0600);e!=nil{return e}
 success=true;_,e=os.Stdout.Write(data);return e
}
