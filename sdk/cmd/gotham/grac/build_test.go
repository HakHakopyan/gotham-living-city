package grac
import("context";"testing";"strings";"sync";"fmt";"os";"gotham/sdk/worlddefinition")
type fakeCompiler struct{}
func(fakeCompiler)Compile(_ context.Context,r Recipe,deps []Artifact)([]byte,error){return []byte(fmt.Sprint(r.Parameters,r.Edges,len(deps))),nil}
func graphFixture(t *testing.T)Plan{
 t.Helper();n:=worlddefinition.AssetNode{ID:"window",Version:"1.0.0",Kind:"element",Compiler:"fake",Output:"mesh",Parameters:map[string]float64{"width":1}}
 a:=n;a.ID="a";a.Parts=[]worlddefinition.Part{{Role:"window",Ref:n.Ref()}}
 b:=a;b.ID="b";b.Parameters=map[string]float64{"width":2}
 g,e:=worlddefinition.ResolveAssets(worlddefinition.AssetCatalog{Schema:2,Units:"cm",Nodes:[]worlddefinition.AssetNode{a,b,n},Roots:[]worlddefinition.AssetRef{a.Ref(),b.Ref()}});if e!=nil{t.Fatal(e)}
 p,e:=MakePlan(g,map[string]string{"fake":strings.Repeat("a",64)});if e!=nil{t.Fatal(e)};return p
}
func TestDiamondAndWarm(t *testing.T){
 p:=graphFixture(t);s,e:=OpenCAS(t.TempDir());if e!=nil{t.Fatal(e)};cs:=map[string]Compiler{"fake":fakeCompiler{}}
 b:=NewBuilder(p,s,cs,4);var wg sync.WaitGroup
 for i:=0;i<100;i++{wg.Add(1);go func(i int){defer wg.Done();if _,e:=b.Resolve(context.Background(),p.Roots[i%2]);e!=nil{t.Error(e)}}(i)};wg.Wait()
 if st:=b.Stats();st.Built!=3||st.Reused!=0{t.Fatal(st)}
 warm:=NewBuilder(p,s,nil,1);for _,k:=range p.Roots{if _,e=warm.Resolve(context.Background(),k);e!=nil{t.Fatal(e)}}
 if st:=warm.Stats();st.Built!=0||st.Reused!=2{t.Fatal(st)}
 if len(p.Affected([]Key{p.Refs["window@1.0.0"]}))!=3{t.Fatal("reverse closure")}
}
func TestCASCorruptionConflict(t *testing.T){
 p:=graphFixture(t);s,e:=OpenCAS(t.TempDir());if e!=nil{t.Fatal(e)}
 b:=NewBuilder(p,s,map[string]Compiler{"fake":fakeCompiler{}},1)
 a,e:=b.Resolve(context.Background(),p.Roots[0]);if e!=nil{t.Fatal(e)}
 if e=os.WriteFile(s.path("objects",a.Record.Digest),[]byte("bad"),0600);e!=nil{t.Fatal(e)}
 if _,e=s.Load(a.Record);e==nil{t.Fatal("accepted corrupt object")}
 a.Data=[]byte("different");a.Record.Digest=digest(a.Data);a.Record.Size=len(a.Data)
 if e=s.Commit(a);e==nil{t.Fatal("accepted conflicting key")}
 if _,e=s.Lookup(a.Record.Key);e!=ErrQuarantine{t.Fatal(e)}
}
