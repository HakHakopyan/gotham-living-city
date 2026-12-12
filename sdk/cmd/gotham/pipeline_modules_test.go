package main
import("testing";"strings")
func TestModuleVersionAndKeys(t *testing.T){
 l,_,_,_:=ciFixture()
 c:=moduleCatalog{Schema:1,Units:[]moduleUnit{
  {ID:"source.unit",Owner:"source",Version:"1.0.0",Files:[]string{"source.py"},Dependencies:map[string]string{}},
  {ID:"consumer.unit",Owner:"consumer",Version:"1.0.0",Files:[]string{"consumer.go"},Dependencies:map[string]string{"source.unit":"1.0.0"}},
  {ID:"downstream.unit",Owner:"downstream",Version:"1.0.0",Files:[]string{"downstream.go"},Dependencies:map[string]string{"consumer.unit":"1.0.0"}},
 }}
 a,e:=moduleIdentities(l,c,nil);if e!=nil{t.Fatal(e)}
 l.Components[0].Files["source.py"]=strings.Repeat("c",40)
 b,e:=moduleIdentities(l,c,nil);if e!=nil{t.Fatal(e)}
 if requireModuleBumps(a,b)==nil{t.Fatal("accepted changed source with old version")}
 ka,kb:=moduleKeys(a),moduleKeys(b);for id:=range ka{if ka[id]==kb[id]{t.Fatalf("missing transitive invalidation %s",id)}}
 c.Units[0].Files=append(c.Units[0].Files,"consumer.go")
 if _,e=moduleIdentities(l,c,nil);e==nil{t.Fatal("accepted cross-owner file")}
}
func TestModuleNumericVersion(t *testing.T){if !versionGreater("1.10.0","1.9.9")||versionGreater("1.0.0","1.0.0")||versionGreater("1.0.0","2.0.0"){t.Fatal("version order")}}
