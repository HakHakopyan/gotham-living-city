package grac

import (
 "bytes"
 "encoding/binary"
 "encoding/json"
 "fmt"
 "math"
 "sort"
)

// CompiledSurface is a prepared static triangle surface. Coordinates in cm,
// Z up; normals and UV are authored data, not inferred from a raw polygon.
type SurfaceVertex struct {
 PositionCM Vec `json:"position_cm"`
 Normal Vec `json:"normal"`
 UV [2]float64 `json:"uv"`
}
type Surface struct {
 Name string `json:"name"`
 Material string `json:"material"`
 Vertices []SurfaceVertex `json:"vertices"`
 Indices []uint32 `json:"indices"`
}
type Texture struct {
 MIME string `json:"mime"`
 Data []byte `json:"data"`
}
type PBRMaterial struct {
 BaseColor [4]float64 `json:"base_color_linear"`
 Metallic float64 `json:"metallic"`
 Roughness float64 `json:"roughness"`
 BaseTexture string `json:"base_texture,omitempty"`
 NormalTexture string `json:"normal_texture,omitempty"`
 NormalScale float64 `json:"normal_scale,omitempty"`
 MetallicRoughnessTexture string `json:"metallic_roughness_texture,omitempty"`
 Emissive [3]float64 `json:"emissive_linear"`
}
type CompiledMesh struct {
 Schema int `json:"schema"`
 Units string `json:"units"`
 Surfaces []Surface `json:"surfaces"`
 Materials map[string]PBRMaterial `json:"materials"`
 Textures map[string]Texture `json:"textures,omitempty"`
}
// The v2 prepared wire format is additive and explicitly selected. Keep the
// public v1 structs and ExportCompiledGLB contract unchanged for existing callers.
// A missing UV channel is not an all-zero texture coordinate channel.
type preparedSurface struct {
 Surface
 UVAbsent bool `json:"uv_absent,omitempty"`
}
type preparedMaterial struct {
 PBRMaterial
 DoubleSided bool `json:"double_sided,omitempty"`
}
type preparedMesh struct {
 Schema int `json:"schema"`
 Units string `json:"units"`
 Surfaces []preparedSurface `json:"surfaces"`
 Materials map[string]preparedMaterial `json:"materials"`
 Textures map[string]Texture `json:"textures,omitempty"`
}
func legacyPrepared(m CompiledMesh)preparedMesh{
 p:=preparedMesh{Schema:m.Schema,Units:m.Units,Textures:m.Textures,Materials:map[string]preparedMaterial{}}
 for _,s:=range m.Surfaces{p.Surfaces=append(p.Surfaces,preparedSurface{Surface:s})}
 for k,v:=range m.Materials{p.Materials[k]=preparedMaterial{PBRMaterial:v}}
 return p
}
func (m CompiledMesh) Validate()error{
 if m.Schema!=1{return fmt.Errorf("invalid compiled mesh contract")};return legacyPrepared(m).validate()
}
func finite(v float64)bool{return !math.IsNaN(v)&&!math.IsInf(v,0)}
func unit(v float64)bool{return finite(v)&&v>=0&&v<=1}
func (m preparedMesh) validate()error{
 if (m.Schema!=1&&m.Schema!=2)||m.Units!="cm"||len(m.Surfaces)==0||len(m.Surfaces)>1024||len(m.Materials)==0||len(m.Materials)>1024||len(m.Textures)>1024{return fmt.Errorf("invalid compiled mesh contract")}
 bytesTotal:=int64(0)
 for k,t:=range m.Textures{
  bytesTotal+=int64(len(t.Data))
  png:=t.MIME=="image/png"&&bytes.HasPrefix(t.Data,[]byte{137,80,78,71,13,10,26,10})
  jpg:=t.MIME=="image/jpeg"&&bytes.HasPrefix(t.Data,[]byte{255,216,255})
  if k==""||(!png&&!jpg)||len(t.Data)>32<<20||bytesTotal>MaxPayload{return fmt.Errorf("invalid texture %s",k)}
 }
 for k,v:=range m.Materials{
  if k==""||!unit(v.Metallic)||!unit(v.Roughness)||!finite(v.NormalScale)||v.NormalScale<0{return fmt.Errorf("invalid material %s",k)}
  for _,x:=range v.BaseColor{if !unit(x){return fmt.Errorf("invalid base color")}}
  for _,x:=range v.Emissive{if !unit(x){return fmt.Errorf("invalid emissive factor")}}
  for _,t:=range []string{v.BaseTexture,v.NormalTexture,v.MetallicRoughnessTexture}{if t!=""{if _,ok:=m.Textures[t];!ok{return fmt.Errorf("missing texture %s",t)}}}
 }
 names:=map[string]bool{};vertices,indices:=0,0
 for _,s:=range m.Surfaces{
  if s.Name==""||names[s.Name]{return fmt.Errorf("duplicate/empty surface")};names[s.Name]=true
  material,ok:=m.Materials[s.Material];if !ok{return fmt.Errorf("missing material")}
  if s.UVAbsent&&(material.BaseTexture!=""||material.NormalTexture!=""||material.MetallicRoughnessTexture!=""){return fmt.Errorf("textured surface requires UV: %s",s.Name)}
  vertices+=len(s.Vertices);indices+=len(s.Indices)
  if len(s.Vertices)<3||len(s.Indices)<3||len(s.Indices)%3!=0||vertices>maxVertices||indices>maxFaces*3{return fmt.Errorf("compiled mesh budget")}
  for _,v:=range s.Vertices{
   norm:=0.0;for i,x:=range v.PositionCM{if !finite(x)||math.Abs(x)>1e8||!finite(v.Normal[i]){return fmt.Errorf("invalid vertex")};norm+=v.Normal[i]*v.Normal[i]}
   if s.UVAbsent&&v.UV!=[2]float64{}{return fmt.Errorf("UV absent with supplied coordinates")}
   if math.Abs(norm-1)>1e-4||!finite(v.UV[0])||!finite(v.UV[1])||math.Abs(v.UV[0])>1e8||math.Abs(v.UV[1])>1e8{return fmt.Errorf("invalid normal/UV")}
  }
  for i:=0;i<len(s.Indices);i+=3{a,b,c:=s.Indices[i],s.Indices[i+1],s.Indices[i+2];if a==b||b==c||a==c||uint64(a)>=uint64(len(s.Vertices))||uint64(b)>=uint64(len(s.Vertices))||uint64(c)>=uint64(len(s.Vertices)){return fmt.Errorf("invalid triangle")}
   p,q,r:=s.Vertices[a].PositionCM,s.Vertices[b].PositionCM,s.Vertices[c].PositionCM;u,v:=Vec{q[0]-p[0],q[1]-p[1],q[2]-p[2]},Vec{r[0]-p[0],r[1]-p[1],r[2]-p[2]};n:=Vec{u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]};if n[0]*n[0]+n[1]*n[1]+n[2]*n[2]<=1e-12{return fmt.Errorf("degenerate triangle")}
  }
 }
 return nil
}
func sortedNames[T any](m map[string]T)[]string{r:=make([]string,0,len(m));for k:=range m{r=append(r,k)};sort.Strings(r);return r}

