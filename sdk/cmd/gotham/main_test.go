package main

import (
 "encoding/json"
 "image"
 "image/color"
 "image/png"
 "os"
 "path/filepath"
 "strings"
 "testing"
)
func put(t *testing.T,root,rel,content string){t.Helper();p:=filepath.Join(root,rel);if err:=os.MkdirAll(filepath.Dir(p),0755);err!=nil{t.Fatal(err)};if err:=os.WriteFile(p,[]byte(content),0600);err!=nil{t.Fatal(err)}}
func fixture(t *testing.T)(string,Registry,map[string]Asset){
 t.Helper();root:=t.TempDir();put(t,root,"tools/blender/a.py","source-a");put(t,root,"tools/blender/b.py","source-b")
 a:=Asset{ID:"a",Kind:"module",Revision:"1",State:"REWORK",Dimensions:[]float64{1,1,1},Inputs:[]string{"tools/blender/a.py"},Builder:"tools/blender/a.py",Artifact:"assets/generated/a.glb",Budget:Budget{100,200,2,1000,1}}
 b:=a;b.ID="b";b.Builder="tools/blender/b.py";b.Inputs=[]string{b.Builder};b.Artifact="assets/generated/b.glb";b.Dependencies=[]string{"a"}
 r:=Registry{1,"S01",map[string]string{"blender":"4.2.9","godot":"4.5.1","go":"1.23"},[]Asset{a,b}}
 data,err:=json.Marshal(r);if err!=nil{t.Fatal(err)};put(t,root,"sdk/registry.json",string(data))
 rr,m,err:=loadRegistry(root);if err!=nil{t.Fatal(err)};return root,rr,m
}
func TestDAGAndFingerprint(t *testing.T){
 root,r,m:=fixture(t);p,err:=plan(root,r,m,"b","art");if err!=nil{t.Fatal(err)}
 if len(p)!=2||p[0].ID!="a"||p[1].ID!="b"{t.Fatalf("bad dependency order %+v",p)}
 again,err:=plan(root,r,m,"b","art");if err!=nil||again[1].SourceKey!=p[1].SourceKey{t.Fatal("nondeterministic key")}
 put(t,root,"tools/blender/a.py","changed");q,err:=plan(root,r,m,"b","art");if err!=nil{t.Fatal(err)}
 if q[0].SourceKey==p[0].SourceKey||q[1].SourceKey==p[1].SourceKey{t.Fatal("dependency change did not invalidate key")}
 a:=m["a"];a.Dependencies=[]string{"b"};m["a"]=a;if _,err:=order(m,"b");err==nil{t.Fatal("accepted cycle")}
 a.Dependencies=[]string{"missing"};m["a"]=a;if _,err:=order(m,"b");err==nil{t.Fatal("accepted missing dependency")}
}
func TestPathAndVersion(t *testing.T){
 root,_,_:=fixture(t)
 for _,p:=range []string{"../outside","/etc/passwd","tools/../sdk/registry.json"}{if _,err:=inside(root,p);err==nil{t.Fatalf("accepted unsafe %s",p)}}
 outside:=t.TempDir();put(t,outside,"x","x");if err:=os.Symlink(filepath.Join(outside,"x"),filepath.Join(root,"link"));err!=nil{t.Fatal(err)};if _,err:=inside(root,"link");err==nil{t.Fatal("accepted escaping symlink")}
 put(t,root,"export_presets.cfg","version/name=\"0.6.0-hero\"\n")
 name,err:=apkName(root,"61","2");if err!=nil||name!="gotham-v0.6.0-hero-build61-r2.apk"{t.Fatalf("%s %v",name,err)}
 for _,bad:=range []string{"0","-1","01","abc","1/2"}{if _,err:=apkName(root,bad,"1");err==nil{t.Fatal("accepted bad run number")}}
 put(t,root,"export_presets.cfg","version/name=\"../unsafe\"\n");if _,err:=apkName(root,"1","1");err==nil{t.Fatal("accepted unsafe version")}
}
func TestRegistryRejectsUnknownFields(t *testing.T){
 root,_,_:=fixture(t);path:=filepath.Join(root,"sdk/registry.json");b,err:=os.ReadFile(path);if err!=nil{t.Fatal(err)};put(t,root,"sdk/registry.json",strings.Replace(string(b),"{","{\"unexpected\":true,",1));if _,_,err:=loadRegistry(root);err==nil{t.Fatal("accepted unknown schema field")}
}
func TestPNGAndTamper(t *testing.T){
 root:=t.TempDir();path:=filepath.Join(root,"view.png")
 im:=image.NewRGBA(image.Rect(0,0,720,960))
 for y:=0;y<960;y++{for x:=0;x<720;x++{im.SetRGBA(x,y,color.RGBA{uint8(x%256),uint8(y%256),75,255})}}
 f,err:=os.Create(path);if err!=nil{t.Fatal(err)};if err=png.Encode(f,im);err!=nil{t.Fatal(err)};f.Close()
 sha,err:=digest(path);if err!=nil{t.Fatal(err)};m:=frameMetric{SHA:sha,Size:[]int{720,960}}
 if err=verifyPNG(path,m);err!=nil{t.Fatal(err)}
 m.SHA="wrong";if err=verifyPNG(path,m);err==nil{t.Fatal("accepted tampered hash")}
 if err=checkVariation(image.NewRGBA(image.Rect(0,0,12,12)));err==nil{t.Fatal("accepted flat image")}
 m.SHA=sha;m.Size=[]int{1,1};if err=verifyPNG(path,m);err==nil{t.Fatal("accepted bad dimensions")}
}
func TestModes(t *testing.T){
 root,r,m:=fixture(t);if _,err:=plan(root,r,m,"b","bogus");err==nil{t.Fatal("accepted unknown mode")};p,err:=plan(root,r,m,"b","full");if err!=nil{t.Fatal(err)}
 if strings.Join(p[1].Tasks,",")!="registry,fetch-materials,blender-build,glb-validate,godot-import,godot-tests,godot-capture,frame-check,visual-review,repeat-validation,apk-export,device-acceptance"{t.Fatal("gate order changed")}
}

