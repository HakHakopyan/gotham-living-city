package main

// AD01 dry road candidate: broad periodic tonal variation, sparse branching
// cracks and irregular repaired areas. Reuses native PNG output and the
// existing district road receipt. The old diagnostic remains untouched.
import (
 "fmt"
 "math"
 "gotham/sdk/worlddefinition"
)

func artRoadNoise(x,y,period,seed int)float64{
 const n=districtRoadSide
 step:=n/period
 gx,gy:=x/step,y/step
 u,v:=float64(x%step)/float64(step),float64(y%step)/float64(step)
 u=u*u*(3-2*u);v=v*v*(3-2*v)
 at:=func(a,b int)float64{return float64(roadHash(roadWrap(a,period),roadWrap(b,period),seed)%65536)/65535}
 return atlasMix(atlasMix(at(gx,gy),at(gx+1,gy),u),atlasMix(at(gx,gy+1),at(gx+1,gy+1),u),v)
}
func districtArtRoad(surface worlddefinition.CitySurface,base string,p cityArtProfile)(map[string][]byte,districtRoadRecord,error){
 r:=districtRoadRecord{BaseMaterial:base,Surface:surface,Files:map[string]string{}}
 if e:=cityArtValid(p);e!=nil{return nil,r,e}
 for _,v:=range []int{surface.Asphalt,surface.Sidewalk,surface.Cracks,surface.Patches}{if v<0||v>100{return nil,r,fmt.Errorf("invalid road policy")}}
 if base==""{return nil,r,fmt.Errorf("missing road base")}
 const n=districtRoadSide
 style:=p.Road
 color,e:=atlasRGB(style.Color);if e!=nil{return nil,r,e}
 cell:=n/style.Cells
 albedo,normal,orm,mask:=make([]byte,n*n*3),make([]byte,n*n*3),make([]byte,n*n*3),make([]byte,n*n*4)
 heights:=make([]float64,n*n)
 for y:=0;y<n;y++{for x:=0;x<n;x++{
  px,py:=float64(x)+.5,float64(y)+.5
  cx,cy:=x/cell,y/cell
  d1,d2:=math.Inf(1),math.Inf(1)
  var a,b uint32
  for dy:=-1;dy<=1;dy++{for dx:=-1;dx<=1;dx++{
   gx,gy:=cx+dx,cy+dy
   h:=roadHash(roadWrap(gx,style.Cells),roadWrap(gy,style.Cells),17)
   sx:=float64(gx*cell)+float64(cell)*(.2+.6*float64(h%1000)/999)
   sy:=float64(gy*cell)+float64(cell)*(.2+.6*float64((h>>10)%1000)/999)
   d:=math.Hypot(px-sx,py-sy)
   if d<d1{d2,b=d1,a;d1,a=d,h}else if d<d2{d2,b=d,h}
  }}
  // Symmetric edge hash; omit portions of edges to avoid a cobblestone grid.
  if a>b{a,b=b,a}
  edge:=roadHash(int(a&65535),int(b&65535),111)
  broad:=artRoadNoise(x,y,4,43)
  mottled:=artRoadNoise(x,y,8,83)
  crack:=surface.Cracks>0&&int(edge%100)<surface.Cracks&&mottled>.27&&d2-d1<style.CrackWidth*(.7+.6*broad)
  // Vary the size, position, angle and outline of repairs within each cell.
  h:=roadHash(cx,cy,51)
  lx,ly:=px-float64(cx*cell),py-float64(cy*cell)
  lx-=float64(cell)*(.35+.3*float64((h>>8)%100)/99)
  ly-=float64(cell)*(.35+.3*float64((h>>16)%100)/99)
  angle:=float64((h>>24)%90)*math.Pi/180
  xx,yy:=math.Cos(angle)*lx+math.Sin(angle)*ly,-math.Sin(angle)*lx+math.Cos(angle)*ly
  wx:=float64(cell)*(.22+.10*float64(h%13)/12)
  wy:=float64(cell)*(.13+.12*float64((h>>12)%13)/12)
  border:=math.Pow(math.Abs(xx)/wx,4)+math.Pow(math.Abs(yy)/wy,4)
  patch:=surface.Patches>0&&int(h%100)<surface.Patches&&border<.86+.30*mottled
  i:=y*n+x
  grain:=float64(roadHash(x,y,79)%256)/255-.5
  quality:=float64(surface.Asphalt)/100
  tone:=(broad-.5)*style.Tone+(mottled-.5)*style.Tone*.35+grain*style.Grain+5*(1-quality)
  height:=(broad-.5)*.045+grain*.008
  rough:=.74+.10*(1-quality)
  if patch{tone-=style.PatchContrast;height+=.012;rough-=.045;mask[i*4+1]=255;r.PatchPixels++}
  if crack&&!patch{tone-=style.PatchContrast*1.35;height-=.065;rough+=.055;mask[i*4]=255;r.CrackPixels++}
  heights[i]=height
  for c:=0;c<3;c++{albedo[i*3+c]=roadByte(color[c]+tone)}
  orm[i*3]=255;orm[i*3+1]=roadByte(rough*255);orm[i*3+2]=0;mask[i*4+3]=255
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
 raw,e:=nativeJSON(struct{Algorithm,Base string;Files map[string]string}{"district-illustrated-road/v1",base,r.Files});if e!=nil{return nil,r,e};r.Key=nativeSHA(raw)
 return out,r,nil
}
