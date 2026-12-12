package main
import("encoding/json";"reflect";"testing";"gotham/sdk/worlddefinition")
func artFixture(t *testing.T)cityArtProfile{
 t.Helper()
 p:=cityArtProfile{Schema:1,ID:"art.fixture@1.0.0",Concept:"concept.fixture@1.0.0",ViewIndependent:true,ShapeLanguage:"fixture",DetailScaleCM:20,LightingIntent:"world-space",AtmosphereIntent:"test",
  Material:artMaterialPolicy{Palette:map[string]string{"surface":"#52666C","accent":"#26434D"},Mix:.28,Relief:.32,Scratch:.2,Chip:.5,Runoff:.85,EdgeWidth:1.75},
  Road:artRoadPolicy{Color:"#34404A",Cells:4,CrackWidth:2.1,Grain:1.5,Tone:15,PatchContrast:12}}
 if e:=cityArtValid(p);e!=nil{t.Fatal(e)};return p
}
func TestCityArtAppearance(t *testing.T){
 p:=artFixture(t);raw:=syntheticAppearance(t)
 var a atlasAppearance;if e:=json.Unmarshal(raw,&a);e!=nil{t.Fatal(e)}
 b,out,e:=districtApplyArt(raw,a,p);if e!=nil{t.Fatal(e)}
 if out.Materials["surface"].Color==a.Materials["surface"].Color||out.Materials["surface"].Relief>=a.Materials["surface"].Relief||out.Materials["accent"].Scratch>=a.Materials["accent"].Scratch||out.Seed!=a.Seed||out.Age!=a.Age{t.Fatal("art profile did not alter expected material semantics")}
 if out.Materials["surface_edge"].Color!=out.Materials["surface"].Color{t.Fatal("edge role fallback")}
 again,_,e:=districtApplyArt(raw,a,p);if e!=nil||string(again)!=string(b){t.Fatal("nondeterministic appearance",e)}
 p.Material.Palette["surface_edge"]="#FFFFFF"
 _,edge,e:=districtApplyArt(raw,a,p);if e!=nil||edge.Materials["surface_edge"].Color==edge.Materials["surface"].Color{t.Fatal("explicit role not used",e)}
 delete(p.Material.Palette,"accent")
 if _,_,e=districtApplyArt(raw,a,p);e==nil{t.Fatal("missing semantic slot accepted")}
 p.ViewIndependent=false;if e=cityArtValid(p);e==nil{t.Fatal("camera dependent profile accepted")}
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
