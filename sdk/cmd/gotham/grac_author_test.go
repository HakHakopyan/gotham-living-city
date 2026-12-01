package main
import("context";"testing";"path/filepath";"os";"encoding/json";"gotham/sdk/cmd/gotham/grac")
func TestAuthorGeometry(t *testing.T){
 for _,r:=range []grac.Recipe{
 {Compiler:"bevel-box/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":25,"depth_cm":80,"height_cm":400,"bevel_cm":2}},
 {Compiler:"cornice-profile/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":310,"depth_cm":80,"height_cm":25,"lip_cm":4}},
 {Compiler:"lathe/v1",Output:"mesh",Parameters:map[string]float64{"base_radius_cm":8,"shaft_radius_cm":4,"top_radius_cm":6,"height_cm":33,"foot_cm":5,"segments":16}},
 }{a,e:=(authorCompiler{}).Compile(context.Background(),r,nil);if e!=nil{t.Fatal(e)};m,e:=grac.DecodeMesh(a);if e!=nil{t.Fatal(e)};lo,hi:=pvBounds(m);if lo[0]>=hi[0]||lo[1]>=hi[1]||lo[2]>=hi[2]{t.Fatal("collapsed bounds")};b,e:=(authorCompiler{}).Compile(context.Background(),r,nil);if e!=nil||string(a)!=string(b){t.Fatal("nondeterministic geometry")}}
 _,e:=(authorCompiler{}).Compile(context.Background(),grac.Recipe{Compiler:"bevel-box/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":10,"depth_cm":10,"height_cm":10,"bevel_cm":5}},nil);if e==nil{t.Fatal("invalid bevel accepted")}
}
func TestAuthorEntranceAssembly(t *testing.T){
 root,e:=rootDir();if e!=nil{t.Fatal(e)}
 dir:=t.TempDir();out:=filepath.Join(dir,"preview")
 cat:="world-definition/author-v2.entrance.json";ref:="noir.storefront.entrance.authored@0.3.0"
 if e=authorCLI(root,[]string{cat,filepath.Join(dir,"cas"),out,ref});e!=nil{t.Fatal(e)}
 raw,e:=os.ReadFile(filepath.Join(out,"mesh.json"));if e!=nil{t.Fatal(e)}
 m,e:=grac.DecodeMesh(raw);if e!=nil{t.Fatal(e)}
 slots:=map[string]bool{};for _,f:=range m.Faces{slots[f.Slot]=true}
 for _,s:=range []string{"stone","stone_edge","stone_base","stone_base_edge","metal","metal_edge","touch","touch_edge","glass"}{if !slots[s]{t.Fatal("missing semantic slot",s)}}
 lo,hi:=pvBounds(m);if hi[0]-lo[0]!=310||hi[2]-lo[2]!=400{t.Fatal("wrong entrance bounds",lo,hi)}
 if e=gracInspect(root,[]string{"inspect",cat,filepath.Join(dir,"cas"),filepath.Join(dir,"view.html"),ref});e!=nil{t.Fatal(e)}
 receipt,e:=os.ReadFile(filepath.Join(out,"author.json"));if e!=nil{t.Fatal(e)};var doc map[string]any;if json.Unmarshal(receipt,&doc)!=nil||doc["asset_ref"]!=ref{t.Fatal("missing receipt")}
}
