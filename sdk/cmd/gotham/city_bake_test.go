package main
import("encoding/json";"reflect";"testing";"gotham/sdk/worlddefinition")

func syntheticAppearance(t *testing.T)[]byte{
 t.Helper()
 mat:=atlasMaterial{Color:"#908070",Worn:"#B4A090",Oxide:"#406060",Rough:.7,Metal:.2,Wear:.5,Dirt:.6,Relief:.2,Scratch:.4,EdgeWidth:1}
 raw,e:=json.Marshal(map[string]any{"schema":1,"seed":7,"age_years":35,"asset_ref":"fixture.module@1.0.0","kind":"module","materials":map[string]atlasMaterial{"surface":mat,"surface_edge":mat,"accent":mat}})
 if e!=nil{t.Fatal(e)}
 return raw
}
func TestDistrictAppearanceReuse(t *testing.T){
 raw:=syntheticAppearance(t)
 p:=districtBakePolicy{Schema:1,ID:"policy.test@1.0.0",AgeCap:80,WearMin:.2,WearMax:1.2,RoughnessDelta:.15,RoadMaterial:"fixture_road"}
 ref:=worlddefinition.AssetRef("fixture.module@1.0.0")
 a,x,e:=districtAppearance(raw,ref,"module",35,30,p);if e!=nil{t.Fatal(e)}
 b,y,e:=districtAppearance(raw,ref,"module",35,90,p);if e!=nil{t.Fatal(e)}
 if string(a)==string(b)||x.Materials["surface"].Dirt<=y.Materials["surface"].Dirt||x.Materials["surface"].Color!=y.Materials["surface"].Color{t.Fatal("district separation or palette reuse failed")}
 again,z,e:=districtAppearance(raw,ref,"module",35,30,p);if e!=nil||string(a)!=string(again)||!reflect.DeepEqual(x,z){t.Fatal("nondeterministic appearance",e)}
 var m map[string]any;if e=json.Unmarshal(a,&m);e!=nil||m["asset_ref"]!=string(ref){t.Fatal("appearance identity",e)}
 if _,_,e=districtAppearance(raw,"wrong@1.0.0","module",35,30,p);e==nil{t.Fatal("unbound source")}
 if _,_,e=districtAppearance(raw,ref,"detail",35,30,p);e==nil{t.Fatal("kind mismatch")}
 if _,_,e=districtAppearance(raw,ref,"module",35,101,p);e==nil{t.Fatal("invalid maintenance")}
 p.WearMax=3;if _,_,e=districtAppearance(raw,ref,"module",35,30,p);e==nil{t.Fatal("invalid policy")}
}
