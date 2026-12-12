package main
import("context";"testing";"gotham/sdk/cmd/gotham/grac")
func TestLoftProfile(t *testing.T){
 p:=map[string]float64{"axis":1,"segments":12,"stations":2,"station_0_at_cm":-10,"station_0_radius_u_cm":5,"station_0_radius_v_cm":4,"station_0_offset_v_cm":0,"station_1_at_cm":10,"station_1_radius_u_cm":6,"station_1_radius_v_cm":3,"station_1_offset_v_cm":1}
 b,e:=(authorCompiler{}).Compile(context.Background(),grac.Recipe{Compiler:"loft-profile/v1",Output:"mesh",Parameters:p},nil);if e!=nil{t.Fatal(e)};m,e:=grac.DecodeMesh(b);if e!=nil||len(m.Faces)!=26{t.Fatalf("invalid loft: %v %d",e,len(m.Faces))};p["station_1_at_cm"]=-12;if _,e=(authorCompiler{}).Compile(context.Background(),grac.Recipe{Compiler:"loft-profile/v1",Output:"mesh",Parameters:p},nil);e==nil{t.Fatal("accepted reversed stations")}
}
