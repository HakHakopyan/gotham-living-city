package worlddefinition

import (
 "encoding/json"
 "reflect"
 "strings"
 "testing"
)
// Construct independent, synthetic domain data. No product asset or city
// package is required for the World Definition compiler's unit tests.
func cityFixture(t *testing.T)(CityDefinition,AssetGraph){
 t.Helper()
 props:=Properties{"land_use":"mixed","wealth":50.0,"maintenance":60.0,"density":50.0,"age_years":30.0,"floors_min":2.0,"floors_max":5.0,"verticality":50.0,"facade_quality":60.0,"ornament_level":40.0,"asphalt_quality":60.0,"sidewalk_quality":60.0,"crack_density":30.0,"patch_density":20.0,"streetlight_level":50.0}
 c:=CityDefinition{Schema:1,City:"city.fixture@1.0.0",Concept:"concept.fixture@1.0.0",Climate:"climate.fixture@1.0.0",Geography:"geography.fixture@1.0.0",Seed:127,
  Profiles:Catalog{Schema:1,Presets:[]Preset{
   {ID:"base",Kind:"district",Properties:props},
   {ID:"low",Kind:"district",Parent:"base",Properties:Properties{"wealth":20.0,"maintenance":30.0,"asphalt_quality":30.0,"crack_density":70.0}},
   {ID:"mid",Kind:"district",Parent:"base",Properties:Properties{}},
   {ID:"high",Kind:"district",Parent:"base",Properties:Properties{"wealth":90.0,"maintenance":90.0,"asphalt_quality":90.0,"crack_density":5.0}},
  },Models:[]Model{
   {ID:"profile.low",Kind:"district",Family:"district",Preset:"low"},
   {ID:"profile.mid",Kind:"district",Family:"district",Preset:"mid"},
   {ID:"profile.high",Kind:"district",Family:"district",Preset:"high"},
  }},
  Streets:[]CityStreet{{ID:"arterial",QualityDelta:10,MaintenanceDelta:10},{ID:"local",QualityDelta:0,MaintenanceDelta:0}},
  Candidates:[]CityCandidate{
   {Ref:"fixture.module@1.0.0",Kind:"module",LandUses:[]string{"mixed"},Wealth:[]int{0,100},Weight:1},
   {Ref:"fixture.detail@1.0.0",Kind:"detail",LandUses:[]string{"mixed"},Wealth:[]int{0,100},Weight:2},
  },Requests:[]CityRequest{},
 }
 for _,profile:=range []string{"low","mid","high"}{for _,kind:=range []string{"module","detail"}{c.Requests=append(c.Requests,CityRequest{ID:"review."+profile+"."+kind,Entity:"fixture.entity",Slot:kind,Kind:kind,Profile:"profile."+profile,Street:"local"})}}
 raw,e:=json.Marshal(c);if e!=nil{t.Fatal(e)}
 c,e=DecodeCity(raw);if e!=nil{t.Fatal(e)}
 cat,e:=DecodeAssets([]byte(`{"schema":2,"units":"cm","nodes":[{"id":"fixture.module","version":"1.0.0","kind":"module","compiler":"box/v1","output":"mesh","parameters":{"width_cm":100,"depth_cm":200,"height_cm":300}},{"id":"fixture.detail","version":"1.0.0","kind":"detail","compiler":"box/v1","output":"mesh","parameters":{"width_cm":10,"depth_cm":20,"height_cm":30}}],"roots":["fixture.module@1.0.0","fixture.detail@1.0.0"]}`));if e!=nil{t.Fatal(e)}
 g,e:=ResolveAssets(cat);if e!=nil{t.Fatal(e)}
 return c,g
}
func TestCityDistrictsDeterministic(t *testing.T){
 c,g:=cityFixture(t)
 a,e:=ResolveCity(c,g);if e!=nil{t.Fatal(e)}
 if len(a.Profiles)!=3||len(a.Choices)!=6||a.ReleaseAuthorized{t.Fatal(a)}
 by:=map[string]CityChoice{}
 for _,v:=range a.Choices{by[v.Request.ID]=v}
 working:=by["review.low.module"];business:=by["review.high.module"]
 if working.Ref!=business.Ref||working.AssetKey!=business.AssetKey||working.Surface.Asphalt>=business.Surface.Asphalt||working.Surface.Cracks<=business.Surface.Cracks{t.Fatal("shared geometry / different surface policy not established")}
 for i,j:=0,len(c.Candidates)-1;i<j;i,j=i+1,j-1{c.Candidates[i],c.Candidates[j]=c.Candidates[j],c.Candidates[i]}
 for i,j:=0,len(c.Requests)-1;i<j;i,j=i+1,j-1{c.Requests[i],c.Requests[j]=c.Requests[j],c.Requests[i]}
 b,e:=ResolveCity(c,g);if e!=nil||!reflect.DeepEqual(a,b){t.Fatal("input order affected output",e)}
 c.Streets[1].QualityDelta=-15
 b,e=ResolveCity(c,g);if e!=nil{t.Fatal(e)}
 for i,v:=range a.Choices{if b.Choices[i].AssetKey!=v.AssetKey||b.Choices[i].ChoiceKey==v.ChoiceKey{t.Fatal("surface change invalidated geometry or did not change choice receipt")}}
}
func TestCitySecondDataPackage(t *testing.T){
 c,g:=cityFixture(t)
 a,e:=ResolveCity(c,g);if e!=nil{t.Fatal(e)}
 c.City="city.synthetic@1.0.0";c.Concept="concept.synthetic@1.0.0";c.Climate="climate.dry@1.0.0";c.Geography="geography.synthetic@1.0.0"
 c.Profiles.Presets[0].Properties["asphalt_quality"]=float64(44)
 b,e:=ResolveCity(c,g);if e!=nil{t.Fatal(e)}
 if b.City==a.City||len(b.Choices)!=len(a.Choices){t.Fatal("city package not isolated")}
 for i,v:=range a.Choices{if b.Choices[i].AssetKey!=v.AssetKey||b.Choices[i].ChoiceKey==v.ChoiceKey{t.Fatal("city namespace leaked into asset identity or choice collided")}}
}
func TestCityRejectInvalid(t *testing.T){
 for _,change:=range []func(*CityDefinition){
  func(c *CityDefinition){c.City="unversioned"},
  func(c *CityDefinition){c.Profiles.Presets[0].Properties["wealth"]=float64(101)},
  func(c *CityDefinition){c.Profiles.Presets[1].Parent=c.Profiles.Presets[1].ID},
  func(c *CityDefinition){c.Candidates[0].Ref="missing@1.0.0"},
  func(c *CityDefinition){c.Candidates[0].Kind="window"},
  func(c *CityDefinition){c.Candidates[0].Wealth=[]int{99,100}},
  func(c *CityDefinition){c.Requests[0].Street="missing"},
  func(c *CityDefinition){c.Requests=append(c.Requests,c.Requests[0])},
 }{c,g:=cityFixture(t);change(&c);if _,e:=ResolveCity(c,g);e==nil{t.Fatal("invalid city accepted")}}
 c,_:=cityFixture(t);raw,_:=json.Marshal(c)
 for _,s:=range []string{strings.Replace(string(raw),"\"schema\":1","\"schema\":1,\"schema\":1",1),string(raw)+"{}",strings.Replace(string(raw),"\"seed\":127,","",1),strings.Replace(string(raw),"\"quality_delta\":10,","",1)}{if _,e:=DecodeCity([]byte(s));e==nil{t.Fatal("invalid JSON accepted")}}
}
func TestCitySurfaceTransition(t *testing.T){
 a:=CitySurface{30,35,70,65};b:=CitySurface{90,95,10,5}
 for _,p:=range []int{0,50,100}{got,e:=BlendCitySurface(a,b,p);if e!=nil{t.Fatal(e)};want:=map[int]CitySurface{0:a,50:{60,65,40,35},100:b}[p];if got!=want{t.Fatal(got,want)}}
 if _,e:=BlendCitySurface(a,b,101);e==nil{t.Fatal("out-of-range transition")}
}
