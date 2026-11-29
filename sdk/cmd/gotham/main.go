// Gotham SDK v0.1: deterministic asset registry, build planning and evidence checks.
package main

import (
 "context"
 "bytes"
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "errors"
 "fmt"
 "image"
 "image/png"
 "io"
 "math"
 "os"
 "os/exec"
 "path/filepath"
 "regexp"
 "reflect"
 "strconv"
 "strings"
 "time"
)

type Budget struct { Triangles int `json:"triangles"`; Vertices int `json:"vertices"`; Primitives int `json:"primitives"`; Bytes int `json:"bytes"`; Images int `json:"images"` }
type Asset struct {
 ID string `json:"id"`
 Kind string `json:"kind"`
 Revision string `json:"revision"`
 State string `json:"state"`
 Dimensions []float64 `json:"dimensions_m"`
 Dependencies []string `json:"dependencies"`
 Inputs []string `json:"inputs"`
 Builder string `json:"builder"`
 Artifact string `json:"artifact"`
 Budget Budget `json:"budget"`
}
type Registry struct {
 Schema int `json:"schema"`
 Stage string `json:"stage"`
 Toolchain map[string]string `json:"toolchain"`
 Assets []Asset `json:"assets"`
}
var identifier = regexp.MustCompile(`^[a-z][a-z0-9_]{0,63}$`)
var versionPattern = regexp.MustCompile(`^[0-9][A-Za-z0-9._-]{0,63}$`)

