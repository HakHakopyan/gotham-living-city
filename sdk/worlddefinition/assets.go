package worlddefinition

import (
 "bytes"
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "io"
 "regexp"
 "sort"
 "strings"
)

const MaxAssets=100000
const MaxDepth=256
const MaxPlacements=1000000
var assetID=regexp.MustCompile("^[a-z][a-z0-9_.-]{0,127}$")
var assetVersion=regexp.MustCompile("^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$")
type AssetRef string
type Transform struct {
 TranslationMM [3]int64 `json:"translation_mm"`
 OffsetUM [3]int64 `json:"offset_um,omitempty"`
 QuarterTurns int `json:"quarter_turns,omitempty"`
}
type Repeat struct {
 Count int `json:"count"`
 StepMM [3]int64 `json:"step_mm"`
}
type Part struct {
 Role string `json:"role"`
 Ref AssetRef `json:"ref"`
 Transform Transform `json:"transform"`
 Repeat *Repeat `json:"repeat,omitempty"`
 Slots map[string]string `json:"slots,omitempty"`
}
type AssetNode struct {
 ID string `json:"id"`
 Version string `json:"version"`
 Kind string `json:"kind"`
 Compiler string `json:"compiler"`
 Output string `json:"output"`
 Extends AssetRef `json:"extends,omitempty"`
 Parameters map[string]int64 `json:"parameters"`
 Parts []Part `json:"parts,omitempty"`
}
func (n AssetNode) Ref() AssetRef{return AssetRef(n.ID+"@"+n.Version)}
type AssetCatalog struct {
 Schema int `json:"schema"`
 Nodes []AssetNode `json:"nodes"`
 Roots []AssetRef `json:"roots"`
}
type ResolvedAsset struct {
 Node AssetNode `json:"node"`
 DefinitionKey string `json:"definition_key"`
}
type AssetGraph struct{
 Nodes map[AssetRef]ResolvedAsset `json:"nodes"`
 Roots []AssetRef `json:"roots"`
 Order []AssetRef `json:"order"`
}
func HashCanonical(v any) (string,error){
 b,e:=json.Marshal(v);if e!=nil{return "",e};h:=sha256.Sum256(b);return hex.EncodeToString(h[:]),nil
}
func validRef(r AssetRef)bool{
 id,v,ok:=strings.Cut(string(r),"@");return ok&&assetID.MatchString(id)&&assetVersion.MatchString(v)
}
func scanJSON(d *json.Decoder,depth int)error{
 if depth>MaxDepth{return fmt.Errorf("JSON nesting exceeds bound")}
 t,e:=d.Token();if e!=nil{return e}
 switch t{
 case json.Delim('{'):
  seen:=map[string]bool{}
  for d.More(){k,e:=d.Token();if e!=nil{return e};s,ok:=k.(string);if !ok||seen[s]{return fmt.Errorf("duplicate/invalid JSON member %v",k)};seen[s]=true;if e=scanJSON(d,depth+1);e!=nil{return e}}
  _,e=d.Token();return e
 case json.Delim('['):
  for d.More(){if e=scanJSON(d,depth+1);e!=nil{return e}};_,e=d.Token();return e
 case nil:return fmt.Errorf("null is not supported in asset definitions")
 }
 return nil
}
func DecodeAssets(data []byte)(AssetCatalog,error){
 var c AssetCatalog
 if len(data)>32<<20{return c,fmt.Errorf("asset catalog too large")}
 s:=json.NewDecoder(bytes.NewReader(data));s.UseNumber()
 if e:=scanJSON(s,0);e!=nil{return c,e}
 if _,e:=s.Token();e!=io.EOF{return c,fmt.Errorf("trailing JSON")}
 d:=json.NewDecoder(bytes.NewReader(data));d.DisallowUnknownFields()
 if e:=d.Decode(&c);e!=nil{return c,e};return c,nil
}
func validateNode(n AssetNode)error{
 if !validRef(n.Ref())||!assetID.MatchString(n.Kind)||!assetID.MatchString(n.Output)||n.Compiler==""||len(n.Compiler)>128{return fmt.Errorf("invalid node %s",n.Ref())}
 if n.Extends!=""&&!validRef(n.Extends){return fmt.Errorf("invalid parent")}
 for k,v:=range n.Parameters{if !assetID.MatchString(k)||v>1000000000||v< -1000000000{return fmt.Errorf("invalid parameter %s",k)}}
 count:=0
 roles:=map[string]bool{}
 for _,p:=range n.Parts{
  if !assetID.MatchString(p.Role)||roles[p.Role]||!validRef(p.Ref)||p.Transform.QuarterTurns<0||p.Transform.QuarterTurns>3{return fmt.Errorf("invalid part in %s",n.Ref())}
  roles[p.Role]=true
  for _,x:=range p.Transform.TranslationMM{if x>1000000000||x< -1000000000{return fmt.Errorf("translation out of range")}}
  c:=1
  if p.Repeat!=nil{c=p.Repeat.Count;if c<1||c>MaxPlacements{return fmt.Errorf("repeat out of range")};for _,x:=range p.Repeat.StepMM{if x>1000000000||x< -1000000000{return fmt.Errorf("step out of range")};if x*int64(c-1)>1000000000||x*int64(c-1)< -1000000000{return fmt.Errorf("repeat extent out of range")}}}
  for _,x:=range p.Transform.OffsetUM{if x<0||x>999{return fmt.Errorf("offset_um out of range")}}
  count+=c;if count>MaxPlacements{return fmt.Errorf("too many placements")}
  for k,v:=range p.Slots{if !assetID.MatchString(k)||!assetID.MatchString(v){return fmt.Errorf("invalid slot binding")}}
 }
 return nil
}
func ResolveAssets(c AssetCatalog)(AssetGraph,error){
 g:=AssetGraph{Nodes:map[AssetRef]ResolvedAsset{},Roots:append([]AssetRef(nil),c.Roots...)}
 if c.Schema!=2||len(c.Nodes)==0||len(c.Nodes)>MaxAssets||len(c.Roots)==0{return g,fmt.Errorf("invalid asset catalog")}
 index:=map[AssetRef]AssetNode{}
 for _,n:=range c.Nodes{if e:=validateNode(n);e!=nil{return g,e};if _,ok:=index[n.Ref()];ok{return g,fmt.Errorf("duplicate node %s",n.Ref())};index[n.Ref()]=n}
 active:=map[AssetRef]bool{}
 var inherit func(AssetRef,int)(ResolvedAsset,error)
 inherit=func(r AssetRef,depth int)(ResolvedAsset,error){
  if v,ok:=g.Nodes[r];ok{return v,nil}
  n,ok:=index[r];if !ok||active[r]||depth>MaxDepth{return ResolvedAsset{},fmt.Errorf("missing/cyclic/deep preset %s",r)}
  active[r]=true;defer delete(active,r)
  effective:=n;effective.Parameters=map[string]int64{};parentKey:=""
  if n.Extends!=""{
   p,e:=inherit(n.Extends,depth+1);if e!=nil{return ResolvedAsset{},e}
   if p.Node.Kind!=n.Kind||p.Node.Output!=n.Output||p.Node.Compiler!=n.Compiler{return ResolvedAsset{},fmt.Errorf("incompatible inheritance %s",r)}
   for k,v:=range p.Node.Parameters{effective.Parameters[k]=v};if n.Parts==nil{effective.Parts=p.Node.Parts};parentKey=p.DefinitionKey
  }
  for k,v:=range n.Parameters{effective.Parameters[k]=v}
  effective.Extends=""
  if e:=validateNode(effective);e!=nil{return ResolvedAsset{},e}
  key,e:=HashCanonical(struct{Node AssetNode;Parent string}{n,parentKey});if e!=nil{return ResolvedAsset{},e}
  v:=ResolvedAsset{effective,key};g.Nodes[r]=v;return v,nil
 }
 refs:=make([]string,0,len(index));for r:=range index{refs=append(refs,string(r))};sort.Strings(refs)
 for _,r:=range refs{if _,e:=inherit(AssetRef(r),0);e!=nil{return g,e}}
 state:=map[AssetRef]uint8{}
 var visit func(AssetRef,int)error
 visit=func(r AssetRef,depth int)error{
  if depth>MaxDepth{return fmt.Errorf("asset depth exceeded")};n,ok:=g.Nodes[r];if !ok||state[r]==1{return fmt.Errorf("missing/cyclic composition %s",r)};if state[r]==2{return nil};state[r]=1
  for _,p:=range n.Node.Parts{if e:=visit(p.Ref,depth+1);e!=nil{return e}}
  state[r]=2;g.Order=append(g.Order,r);return nil
 }
 for _,r:=range refs{if e:=visit(AssetRef(r),0);e!=nil{return g,e}}
 roots:=map[AssetRef]bool{};for _,r:=range g.Roots{if _,ok:=g.Nodes[r];!ok||roots[r]{return g,fmt.Errorf("missing/duplicate root %s",r)};roots[r]=true}
 return g,nil
}
// Published definition versions are immutable. Old refs may remain in the
// catalog or in a release lock; an altered existing ref is never accepted.
func CheckPublished(g AssetGraph,published map[AssetRef]string)error{
 for r,h:=range published{if n,ok:=g.Nodes[r];ok&&n.DefinitionKey!=h{return fmt.Errorf("published definition changed: %s",r)}};return nil
}
