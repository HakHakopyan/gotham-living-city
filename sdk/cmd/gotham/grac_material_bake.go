package main

// Native material producer. Python remains an independent review/AB tool.
// The prepared v1 contract is unchanged; native encoded bytes have their own
// content identities and cache keys, never overwrite historical Python assets.
import (
 "bytes"
 "crypto/sha256"
 "encoding/json"
 "fmt"
 "image"
 "image/png"
 "math"
 "os"
 "path/filepath"
 "runtime"
 "strconv"
 "strings"
 "time"

 "gotham/sdk/cmd/gotham/grac"
)

var nativeMapNames=[]string{"albedo","normal","orm","weather_masks"}
var nativeBakeFiles=[]string{"albedo.png","normal.png","orm.png","weather_masks.png","prepared.json"}
const nativeBakeLimit=64<<20

func nativeSHA(b []byte)string{return fmt.Sprintf("%x",sha256.Sum256(b))}
func nativeJSON(v any)([]byte,error){b,e:=json.Marshal(v);return append(b,'\n'),e}
func nativeRead(path string,limit int64)([]byte,error){
 s,e:=os.Lstat(path);if e!=nil{return nil,e}
 if !s.Mode().IsRegular()||s.Size()>limit{return nil,fmt.Errorf("unsafe or oversized bake input %s",path)}
 return os.ReadFile(path)
}
func nativePNG(side int,raw []byte,channels int)([]byte,error){
 if channels!=3&&channels!=4||len(raw)!=side*side*channels{return nil,fmt.Errorf("invalid map size")}
 im:=image.NewNRGBA(image.Rect(0,0,side,side))
 if channels==4{copy(im.Pix,raw)}else{for i:=0;i<side*side;i++{copy(im.Pix[i*4:i*4+3],raw[i*3:i*3+3]);im.Pix[i*4+3]=255}}
 var b bytes.Buffer
 e:=(&png.Encoder{CompressionLevel:png.DefaultCompression}).Encode(&b,im)
 return b.Bytes(),e
}
// A smooth material slot opts into circumferential vertex normals. Preserve
// axial profile breaks and caps; never average unrelated ordinary faces.
// Quantization joins coincident vertices across atlas seams without changing UVs.
func nativeSmoothNormals(m grac.Mesh, faces []atlasFace) map[[2]int]grac.Vec {
 type pointKey struct { slot string; p [3]int64 }
 type incident struct { face,vertex int }
 groups:=map[pointKey][]incident{}
 for i,f:=range m.Faces {
  if !strings.HasSuffix(f.Slot,"_smooth") || math.Abs(faces[i].n[2])>.999999 {continue}
  for _,idx:=range f.Indices {v:=m.Vertices[idx];k:=pointKey{slot:f.Slot};for a:=range v{k.p[a]=int64(math.Round(v[a]*1e5))};groups[k]=append(groups[k],incident{i,idx})}
 }
 result:=map[[2]int]grac.Vec{}
 for _,g:=range groups {for _,a:=range g {
  n:=faces[a.face].n;var sum grac.Vec
  for _,b:=range g {other:=faces[b.face].n;if (!strings.Contains(m.Faces[a.face].Slot,"loft") && math.Abs(n[2]-other[2])>1e-6)||pvDot(n,other)<.8 {continue};for j:=range sum{sum[j]+=other[j]}}
  result[[2]int{a.face,a.vertex}]=pvUnit(sum)
 }}
 return result
}
func nativePrepared(m grac.Mesh,a atlasAppearance,side int,maps map[string][]byte)(grac.CompiledMesh,error){
 p:=grac.CompiledMesh{Schema:1,Units:"cm",Materials:map[string]grac.PBRMaterial{},Textures:map[string]grac.Texture{}}
 faces,e:=atlasPlan(m,a);if e!=nil{return p,e}
 ids:=map[string]string{}
 for _,name:=range nativeMapNames[:3]{data:=maps[name];id:="tex."+nativeSHA(data);ids[name]=id;p.Textures[id]=grac.Texture{MIME:"image/png",Data:data}}
 key:="author."+nativeSHA([]byte(ids["albedo"]+ids["normal"]+ids["orm"]))
 p.Materials[key]=grac.PBRMaterial{BaseColor:[4]float64{1,1,1,1},Metallic:1,Roughness:1,BaseTexture:ids["albedo"],NormalTexture:ids["normal"],NormalScale:.7,MetallicRoughnessTexture:ids["orm"]}
 slots:=map[string]int{};cols:=side/atlasTile
 smooth:=nativeSmoothNormals(m,faces)
 for i,f:=range m.Faces{
  at,ok:=slots[f.Slot];if !ok{at=len(p.Surfaces);slots[f.Slot]=at;p.Surfaces=append(p.Surfaces,grac.Surface{Name:f.Slot,Material:key})}
  surface:=&p.Surfaces[at];start:=uint32(len(surface.Vertices));basis:=faces[i];ox,oy:=i%cols*atlasTile,i/cols*atlasTile
  for _,idx:=range f.Indices{pos:=m.Vertices[idx];u,v:=pvDot(pos,basis.t),pvDot(pos,basis.b)
   uv:=[2]float64{(float64(ox+atlasPad)+.5+(u-basis.lo[0])/(basis.hi[0]-basis.lo[0])*float64(atlasTile-2*atlasPad-1))/float64(side),(float64(oy+atlasPad)+.5+(basis.hi[1]-v)/(basis.hi[1]-basis.lo[1])*float64(atlasTile-2*atlasPad-1))/float64(side)}
   normal:=basis.n;if n,ok:=smooth[[2]int{i,idx}];ok{normal=n}
   surface.Vertices=append(surface.Vertices,grac.SurfaceVertex{PositionCM:pos,Normal:normal,UV:uv})
  }
  for j:=1;j<len(f.Indices)-1;j++{surface.Indices=append(surface.Indices,start,start+uint32(j),start+uint32(j+1))}
 }
 return p,p.Validate()
}
type nativeBakeRecord struct{
 Faces int `json:"faces"`
 AtlasSize int `json:"atlas_size"`
 Aged bool `json:"aged"`
 Maps map[string]string `json:"maps"`
 PreparedSHA string `json:"prepared_sha256"`
 PreparedRef string `json:"prepared_ref"`
}
type nativeManifest struct{
 Schema int `json:"schema"`
 Key string `json:"key"`
 Files map[string]string `json:"files"`
 Record nativeBakeRecord `json:"record"`
}
func nativeProduce(m grac.Mesh,a atlasAppearance,mode string,workers int)(map[string][]byte,nativeBakeRecord,error){
 r:=nativeBakeRecord{Faces:len(m.Faces),Aged:mode=="aged",Maps:map[string]string{}}
 side,raw,e:=atlasRaster(m,a,r.Aged,workers);if e!=nil{return nil,r,e};r.AtlasSize=side
 maps:=map[string][]byte{};files:=map[string][]byte{}
 for i,name:=range nativeMapNames{channels:=3;if i==3{channels=4};b,e:=nativePNG(side,raw[i],channels);if e!=nil{return nil,r,e};maps[name]=b;files[name+".png"]=b;r.Maps[name]=nativeSHA(b)}
 prepared,e:=nativePrepared(m,a,side,maps);if e!=nil{return nil,r,e}
 b,e:=nativeJSON(prepared);if e!=nil{return nil,r,e};files["prepared.json"]=b;r.PreparedSHA=nativeSHA(b)
 r.PreparedRef="noir.author."+mode+".assembly."+r.PreparedSHA+"@1.0.0"
 return files,r,nil
}
func nativeVerify(entry,key,mode string)(map[string][]byte,nativeManifest,error){
 var man nativeManifest
 s,e:=os.Lstat(entry);if e!=nil{return nil,man,e};if !s.IsDir(){return nil,man,fmt.Errorf("unsafe native bake entry")}
 ls,e:=os.ReadDir(entry);if e!=nil{return nil,man,e};if len(ls)!=len(nativeBakeFiles)+1{return nil,man,fmt.Errorf("bad native bake inventory")}
 raw,e:=nativeRead(filepath.Join(entry,"manifest.json"),1<<20);if e!=nil{return nil,man,e}
 if e=json.Unmarshal(raw,&man);e!=nil{return nil,man,e}
 if man.Schema!=1||man.Key!=key||len(man.Files)!=len(nativeBakeFiles)||man.Record.Aged!=(mode=="aged"){return nil,man,fmt.Errorf("bad native bake manifest")}
 files:=map[string][]byte{};total:=0
 for _,name:=range nativeBakeFiles{b,e:=nativeRead(filepath.Join(entry,name),nativeBakeLimit);if e!=nil{return nil,man,e};total+=len(b);if total>nativeBakeLimit||nativeSHA(b)!=man.Files[name]{return nil,man,fmt.Errorf("corrupt native bake %s",name)};files[name]=b}
 r:=man.Record
 if r.PreparedSHA!=man.Files["prepared.json"]||r.PreparedRef!="noir.author."+mode+".assembly."+r.PreparedSHA+"@1.0.0"||len(r.Maps)!=4||r.Faces<1||r.Faces>1024||r.AtlasSize<48||r.AtlasSize>1536{return nil,man,fmt.Errorf("invalid native bake record")}
 for _,name:=range nativeMapNames{if r.Maps[name]!=man.Files[name+".png"]{return nil,man,fmt.Errorf("invalid map digest")}}
 var p grac.CompiledMesh;if e=json.Unmarshal(files["prepared.json"],&p);e!=nil{return nil,man,e};if e=p.Validate();e!=nil{return nil,man,e}
 return files,man,nil
}
func nativeCached(cache,key,mode string,m grac.Mesh,a atlasAppearance,workers int)(map[string][]byte,nativeBakeRecord,string,error){
 entry:=filepath.Join(cache,key);status:="HIT"
 _,e:=os.Lstat(entry)
 if os.IsNotExist(e){
  status="BUILT";files,r,e:=nativeProduce(m,a,mode,workers);if e!=nil{return nil,r,"",e}
  stage,e:=os.MkdirTemp(cache,".native-");if e!=nil{return nil,r,"",e};defer os.RemoveAll(stage)
  man:=nativeManifest{Schema:1,Key:key,Files:map[string]string{},Record:r}
  for name,data:=range files{if e=os.WriteFile(filepath.Join(stage,name),data,0600);e!=nil{return nil,r,"",e};man.Files[name]=nativeSHA(data)}
  raw,e:=nativeJSON(man);if e!=nil{return nil,r,"",e};if e=os.WriteFile(filepath.Join(stage,"manifest.json"),raw,0600);e!=nil{return nil,r,"",e}
  if _,_,e=nativeVerify(stage,key,mode);e!=nil{return nil,r,"",e}
  if e=os.Rename(stage,entry);e!=nil{
   _,existing,ve:=nativeVerify(entry,key,mode);if ve!=nil{return nil,r,"",e}
   b,_:=nativeJSON(existing);if !bytes.Equal(b,raw){return nil,r,"",fmt.Errorf("native bake immutable conflict")};status="HIT_CONCURRENT"
  }
 }else if e!=nil{return nil,nativeBakeRecord{},"",e}
 files,man,e:=nativeVerify(entry,key,mode);return files,man.Record,status,e
}
func nativeBakeKey(root string,mesh,ap []byte,mode string)(string,error){
 sources:=map[string]string{}
 for _,p:=range []string{"sdk/cmd/gotham/grac_bake_atlas.go","sdk/cmd/gotham/grac_material_bake.go","sdk/cmd/gotham/grac_preview.go","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/compiled.go","sdk/go.mod"}{b,e:=nativeRead(filepath.Join(root,p),nativeBakeLimit);if e!=nil{return "",e};sources[p]=nativeSHA(b)}
 data,e:=nativeJSON(map[string]any{"kind":"native-author-bake/v1","mesh":nativeSHA(mesh),"appearance":nativeSHA(ap),"variant":mode,"go":runtime.Version(),"os":runtime.GOOS,"arch":runtime.GOARCH,"sources":sources});if e!=nil{return "",e}
 return nativeSHA(data),nil
}
func nativeMaterialCLI(root string,args []string)error{
 if len(args)!=6{return fmt.Errorf("usage: gotham material-bake MESH APPEARANCE CAS NEW_OUT clean|aged|both WORKERS")}
 workers,e:=strconv.Atoi(args[5]);if e!=nil||workers<1||workers>2{return fmt.Errorf("material worker budget 1–2")}
 modes:=[]string{args[4]};if args[4]=="both"{modes=[]string{"clean","aged"}}else if args[4]!="clean"&&args[4]!="aged"{return fmt.Errorf("invalid variant")}
 started:=time.Now();raw,e:=nativeRead(args[0],32<<20);if e!=nil{return e};m,e:=grac.DecodeMesh(raw);if e!=nil{return e}
 ap,e:=nativeRead(args[1],1<<20);if e!=nil{return e};var a atlasAppearance;if e=json.Unmarshal(ap,&a);e!=nil{return e}
 var meta struct{Kind string `json:"kind"`;Age *float64 `json:"age_years"`;Seed *int `json:"seed"`}
 if e=json.Unmarshal(ap,&meta);e!=nil{return e};if meta.Seed==nil||meta.Age==nil{return fmt.Errorf("missing age or seed")}
 kind:=meta.Kind;if kind==""{kind="storefront"};if kind!="storefront"&&kind!="window"&&kind!="street_light"&&kind!="street_furniture"&&kind!="vehicle"&&kind!="pedestrian"{return fmt.Errorf("unsupported kind")}
 // Validate even on cache hit. Fail closed on corrupt existing entries.
 if _,e=atlasPlan(m,a);e!=nil{return e}
 cache,e:=filepath.Abs(args[2]);if e!=nil{return e};if e=os.MkdirAll(cache,0700);e!=nil{return e};actual,e:=filepath.EvalSymlinks(cache);if e!=nil||actual!=cache{return fmt.Errorf("unsafe cache root")}
 out,e:=filepath.Abs(args[3]);if e!=nil{return e};rel,e:=filepath.Rel(cache,out);if e!=nil||rel=="."||rel!=".."&&!strings.HasPrefix(rel,".."+string(os.PathSeparator)){return fmt.Errorf("output must be outside CAS")}
 if e=os.Mkdir(out,0700);e!=nil{return e};success:=false;defer func(){if !success{os.RemoveAll(out)}}()
 inputs:=filepath.Join(out,"prepared-input");if e=os.Mkdir(inputs,0700);e!=nil{return e}
 records:=map[string]nativeBakeRecord{};cacheRecords:=map[string]any{};timings:=map[string]int64{}
 for _,mode:=range modes{
  start:=time.Now();key,e:=nativeBakeKey(root,raw,ap,mode);if e!=nil{return e}
  files,r,status,e:=nativeCached(cache,key,mode,m,a,workers);if e!=nil{return e}
  dir:=filepath.Join(out,mode);if e=os.Mkdir(dir,0700);e!=nil{return e}
  for name,b:=range files{if e=os.WriteFile(filepath.Join(dir,name),b,0600);e!=nil{return e}}
  leaf:="noir.author."+mode+".leaf."+r.PreparedSHA
  assembly:=strings.TrimSuffix(r.PreparedRef,"@1.0.0")
  catalog:=map[string]any{"schema":2,"units":"cm","nodes":[]any{
   map[string]any{"id":leaf,"version":"1.0.0","kind":kind,"compiler":"prepared/"+r.PreparedSHA,"output":"prepared","parameters":map[string]any{}},
   map[string]any{"id":assembly,"version":"1.0.0","kind":kind,"compiler":"prepared-assembly/v1","output":"prepared","parameters":map[string]any{},"parts":[]any{map[string]any{"role":"entry","ref":leaf+"@1.0.0","transform":map[string]any{"translation_cm":[]int{0,0,0}}}}}},"roots":[]string{r.PreparedRef}}
  cat,e:=nativeJSON(catalog);if e!=nil{return e};if e=os.WriteFile(filepath.Join(dir,"catalog.json"),cat,0600);e!=nil{return e}
  if e=os.WriteFile(filepath.Join(inputs,r.PreparedSHA+".json"),files["prepared.json"],0600);e!=nil{return e}
  records[mode]=r;cacheRecords[mode]=map[string]any{"key":key,"status":status,"prepared_sha256":r.PreparedSHA};timings[mode]=time.Since(start).Milliseconds()
 }
 if len(modes)==2&&a.Age>0&&records["clean"].Maps["albedo"]==records["aged"].Maps["albedo"]{return fmt.Errorf("wear did not change albedo")}
 receipt:=map[string]any{"schema":1,"scope":"authoring_v2_offline","producer":"native-go-v1","mesh_sha256":nativeSHA(raw),"appearance_sha256":nativeSHA(ap),"variants":records,"cache":cacheRecords,"timing":map[string]any{"variant_ms":timings,"wall_ms":time.Since(started).Milliseconds(),"workers":workers},"limitations":"Prepared v1 static maps; no physical glass, true AO or artistic acceptance."}
 b,e:=nativeJSON(receipt);if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,"receipt.json"),b,0600);e!=nil{return e};success=true
 _,e=os.Stdout.Write(b);return e
}
