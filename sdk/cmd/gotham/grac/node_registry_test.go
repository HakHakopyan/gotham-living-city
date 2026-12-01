package grac
import("context";"errors";"testing";"path/filepath";"gotham/sdk/worlddefinition")
type fakeNodes struct{data map[Key]Artifact;published []Key}
func(f *fakeNodes) Pull(k Key)(Artifact,error){a,ok:=f.data[k];if !ok{return Artifact{},ErrMiss};return a,nil}
func(f *fakeNodes) Publish(a Artifact)error{f.data[a.Record.Key]=a;f.published=append(f.published,a.Record.Key);return nil}
func TestRegistryPartialReuse(t *testing.T){
 leaf:=Recipe{Schema:2,Compiler:"box/v1",Output:"mesh",Parameters:map[string]float64{"width_cm":100,"depth_cm":100,"height_cm":100}}
 lk,_:=RecipeKey(leaf);parent:=Recipe{Schema:2,Compiler:"assembly/v1",Output:"mesh",Edges:[]Edge{{Role:"part",Key:lk}}};pk,_:=RecipeKey(parent)
 p:=Plan{Nodes:map[Key]Recipe{lk:leaf,pk:parent},Roots:[]Key{pk}}
 s,e:=OpenCAS(filepath.Join(t.TempDir(),"a"));if e!=nil{t.Fatal(e)}
 c:=map[string]Compiler{"box/v1":MeshCompiler{},"assembly/v1":MeshCompiler{}}
 a,e:=NewBuilder(p,s,c,1).Resolve(context.Background(),pk);if e!=nil{t.Fatal(e)}
 remote:=&fakeNodes{data:map[Key]Artifact{}}
 if e=PublishRegistry(s,p,remote);e!=nil{t.Fatal(e)};if len(remote.published)!=2||remote.published[0]!=lk{t.Fatal("not dependency first")}
 other,e:=OpenCAS(filepath.Join(t.TempDir(),"b"));if e!=nil{t.Fatal(e)}
 b:=NewBuilder(p,NewRegistryStore(other,p,remote),nil,1);out,e:=b.Resolve(context.Background(),pk);if e!=nil||out.Record.Digest!=a.Record.Digest||b.Stats().Built!=0{t.Fatal("remote restore",e)}
 // Copy the edge slice: the original recipe must remain bound to its original key.
 parent.Edges=append([]Edge(nil),parent.Edges...)
 parent.Edges[0].Transform=worlddefinition.Transform{TranslationCM:[3]float64{200,0,0}};newKey,_:=RecipeKey(parent)
 if original,e:=RecipeKey(p.Nodes[pk]);e!=nil||original!=pk{t.Fatal("original plan mutated",e)}
 p2:=Plan{Nodes:map[Key]Recipe{lk:leaf,newKey:parent},Roots:[]Key{newKey}}
 third,e:=OpenCAS(filepath.Join(t.TempDir(),"c"));if e!=nil{t.Fatal(e)}
 b=NewBuilder(p2,NewRegistryStore(third,p2,remote),c,1);out,e=b.Resolve(context.Background(),newKey)
 if e!=nil||b.Stats().Built!=1||b.Stats().Reused!=1||out.Record.Digest==a.Record.Digest{t.Fatal("partial reuse",e,b.Stats())}
 delete(remote.data,lk)
 fourth,e:=OpenCAS(filepath.Join(t.TempDir(),"d"));if e!=nil{t.Fatal(e)}
 if _,e=NewBuilder(p,NewRegistryStore(fourth,p,remote),c,1).Resolve(context.Background(),pk);!errors.Is(e,ErrQuarantine){t.Fatal("broken remote closure not quarantined",e)}
}

func TestRegistryPinsFailClosed(t *testing.T){
 k:=Key("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
 other:=Key("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb")
 d:="sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
 p:=Plan{Nodes:map[Key]Recipe{k:{}}}
 if e:=ValidateRegistryPins(p,map[Key]string{k:d});e!=nil{t.Fatal(e)}
 for _,bad:=range []map[Key]string{nil,{k:"latest"},{other:d},{k:d,other:d}}{if e:=ValidateRegistryPins(p,bad);e==nil{t.Fatal("invalid closure accepted",bad)}}
 r:=PinnedOCIRegistry{Pinned:map[Key]string{k:d}}
 if _,e:=r.Pull(other);e==nil||errors.Is(e,ErrMiss){t.Fatal("missing pin must block, not miss",e)}
 if e:=r.Publish(Artifact{});e==nil{t.Fatal("pinned publisher permitted")}
}
