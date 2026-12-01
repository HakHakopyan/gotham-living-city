package main
import("context";"encoding/json";"strings";"io";"fmt";"os";"path/filepath";"runtime";"time";"regexp";"os/exec";"gotham/sdk/cmd/gotham/grac";"gotham/sdk/worlddefinition")
func gracPlan(root,catalog string)(grac.Plan,error){
 p,e:=inside(root,catalog);if e!=nil{return grac.Plan{},e};raw,e:=os.ReadFile(p);if e!=nil{return grac.Plan{},e}
 c,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return grac.Plan{},e};g,e:=worlddefinition.ResolveAssets(c);if e!=nil{return grac.Plan{},e}
 files:=map[string]string{};for _,p:=range []string{"sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"}{f,e:=inside(root,p);if e!=nil{return grac.Plan{},e};h,e:=digest(f);if e!=nil{return grac.Plan{},e};files[p]=h}
 ids:=map[string]string{};for _,n:=range []string{"box/v1","taper/v1","lancet/v1","assembly/v1"}{h,e:=worlddefinition.HashCanonical(struct{Compiler,Go,OS,Arch string;Files map[string]string}{n,runtime.Version(),runtime.GOOS,runtime.GOARCH,files});if e!=nil{return grac.Plan{},e};ids[n]=h}
 return grac.MakePlan(g,ids)
}
func gracCompilers()map[string]grac.Compiler{m:=map[string]grac.Compiler{};for _,id:=range []string{"box/v1","taper/v1","lancet/v1","assembly/v1"}{m[id]=grac.MeshCompiler{}};return m}
func gracCLI(root string,args []string)error{
 if len(args)>0&&args[0]=="preview"{return gracPreview(root,args)}
 if len(args)==3&&args[0]=="export-compiled"{
  p,e:=inside(root,args[1]);if e!=nil{return e};raw,e:=os.ReadFile(p);if e!=nil{return e};if len(raw)>grac.MaxPayload{return fmt.Errorf("compiled input too large")}
  var m grac.CompiledMesh;d:=json.NewDecoder(strings.NewReader(string(raw)));d.DisallowUnknownFields();if e=d.Decode(&m);e!=nil{return e};var extra any;if d.Decode(&extra)!=io.EOF{return fmt.Errorf("trailing compiled input")}
  glb,e:=grac.ExportCompiledGLB(m);if e!=nil{return e};f,e:=os.OpenFile(args[2],os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e};if _,e=f.Write(glb);e!=nil{f.Close();return e};return f.Close()
 }
 if len(args)!=2&&len(args)!=4{return fmt.Errorf("usage: gotham grac plan CATALOG | build|ab|pack|unpack|pull CATALOG CAS OUTPUT_OR_DIGEST")}
 p,e:=gracPlan(root,args[1]);if e!=nil{return e}
 if args[0]=="plan"&&len(args)==2{return json.NewEncoder(os.Stdout).Encode(p)}
 if len(args)!=4{return fmt.Errorf("invalid grac command")}
 store,e:=grac.OpenCAS(args[2]);if e!=nil{return e}
 if args[0]=="pack"{
  producer:=grac.Provenance{Repository:os.Getenv("GITHUB_REPOSITORY"),Ref:os.Getenv("GITHUB_REF"),Checkout:os.Getenv("GITHUB_SHA"),Run:os.Getenv("GITHUB_RUN_ID"),Attempt:os.Getenv("GITHUB_RUN_ATTEMPT")}
  return grac.ExportPack(store,p.Roots,args[3],producer)
 }
 if args[0]=="unpack"||args[0]=="pull"{
  src:=args[3];trust:=func(v grac.Provenance)error{return nil} // local diagnostic fixture
  if args[0]=="pull"{
   if !regexp.MustCompile("^sha256:[0-9a-f]{64}$").MatchString(src){return fmt.Errorf("immutable OCI digest required")}
   tmp,e:=os.MkdirTemp("","grac-pull-");if e!=nil{return e};defer os.RemoveAll(tmp)
   cmd:=exec.Command("oras","pull","ghcr.io/hakhakopyan/gotham-living-city-grac@"+src,"-o",tmp);cmd.Stdout=os.Stderr;cmd.Stderr=os.Stderr;if e=cmd.Run();e!=nil{return e};src=tmp
   trust=func(v grac.Provenance)error{if v.Repository!="HakHakopyan/gotham-living-city"||v.Ref!="refs/heads/feature/component-integration"||!regexp.MustCompile("^[0-9a-f]{40}$").MatchString(v.Checkout)||!regexp.MustCompile("^[1-9][0-9]*$").MatchString(v.Run)||!regexp.MustCompile("^[1-9][0-9]*$").MatchString(v.Attempt){return fmt.Errorf("untrusted producer")};return nil}
  }
  n,e:=grac.ImportPack(store,p,src,trust);if e!=nil{return e};return json.NewEncoder(os.Stdout).Encode(map[string]any{"scope":"diagnostic_only","imported":n})
 }
 if args[0]!="build"&&args[0]!="ab"{return fmt.Errorf("invalid grac command")}
 dst,e:=filepath.Abs(args[3]);if e!=nil{return e}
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