// ExportCompiledGLB supports prepared static triangle meshes only. It never
// invokes Blender, regenerates normals/UV or silently drops unsupported data.
func ExportCompiledGLB(m CompiledMesh)([]byte,error){
 if m.Schema!=1{return nil,fmt.Errorf("invalid compiled mesh contract")};return exportPreparedGLB(legacyPrepared(m))
}
func exportPreparedGLB(m preparedMesh)([]byte,error){
 if e:=m.validate();e!=nil{return nil,e}
 var bin bytes.Buffer
 views,accessors,images,textures,materials,nodes,meshes:=[]any{},[]any{},[]any{},[]any{},[]any{},[]any{},[]any{}
 addView:=func(b []byte,target int)int{for bin.Len()%4!=0{bin.WriteByte(0)};off:=bin.Len();bin.Write(b);v:=map[string]any{"buffer":0,"byteOffset":off,"byteLength":len(b)};if target!=0{v["target"]=target};views=append(views,v);return len(views)-1}
 addAccessor:=func(b []byte,target,component,count int,kind string,min,max []float64)int{a:=map[string]any{"bufferView":addView(b,target),"componentType":component,"count":count,"type":kind};if min!=nil{a["min"]=min;a["max"]=max};accessors=append(accessors,a);return len(accessors)-1}
 texIDs:=map[string]int{};for _,k:=range sortedNames(m.Textures){t:=m.Textures[k];images=append(images,map[string]any{"bufferView":addView(t.Data,0),"mimeType":t.MIME});texIDs[k]=len(textures);textures=append(textures,map[string]any{"source":len(images)-1})}
 matIDs:=map[string]int{};for _,k:=range sortedNames(m.Materials){v:=m.Materials[k];p:=map[string]any{"baseColorFactor":v.BaseColor,"metallicFactor":v.Metallic,"roughnessFactor":v.Roughness};if v.BaseTexture!=""{p["baseColorTexture"]=map[string]any{"index":texIDs[v.BaseTexture]}};if v.MetallicRoughnessTexture!=""{p["metallicRoughnessTexture"]=map[string]any{"index":texIDs[v.MetallicRoughnessTexture]}};obj:=map[string]any{"name":k,"pbrMetallicRoughness":p,"emissiveFactor":v.Emissive};if v.DoubleSided{obj["doubleSided"]=true};if v.NormalTexture!=""{obj["normalTexture"]=map[string]any{"index":texIDs[v.NormalTexture],"scale":v.NormalScale}};matIDs[k]=len(materials);materials=append(materials,obj)}
 roots:=[]int{}
 for _,s:=range m.Surfaces{
  var pos,norm,uv,idx bytes.Buffer
  lo,hi:=[]float64{math.Inf(1),math.Inf(1),math.Inf(1)},[]float64{math.Inf(-1),math.Inf(-1),math.Inf(-1)}
  for _,v:=range s.Vertices{
   p:=Vec{v.PositionCM[0]/100,v.PositionCM[2]/100,-v.PositionCM[1]/100};n:=Vec{v.Normal[0],v.Normal[2],-v.Normal[1]}
   for j,x:=range p{f:=float32(x);binary.Write(&pos,binary.LittleEndian,f);lo[j]=math.Min(lo[j],float64(f));hi[j]=math.Max(hi[j],float64(f))}
   for _,x:=range n{binary.Write(&norm,binary.LittleEndian,float32(x))}
   if !s.UVAbsent{for _,x:=range v.UV{binary.Write(&uv,binary.LittleEndian,float32(x))}}
  }
  for _,i:=range s.Indices{binary.Write(&idx,binary.LittleEndian,i)}
  attrs:=map[string]int{"POSITION":addAccessor(pos.Bytes(),34962,5126,len(s.Vertices),"VEC3",lo,hi),"NORMAL":addAccessor(norm.Bytes(),34962,5126,len(s.Vertices),"VEC3",nil,nil)}
  if !s.UVAbsent{attrs["TEXCOORD_0"]=addAccessor(uv.Bytes(),34962,5126,len(s.Vertices),"VEC2",nil,nil)}
  primitive:=map[string]any{"attributes":attrs,"indices":addAccessor(idx.Bytes(),34963,5125,len(s.Indices),"SCALAR",nil,nil),"material":matIDs[s.Material],"mode":4}
  roots=append(roots,len(nodes));nodes=append(nodes,map[string]any{"name":s.Name,"mesh":len(meshes)});meshes=append(meshes,map[string]any{"name":s.Name,"primitives":[]any{primitive}})
 }
 for bin.Len()%4!=0{bin.WriteByte(0)}
 doc:=map[string]any{"asset":map[string]string{"version":"2.0","generator":"Gotham GRAC compiled mesh v1"},"scene":0,"scenes":[]any{map[string]any{"nodes":roots}},"nodes":nodes,"meshes":meshes,"materials":materials,"buffers":[]any{map[string]int{"byteLength":bin.Len()}},"bufferViews":views,"accessors":accessors}
 if len(images)>0{doc["images"]=images;doc["textures"]=textures}
 j,e:=json.Marshal(doc);if e!=nil{return nil,e};for len(j)%4!=0{j=append(j,' ')}
 total:=12+8+len(j)+8+bin.Len();if total>MaxPayload{return nil,fmt.Errorf("GLB size exceeds budget")}
 var out bytes.Buffer;out.WriteString("glTF");binary.Write(&out,binary.LittleEndian,uint32(2));binary.Write(&out,binary.LittleEndian,uint32(total));binary.Write(&out,binary.LittleEndian,uint32(len(j)));out.WriteString("JSON");out.Write(j);binary.Write(&out,binary.LittleEndian,uint32(bin.Len()));out.Write([]byte{'B','I','N',0});out.Write(bin.Bytes());return out.Bytes(),nil
}
