package main
import("context";"encoding/json";"fmt";"os";"path/filepath";"runtime";"time";"gotham/sdk/cmd/gotham/grac";"gotham/sdk/worlddefinition")
func gracPlan(root,catalog string)(grac.Plan,error){
 p,e:=inside(root,catalog);if e!=nil{return grac.Plan{},e};raw,e:=os.ReadFile(p);if e!=nil{return grac.Plan{},e}
 c,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return grac.Plan{},e};g,e:=worlddefinition.ResolveAssets(c);if e!=nil{return grac.Plan{},e}
 files:=map[string]string{};for _,p:=range []string{"sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"}{f,e:=inside(root,p);if e!=nil{return grac.Plan{},e};h,e:=digest(f);if e!=nil{return grac.Plan{},e};files[p]=h}
 ids:=map[string]string{};for _,n:=range []string{"box/v1","taper/v1","lancet/v1","assembly/v1"}{h,e:=worlddefinition.HashCanonical(struct{Compiler,Go,OS,Arch string;Files map[string]string}{n,runtime.Version(),runtime.GOOS,runtime.GOARCH,files});if e!=nil{return grac.Plan{},e};ids[n]=h}
 return grac.MakePlan(g,ids)
}
func gracCompilers()map[string]grac.Compiler{m:=map[string]grac.Compiler{};for _,id:=range []string{"box/v1","taper/v1","lancet/v1","assembly/v1"}{m[id]=grac.MeshCompiler{}};return m}
func gracCLI(root string,args []string)error{
 if len(args)!=2&&len(args)!=4{return fmt.Errorf("usage: gotham grac plan CATALOG | build CATALOG CAS OUTPUT_DIR | ab CATALOG CAS OUTPUT_DIR")}
 p,e:=gracPlan(root,args[1]);if e!=nil{return e}
 if args[0]=="plan"&&len(args)==2{return json.NewEncoder(os.Stdout).Encode(p)}
 if len(args)!=4||(args[0]!="build"&&args[0]!="ab"){return fmt.Errorf("invalid grac command")}
 store,e:=grac.OpenCAS(args[2]);if e!=nil{return e};dst,e:=filepath.Abs(args[3]);if e!=nil{return e}
 if e=os.MkdirAll(dst,0700);e!=nil{return e}
 run:=func()(map[grac.Key]string,grac.Stats,int64,error){
  started:=time.Now();b:=grac.NewBuilder(p,store,gracCompilers(),4);hashes:=map[grac.Key]string{}
  for _,k:=range p.Roots{a,e:=b.Resolve(context.Background(),k);if e!=nil{return nil,b.Stats(),0,e};if _,e=grac.DecodeMesh(a.Data);e!=nil{return nil,b.Stats(),0,e}
   if e=os.WriteFile(filepath.Join(dst,string(k)+".mesh.json"),a.Data,0600);e!=nil{return nil,b.Stats(),0,e};hashes[k]=a.Record.Digest}
  return hashes,b.Stats(),time.Since(started).Milliseconds(),nil
 }
 first,fs,ms,e:=run();if e!=nil{return e};report:=map[string]any{"schema":1,"scope":"diagnostic_only","execution_authorized_for_release":false,"roots":first,"first":fs,"first_ms":ms,"unique_recipes":len(p.Nodes)}
 if args[0]=="ab"{second,ss,ms,e:=run();if e!=nil{return e};if len(first)!=len(second)||ss.Built!=0{return fmt.Errorf("warm build did not reuse")};for k,h:=range first{if second[k]!=h{return fmt.Errorf("warm content differs")}};report["warm"]=ss;report["warm_ms"]=ms}
 return json.NewEncoder(os.Stdout).Encode(report)
}
