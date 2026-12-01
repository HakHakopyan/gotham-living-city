package main

import(
 "encoding/json"
 "os"
 "path/filepath"
 "strings"
 "testing"
)
func TestGRACInspectorCandidate(t *testing.T){
 root,e:=rootDir();if e!=nil{t.Fatal(e)}
 dir:=t.TempDir();out:=filepath.Join(dir,"view.html")
 args:=[]string{"inspect","world-definition/stylized-noir.assets.json",filepath.Join(dir,"cas"),out,"building.old_01.stylized@0.1.0","world-definition/stylized-noir.assets.json","noir.window.office@0.1.0"}
 if e=gracInspect(root,args);e!=nil{t.Fatal(e)}
 raw,e:=os.ReadFile(out);if e!=nil{t.Fatal(e)}
 open:="<script id=\"payload\" type=\"application/json\">";_,body,ok:=strings.Cut(string(raw),open);if !ok{t.Fatal("missing payload")};payload,_,ok:=strings.Cut(body,"</script>");if !ok{t.Fatal("missing end")}
 var models []inspectModel;if e=json.Unmarshal([]byte(payload),&models);e!=nil{t.Fatal(e)}
 if len(models)!=2||models[0].Size!=[3]float64{23,25,29}||models[0].MeshSHA!="449b7a1a9f14a0e650db47a04b6910b9006270050c9934915d0f54838bf452a8"{t.Fatal("unexpected candidate mesh")}
 for _,m:=range models{offset:=0;for _,g:=range m.Groups{if g.Start!=offset||g.End<=g.Start{t.Fatal("invalid group coverage")};offset=g.End};if offset!=len(m.Mesh.Faces){t.Fatal("incomplete group mapping")}}
 if models[0].Style["stone"]!="#A6A09A"{t.Fatal("wrong style palette")}
 if e=gracInspect(root,args);e==nil{t.Fatal("overwrote prior inspection")}
}
