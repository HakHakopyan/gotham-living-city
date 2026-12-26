package main

import(
 "context"
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "runtime"
 "strings"
 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

func preparedPlan(root,catalog,dir string)(grac.Plan,map[string]grac.Compiler,error){
 var p grac.Plan
 f,e:=inside(root,catalog);if e!=nil{return p,nil,e};raw,e:=os.ReadFile(f);if e!=nil{return p,nil,e}
 c,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return p,nil,e};g,e:=worlddefinition.ResolveAssets(c);if e!=nil{return p,nil,e}
 files:=map[string]string{}
 for _,rel:=range []string{"sdk/cmd/gotham/grac/prepared.go","sdk/cmd/gotham/grac/compiled.go","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"}{
  f,e:=inside(root,rel);if e!=nil{return p,nil,e};h,e:=digest(f);if e!=nil{return p,nil,e};files[rel]=h
 }
 ids:=map[string]string{};compilers:=map[string]grac.Compiler{}
 for _,n:=range g.Nodes{
  id:=n.Node.Compiler
  if n.Node.Output!="prepared"||(id!="prepared-assembly/v1"&&!strings.HasPrefix(id,"prepared/")){return p,nil,fmt.Errorf("unsupported prepared node")}
  h,e:=worlddefinition.HashCanonical(struct{Compiler,Go,OS,Arch string;Files map[string]string}{id,runtime.Version(),runtime.GOOS,runtime.GOARCH,files});if e!=nil{return p,nil,e};ids[id]=h;compilers[id]=grac.PreparedCompiler{InputDir:dir}
 }
 p,e=grac.MakePlan(g,ids);return p,compilers,e
}
func preparedCLI(root string,args []string)error{
 if len(args)==0{return fmt.Errorf("missing prepared operation")}
 strict:=args[0]=="registry-restore"
 if (!strict&&(len(args)!=5||args[0]!="build"&&args[0]!="registry-build"&&args[0]!="registry-publish"))||(strict&&len(args)!=6){return fmt.Errorf("usage: gotham prepared build|registry-build|registry-publish CATALOG INPUT_DIR CAS OUTPUT_DIR; registry-restore CATALOG ABSENT_INPUT_DIR NEW_CAS OUTPUT_DIR PINS_JSON")}
 p,c,e:=preparedPlan(root,args[1],args[2]);if e!=nil{return e}
 var pins map[grac.Key]string
 if strict{
  raw,e:=nativeRead(args[5],1<<20);if e!=nil{return e}
  if e=json.Unmarshal(raw,&pins);e!=nil{return e}
  if e=grac.ValidateRegistryPins(p,pins);e!=nil{return e}
  if _,e=os.Lstat(args[2]);!os.IsNotExist(e){return fmt.Errorf("strict registry restore requires absent source directory")}
  if e=os.Mkdir(args[3],0700);e!=nil{return fmt.Errorf("strict registry restore requires new CAS: %w",e)}
  c=nil // no compiler fallback for any missing pinned resource
 }
 s,e:=grac.OpenCAS(args[3]);if e!=nil{return e}
 var store grac.Store=s
 if args[0]=="registry-build"{store=grac.NewRegistryStore(s,p,grac.OCIRegistry{})}
 if strict{store=grac.NewRegistryStore(s,p,grac.PinnedOCIRegistry{Pinned:pins})}
 b:=grac.NewBuilder(p,store,c,4)
 if e=os.MkdirAll(args[4],0700);e!=nil{return e}
 hashes:=map[grac.Key]string{}
 for _,k:=range p.Roots{
  a,e:=b.Resolve(context.Background(),k);if e!=nil{return e}
  glb,e:=grac.PreparedGLB(a.Data);if e!=nil{return e}
  for ext,data:=range map[string][]byte{".prepared.json":a.Data,".glb":glb}{
   f,e:=os.OpenFile(filepath.Join(args[4],string(k)+ext),os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e};if _,e=f.Write(data);e!=nil{f.Close();return e};if e=f.Close();e!=nil{return e}
  }
  hashes[k]=a.Record.Digest
 }
 if args[0]=="registry-publish"{if e=grac.PublishRegistry(s,p,grac.OCIRegistry{});e!=nil{return e}}
 report:=map[string]any{"schema":1,"roots":hashes,"stats":b.Stats(),"recipes":len(p.Nodes),"release_authorized":false}
 if args[0]=="registry-publish"{
  keys:=map[grac.Key]string{}
  for k:=range p.Nodes{r,e:=s.Lookup(k);if e!=nil{return e};keys[k]=r.Digest}
  report["published_nodes"]=keys
 }
 return json.NewEncoder(os.Stdout).Encode(report)
}
