package worlddefinition
import("testing";"strings")
func TestAssetGraph(t *testing.T){
 raw:=`{"schema":2,"units":"cm","nodes":[{"id":"window","version":"1.0.0","kind":"element","compiler":"box/v1","output":"mesh","parameters":{"width_cm":100}},{"id":"floor","version":"1.0.0","kind":"assembly","compiler":"assembly/v1","output":"mesh","parameters":{},"parts":[{"role":"window","ref":"window@1.0.0","transform":{"translation_cm":[0,0,0]},"repeat":{"count":7,"step_cm":[280,0,0]}}]}],"roots":["floor@1.0.0"]}`
 c,e:=DecodeAssets([]byte(raw));if e!=nil{t.Fatal(e)};g,e:=ResolveAssets(c);if e!=nil||len(g.Order)!=2{t.Fatal(g,e)}
 h:=g.Nodes["window@1.0.0"].DefinitionKey;c.Nodes[0].Parameters["width_cm"]=150;g,e=ResolveAssets(c);if e!=nil{t.Fatal(e)};if CheckPublished(g,map[AssetRef]string{"window@1.0.0":h})==nil{t.Fatal("mutated release")}
 c.Nodes[0].Parts=[]Part{{Role:"cycle",Ref:"floor@1.0.0"}};if _,e=ResolveAssets(c);e==nil{t.Fatal("cycle")}
 for _,bad:=range []string{strings.Replace(raw,"\"schema\":2","\"schema\":2,\"schema\":2",1),strings.Replace(raw,"\"schema\":2","\"schema\":2,\"unknown\":true",1),raw+" {}",strings.Replace(raw,`"cm"`,`"mm"`,1)}{if _,e=DecodeAssets([]byte(bad));e==nil{t.Fatal("accepted invalid JSON")}}
}
func TestAssetInheritance(t *testing.T){
 n:=AssetNode{ID:"a",Version:"1.0.0",Kind:"element",Compiler:"box/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":100,"height_cm":200}}
 b:=n;b.ID="b";b.Extends=n.Ref();b.Parameters=map[string]float64{"width_cm":200}
 g,e:=ResolveAssets(AssetCatalog{2,"cm",[]AssetNode{n,b},[]AssetRef{b.Ref()}});if e!=nil{t.Fatal(e)}
 if g.Nodes[b.Ref()].Node.Parameters["height_cm"]!=200{t.Fatal("inheritance lost")}
}

func TestFractionalCentimetres(t *testing.T){
 raw:=`{"schema":2,"units":"cm","nodes":[{"id":"window","version":"1.0.0","kind":"element","compiler":"box/v1","output":"mesh","parameters":{"width_cm":148.05}}],"roots":["window@1.0.0"]}`
 c,e:=DecodeAssets([]byte(raw));if e!=nil{t.Fatal(e)};g,e:=ResolveAssets(c);if e!=nil{t.Fatal(e)};if g.Nodes["window@1.0.0"].Node.Parameters["width_cm"]!=148.05{t.Fatal("fractional cm lost")}
}
