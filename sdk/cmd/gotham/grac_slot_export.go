package main

// Convert validated convex GRAC faces into the existing compiled GLB format.
// No geometry generation, second compiler or cache.
import (
 "encoding/json"
 "fmt"
 "os"
 "math"
 "strconv"
 "gotham/sdk/cmd/gotham/grac"
)

type slotStyle struct {
 Color string `json:"preview_color"`
 Roughness float64 `json:"roughness"`
 Metallic float64 `json:"metallic"`
 Emission float64 `json:"emission_strength"`
}

func slotsPrepared(m grac.Mesh, styles map[string]slotStyle)(grac.CompiledMesh,error){
 p:=grac.CompiledMesh{Schema:1,Units:"cm",Materials:map[string]grac.PBRMaterial{}}
 if e:=m.Validate();e!=nil{return p,e}
 surfaces:=map[string]int{}
 linear:=func(x float64)float64{if x<=.04045{return x/12.92};return math.Pow((x+.055)/1.055,2.4)}
 for _,f:=range m.Faces{
  at,ok:=surfaces[f.Slot]
  if !ok{
   s,exists:=styles[f.Slot];if !exists{return p,fmt.Errorf("missing style for slot %s",f.Slot)}
   if len(s.Color)!=7||s.Color[0]!='#'{return p,fmt.Errorf("invalid slot color")}
   c,e:=strconv.ParseUint(s.Color[1:],16,24);if e!=nil{return p,e}
   var mat grac.PBRMaterial
   mat.BaseColor=[4]float64{linear(float64(c>>16)/255),linear(float64(c>>8&255)/255),linear(float64(c&255)/255),1}
   mat.Roughness=s.Roughness;mat.Metallic=s.Metallic
   for i:=0;i<3;i++{mat.Emissive[i]=mat.BaseColor[i]*s.Emission}
   p.Materials[f.Slot]=mat
   at=len(p.Surfaces);surfaces[f.Slot]=at;p.Surfaces=append(p.Surfaces,grac.Surface{Name:f.Slot,Material:f.Slot})
  }
  var normal grac.Vec
  for i,j:=range f.Indices{a,b:=m.Vertices[j],m.Vertices[f.Indices[(i+1)%len(f.Indices)]];normal[0]+=(a[1]-b[1])*(a[2]+b[2]);normal[1]+=(a[2]-b[2])*(a[0]+b[0]);normal[2]+=(a[0]-b[0])*(a[1]+b[1])}
  n:=pvUnit(normal)
  for i:=range f.Indices{a,b,c:=m.Vertices[f.Indices[i]],m.Vertices[f.Indices[(i+1)%len(f.Indices)]],m.Vertices[f.Indices[(i+2)%len(f.Indices)]];if pvDot(pvCross(pvSub(b,a),pvSub(c,b)),n) < -1e-8{return p,fmt.Errorf("non-convex slot face")}}
  s:=&p.Surfaces[at];start:=uint32(len(s.Vertices))
  axis:=0;if math.Abs(n[1])>math.Abs(n[axis]){axis=1};if math.Abs(n[2])>math.Abs(n[axis]){axis=2}
  for _,j:=range f.Indices{v:=m.Vertices[j];s.Vertices=append(s.Vertices,grac.SurfaceVertex{PositionCM:v,Normal:n,UV:[2]float64{v[(axis+1)%3]/100,v[(axis+2)%3]/100}})}
  for i:=1;i<len(f.Indices)-1;i++{s.Indices=append(s.Indices,start,start+uint32(i),start+uint32(i+1))}
 }
 return p,p.Validate()
}

func slotExportCLI(args []string)error{
 if len(args)!=3{return fmt.Errorf("usage: gotham grac export-slots MESH_JSON STYLE_JSON NEW_GLB")}
 raw,e:=nativeRead(args[0],32<<20);if e!=nil{return e}
 m,e:=grac.DecodeMesh(raw);if e!=nil{return e}
 raw,e=nativeRead(args[1],1<<20);if e!=nil{return e}
 var style struct{Materials map[string]slotStyle `json:"materials"`}
 if e=json.Unmarshal(raw,&style);e!=nil{return e}
 p,e:=slotsPrepared(m,style.Materials);if e!=nil{return e}
 glb,e:=grac.ExportCompiledGLB(p);if e!=nil{return e}
 f,e:=os.OpenFile(args[2],os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e}
 if _,e=f.Write(glb);e!=nil{f.Close();return e};return f.Close()
}
