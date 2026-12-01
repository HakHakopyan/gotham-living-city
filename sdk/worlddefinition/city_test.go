package worlddefinition

import (
 "encoding/json"
 "os"
 "reflect"
 "strings"
 "testing"
)
func cityFixture(t *testing.T)(CityDefinition,AssetGraph){
 t.Helper()
 raw,e:=os.ReadFile("../../world-definition/cities/gotham.json");if e!=nil{t.Fatal(e)}
 c,e:=DecodeCity(raw);if e!=nil{t.Fatal(e)}
 raw,e=os.ReadFile("../../world-definition/library-v1.assets.json");if e!=nil{t.Fatal(e)}
 cat,e:=DecodeAssets(raw);if e!=nil{t.Fatal(e)}
 g,e:=ResolveAssets(cat);if e!=nil{t.Fatal(e)}
 return c,g
}
func TestCityDistrictsDeterministic(t *testing.T){
 c,g:=cityFixture(t)
 a,e:=ResolveCity(c,g);if e!=nil{t.Fatal(e)}
 if len(a.Profiles)!=6||len(a.Choices)!=6||a.ReleaseAuthorized{t.Fatal(a)}
 by:=map[string]CityChoice{}
 for _,v:=range a.Choices{by[v.Request.ID]=v}
 working:=by["review.working_class.window"];business:=by["review.business_core.window"]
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
