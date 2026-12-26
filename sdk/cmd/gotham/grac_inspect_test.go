package main

import(
 "encoding/json"
 "os"
 "path/filepath"
 "strings"
 "testing"
)
const inspectorFixture="sdk/cmd/gotham/testdata/grac-contract.assets.json"
func inspectorTestRoot(t *testing.T)string{
 t.Helper()
 source,e:=rootDir();if e!=nil{t.Fatal(e)}
 root:=t.TempDir()
 // Only compiler identity sources and a synthetic catalog. No product
 // registry, city definition, art assets or default style are available.
 for _,p:=range []string{inspectorFixture,"sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go","sdk/cmd/gotham/grac_author.go","sdk/cmd/gotham/grac_preview.go"}{
  raw,e:=os.ReadFile(filepath.Join(source,p));if e!=nil{t.Fatal(e)}
  put(t,root,p,string(raw))
 }
 return root
}
func inspectorModels(t *testing.T,out string)[]inspectModel{
 t.Helper()
 raw,e:=os.ReadFile(out);if e!=nil{t.Fatal(e)}
 open:="<script id=\"payload\" type=\"application/json\">"
 _,body,ok:=strings.Cut(string(raw),open);if !ok{t.Fatal("missing payload")}
 payload,_,ok:=strings.Cut(body,"</script>");if !ok{t.Fatal("missing end")}
 var models []inspectModel;if e=json.Unmarshal([]byte(payload),&models);e!=nil{t.Fatal(e)}
 return models
}
func TestGRACInspectorSyntheticContract(t *testing.T){
 root:=inspectorTestRoot(t);dir:=t.TempDir();out:=filepath.Join(dir,"view.html")
 args:=[]string{"inspect",inspectorFixture,filepath.Join(dir,"cas"),out,"fixture.composition@1.0.0",inspectorFixture,"fixture.primitive@1.0.0"}
 if e:=gracInspect(root,args);e!=nil{t.Fatal(e)}
 models:=inspectorModels(t,out)
 if len(models)!=2||models[0].Size!=[3]float64{3.5,2,7}||models[1].Size!=[3]float64{1,2,3}||len(models[0].Mesh.Faces)!=18||len(models[1].Mesh.Faces)!=6||len(models[0].MeshSHA)!=64{t.Fatal("unexpected fixture geometry")}
 for _,m:=range models{offset:=0;for _,g:=range m.Groups{if g.Start!=offset||g.End<=g.Start{t.Fatal("invalid group coverage")};offset=g.End};if offset!=len(m.Mesh.Faces){t.Fatal("incomplete group mapping")}}
 if len(models[0].Groups)!=2||models[0].Groups[0].End!=12||models[0].Groups[1].Start!=12{t.Fatal("repeat/rotation mapping")}
 if models[0].Style["stone"]!=models[0].Palette["stone"]{t.Fatal("default palette must not require a city style")}
 if e:=gracInspect(root,args);e==nil{t.Fatal("overwrote prior inspection")}
 args[3]=filepath.Join(dir,"repeat.html")
 if e:=gracInspect(root,args);e!=nil{t.Fatal(e)}
 repeat:=inspectorModels(t,args[3])
 if repeat[0].MeshSHA!=models[0].MeshSHA||repeat[0].RecipeKey!=models[0].RecipeKey{t.Fatal("nondeterministic inspector")}
}
func TestGRACInspectorExplicitPalette(t *testing.T){
 root:=inspectorTestRoot(t);dir:=t.TempDir();out:=filepath.Join(dir,"style.html")
 put(t,root,"fixture-style.json",`{"schema":1,"scope":"authoring_preview_candidates_not_runtime","materials":{"surface":{"preview_color":"#123456"}}}`)
 args:=[]string{"inspect",inspectorFixture,filepath.Join(dir,"cas"),out,"fixture.primitive@1.0.0","--style","fixture-style.json"}
 if e:=gracInspect(root,args);e!=nil{t.Fatal(e)}
 if m:=inspectorModels(t,out);len(m)!=1||m[0].Style["surface"]!="#123456"{t.Fatal("explicit palette missing")}
 args[3]=filepath.Join(dir,"invalid.html");args[6]="missing.json"
 if e:=gracInspect(root,args);e==nil{t.Fatal("missing profile accepted")}
}
