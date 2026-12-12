package main
import("reflect";"testing";"gotham/sdk/worlddefinition")
func TestDistrictRoadDamage(t *testing.T){
 poor:=worlddefinition.CitySurface{Asphalt:30,Sidewalk:35,Cracks:70,Patches:65}
 rich:=worlddefinition.CitySurface{Asphalt:92,Sidewalk:90,Cracks:6,Patches:4}
 _,a,e:=districtRoad(poor,"asphalt@1");if e!=nil{t.Fatal(e)}
 _,b,e:=districtRoad(rich,"asphalt@1");if e!=nil{t.Fatal(e)}
 if a.Key==b.Key||a.CrackPixels<=b.CrackPixels||a.PatchPixels<=b.PatchPixels{t.Fatal(a,b)}
 _,again,e:=districtRoad(poor,"asphalt@1");if e!=nil||!reflect.DeepEqual(a,again){t.Fatal("nondeterministic road",e)}
 poor.Cracks=101;if _,_,e=districtRoad(poor,"asphalt@1");e==nil{t.Fatal("invalid damage accepted")}
}
