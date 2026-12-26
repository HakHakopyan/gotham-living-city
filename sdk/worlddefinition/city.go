package worlddefinition

import (
 "bytes"
 "encoding/binary"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "io"
 "math"
 "sort"
)

// CityDefinition is an offline data package. Existing Catalog owns inheritance.
type CityDefinition struct {
 Schema int `json:"schema"`
 City AssetRef `json:"city"`
 Concept AssetRef `json:"concept"`
 Climate AssetRef `json:"climate"`
 Geography AssetRef `json:"geography"`
 Seed uint64 `json:"seed"`
 Profiles Catalog `json:"profiles"`
 Streets []CityStreet `json:"streets"`
 Candidates []CityCandidate `json:"candidates"`
 Requests []CityRequest `json:"requests"`
}
type CityStreet struct {
 ID string `json:"id"`
 QualityDelta int `json:"quality_delta"`
 MaintenanceDelta int `json:"maintenance_delta"`
}
type CityCandidate struct {
 Ref AssetRef `json:"ref"`
 Kind string `json:"kind"`
 LandUses []string `json:"land_uses"`
 Wealth []int `json:"wealth_range"`
 Weight int `json:"weight"`
}
type CityRequest struct {
 ID string `json:"id"`
 Entity string `json:"entity"`
 Slot string `json:"slot"`
 Kind string `json:"kind"`
 Profile string `json:"profile"`
 Street string `json:"street"`
}
type CitySurface struct {
 Asphalt int `json:"asphalt_quality"`
 Sidewalk int `json:"sidewalk_quality"`
 Cracks int `json:"crack_density"`
 Patches int `json:"patch_density"`
}
type CityChoice struct {
 Request CityRequest `json:"request"`
 Ref AssetRef `json:"ref"`
 AssetKey string `json:"asset_definition_key"`
 ProfileKey string `json:"profile_definition_key"`
 Surface CitySurface `json:"surface_policy"`
 Maintenance int `json:"maintenance"`
 ChoiceKey string `json:"choice_key"`
}
type CityResolution struct {
 Schema int `json:"schema"`
 City AssetRef `json:"city"`
 Concept AssetRef `json:"concept"`
 Climate AssetRef `json:"climate"`
 Geography AssetRef `json:"geography"`
 Profiles []Resolved `json:"profiles"`
 Choices []CityChoice `json:"choices"`
 ReleaseAuthorized bool `json:"release_authorized"`
}
var cityFields=map[string]int{
 "wealth":100,"maintenance":100,"density":100,"age_years":500,
 "floors_min":200,"floors_max":200,"verticality":100,"facade_quality":100,
 "ornament_level":100,"asphalt_quality":100,"sidewalk_quality":100,
 "crack_density":100,"patch_density":100,"streetlight_level":100,
}
func DecodeCity(raw []byte)(CityDefinition,error){
 var c CityDefinition
 if len(raw)==0||len(raw)>2<<20{return c,fmt.Errorf("city definition size")}
 s:=json.NewDecoder(bytes.NewReader(raw));s.UseNumber()
 if e:=scanJSON(s,0);e!=nil{return c,e}
 if _,e:=s.Token();e!=io.EOF{return c,fmt.Errorf("trailing city JSON")}
 var top map[string]json.RawMessage
 if e:=json.Unmarshal(raw,&top);e!=nil{return c,e}
 for _,k:=range []string{"schema","city","concept","climate","geography","seed","profiles","streets","candidates","requests"}{if _,ok:=top[k];!ok{return c,fmt.Errorf("missing city field %s",k)}}
 for _,group:=range []struct{name string;fields []string}{
  {"streets",[]string{"id","quality_delta","maintenance_delta"}},
  {"candidates",[]string{"ref","kind","land_uses","wealth_range","weight"}},
  {"requests",[]string{"id","entity","slot","kind","profile","street"}},
 }{
  var rows []map[string]json.RawMessage
  if e:=json.Unmarshal(top[group.name],&rows);e!=nil{return c,e}
  for _,row:=range rows{for _,k:=range group.fields{if _,ok:=row[k];!ok{return c,fmt.Errorf("missing %s.%s",group.name,k)}}}
 }
 d:=json.NewDecoder(bytes.NewReader(raw));d.DisallowUnknownFields()
 if e:=d.Decode(&c);e!=nil{return c,e}
 return c,nil
}
func cityInt(p Properties,k string)int{return int(p[k].(float64))}
func cityProfile(p Resolved)error{
 if p.Kind!="district"||len(p.Properties)!=len(cityFields)+1{return fmt.Errorf("invalid district fields %s",p.ID)}
 land,ok:=p.Properties["land_use"].(string);if !ok||!assetID.MatchString(land){return fmt.Errorf("invalid land use %s",p.ID)}
 for k,max:=range cityFields{
  v,ok:=p.Properties[k].(float64);if !ok||math.IsNaN(v)||math.IsInf(v,0)||v!=math.Trunc(v)||v<0||v>float64(max){return fmt.Errorf("invalid district property %s.%s",p.ID,k)}
 }
 if cityInt(p.Properties,"floors_min")<1||cityInt(p.Properties,"floors_max")<cityInt(p.Properties,"floors_min"){return fmt.Errorf("invalid floor range")}
 return nil
}
func cityClamp(x int)int{if x<0{return 0};if x>100{return 100};return x}
func citySurface(p Properties,s CityStreet)CitySurface{
 return CitySurface{Asphalt:cityClamp(cityInt(p,"asphalt_quality")+s.QualityDelta),
  Sidewalk:cityClamp(cityInt(p,"sidewalk_quality")+s.QualityDelta),
  Cracks:cityClamp(cityInt(p,"crack_density")-s.MaintenanceDelta),
  Patches:cityClamp(cityInt(p,"patch_density")-s.MaintenanceDelta)}
}
// Blend only offline surface indices, never topology, building choices or weather.
func BlendCitySurface(a,b CitySurface,percent int)(CitySurface,error){
 if percent<0||percent>100{return CitySurface{},fmt.Errorf("invalid transition percent")}
 for _,s:=range []CitySurface{a,b}{for _,v:=range []int{s.Asphalt,s.Sidewalk,s.Cracks,s.Patches}{if v<0||v>100{return CitySurface{},fmt.Errorf("invalid surface range")}}}
 lerp:=func(x,y int)int{return (x*(100-percent)+y*percent+50)/100}
 return CitySurface{lerp(a.Asphalt,b.Asphalt),lerp(a.Sidewalk,b.Sidewalk),lerp(a.Cracks,b.Cracks),lerp(a.Patches,b.Patches)},nil
}
func ResolveCity(c CityDefinition,g AssetGraph)(CityResolution,error){
 out:=CityResolution{Schema:1,City:c.City,Concept:c.Concept,Climate:c.Climate,Geography:c.Geography,Choices:[]CityChoice{}}
 if c.Schema!=1||!validRef(c.City)||!validRef(c.Concept)||!validRef(c.Climate)||!validRef(c.Geography)||c.Seed>9007199254740991||len(c.Profiles.Models)<1||len(c.Profiles.Models)>128||len(c.Profiles.Presets)>128||len(c.Streets)<1||len(c.Streets)>64||len(c.Candidates)<1||len(c.Candidates)>1024||len(c.Requests)>4096{return out,fmt.Errorf("invalid city definition")}
 r,e:=Compile(c.Profiles);if e!=nil{return out,e}
 profiles:=map[string]Resolved{};landUses:=map[string]bool{}
 for _,p:=range r.Models{if e=cityProfile(p);e!=nil{return out,e};profiles[p.ID]=p;landUses[p.Properties["land_use"].(string)]=true}
 out.Profiles=r.Models
 streets:=map[string]CityStreet{}
 for _,s:=range c.Streets{if !assetID.MatchString(s.ID)||streets[s.ID].ID!=""||s.QualityDelta< -100||s.QualityDelta>100||s.MaintenanceDelta< -100||s.MaintenanceDelta>100{return out,fmt.Errorf("invalid/duplicate street %s",s.ID)};streets[s.ID]=s}
 candidates:=append([]CityCandidate(nil),c.Candidates...)
 sort.Slice(candidates,func(i,j int)bool{return candidates[i].Ref<candidates[j].Ref})
 seen:=map[AssetRef]bool{}
 for _,a:=range candidates{
  n,ok:=g.Nodes[a.Ref]
  if !ok||!validRef(a.Ref)||seen[a.Ref]||!assetID.MatchString(a.Kind)||n.Node.Kind!=a.Kind||len(n.DefinitionKey)!=64||len(a.Wealth)!=2||a.Wealth[0]<0||a.Wealth[1]>100||a.Wealth[0]>a.Wealth[1]||a.Weight<1||a.Weight>1000||len(a.LandUses)==0{return out,fmt.Errorf("invalid candidate %s",a.Ref)}
  seen[a.Ref]=true;uses:=map[string]bool{}
  for _,u:=range a.LandUses{if !landUses[u]||uses[u]{return out,fmt.Errorf("invalid candidate land use %s",u)};uses[u]=true}
 }
 requests:=append([]CityRequest(nil),c.Requests...)
 sort.Slice(requests,func(i,j int)bool{return requests[i].ID<requests[j].ID})
 ids:=map[string]bool{}
 for _,q:=range requests{
  p,ok:=profiles[q.Profile];s,streetOK:=streets[q.Street]
  if !ok||!streetOK||!assetID.MatchString(q.ID)||!assetID.MatchString(q.Entity)||!assetID.MatchString(q.Slot)||!assetID.MatchString(q.Kind)||ids[q.ID]{return out,fmt.Errorf("invalid request %s",q.ID)}
  ids[q.ID]=true
  pool:=[]CityCandidate{};total:=0;wealth:=cityInt(p.Properties,"wealth");land:=p.Properties["land_use"].(string)
  for _,a:=range candidates{if a.Kind!=q.Kind||wealth<a.Wealth[0]||wealth>a.Wealth[1]{continue};for _,u:=range a.LandUses{if u==land{pool=append(pool,a);total+=a.Weight;break}}}
  if total==0{return out,fmt.Errorf("no compatible candidate for %s",q.ID)}
  draw,e:=HashCanonical(struct{City AssetRef;Seed uint64;Entity,Slot,Kind string}{c.City,c.Seed,q.Entity,q.Slot,q.Kind});if e!=nil{return out,e}
  raw,e:=hex.DecodeString(draw);if e!=nil{return out,e}
  pick:=int(binary.BigEndian.Uint64(raw[:8])%uint64(total))
  chosen:=pool[0];for _,a:=range pool{if pick<a.Weight{chosen=a;break};pick-=a.Weight}
  choice:=CityChoice{Request:q,Ref:chosen.Ref,AssetKey:g.Nodes[chosen.Ref].DefinitionKey,ProfileKey:p.Key,Surface:citySurface(p.Properties,s),Maintenance:cityClamp(cityInt(p.Properties,"maintenance")+s.MaintenanceDelta)}
  choice.ChoiceKey,e=HashCanonical(struct{City,Concept,Climate,Geography AssetRef;Seed uint64;Choice CityChoice;Pool []CityCandidate}{c.City,c.Concept,c.Climate,c.Geography,c.Seed,choice,pool});if e!=nil{return out,e}
  out.Choices=append(out.Choices,choice)
 }
 return out,nil
}
