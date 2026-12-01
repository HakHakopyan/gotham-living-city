package main

// CI profile selection precedes engine/art tool provisioning. Narrow auto
// routing is deliberately independent of the conservative affected report.
import (
 "context"
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "reflect"
 "sort"
 "strings"
 "gotham/sdk/cmd/gotham/grac"
)

type CIProfile struct {
 Name string `json:"name"`
 Tools []string `json:"tools"`
 ReferenceProducer bool `json:"reference_producer"`
 APK bool `json:"apk"`
}
func ciProfiles()[]CIProfile{return []CIProfile{
 {"asset-build",[]string{"go"},false,false},
 {"art-production",[]string{"go","blender"},true,false},
 {"engine-integration",[]string{"go","godot"},false,false},
 // Release is still the existing fresh producer + engine acceptance path.
 {"apk-release",[]string{"go","blender","godot","android-sdk"},true,true},
 {"full",[]string{"go","blender","godot"},true,false},
}}
type CIRoute struct{
 Schema int `json:"schema"`
 Profile string `json:"profile"`
 Tools []string `json:"tools"`
 Reason string `json:"reason"`
 Base string `json:"base,omitempty"`
 Head string `json:"head,omitempty"`
 Changed []string `json:"changed_paths,omitempty"`
 AssetProofRequired bool `json:"asset_proof_required"`
 ReleaseAuthorized bool `json:"release_authorized"`
}
func profileRoute(name,reason string)(CIRoute,error){
 for _,p:=range ciProfiles(){if p.Name==name{return CIRoute{Schema:1,Profile:name,Tools:p.Tools,Reason:reason,AssetProofRequired:name=="asset-build"},nil}}
 return CIRoute{},fmt.Errorf("unknown CI profile %s",name)
}
var cacheOnlyPaths=map[string]bool{
 "sdk/cmd/gotham/grac/store.go":true,
 "sdk/cmd/gotham/grac/build.go":true,
 "sdk/cmd/gotham/grac/pack.go":true,
 "sdk/cmd/gotham/grac/build_test.go":true,
 "sdk/cmd/gotham/grac/pack_test.go":true,
}
var routeMetadata=map[string]bool{
 "components.lock.json":true,
 "docs/examples/submodules.lock.json":true,
 "docs/DEVELOPMENT_LOG.md":true,
 "docs/CI_OPTIMIZATION.md":true,
}
func cacheOnlyDiff(paths []string)bool{
 changed:=false
 for _,p:=range paths{if cacheOnlyPaths[p]{changed=true;continue};if !routeMetadata[p]{return false}}
 return changed
}
func readRouteLock(root,base string)(ciLock,error){
 var l ciLock
 if base==""{e:=readJSON(filepath.Join(root,"components.lock.json"),&l);return l,e}
 b,e:=impactGit(root,"show",base+":components.lock.json");if e!=nil{return l,e};e=json.Unmarshal(b,&l);return l,e
}
func safeCoreLockChange(before,after ciLock,paths []string)bool{
 if before.Schema!=after.Schema||before.Layout!=after.Layout||len(before.Components)!=len(after.Components){return false}
 prior:=map[string]ciLockComponent{};for _,c:=range before.Components{prior[c.ID]=c}
 allowed:=map[string]bool{};for _,p:=range paths{if cacheOnlyPaths[p]{allowed[p]=true}}
 for _,c:=range after.Components{
  a,ok:=prior[c.ID];if !ok{return false};delete(prior,c.ID)
  if c.ID!="core"{if !reflect.DeepEqual(a,c){return false};continue}
  if !versionGreater(c.Version,a.Version)||c.Contract!=a.Contract||c.Source.Kind!=a.Source.Kind||!reflect.DeepEqual(c.Dependencies,a.Dependencies)||len(c.Files)!=len(a.Files){return false}
  for p,h:=range c.Files{old,ok:=a.Files[p];if !ok||((old!=h)!=allowed[p]){return false};delete(allowed,p)}
 }
 return len(prior)==0&&len(allowed)==0
}
func autoCIRoute(root,base string)(CIRoute,error){
 full,_:=profileRoute("full","conservative full validation")
 head,paths,reasons,e:=changedForImpact(root,base)
 if e!=nil{return full,e}
 full.Base=base;full.Head=head;full.Changed=paths
 if len(reasons)>0{full.Reason=strings.Join(reasons,"; ");return full,nil}
 if !cacheOnlyDiff(paths){full.Reason="non-cache or unknown source change";return full,nil}
 before,e:=readRouteLock(root,base);if e!=nil{full.Reason="prior lock unavailable";return full,nil}
 after,e:=readRouteLock(root,"");if e!=nil{return full,e}
 if !safeCoreLockChange(before,after,paths){full.Reason="component lock change outside cache-only scope";return full,nil}
 _,assets,e:=loadRegistry(root);if e!=nil{return full,e}
 ids:=make([]string,0,len(assets));for id:=range assets{ids=append(ids,id)};sort.Strings(ids)
 for _,id:=range ids{if _,e=modulePlan(root,assets[id],base);e!=nil{full.Reason="module contract not proven: "+e.Error();return full,nil}}
 r,_:=profileRoute("asset-build","bounded cache-only diff; current geometry proof required")
 r.Base=base;r.Head=head;r.Changed=paths;return r,nil
}
type geometryBaseline struct{
 Schema int `json:"schema"`
 Asset string `json:"asset"`
 Revision string `json:"revision"`
 Source string `json:"source_checkout"`
 Run int64 `json:"run"`
 Artifact int64 `json:"artifact"`
 MeshSchema int `json:"mesh_schema"`
 Units string `json:"units"`
 SHA string `json:"mesh_sha256"`
 Faces int `json:"faces"`
 Groups []string `json:"material_groups"`
 Comparison json.RawMessage `json:"legacy_comparison"`
}
func verifyContentProof(root,manifest string)(map[string]any,error){
 var p struct{Schema int `json:"schema"`;Catalog string `json:"catalog"`;Baseline string `json:"baseline"`}
 path,e:=inside(root,manifest);if e!=nil{return nil,e}
 if e=readJSON(path,&p);e!=nil{return nil,e}
 if p.Schema!=1||p.Catalog==""||p.Baseline==""{return nil,fmt.Errorf("invalid content proof declaration")}
 return verifyAssetProfile(root,p.Catalog,p.Baseline)
}
func verifyAssetProfile(root,catalog,baselinePath string)(map[string]any,error){
 var baseline geometryBaseline
 path,e:=inside(root,baselinePath);if e!=nil{return nil,e}
 if e=readJSON(path,&baseline);e!=nil{return nil,e}
 if baseline.Schema!=1||!identifier.MatchString(baseline.Asset)||baseline.Units!="cm"||baseline.MeshSchema!=2||baseline.Faces<1||len(baseline.SHA)!=64{return nil,fmt.Errorf("invalid geometry baseline")}
 p,e:=gracPlan(root,catalog);if e!=nil{return nil,e}
 if len(p.Roots)!=1{return nil,fmt.Errorf("geometry proof requires one explicit root")}
 dir,e:=os.MkdirTemp("","gotham-ci-asset-");if e!=nil{return nil,e};defer os.RemoveAll(dir)
 // macOS /var is a symlink: normalize the temporary directory first.
 dir,e=filepath.EvalSymlinks(dir);if e!=nil{return nil,e}
 s,e:=grac.OpenCAS(filepath.Join(dir,"cold"));if e!=nil{return nil,e}
 ctx:=context.Background();cold:=grac.NewBuilder(p,s,gracCompilers(),4)
 a,e:=cold.Resolve(ctx,p.Roots[0]);if e!=nil{return nil,e}
 m,e:=grac.DecodeMesh(a.Data);if e!=nil{return nil,e}
 groupSet:=map[string]bool{};for _,f:=range m.Faces{groupSet[f.Slot]=true}
 groups:=[]string{};for k:=range groupSet{groups=append(groups,k)};sort.Strings(groups)
 if a.Record.Digest!=baseline.SHA||len(m.Faces)!=baseline.Faces||!reflect.DeepEqual(groups,baseline.Groups){return nil,fmt.Errorf("asset output differs from approved baseline; engine integration required")}
 warm:=grac.NewBuilder(p,s,nil,1);b,e:=warm.Resolve(ctx,p.Roots[0]);if e!=nil{return nil,e}
 if b.Record.Digest!=a.Record.Digest||warm.Stats().Built!=0{return nil,fmt.Errorf("warm output mismatch")}
 pack:=filepath.Join(dir,"pack")
 if e=grac.ExportPack(s,p.Roots,pack,grac.Provenance{Repository:"local-profile-proof"});e!=nil{return nil,e}
 other,e:=grac.OpenCAS(filepath.Join(dir,"restored"));if e!=nil{return nil,e}
 count,e:=grac.ImportPack(other,p,pack,func(v grac.Provenance)error{if v.Repository!="local-profile-proof"{return fmt.Errorf("unexpected local producer")};return nil});if e!=nil{return nil,e}
 restored:=grac.NewBuilder(p,other,nil,1);c,e:=restored.Resolve(ctx,p.Roots[0]);if e!=nil{return nil,e}
 if c.Record.Digest!=a.Record.Digest||restored.Stats().Built!=0{return nil,fmt.Errorf("restored output mismatch")}
 return map[string]any{"schema":1,"scope":"asset_build_only","mesh_sha256":a.Record.Digest,"faces":len(m.Faces),"cold":cold.Stats(),"warm":warm.Stats(),"restored":restored.Stats(),"imported":count,"blender_invocations":0,"godot_invocations":0,"release_authorized":false},nil
}
func ciProfileCLI(root string,args []string)error{
 enc:=json.NewEncoder(os.Stdout);enc.SetIndent("","  ")
 if len(args)==1&&args[0]=="profiles"{return enc.Encode(ciProfiles())}
 if len(args)==2&&args[0]=="verify-asset"{r,e:=verifyContentProof(root,args[1]);if e!=nil{return e};return enc.Encode(r)}
 if len(args)==3&&args[0]=="verify-asset"{r,e:=verifyAssetProfile(root,args[1],args[2]);if e!=nil{return e};return enc.Encode(r)}
 if len(args)==3&&args[0]=="route"&&args[1]=="auto"{r,e:=autoCIRoute(root,args[2]);if e!=nil{return e};return enc.Encode(r)}
 if len(args)==2&&args[0]=="route"{r,e:=profileRoute(args[1],"explicit profile");if e!=nil{return e};return enc.Encode(r)}
 return fmt.Errorf("usage: gotham ci profiles | route PROFILE [BASE_SHA] | verify-asset PROOF_MANIFEST | verify-asset CATALOG BASELINE")
}
