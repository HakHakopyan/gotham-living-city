package main

// Bounded dry procedural candidate, deliberately not a replacement for the
// approved source-map catalog, a road mesh, or physical weather parameters.
import (
 "fmt"
 "math"
 "gotham/sdk/worlddefinition"
)

const districtRoadSide=256
type districtRoadRecord struct {
 Key string `json:"key"`
 BaseMaterial string `json:"base_material"`
 Surface worlddefinition.CitySurface `json:"surface_policy"`
 Files map[string]string `json:"files"`
 CrackPixels int `json:"crack_pixels"`
 PatchPixels int `json:"patch_pixels"`
}
func roadHash(x,y,s int)uint32{
 v:=uint32(x)*0x9e3779b1^uint32(y)*0x85ebca77^uint32(s)*0xc2b2ae3d
 v^=v>>16;v*=0x7feb352d;v^=v>>15;v*=0x846ca68b;return v^(v>>16)
}
func roadWrap(x,n int)int{return (x%n+n)%n}
func roadByte(v float64)byte{return byte(math.Round(math.Max(0,math.Min(255,v))))}
func districtRoad(surface worlddefinition.CitySurface,base string)(map[string][]byte,districtRoadRecord,error){
 r:=districtRoadRecord{BaseMaterial:base,Surface:surface,Files:map[string]string{}}
 for _,v:=range []int{surface.Asphalt,surface.Sidewalk,surface.Cracks,surface.Patches}{if v<0||v>100{return nil,r,fmt.Errorf("invalid road policy")}}
 if base==""{return nil,r,fmt.Errorf("missing base material")}
 const n=districtRoadSide
 albedo,normal,orm,mask:=make([]byte,n*n*3),make([]byte,n*n*3),make([]byte,n*n*3),make([]byte,n*n*4)
 heights:=make([]float64,n*n)
 // Periodic cell sites and distance to nearest Voronoi boundary.
 // All profiles share site positions; higher wear reveals more of that pattern.
 for y:=0;y<n;y++{for x:=0;x<n;x++{
  px,py:=float64(x)+.5,float64(y)+.5
  cx,cy:=x/32,y/32
  d1,d2:=math.Inf(1),math.Inf(1);nearest:=uint32(0)
  for dy:=-1;dy<=1;dy++{for dx:=-1;dx<=1;dx++{
   gx,gy:=cx+dx,cy+dy;h:=roadHash(roadWrap(gx,8),roadWrap(gy,8),17)
   sx:=float64(gx*32+4+int(h%24));sy:=float64(gy*32+4+int((h>>8)%24))
   d:=math.Hypot(px-sx,py-sy)
   if d<d1{d2=d1;d1=d;nearest=h}else if d<d2{d2=d}
  }}
  // A fixed material pattern and deterministic thresholds; not a measured
  // percentage of real pavement damage. Rectangular patches have feathered
  // margins and are separate from crack pixels.
  crack:=surface.Cracks>0&&int(nearest%100)<surface.Cracks&&d2-d1<.8+float64(surface.Cracks)*.018
  patchHash:=roadHash(x/32,y/32,51);lx,ly:=x%32,y%32
  patch:=surface.Patches>0&&int(patchHash%100)<surface.Patches&&lx>=5&&lx<27&&ly>=6&&ly<25
  i:=y*n+x;grain:=float64(roadHash(x,y,79)%256)/255-.5
  quality:=float64(surface.Asphalt)/100
  value:=51+12*(1-quality)+grain*(7+11*(1-quality))
  height:=grain*(.035+.06*(1-quality))
  rough:=.74+.12*(1-quality)
  if patch{value-=8;height+=.025;rough-=.06;mask[i*4+1]=255;r.PatchPixels++}
  if crack&&!patch{value-=20;height-=.13;rough+=.08;mask[i*4]=255;r.CrackPixels++}
  heights[i]=height
  albedo[i*3]=roadByte(value);albedo[i*3+1]=roadByte(value+2);albedo[i*3+2]=roadByte(value+4)
  orm[i*3]=255;orm[i*3+1]=roadByte(rough*255);orm[i*3+2]=0
  mask[i*4+3]=255
 }}
 at:=func(x,y int)float64{return heights[roadWrap(y,n)*n+roadWrap(x,n)]}
 for y:=0;y<n;y++{for x:=0;x<n;x++{
  dx,dy:=at(x-1,y)-at(x+1,y),at(x,y-1)-at(x,y+1)
  l:=math.Sqrt(dx*dx+dy*dy+1);i:=(y*n+x)*3
  normal[i]=roadByte((dx/l*.5+.5)*255);normal[i+1]=roadByte((dy/l*.5+.5)*255);normal[i+2]=roadByte((1/l*.5+.5)*255)
 }}
 out:=map[string][]byte{}
 for _,v:=range []struct{name string;data []byte;channels int}{{"albedo.png",albedo,3},{"normal.png",normal,3},{"orm.png",orm,3},{"damage.png",mask,4}}{
  b,e:=nativePNG(n,v.data,v.channels);if e!=nil{return nil,r,e};out[v.name]=b;r.Files[v.name]=nativeSHA(b)
 }
 // Content identity includes actual map hashes, not a city or district name.
 raw,e:=nativeJSON(struct{Algorithm,Base string;Files map[string]string}{"district-dry-road/v1",base,r.Files});if e!=nil{return nil,r,e};r.Key=nativeSHA(raw)
 return out,r,nil
}
