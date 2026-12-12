package worlddefinition

import (
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "sort"
 "strings"
 "regexp"
)
var idPattern=regexp.MustCompile(`^[a-z][a-z0-9_.-]*$`)
type Properties map[string]any
type Preset struct { ID string `json:"id"`; Kind string `json:"kind"`; Parent string `json:"parent,omitempty"`; Properties Properties `json:"properties"`; Locked []string `json:"locked,omitempty"` }
type Model struct { ID string `json:"id"`; Kind string `json:"kind"`; Family string `json:"family"`; Preset string `json:"preset"`; Overrides Properties `json:"overrides,omitempty"` }
type Catalog struct { Schema int `json:"schema"`; Presets []Preset `json:"presets"`; Models []Model `json:"models"` }
type Resolved struct { ID string `json:"id"`; Kind string `json:"kind"`; Family string `json:"family"`; Properties Properties `json:"properties"`; Dependencies []string `json:"dependencies"`; Key string `json:"definition_key"` }
type Result struct { Schema int `json:"schema"`; Models []Resolved `json:"models"` }
type resolvedPreset struct { props Properties; locks map[string]bool; deps []string }
func clone(v any) any { switch x:=v.(type){case map[string]any: m:=map[string]any{};for k,z:=range x{m[k]=clone(z)};return m;case []any: a:=make([]any,len(x));for i,z:=range x{a[i]=clone(z)};return a;default:return v} }
func check(v any)error{switch x:=v.(type){case nil:return fmt.Errorf("null is not an implicit deletion");case map[string]any:for k,z:=range x{if !idPattern.MatchString(k){return fmt.Errorf("invalid property %q",k)};if e:=check(z);e!=nil{return e}};case []any:for _,z:=range x{if e:=check(z);e!=nil{return e}};case string,bool,json.Number,float64:default:return fmt.Errorf("unsupported property type %T",v)};return nil}
func merge(base,over Properties,locks map[string]bool)(Properties,error){
 out:=Properties{};for k,v:=range base{out[k]=clone(v)}
 for k,v:=range over{if e:=check(v);e!=nil{return nil,e};if !idPattern.MatchString(k){return nil,fmt.Errorf("invalid property %q",k)}
  old,exists:=out[k];if exists{if locks[k]{return nil,fmt.Errorf("locked property %s",k)};if fmt.Sprintf("%T",old)!=fmt.Sprintf("%T",v){return nil,fmt.Errorf("type mismatch %s",k)};if m,ok:=old.(map[string]any);ok{n,e:=merge(Properties(m),Properties(v.(map[string]any)),nil);if e!=nil{return nil,e};out[k]=map[string]any(n);continue}}
  out[k]=clone(v)
 };return out,nil
}
func Compile(c Catalog)(Result,error){
 r:=Result{Schema:1,Models:[]Resolved{}};if c.Schema!=1{return r,fmt.Errorf("unsupported schema")}
 presets:=map[string]Preset{};for _,p:=range c.Presets{if !idPattern.MatchString(p.ID)||!idPattern.MatchString(p.Kind)||presets[p.ID].ID!=""{return r,fmt.Errorf("invalid/duplicate preset %q",p.ID)};presets[p.ID]=p}
 done:=map[string]resolvedPreset{};active:=map[string]bool{}
 var visit func(string)(resolvedPreset,error)
 visit=func(id string)(resolvedPreset,error){if v,ok:=done[id];ok{return v,nil};p,ok:=presets[id];if !ok||active[id]{return resolvedPreset{},fmt.Errorf("missing/cyclic preset %s",id)};active[id]=true;defer delete(active,id)
  v:=resolvedPreset{props:Properties{},locks:map[string]bool{},deps:[]string{}}
  if p.Parent!=""{parent,e:=visit(p.Parent);if e!=nil{return v,e};if presets[p.Parent].Kind!=p.Kind{return v,fmt.Errorf("cross-kind inheritance")};v.props=parent.props;for k,b:=range parent.locks{v.locks[k]=b};v.deps=append(v.deps,parent.deps...)}
  props,e:=merge(v.props,p.Properties,v.locks);if e!=nil{return v,e};v.props=props
  for _,k:=range p.Locked{if _,ok:=v.props[k];!ok{return v,fmt.Errorf("missing locked property %s",k)};v.locks[k]=true};v.deps=append(v.deps,id);done[id]=v;return v,nil
 }
 for id:=range presets{if _,e:=visit(id);e!=nil{return r,e}}
 seen:=map[string]bool{};for _,m:=range c.Models{if !idPattern.MatchString(m.ID)||!idPattern.MatchString(m.Family)||!idPattern.MatchString(m.Kind)||seen[m.ID]{return r,fmt.Errorf("invalid/duplicate model %q",m.ID)};seen[m.ID]=true
  p,e:=visit(m.Preset);if e!=nil{return r,e};if presets[m.Preset].Kind!=m.Kind{return r,fmt.Errorf("model kind mismatch")};props,e:=merge(p.props,m.Overrides,p.locks);if e!=nil{return r,e}
  row:=Resolved{ID:m.ID,Kind:m.Kind,Family:m.Family,Properties:props,Dependencies:append([]string{},p.deps...)}
  // Include exact inherited preset content, even if a changed default is overridden.
  chain:=[]Preset{};for _,id:=range p.deps{chain=append(chain,presets[id])};b,e:=json.Marshal(struct{Schema int; Model Model; Chain []Preset}{1,m,chain});if e!=nil{return r,e};h:=sha256.Sum256(b);row.Key=hex.EncodeToString(h[:]);r.Models=append(r.Models,row)
 };sort.Slice(r.Models,func(i,j int)bool{return strings.Compare(r.Models[i].ID,r.Models[j].ID)<0});return r,nil
}
