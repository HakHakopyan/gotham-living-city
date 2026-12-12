package main

// Content-independent job adapter for the existing Pipeline Core DAG. Inputs
// select data; they never select arbitrary commands or executable code.
import (
 "context"
 "bytes"
 "io"
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "strings"
 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

type pipelineJobSpec struct {
 Schema int `json:"schema"`
 ID string `json:"id"`
 Tasks []pipelineJobStep `json:"tasks"`
}
type pipelineJobStep struct {
 ID string `json:"id"`
 Operation string `json:"operation"`
 Dependencies []string `json:"dependencies"`
 Input string `json:"input"`
 Reference string `json:"ref,omitempty"`
 Output string `json:"output"`
}
func jobPath(p string)bool{
 return p!=""&&p!="."&&p!=".."&&!filepath.IsAbs(p)&&filepath.Clean(p)==p&&!strings.Contains(p,"\\")&&!strings.HasPrefix(p,"../")&&!strings.ContainsRune(p,0)
}
func jobCompilerInputs()[]string{
 return []string{"sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go","sdk/cmd/gotham/grac_author.go","sdk/cmd/gotham/grac_preview.go"}
}
func jobWrite(root,rel string,data []byte)error{
 p,e:=outputPath(root,rel);if e!=nil{return e}
 if e=os.MkdirAll(filepath.Dir(p),0755);e!=nil{return e}
 // Never overwrite here: Pipeline Core owns clearing declared outputs.
 out,e:=os.OpenFile(p,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e}
 if _,e=out.Write(data);e!=nil{out.Close();return e}
 return out.Close()
}
func jobRead(root,rel string)([]byte,error){
 p,e:=inside(root,rel);if e!=nil{return nil,e}
 return nativeRead(p,nativeBakeLimit)
}
func jobTasks(root,manifest string,spec pipelineJobSpec)([]pipelineTask,error){
 if spec.Schema!=1||!identifier.MatchString(spec.ID)||len(spec.Tasks)<1||len(spec.Tasks)>128||!jobPath(manifest){return nil,fmt.Errorf("invalid job manifest")}
 prefix:="build/jobs/"+spec.ID+"/"
 if strings.HasPrefix(manifest,prefix){return nil,fmt.Errorf("manifest cannot be job output")}
 outputs:=map[string]bool{}
 for _,s:=range spec.Tasks{
  if !jobPath(s.Output)||!strings.HasPrefix(s.Output,prefix)||s.Output==manifest||outputs[s.Output]{return nil,fmt.Errorf("invalid/duplicate job output %s",s.Output)}
  if _,e:=outputPath(root,s.Output);e!=nil{return nil,e}
  for p:=range outputs{if strings.HasPrefix(p,s.Output+"/")||strings.HasPrefix(s.Output,p+"/"){return nil,fmt.Errorf("overlapping job outputs")}}
  outputs[s.Output]=true
 }
 tasks:=[]pipelineTask{}
 for _,s:=range spec.Tasks{
  s:=s
  if !jobPath(s.Input)||s.Input==s.Output||s.Input==manifest{return nil,fmt.Errorf("invalid job input")}
  if strings.HasPrefix(s.Input,prefix)&&!outputs[s.Input]{return nil,fmt.Errorf("unproduced job-local input %s",s.Input)}
  t:=pipelineTask{ID:s.ID,Deps:s.Dependencies,Inputs:[]string{manifest,s.Input},Outputs:[]string{s.Output},ResumeSafe:true}
  switch s.Operation{
  case "compile_mesh":
   if s.Reference==""||!strings.HasSuffix(s.Output,".mesh.json"){return nil,fmt.Errorf("compile_mesh requires explicit ref and mesh output")}
   t.Inputs=combine(t.Inputs,jobCompilerInputs())
   t.Action=func()error{
    plan,e:=authorPlan(root,s.Input);if e!=nil{return e}
    key,ok:=plan.Refs[worlddefinition.AssetRef(s.Reference)];if !ok{return fmt.Errorf("unknown requested ref %s",s.Reference)}
    // Disposable CAS per task; reuse existing GRAC implementation and no
    // external tool. Persistent/remote transport is a separate explicit job.
    tmp,e:=os.MkdirTemp("","gotham-job-cas-");if e!=nil{return e};defer os.RemoveAll(tmp)
    tmp,e=filepath.EvalSymlinks(tmp);if e!=nil{return e}
    store,e:=grac.OpenCAS(tmp);if e!=nil{return e}
    a,e:=grac.NewBuilder(plan,store,authorCompilers(),4).Resolve(context.Background(),key);if e!=nil{return e}
    if _,e=grac.DecodeMesh(a.Data);e!=nil{return e}
    return jobWrite(root,s.Output,a.Data)
   }
  case "validate_mesh":
   if s.Reference!=""||!strings.HasSuffix(s.Output,".json"){return nil,fmt.Errorf("invalid validate_mesh declaration")}
   t.Action=func()error{
    data,e:=jobRead(root,s.Input);if e!=nil{return e}
    m,e:=grac.DecodeMesh(data);if e!=nil{return e}
    lo,hi:=pvBounds(m)
    report,e:=nativeJSON(map[string]any{"schema":1,"mesh_sha256":nativeSHA(data),"faces":len(m.Faces),"vertices":len(m.Vertices),"size_m":inspectSize(lo,hi),"release_authorized":false});if e!=nil{return e}
    return jobWrite(root,s.Output,report)
   }
  case "export_prepared":
   if s.Reference!=""||!strings.HasSuffix(s.Output,".glb"){return nil,fmt.Errorf("invalid export_prepared declaration")}
   t.Action=func()error{
    data,e:=jobRead(root,s.Input);if e!=nil{return e}
    glb,e:=grac.PreparedGLB(data);if e!=nil{return e}
    return jobWrite(root,s.Output,glb)
   }
  default:return nil,fmt.Errorf("unsupported job operation %s",s.Operation)
  }
  tasks=append(tasks,t)
 }
 // Existing DAG checks cycles, duplicate tasks and generated input closure.
 return sortTasks(tasks)
}
func pipelineJobCLI(root string,args []string)error{
 if len(args)!=2{return fmt.Errorf("usage: gotham pipeline job plan|run|resume MANIFEST")}
 if args[0]!="plan"&&args[0]!="run"&&args[0]!="resume"{return fmt.Errorf("unknown job command")}
 p,e:=inside(root,args[1]);if e!=nil{return e}
 raw,e:=nativeRead(p,1<<20);if e!=nil{return e}
 var spec pipelineJobSpec
 d:=json.NewDecoder(bytes.NewReader(raw));d.DisallowUnknownFields()
 if e=d.Decode(&spec);e!=nil{return e}
 if e=d.Decode(new(any));e!=io.EOF{return fmt.Errorf("trailing job manifest") }
 tasks,e:=jobTasks(root,args[1],spec);if e!=nil{return e}
 if args[0]=="plan"{return json.NewEncoder(os.Stdout).Encode(map[string]any{"schema":1,"job":spec.ID,"scope":"content_independent_diagnostic","tasks":tasks,"release_authorized":false})}
 produced:=map[string]bool{};for _,t:=range tasks{for _,p:=range t.Outputs{produced[p]=true}}
 external:=[]string{};for _,t:=range tasks{for _,p:=range t.Inputs{if !produced[p]{external=combine(external,[]string{p})}}}
 hashes,e:=fileHashes(root,external);if e!=nil{return e}
 if hashes[args[1]]!=nativeSHA(raw){return fmt.Errorf("job manifest changed during planning")}
 identities:=[]string{};for p,h:=range hashes{identities=append(identities,p+":"+h)}
 key,e:=pipelineSource(root,nativeSHA(raw),tasks,identities);if e!=nil{return e}
 return runPipeline(root,spec.ID,"job",key,tasks,args[0]=="resume")
}
