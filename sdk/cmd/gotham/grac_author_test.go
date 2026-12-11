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
func TestAuthorAssemblyContract(t *testing.T){
 root:=inspectorTestRoot(t);dir:=t.TempDir();out:=filepath.Join(dir,"preview")
 cat:="author-fixture.json";ref:="fixture.assembly@1.0.0"
 put(t,root,cat,`{"schema":2,"units":"cm","nodes":[{"id":"fixture.bevel","version":"1.0.0","kind":"element","compiler":"bevel-box/v1","output":"mesh","parameters":{"width_cm":100,"depth_cm":40,"height_cm":200,"bevel_cm":2}},{"id":"fixture.assembly","version":"1.0.0","kind":"module","compiler":"assembly/v1","output":"mesh","parameters":{},"parts":[{"role":"a","ref":"fixture.bevel@1.0.0","transform":{"translation_cm":[0,0,0]},"slots":{"surface":"finish","edge":"rim"}},{"role":"b","ref":"fixture.bevel@1.0.0","transform":{"translation_cm":[200,0,0],"quarter_turns":1},"slots":{"surface":"accent","edge":"edge"}}]}],"roots":["fixture.assembly@1.0.0"]}`)
 if e:=authorCLI(root,[]string{cat,filepath.Join(dir,"cas"),out,ref});e!=nil{t.Fatal(e)}
 raw,e:=os.ReadFile(filepath.Join(out,"mesh.json"));if e!=nil{t.Fatal(e)}
 m,e:=grac.DecodeMesh(raw);if e!=nil{t.Fatal(e)}
 slots:=map[string]bool{};for _,f:=range m.Faces{slots[f.Slot]=true}
 for _,s:=range []string{"finish","rim","accent","edge"}{if !slots[s]{t.Fatal("missing semantic slot",s)}}
 lo,hi:=pvBounds(m);if hi[0]-lo[0]!=270||hi[1]-lo[1]!=100||hi[2]-lo[2]!=200||len(m.Faces)!=52{t.Fatal("wrong synthetic assembly bounds/count",lo,hi)}
 if e=gracInspect(root,[]string{"inspect",cat,filepath.Join(dir,"cas"),filepath.Join(dir,"view.html"),ref});e!=nil{t.Fatal(e)}
 receipt,e:=os.ReadFile(filepath.Join(out,"author.json"));if e!=nil{t.Fatal(e)};var doc map[string]any;if json.Unmarshal(receipt,&doc)!=nil||doc["asset_ref"]!=ref{t.Fatal("missing receipt")}
}

// The rounded section is explicitly opt-in. Existing ellipse recipes retain
// their exact bytes and invalid or unexpected parameters fail closed.
func TestLoftRoundedSection(t *testing.T){
 p:=map[string]float64{"axis":1,"segments":16,"stations":2,"station_0_at_cm":-20,"station_0_radius_u_cm":10,"station_0_radius_v_cm":15,"station_0_offset_v_cm":0,"station_1_at_cm":20,"station_1_radius_u_cm":10,"station_1_radius_v_cm":15,"station_1_offset_v_cm":0}
 r:=grac.Recipe{Compiler:"loft-profile/v1",Output:"mesh",Parameters:p}
 c:=authorCompiler{};base,e:=c.Compile(context.Background(),r,nil);if e!=nil{t.Fatal(e)}
 p["section_power"]=2;same,e:=c.Compile(context.Background(),r,nil);if e!=nil||string(base)!=string(same){t.Fatal("default ellipse changed",e)}
 p["section_power"]=3.4;rounded,e:=c.Compile(context.Background(),r,nil);if e!=nil{t.Fatal(e)};if string(base)==string(rounded){t.Fatal("rounded section ignored")};m,e:=grac.DecodeMesh(rounded);if e!=nil{t.Fatal(e)};lo,hi:=pvBounds(m);if lo[0]!=-15||hi[0]!=15||lo[1]!=-20||hi[1]!=20||lo[2]!=-10||hi[2]!=10{t.Fatal("wrong bounds",lo,hi)}
 for _,x:=range []float64{1.9,4.1}{p["section_power"]=x;if _,e=c.Compile(context.Background(),r,nil);e==nil{t.Fatal("invalid section power accepted")}}
}
