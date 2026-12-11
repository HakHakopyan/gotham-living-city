package grac
import("context";"testing";"gotham/sdk/worlddefinition")
func TestMeshLancetAndPlacement(t *testing.T){
 c:=MeshCompiler{};r:=Recipe{Compiler:"lancet/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":148,"spring_cm":155,"rise_cm":82}}
 data,e:=c.Compile(context.Background(),r,nil);if e!=nil{t.Fatal(e)};m,e:=DecodeMesh(data);if e!=nil{t.Fatal(e)}
 slots:=map[string]int{};for _,f:=range m.Faces{slots[f.Slot]++};if slots["glass"]!=1||slots["stone"]==0||slots["metal"]==0||slots["masonry"]==0{t.Fatal(slots)}
 a:=Mesh{Schema:2};edge:=Edge{Transform:worlddefinition.Transform{TranslationCM:[3]float64{100,200,300},QuarterTurns:1},Repeat:&worlddefinition.Repeat{Count:7,StepCM:[3]float64{0,280,0}},Slots:map[string]string{"glass":"warm_windows"}}
 if e=appendPlaced(&a,m,edge);e!=nil{t.Fatal(e)};if e=a.Validate();e!=nil{t.Fatal(e)};if len(a.Vertices)!=len(m.Vertices)*7||len(a.Faces)!=len(m.Faces)*7{t.Fatal("repeat")}
 if a.Vertices[0][0]!=100-m.Vertices[0][1]||a.Vertices[0][1]!=200+m.Vertices[0][0]{t.Fatal("rotation")}
 edge.Slots=map[string]string{"absent":"stone"};if appendPlaced(&a,m,edge)==nil{t.Fatal("unknown slot")}
}
func TestBoxMesh(t *testing.T){
 m:=Mesh{Schema:2};box(&m,"surface",0,0,0,100,200,300);if e:=m.Validate();e!=nil{t.Fatal(e)};if len(m.Vertices)!=8||len(m.Faces)!=6{t.Fatal("box")}
 m.Faces[0].Indices[0]=100;if m.Validate()==nil{t.Fatal("bad index")}
}