func TestCameraEvidence(t *testing.T){
 b,g:=t.TempDir(),t.TempDir()
 sha:=strings.Repeat("a",64)
 views:="[{\"position\":[1,2,3],\"target\":[0,0,1]},{\"position\":[4,5,6],\"target\":[0,0,1]},{\"position\":[7,8,9],\"target\":[0,0,1]}]"
 put(t,b,"manifest.json","{\"views\":"+views+",\"vertical_fov_degrees\":49,\"glb_sha256\":\""+sha+"\"}")
 meta:="{\"views\":"+views+",\"vertical_fov_degrees\":49,\"asset_sha256\":\""+sha+"\",\"renderer\":\"mobile\",\"driver\":\"vulkan\"}"
 put(t,g,"metadata.json",meta);if err:=cameraEvidence(b,g);err!=nil{t.Fatal(err)}
 put(t,g,"metadata.json",strings.Replace(meta,"49","50",1));if err:=cameraEvidence(b,g);err==nil{t.Fatal("accepted different camera")}
 put(t,g,"metadata.json",strings.Replace(meta,"vulkan","dummy",1));if err:=cameraEvidence(b,g);err==nil{t.Fatal("accepted dummy renderer")}
}
func TestBudget(t *testing.T){
 root,_,m:=fixture(t);a:=m["a"];put(t,root,a.Artifact,"glb");sha,err:=digest(filepath.Join(root,a.Artifact));if err!=nil{t.Fatal(err)}
 r:=geometryReport{50,100,1,3,1,sha};raw,_:=json.Marshal(r);put(t,root,"assets/generated/validation.json",string(raw))
 if err=verifyBudget(root,a);err!=nil{t.Fatal(err)}
 r.Triangles=101;raw,_=json.Marshal(r);put(t,root,"assets/generated/validation.json",string(raw));if err=verifyBudget(root,a);err==nil{t.Fatal("accepted budget regression")}
}
