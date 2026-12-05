package main
import("encoding/json";"os";"path/filepath";"testing";"gotham/sdk/cmd/gotham/grac")
func jobFixture(t *testing.T,root,id,ref string)pipelineJobSpec{
 t.Helper()
 dir:="build/jobs/"+id+"/"
 spec:=pipelineJobSpec{Schema:1,ID:id,Tasks:[]pipelineJobStep{
  {ID:"check",Operation:"validate_mesh",Dependencies:[]string{"compile"},Input:dir+"mesh.mesh.json",Output:dir+"report.json"},
  {ID:"compile",Operation:"compile_mesh",Input:inspectorFixture,Reference:ref,Output:dir+"mesh.mesh.json"},
 }}
 raw,e:=json.Marshal(spec);if e!=nil{t.Fatal(e)};put(t,root,id+".json",string(raw));return spec
}
func TestPipelineJobIndependentContent(t *testing.T){
 root:=inspectorTestRoot(t)
 // There is no registry, city scene, material catalog or production asset.
 for _,tc:=range []struct{id,ref string;faces int}{{"first","fixture.primitive@1.0.0",6},{"second","fixture.composition@1.0.0",18}}{
  jobFixture(t,root,tc.id,tc.ref)
  for _,op:=range []string{"plan","run","resume"}{if e:=pipelineJobCLI(root,[]string{op,tc.id+".json"});e!=nil{t.Fatal(op,e)}}
  dir:=filepath.Join(root,"build/jobs",tc.id)
  b,e:=os.ReadFile(filepath.Join(dir,"mesh.mesh.json"));if e!=nil{t.Fatal(e)}
  m,e:=grac.DecodeMesh(b);if e!=nil||len(m.Faces)!=tc.faces{t.Fatal("wrong geometry",e)}
  var r struct{Schema int `json:"schema"`;Mesh string `json:"mesh_sha256"`;Faces int `json:"faces"`;Vertices int `json:"vertices"`;Size [3]float64 `json:"size_m"`;Release bool `json:"release_authorized"`}
  if e=readJSON(filepath.Join(dir,"report.json"),&r);e!=nil||r.Mesh!=nativeSHA(b)||r.Release||r.Faces!=tc.faces{t.Fatal(r,e)}
  var j pipelineJournal
  if e=readJSON(filepath.Join(root,"build/pipeline",tc.id+"-job.json"),&j);e!=nil||j.Tasks["compile"].Attempts!=1||j.State!="TECHNICAL_PASS"{t.Fatal(j,e)}
  // Tampered declared output is rebuilt, not treated as an accepted cache hit.
  if e=os.WriteFile(filepath.Join(dir,"mesh.mesh.json"),[]byte("tampered"),0600);e!=nil{t.Fatal(e)}
  if e=pipelineJobCLI(root,[]string{"resume",tc.id+".json"});e!=nil{t.Fatal(e)}
  after,e:=os.ReadFile(filepath.Join(dir,"mesh.mesh.json"));if e!=nil||string(after)!=string(b){t.Fatal("tamper not repaired",e)}
 }
}
func TestPipelineJobRejectsUnsafeContracts(t *testing.T){
 root:=inspectorTestRoot(t)
 for _,change:=range []func(*pipelineJobSpec){
  func(p *pipelineJobSpec){p.ID="../escape"},
  func(p *pipelineJobSpec){p.Tasks[0].Dependencies=nil},
  func(p *pipelineJobSpec){p.Tasks[0].Operation="shell"},
  func(p *pipelineJobSpec){p.Tasks[0].Output="assets/generated/wrong.glb"},
  func(p *pipelineJobSpec){p.Tasks[0].Output=p.Tasks[1].Output},
  func(p *pipelineJobSpec){p.Tasks[0].Input="build/jobs/fixture/missing.json"},
  func(p *pipelineJobSpec){p.Tasks[1].Reference=""},
  func(p *pipelineJobSpec){p.Tasks[1].Dependencies=[]string{"check"}},
 }{p:=jobFixture(t,root,"fixture","fixture.primitive@1.0.0");change(&p);if _,e:=jobTasks(root,"fixture.json",p);e==nil{t.Fatal("unsafe job accepted",p)}}
}
func TestPipelineJobPreparedExport(t *testing.T){
 root:=inspectorTestRoot(t)
 raw:=`{"schema":1,"units":"cm","surfaces":[{"name":"triangle","material":"mat","vertices":[{"position_cm":[0,0,0],"normal":[0,0,1],"uv":[0,0]},{"position_cm":[100,0,0],"normal":[0,0,1],"uv":[1,0]},{"position_cm":[0,100,0],"normal":[0,0,1],"uv":[0,1]}],"indices":[0,1,2]}],"materials":{"mat":{"base_color_linear":[0.5,0.5,0.5,1],"metallic":0,"roughness":0.8,"emissive_linear":[0,0,0]}}}`
 put(t,root,"triangle.json",raw)
 p:=pipelineJobSpec{Schema:1,ID:"triangle",Tasks:[]pipelineJobStep{{ID:"export",Operation:"export_prepared",Input:"triangle.json",Output:"build/jobs/triangle/triangle.glb"}}}
 b,e:=json.Marshal(p);if e!=nil{t.Fatal(e)};put(t,root,"job.json",string(b))
 if e=pipelineJobCLI(root,[]string{"run","job.json"});e!=nil{t.Fatal(e)}
 got,e:=os.ReadFile(filepath.Join(root,p.Tasks[0].Output));if e!=nil{t.Fatal(e)}
 expected,e:=grac.PreparedGLB([]byte(raw));if e!=nil||string(got)!=string(expected)||string(got[:4])!="glTF"{t.Fatal("wrong export",e)}
}
