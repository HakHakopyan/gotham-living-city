package main
import("encoding/json";"os";"reflect";"testing";"gotham/sdk/worlddefinition")
func TestDistrictAppearanceReuse(t *testing.T){
 raw,e:=os.ReadFile("../../../world-definition/library-v1.window.appearance.json");if e!=nil{t.Fatal(e)}
 p:=districtBakePolicy{Schema:1,ID:"policy.test@1.0.0",AgeCap:80,WearMin:.2,WearMax:1.2,RoughnessDelta:.15,RoadMaterial:"asphalt_reference_01"}
 ref:=worlddefinition.AssetRef("noir.window.office.authored@0.1.0")
 a,x,e:=districtAppearance(raw,ref,"window",35,30,p);if e!=nil{t.Fatal(e)}
 b,y,e:=districtAppearance(raw,ref,"window",35,90,p);if e!=nil{t.Fatal(e)}
 if string(a)==string(b)||x.Materials["stone"].Dirt<=y.Materials["stone"].Dirt||x.Materials["stone"].Color!=y.Materials["stone"].Color{t.Fatal("district separation or palette reuse failed")}
 again,z,e:=districtAppearance(raw,ref,"window",35,30,p);if e!=nil||string(a)!=string(again)||!reflect.DeepEqual(x,z){t.Fatal("nondeterministic appearance",e)}
 var m map[string]any;if e=json.Unmarshal(a,&m);e!=nil||m["asset_ref"]!=string(ref){t.Fatal("appearance identity",e)}
 if _,_,e=districtAppearance(raw,"wrong@1.0.0","window",35,30,p);e==nil{t.Fatal("unbound source")}
 if _,_,e=districtAppearance(raw,ref,"window",35,101,p);e==nil{t.Fatal("invalid maintenance")}
 p.WearMax=3;if _,_,e=districtAppearance(raw,ref,"window",35,30,p);e==nil{t.Fatal("invalid policy")}
}