func readJSON(path string, target any) error {
 f,err:=os.Open(path); if err!=nil{return err}; defer f.Close()
 d:=json.NewDecoder(io.LimitReader(f,4<<20)); d.DisallowUnknownFields()
 if err=d.Decode(target);err!=nil{return fmt.Errorf("%s: %w",path,err)}
 var extra any; if err=d.Decode(&extra);err!=io.EOF{return fmt.Errorf("%s: trailing JSON",path)}
 return nil
}
func inside(root, rel string) (string,error) {
 if rel=="" || filepath.IsAbs(rel) || strings.Contains(rel,"\\") || filepath.Clean(rel)!=rel || rel=="." || rel==".." || strings.HasPrefix(rel,"../"){return "",fmt.Errorf("unsafe path %q",rel)}
 p:=filepath.Join(root,rel)
 real,err:=filepath.EvalSymlinks(p);if err!=nil{return "",err}
 base,err:=filepath.EvalSymlinks(root);if err!=nil{return "",err}
 r,err:=filepath.Rel(base,real);if err!=nil || r==".." || strings.HasPrefix(r,".."+string(os.PathSeparator)){return "",fmt.Errorf("path escapes repository: %s",rel)}
 st,err:=os.Stat(real);if err!=nil{return "",err};if !st.Mode().IsRegular(){return "",fmt.Errorf("not a file: %s",rel)}
 return real,nil
}
func digest(path string)(string,error){
 f,err:=os.Open(path);if err!=nil{return "",err};defer f.Close()
 h:=sha256.New();if _,err=io.Copy(h,f);err!=nil{return "",err};return hex.EncodeToString(h.Sum(nil)),nil
}
func loadRegistry(root string)(Registry,map[string]Asset,error){
 var r Registry
 if err:=readJSON(filepath.Join(root,"sdk/registry.json"),&r);err!=nil{return r,nil,err}
 if r.Schema!=1 || r.Stage!="S01" || len(r.Assets)==0{return r,nil,errors.New("unsupported schema/stage or empty registry")}
 for _,k:=range []string{"blender","godot","go"}{if !versionPattern.MatchString(r.Toolchain[k]){return r,nil,fmt.Errorf("missing/invalid toolchain version: %s",k)}}
 m:=map[string]Asset{};outputs:=map[string]bool{}
 for _,a:=range r.Assets{
  if !identifier.MatchString(a.ID)||a.Revision==""||a.Kind==""{return r,nil,fmt.Errorf("invalid asset identity: %q",a.ID)}
  if _,ok:=m[a.ID];ok{return r,nil,fmt.Errorf("duplicate asset %s",a.ID)}
  if a.State!="REWORK"&&a.State!="BLOCKED"&&a.State!="CANDIDATE"&&a.State!="PLANNED"{return r,nil,fmt.Errorf("invalid review state for %s",a.ID)}
  if len(a.Dimensions)!=3{return r,nil,fmt.Errorf("invalid dimensions %s",a.ID)}
  for _,v:=range a.Dimensions{if v<=0||math.IsNaN(v)||math.IsInf(v,0){return r,nil,fmt.Errorf("invalid dimension %s",a.ID)}}
  b:=a.Budget;if b.Triangles<=0||b.Vertices<=0||b.Primitives<=0||b.Bytes<=0||b.Images<=0{return r,nil,fmt.Errorf("invalid budgets %s",a.ID)}
  if a.Artifact!="assets/generated/"+a.ID+".glb"||outputs[a.Artifact]{return r,nil,fmt.Errorf("invalid/duplicate artifact %s",a.Artifact)}
  outputs[a.Artifact]=true
  inputs:=map[string]bool{}
  for _,p:=range a.Inputs{if inputs[p]{return r,nil,fmt.Errorf("duplicate input %s",p)};inputs[p]=true;if _,err:=inside(root,p);err!=nil{return r,nil,err}}
  if !inputs[a.Builder]||!strings.HasPrefix(a.Builder,"tools/blender/")||!strings.HasSuffix(a.Builder,".py"){return r,nil,fmt.Errorf("builder must be declared Python input %s",a.ID)}
  m[a.ID]=a
 }
 for _,a:=range r.Assets{if _,err:=order(m,a.ID);err!=nil{return r,nil,err}}
 return r,m,nil
}
func order(m map[string]Asset,id string)([]Asset,error){
 visiting:=map[string]bool{};done:=map[string]bool{};var out []Asset
 var visit func(string)error
 visit=func(k string)error{
  if visiting[k]{return fmt.Errorf("dependency cycle at %s",k)}
  if done[k]{return nil}
  a,ok:=m[k];if !ok{return fmt.Errorf("unknown asset dependency %s",k)}
  visiting[k]=true
  seen:=map[string]bool{}
  for _,dep:=range a.Dependencies{if seen[dep]{return fmt.Errorf("duplicate dependency %s",dep)};seen[dep]=true;if err:=visit(dep);err!=nil{return err}}
  visiting[k]=false;done[k]=true;out=append(out,a);return nil
 }
 if err:=visit(id);err!=nil{return nil,err};return out,nil
}
type Planned struct{ID string `json:"id"`; SourceKey string `json:"source_key"`; State string `json:"state"`; Tasks []string `json:"tasks"`}
func plan(root string,r Registry,m map[string]Asset,id,mode string)([]Planned,error){
 modes:=map[string][]string{
 "fast":{"registry","source-check"},
 "art":{"registry","fetch-materials","blender-build","glb-validate"},
 "engine":{"registry","glb-validate","godot-import","godot-tests","godot-capture","frame-check"},
 "full":{"registry","fetch-materials","blender-build","glb-validate","godot-import","godot-tests","godot-capture","frame-check","visual-review","repeat-validation","apk-export","device-acceptance"},
 }
 tasks,ok:=modes[mode];if !ok{return nil,fmt.Errorf("unknown mode %s",mode)}
 assets,err:=order(m,id);if err!=nil{return nil,err}
 keys:=map[string]string{};out:=[]Planned{}
 for _,a:=range assets{
  h:=sha256.New();source:=a;source.State="";data,_:=json.Marshal(struct{Schema int; Tools map[string]string; Asset Asset}{r.Schema,r.Toolchain,source});h.Write(data)
  for _,p:=range a.Inputs{f,err:=inside(root,p);if err!=nil{return nil,err};hash,err:=digest(f);if err!=nil{return nil,err};fmt.Fprintf(h,"\x00%s\x00%s",p,hash)}
  for _,dep:=range a.Dependencies{fmt.Fprintf(h,"\x00%s\x00%s",dep,keys[dep])}
  key:=hex.EncodeToString(h.Sum(nil));keys[a.ID]=key
  out=append(out,Planned{a.ID,key,a.State,tasks})
 }
 return out,nil
}
type frameMetric struct {
 SHA string `json:"sha256"`; Size []int `json:"size"`; Mean float64 `json:"mean_luma"`; SD float64 `json:"luma_stddev"`; Black float64 `json:"black_fraction"`; White float64 `json:"white_fraction"`
}
func verifyPNG(path string,metric frameMetric)error{
 st,err:=os.Stat(path);if err!=nil{return err};if st.Size()<=0||st.Size()>20<<20{return fmt.Errorf("invalid PNG byte size: %s",path)}
 f,err:=os.Open(path);if err!=nil{return err};defer f.Close()
 cfg,err:=png.DecodeConfig(f);if err!=nil{return err}
 if cfg.Width!=720||cfg.Height!=960||len(metric.Size)!=2||metric.Size[0]!=cfg.Width||metric.Size[1]!=cfg.Height{return fmt.Errorf("unexpected frame dimensions: %s",path)}
 if _,err=f.Seek(0,0);err!=nil{return err};im,err:=png.Decode(f);if err!=nil{return err}
 if err=checkVariation(im);err!=nil{return fmt.Errorf("%s: %w",path,err)}
 sha,err:=digest(path);if err!=nil{return err};if sha!=metric.SHA{return fmt.Errorf("frame hash mismatch: %s",path)}
 return nil
}
func checkVariation(im image.Image)error{
 b:=im.Bounds();var sum,sq float64;hist:=[256]int{};n:=b.Dx()*b.Dy()
 if n==0{return errors.New("empty frame")}
 for y:=b.Min.Y;y<b.Max.Y;y++{for x:=b.Min.X;x<b.Max.X;x++{r,g,bl,_:=im.At(x,y).RGBA();v:=float64((299*r+587*g+114*bl)/1000>>8);sum+=v;sq+=v*v;hist[int(v)]++}}
 mean:=sum/float64(n);if math.Sqrt(math.Max(0,sq/float64(n)-mean*mean))<=3{return errors.New("flat frame")}
 for _,c:=range hist{if float64(c)>=.99*float64(n){return errors.New("nearly monochrome frame")}}
 return nil
}
type cameraManifest struct{
 Views []struct{Position []float64 `json:"position"`;Target []float64 `json:"target"`} `json:"views"`
 FOV float64 `json:"vertical_fov_degrees"`
 GLBSHA string `json:"glb_sha256"`
 AssetSHA string `json:"asset_sha256"`
 Renderer string `json:"renderer"`
 Driver string `json:"driver"`
}
func cameraEvidence(blender,godot string)error{
 var b,g cameraManifest
 for _,e:=range []struct{path string;out *cameraManifest}{{filepath.Join(blender,"manifest.json"),&b},{filepath.Join(godot,"metadata.json"),&g}}{
  raw,err:=os.ReadFile(e.path);if err!=nil{return err};if len(raw)>1<<20{return errors.New("oversize camera metadata")}
  if err=json.Unmarshal(raw,e.out);err!=nil{return err}
 }
 if len(b.Views)!=3||!reflect.DeepEqual(b.Views,g.Views)||b.FOV<=0||math.Abs(b.FOV-g.FOV)>.01{return errors.New("camera evidence does not match")}
 if len(b.GLBSHA)!=64||b.GLBSHA!=g.AssetSHA||g.Renderer!="mobile"||g.Driver!="vulkan"{return errors.New("asset or renderer evidence does not match")}
 return nil
}
type geometryReport struct{
 Triangles int `json:"triangles"`;Vertices int `json:"vertices"`;Primitives int `json:"primitives"`;Bytes int `json:"glb_bytes"`;Images int `json:"embedded_images"`;SHA string `json:"sha256"`
}
func verifyBudget(root string,a Asset)error{
 var r geometryReport
 if err:=readJSON(filepath.Join(root,"assets/generated/validation.json"),&r);err!=nil{return err}
 b:=a.Budget
 if r.Triangles<=0||r.Triangles>b.Triangles||r.Vertices<=0||r.Vertices>b.Vertices||r.Primitives<=0||r.Primitives>b.Primitives||r.Bytes<=0||r.Bytes>b.Bytes||r.Images<0||r.Images>b.Images{return errors.New("geometry report exceeds registry budget")}
 file,err:=inside(root,a.Artifact);if err!=nil{return err};st,err:=os.Stat(file);if err!=nil{return err};sha,err:=digest(file);if err!=nil{return err}
 if int64(r.Bytes)!=st.Size()||sha!=r.SHA{return errors.New("geometry report does not match GLB")}
 return nil
}
func verifyReview(blender,godot,metrics string)error{
 if err:=cameraEvidence(blender,godot);err!=nil{return err}
 var report map[string]frameMetric;if err:=readJSON(metrics,&report);err!=nil{return err}
 if len(report)!=12{return fmt.Errorf("expected 12 metrics, found %d",len(report))}
 for _,mode:=range []string{"day","night"}{for i:=1;i<=3;i++{
  name:=mode;if i>1{name+="_"+strconv.Itoa(i)};name+=".png"
  for _,e:=range []struct{label,folder string}{{"Blender",blender},{"Godot Mobile",godot}}{
   v,ok:=report[e.label+"/"+name];if !ok{return fmt.Errorf("missing metric %s/%s",e.label,name)}
   if err:=verifyPNG(filepath.Join(e.folder,name),v);err!=nil{return err}
  }
 }}
 return nil
}
func apkName(root,run,attempt string)(string,error){
 for _,s:=range []string{run,attempt}{v,err:=strconv.ParseUint(s,10,64);if err!=nil||v==0||strconv.FormatUint(v,10)!=s{return "",errors.New("run and attempt must be positive canonical integers")}}
 b,err:=os.ReadFile(filepath.Join(root,"export_presets.cfg"));if err!=nil{return "",err}
 re:=regexp.MustCompile(`(?m)^version/name="([^"]+)"\r?$`);v:=re.FindAllStringSubmatch(string(b),-1)
 if len(v)!=1||!versionPattern.MatchString(v[0][1]){return "",errors.New("expected exactly one safe Android version/name")}
 return fmt.Sprintf("gotham-v%s-build%s-r%s.apk",v[0][1],run,attempt),nil
}
func execute(root string,argv ...string)error{return executeEnv(root,nil,argv...)}
func executeEnv(root string,env []string,argv ...string)error{
 ctx,cancel:=context.WithTimeout(context.Background(),30*time.Minute);defer cancel()
 cmd:=exec.CommandContext(ctx,argv[0],argv[1:]...);cmd.Dir=root
 cmd.Env=append(os.Environ(),env...)
 var logs bytes.Buffer
 writer:=io.MultiWriter(os.Stdout,&logs);cmd.Stdout=writer;cmd.Stderr=writer
 if err:=cmd.Run();err!=nil{return fmt.Errorf("%s: %w",argv[0],err)}
 for _,line:=range strings.Split(logs.String(),"\n"){line=strings.TrimSpace(line);if strings.HasPrefix(line,"ERROR:")||strings.Contains(line,"SCRIPT ERROR:"){return fmt.Errorf("%s reported %s",argv[0],line)}}
 return nil
}
func executable(env, fallback string)string{if v:=os.Getenv(env);v!=""{return v};return fallback}
func runAsset(root string,a Asset,mode string)error{
 // Current Python and GDScript adapters still target the isolated old_01 scene.
 if a.ID!="old_01"||len(a.Dependencies)!=0{return errors.New("this runtime adapter supports old_01 only")}
 python:=executable("GOTHAM_PYTHON","python3");blender:=executable("GOTHAM_BLENDER","blender");godot:=executable("GOTHAM_GODOT","godot")
 switch mode {
 case "fast":return nil
 case "art":
  if err:=execute(root,python,"tools/fetch_pbr_assets.py");err!=nil{return err}
  if err:=execute(root,blender,"--background","--factory-startup","--python-exit-code","1","--python",a.Builder);err!=nil{return err}
  if err:=execute(root,python,"tools/blender/validate_asset.py");err!=nil{return err};return verifyBudget(root,a)
 case "engine":
  if err:=execute(root,python,"tools/blender/validate_asset.py");err!=nil{return err}
  if err:=verifyBudget(root,a);err!=nil{return err}
  if err:=execute(root,godot,"--headless","--render-thread","safe","--path",".","--editor","--import");err!=nil{return err}
  if err:=execute(root,godot,"--headless","--path",".","--script","res://tests/preview_checks.gd");err!=nil{return err}
  if err:=execute(root,godot,"--headless","--path",".","--quit-after","120");err!=nil{return err}
  // Capture requires an actual desktop display or an externally provided Xvfb.
  if err:=execute(root,godot,"--path",".","--rendering-method","mobile","--script","res://tools/visual/capture_hero.gd");err!=nil{return err}
  if err:=execute(root,python,"tools/visual/check_frames.py","build/artwork","build/godot-review","build/visual-review");err!=nil{return err}
  return verifyReview(filepath.Join(root,"build/artwork"),filepath.Join(root,"build/godot-review"),filepath.Join(root,"build/visual-review/visual-metrics.json"))
 default:return errors.New("full is a plan only; use validated GitHub CI for APK and repeat review")
 }
}
func rootDir()(string,error){
 if r:=os.Getenv("GOTHAM_ROOT");r!=""{return filepath.Abs(r)}
 wd,err:=os.Getwd();if err!=nil{return "",err}
 for {if _,err:=os.Stat(filepath.Join(wd,"sdk/registry.json"));err==nil{return wd,nil};p:=filepath.Dir(wd);if p==wd{return "",errors.New("repository root not found")};wd=p}
}
func cli(args []string)error{
 if len(args)==0{return errors.New("usage: gotham pipeline | check | stage | verify-budget ID | plan ID MODE | run ID MODE | review-verify BLENDER GODOT METRICS | apk-name RUN ATTEMPT")}
 root,err:=rootDir();if err!=nil{return err}
 if args[0]=="pipeline"{return pipelineCLI(root,args[1:])}
 if args[0]=="review-verify"&&len(args)==4{if err:=verifyReview(args[1],args[2],args[3]);err!=nil{return err};fmt.Println("12 frame hashes, PNGs and basic variation verified; art approval still required");return nil}
 if args[0]=="apk-name"&&len(args)==3{n,err:=apkName(root,args[1],args[2]);if err==nil{fmt.Println(n)};return err}
 r,m,err:=loadRegistry(root);if err!=nil{return err}
 switch args[0]{
 case "check","stage":
  if len(args)!=1{return errors.New("unexpected arguments")}
  if args[0]=="check"{fmt.Printf("registry valid: %d assets; current stage %s\n",len(m),r.Stage)}else{for _,a:=range r.Assets{fmt.Printf("%s %s %s (registry declaration, not acceptance)\n",r.Stage,a.ID,a.State)}}
 case "verify-budget":
  if len(args)!=2{return errors.New("expected asset ID")};a,ok:=m[args[1]];if !ok{return errors.New("unknown asset")};return verifyBudget(root,a)
 case "plan","run":
  if len(args)!=3{return errors.New("expected ID MODE")}
  p,err:=plan(root,r,m,args[1],args[2]);if err!=nil{return err}
  if args[0]=="plan"{e:=json.NewEncoder(os.Stdout);e.SetIndent("","  ");return e.Encode(p)}
  return runAsset(root,m[args[1]],args[2])
 default:return errors.New("unknown command")
 };return nil
}
func main(){if err:=cli(os.Args[1:]);err!=nil{fmt.Fprintln(os.Stderr,"gotham:",err);os.Exit(1)}}
