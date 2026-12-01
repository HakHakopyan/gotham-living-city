package main
import("testing";"reflect";"context";"encoding/json";"path/filepath";"gotham/sdk/cmd/gotham/grac")
func TestCIProfiles(t *testing.T){
 for _,name:=range []string{"asset-build","art-production","engine-integration","apk-release","full"}{r,e:=profileRoute(name,"test");if e!=nil||r.ReleaseAuthorized{t.Fatal(r,e)}
 if name=="asset-build"&&(!r.AssetProofRequired||!reflect.DeepEqual(r.Tools,[]string{"go"})){t.Fatal(r)}
 if name=="engine-integration"&&!reflect.DeepEqual(r.Tools,[]string{"go","godot"}){t.Fatal(r)}}
 if _,e:=profileRoute("unknown","test");e==nil{t.Fatal("unknown route")}
}
func TestCacheOnlyDiff(t *testing.T){
 p:="sdk/cmd/gotham/grac/store.go"
 if !cacheOnlyDiff([]string{p,"components.lock.json","docs/examples/submodules.lock.json","docs/DEVELOPMENT_LOG.md"}){t.Fatal("cache scope rejected")}
 for _,x:=range []string{"world-definition/old_01.assets.json","sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/compiled.go","city/preview.gd","tools/integration/compiled_assets.py",".github/workflows/android-preview.yml","unknown"}{if cacheOnlyDiff([]string{p,x}){t.Fatal("unsafe skip",x)}}
 if cacheOnlyDiff(nil)||cacheOnlyDiff([]string{"components.lock.json"}){t.Fatal("empty scope")}
}
func TestCacheLockScope(t *testing.T){
 p:="sdk/cmd/gotham/grac/store.go"
 a:=ciLock{Schema:1,Layout:"local_snapshot",Components:[]ciLockComponent{{ID:"core",Version:"0.1.1",Files:map[string]string{p:"old"}},{ID:"runtime",Version:"0.1.0",Files:map[string]string{"city/a.gd":"x"}}}}
 b:=a;b.Components=append([]ciLockComponent(nil),a.Components...);b.Components[0].Version="0.1.2";b.Components[0].Files=map[string]string{p:"new"}
 if !safeCoreLockChange(a,b,[]string{p}){t.Fatal("valid lock rejected")}
 b.Components[1].Version="0.1.1";if safeCoreLockChange(a,b,[]string{p}){t.Fatal("runtime lock mutation accepted")}
}

func TestExplicitContentProofWithoutCity(t *testing.T){
 root:=inspectorTestRoot(t)
 p,e:=gracPlan(root,inspectorFixture);if e!=nil{t.Fatal(e)}
 s,e:=grac.OpenCAS(filepath.Join(t.TempDir(),"cas"));if e!=nil{t.Fatal(e)}
 a,e:=grac.NewBuilder(p,s,gracCompilers(),1).Resolve(context.Background(),p.Roots[0]);if e!=nil{t.Fatal(e)}
 b:=geometryBaseline{Schema:1,Asset:"fixture",Units:"cm",MeshSchema:2,SHA:a.Record.Digest,Faces:18,Groups:[]string{"metal","stone"}}
 data,e:=json.Marshal(b);if e!=nil{t.Fatal(e)};put(t,root,"baseline.json",string(data))
 spec,e:=json.Marshal(map[string]any{"schema":1,"catalog":inspectorFixture,"baseline":"baseline.json"});if e!=nil{t.Fatal(e)};put(t,root,"proof.json",string(spec))
 r,e:=verifyContentProof(root,"proof.json");if e!=nil||r["release_authorized"]!=false||r["faces"]!=18{t.Fatal(r,e)}
 b.SHA="0000000000000000000000000000000000000000000000000000000000000000";data,e=json.Marshal(b);if e!=nil{t.Fatal(e)};put(t,root,"baseline.json",string(data))
 if _,e=verifyContentProof(root,"proof.json");e==nil{t.Fatal("changed baseline accepted")}
 if _,e=verifyContentProof(root,"missing.json");e==nil{t.Fatal("missing proof accepted")}
}
