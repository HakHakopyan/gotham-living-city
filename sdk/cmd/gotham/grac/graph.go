package grac
import(
 "fmt"
 "regexp"
 "gotham/sdk/worlddefinition"
)
type Key string
var hexKey=regexp.MustCompile("^[0-9a-f]{64}$")
func valid(k Key)bool{return hexKey.MatchString(string(k))}
type Edge struct{
 Role string `json:"role"`
 Key Key `json:"key"`
 Transform worlddefinition.Transform `json:"transform"`
 Repeat *worlddefinition.Repeat `json:"repeat,omitempty"`
 Slots map[string]string `json:"slots,omitempty"`
}
type Recipe struct{
 Schema int `json:"schema"`
 Compiler string `json:"compiler"`
 Identity string `json:"identity"`
 Output string `json:"output"`
 Parameters map[string]float64 `json:"parameters"`
 Edges []Edge `json:"edges"`
}
type Plan struct{
 Nodes map[Key]Recipe `json:"nodes"`
 Refs map[worlddefinition.AssetRef]Key `json:"refs"`
 Roots []Key `json:"roots"`
 Reverse map[Key][]Key `json:"reverse"`
}
func RecipeKey(r Recipe)(Key,error){h,e:=worlddefinition.HashCanonical(r);return Key(h),e}
func MakePlan(g worlddefinition.AssetGraph,identities map[string]string)(Plan,error){
 p:=Plan{Nodes:map[Key]Recipe{},Refs:map[worlddefinition.AssetRef]Key{},Reverse:map[Key][]Key{}}
 for _,ref:=range g.Order{
  v,ok:=g.Nodes[ref];if !ok{return p,fmt.Errorf("unknown definition %s",ref)};n:=v.Node
  id:=identities[n.Compiler];if !hexKey.MatchString(id){return p,fmt.Errorf("missing compiler identity %s",n.Compiler)}
  r:=Recipe{Schema:2,Compiler:n.Compiler,Identity:id,Output:n.Output,Parameters:n.Parameters,Edges:[]Edge{}}
  for _,part:=range n.Parts{k,ok:=p.Refs[part.Ref];if !ok{return p,fmt.Errorf("non-topological dependency %s",part.Ref)};r.Edges=append(r.Edges,Edge{part.Role,k,part.Transform,part.Repeat,part.Slots})}
  k,e:=RecipeKey(r);if e!=nil{return p,e};p.Refs[ref]=k
  if _,ok:=p.Nodes[k];!ok{p.Nodes[k]=r;for _,edge:=range r.Edges{p.Reverse[edge.Key]=append(p.Reverse[edge.Key],k)}}
 }
 for _,ref:=range g.Roots{k,ok:=p.Refs[ref];if !ok{return p,fmt.Errorf("unknown root")};p.Roots=append(p.Roots,k)}
 return p,nil
}
func (p Plan) Affected(keys []Key)map[Key]bool{
 seen:=map[Key]bool{};q:=append([]Key(nil),keys...)
 for len(q)>0{k:=q[0];q=q[1:];if seen[k]{continue};seen[k]=true;q=append(q,p.Reverse[k]...)}
 return seen
}
