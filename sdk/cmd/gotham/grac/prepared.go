package grac

import (
 "bytes"
 "context"
 "encoding/json"
 "fmt"
 "io"
 "os"
 "path/filepath"
 "reflect"
 "strings"
)

// PreparedCompiler consumes immutable authored static resources and assembles
// them recursively, without reconstructing UVs/normals or invoking a DCC tool.
// Prepared leaf identity is the SHA256 of the supplied JSON bytes.
type PreparedCompiler struct { InputDir string }

func decodePrepared(data []byte)(preparedMesh,error){
 var m preparedMesh
 if len(data)==0||len(data)>MaxPayload{return m,fmt.Errorf("prepared payload size")}
 var header struct{Schema int `json:"schema"`}
 if e:=json.Unmarshal(data,&header);e!=nil{return m,e}
 d:=json.NewDecoder(bytes.NewReader(data));d.DisallowUnknownFields()
 switch header.Schema{
 case 1:
  var old CompiledMesh
  if e:=d.Decode(&old);e!=nil{return m,e};m=legacyPrepared(old)
 case 2:
  if e:=d.Decode(&m);e!=nil{return m,e}
 default:return m,fmt.Errorf("unsupported prepared schema")
 }
 if e:=d.Decode(new(any));e!=io.EOF{return m,fmt.Errorf("trailing prepared payload")}
 return m,m.validate()
}
func (c PreparedCompiler) Compile(ctx context.Context,r Recipe,deps []Artifact)([]byte,error){
 if r.Output!="prepared"||len(r.Parameters)!=0{return nil,fmt.Errorf("invalid prepared recipe")}
 if strings.HasPrefix(r.Compiler,"prepared/"){
  h:=strings.TrimPrefix(r.Compiler,"prepared/")
  if !hexKey.MatchString(h)||len(deps)!=0||len(r.Edges)!=0{return nil,fmt.Errorf("invalid prepared leaf")}
  dir,e:=filepath.Abs(c.InputDir);if e!=nil{return nil,e}
  actual,e:=filepath.EvalSymlinks(dir);if e!=nil||actual!=dir{return nil,fmt.Errorf("unsafe prepared input directory")}
  b,e:=readRegular(filepath.Join(dir,h+".json"),MaxPayload)
  if os.IsNotExist(e)||e==ErrMiss{return nil,fmt.Errorf("BLOCKED_ASSET prepared/%s",h)}
  if e!=nil{return nil,e};if digest(b)!=h{return nil,fmt.Errorf("prepared input digest mismatch")}
  if _,e=decodePrepared(b);e!=nil{return nil,e};return b,nil
 }
 if r.Compiler!="prepared-assembly/v1"||len(deps)==0||len(deps)!=len(r.Edges){return nil,fmt.Errorf("invalid prepared assembly")}
 result:=preparedMesh{Schema:1,Units:"cm",Materials:map[string]preparedMaterial{},Textures:map[string]Texture{}}
 children:=make([]preparedMesh,len(deps))
 for i,a:=range deps{
  if a.Record.Key!=r.Edges[i].Key||a.Record.Output!="prepared"||digest(a.Data)!=a.Record.Digest{return nil,fmt.Errorf("invalid prepared dependency")}
  m,e:=decodePrepared(a.Data);if e!=nil{return nil,e};children[i]=m;if m.Schema==2{result.Schema=2}
  for k,v:=range m.Materials{if old,ok:=result.Materials[k];ok&&!reflect.DeepEqual(old,v){return nil,fmt.Errorf("material identity conflict %s",k)};result.Materials[k]=v}
  for k,v:=range m.Textures{if old,ok:=result.Textures[k];ok&&!reflect.DeepEqual(old,v){return nil,fmt.Errorf("texture identity conflict %s",k)};result.Textures[k]=v}
 }
 vertexCount,indexCount:=0,0
 for i,m:=range children{
  edge:=r.Edges[i];count:=1;var step [3]float64
  if edge.Repeat!=nil{count=edge.Repeat.Count;step=edge.Repeat.StepCM}
  if count<1||count>1000000||edge.Transform.QuarterTurns<0||edge.Transform.QuarterTurns>3{return nil,fmt.Errorf("invalid prepared placement")}
  for a,b:=range edge.Slots{if _,ok:=m.Materials[a];!ok{return nil,fmt.Errorf("unknown source material %s",a)};if _,ok:=result.Materials[b];!ok{return nil,fmt.Errorf("unknown replacement material %s",b)}}
  if int64(len(result.Surfaces))+int64(count)*int64(len(m.Surfaces))>1024{return nil,fmt.Errorf("prepared surface budget")}
  for j:=0;j<count;j++{
   if e:=ctx.Err();e!=nil{return nil,e}
   for _,s:=range m.Surfaces{
    vertexCount+=len(s.Vertices);indexCount+=len(s.Indices)
    if vertexCount>maxVertices||indexCount>maxFaces*3{return nil,fmt.Errorf("prepared geometry budget")}
    placed:=preparedSurface{Surface:Surface{Name:fmt.Sprintf("%d:%s:%d/%s",i,edge.Role,j,s.Name),Material:s.Material,
                    Vertices:make([]SurfaceVertex,len(s.Vertices)),Indices:append([]uint32(nil),s.Indices...)},UVAbsent:s.UVAbsent}
    if replacement,ok:=edge.Slots[s.Material];ok{placed.Material=replacement}
    for v,p:=range s.Vertices{
     p.PositionCM=rotate(p.PositionCM,edge.Transform.QuarterTurns)
     p.Normal=rotate(p.Normal,edge.Transform.QuarterTurns)
     for axis:=range p.PositionCM{p.PositionCM[axis]+=edge.Transform.TranslationCM[axis]+step[axis]*float64(j)}
     placed.Vertices[v]=p
    }
    result.Surfaces=append(result.Surfaces,placed)
   }
  }
 }
 if e:=result.validate();e!=nil{return nil,e}
 data,e:=json.Marshal(result);if e!=nil{return nil,e};if len(data)>MaxPayload{return nil,fmt.Errorf("prepared result too large")};return data,nil
}

// PreparedGLB exports a validated prepared CAS payload, with explicit units.
func PreparedGLB(data []byte)([]byte,error){
 m,e:=decodePrepared(data);if e!=nil{return nil,e};return exportPreparedGLB(m)
}
