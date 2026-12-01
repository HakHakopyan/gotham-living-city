package main
import("encoding/json";"os";"reflect";"testing";"gotham/sdk/worlddefinition")
func artFixture(t *testing.T)cityArtProfile{
 t.Helper()
 raw,e:=os.ReadFile("../../../docs/examples/gotham-art-direction-v1.json");if e!=nil{t.Fatal(e)}
 var p cityArtProfile;if e=json.Unmarshal(raw,&p);e!=nil{t.Fatal(e)}
 if e=cityArtValid(p);e!=nil{t.Fatal(e)};return p
}
func TestCityArtAppearance(t *testing.T){
 p:=artFixture(t)
 raw,e:=os.ReadFile("../../../world-definition/library-v1.window.appearance.json");if e!=nil{t.Fatal(e)}
 var a atlasAppearance;if e=json.Unmarshal(raw,&a);e!=nil{t.Fatal(e)}
 b,out,e:=districtApplyArt(raw,a,p);if e!=nil{t.Fatal(e)}
 if out.Materials["stone"].Color==a.Materials["stone"].Color||out.Materials["stone"].Relief>=a.Materials["stone"].Relief||out.Materials["metal"].Scratch>=a.Materials["metal"].Scratch||out.Seed!=a.Seed||out.Age!=a.Age{t.Fatal("art profile did not alter expected material semantics")}
 again,_,e:=districtApplyArt(raw,a,p);if e!=nil||string(again)!=string(b){t.Fatal("nondeterministic appearance",e)}
 p.ViewIndependent=false;if _,_,e=districtApplyArt(raw,a,p);e==nil{t.Fatal("camera dependent profile accepted")}
}
func TestCityArtRoad(t *testing.T){
 p:=artFixture(t)
 poor:=worlddefinition.CitySurface{Asphalt:30,Sidewalk:35,Cracks:70,Patches:65}
 rich:=worlddefinition.CitySurface{Asphalt:92,Sidewalk:90,Cracks:6,Patches:4}
 _,a,e:=districtArtRoad(poor,"asphalt@1",p);if e!=nil{t.Fatal(e)}
 _,b,e:=districtArtRoad(rich,"asphalt@1",p);if e!=nil{t.Fatal(e)}
 if a.Key==b.Key||a.CrackPixels<=b.CrackPixels||a.PatchPixels<=b.PatchPixels{t.Fatal(a,b)}
 _,again,e:=districtArtRoad(poor,"asphalt@1",p);if e!=nil||!reflect.DeepEqual(a,again){t.Fatal("road not deterministic",e)}
 _,old,e:=districtRoad(poor,"asphalt@1");if e!=nil||old.Key==a.Key{t.Fatal("old material identity reused",e)}
 p.Road.Cells=5;if _,_,e=districtArtRoad(poor,"asphalt@1",p);e==nil{t.Fatal("invalid grid accepted")}
}
