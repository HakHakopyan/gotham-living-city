package main

// Fast authoring evidence from the exact GRAC mesh IR. No art renderer,
// geometry recreation, GLB export, network, or production acceptance.
import (
 "context"
 "encoding/json"
 "fmt"
 "image"
 "image/color"
 "image/draw"
 "image/png"
 "math"
 "os"
 "path/filepath"
 "sort"
 "strings"
 "time"

 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

const previewSize=512
const previewMaxFaces=250000
type previewView struct { name string; eye,up grac.Vec }
var previewViews=[]previewView{
 {"front",grac.Vec{0,-1,0},grac.Vec{0,0,1}},
 {"right",grac.Vec{1,0,0},grac.Vec{0,0,1}},
 {"rear",grac.Vec{0,1,0},grac.Vec{0,0,1}},
 {"left",grac.Vec{-1,0,0},grac.Vec{0,0,1}},
 {"top",grac.Vec{0,0,1},grac.Vec{0,1,0}},
 {"axonometric",grac.Vec{1,-1,.72},grac.Vec{0,0,1}},
}
func pvDot(a,b grac.Vec)float64{return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
func pvCross(a,b grac.Vec)grac.Vec{return grac.Vec{a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]}}
func pvSub(a,b grac.Vec)grac.Vec{return grac.Vec{a[0]-b[0],a[1]-b[1],a[2]-b[2]}}
func pvUnit(a grac.Vec)grac.Vec{l:=math.Sqrt(pvDot(a,a));if l==0{return grac.Vec{}};return grac.Vec{a[0]/l,a[1]/l,a[2]/l}}
func pvBounds(m grac.Mesh)(lo,hi grac.Vec){lo=m.Vertices[0];hi=lo;for _,p:=range m.Vertices{for i:=0;i<3;i++{lo[i]=math.Min(lo[i],p[i]);hi[i]=math.Max(hi[i],p[i])}};return}
func pvColor(slot string)color.RGBA{
 switch {
 case strings.Contains(slot,"warm"):return color.RGBA{210,148,74,255}
 case strings.Contains(slot,"cool"):return color.RGBA{105,159,192,255}
 case strings.Contains(slot,"glass")||strings.Contains(slot,"window"):return color.RGBA{64,92,115,255}
 case strings.Contains(slot,"metal"):return color.RGBA{101,112,123,255}
 case strings.Contains(slot,"roof"):return color.RGBA{83,95,100,255}
 case strings.Contains(slot,"stone"):return color.RGBA{193,180,158,255}
 case strings.Contains(slot,"masonry"):return color.RGBA{155,117,99,255}
 }
 var h uint32=2166136261;for i:=0;i<len(slot);i++{h=(h^uint32(slot[i]))*16777619}
 return color.RGBA{uint8(105+h%101),uint8(105+(h>>8)%101),uint8(105+(h>>16)%101),255}
}
type pvPoint struct{x,y,z float64}
func pvShade(m grac.Mesh,f grac.Face,base color.RGBA,view grac.Vec)color.RGBA{
 // Newell normal also handles polygons with collinear first vertices.
 var n grac.Vec
 for i,j:=range f.Indices{a,b:=m.Vertices[j],m.Vertices[f.Indices[(i+1)%len(f.Indices)]];n[0]+=(a[1]-b[1])*(a[2]+b[2]);n[1]+=(a[2]-b[2])*(a[0]+b[0]);n[2]+=(a[0]-b[0])*(a[1]+b[1])}
 n=pvUnit(n);if pvDot(n,view)<0{n=grac.Vec{-n[0],-n[1],-n[2]}}
 light:=pvUnit(grac.Vec{-.55,-.7,1});s:=.56+.44*math.Max(0,pvDot(n,light))
 return color.RGBA{uint8(float64(base.R)*s),uint8(float64(base.G)*s),uint8(float64(base.B)*s),255}
}
// Scanline polygon rasterization with per-pixel depth. Even/odd spans preserve
// concave planar outlines; nearer surfaces hide rear faces. Preview only.
func pvRender(m grac.Mesh,v previewView,clay bool)(*image.RGBA,error){
 if e:=m.Validate();e!=nil{return nil,e}
 if len(m.Faces)>previewMaxFaces{return nil,fmt.Errorf("preview face budget exceeded: select a smaller Definition node")}
 eye:=pvUnit(v.eye);right:=pvUnit(pvCross(v.up,eye));up:=pvUnit(pvCross(eye,right))
 if pvDot(right,right)==0{return nil,fmt.Errorf("invalid preview camera")}
 lo,hi:=pvBounds(m);center:=grac.Vec{(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2}
 pts:=make([]pvPoint,len(m.Vertices));minX,minY:=math.Inf(1),math.Inf(1);maxX,maxY:=math.Inf(-1),math.Inf(-1)
 for i,p:=range m.Vertices{q:=pvSub(p,center);x,y:=pvDot(q,right),pvDot(q,up);pts[i]=pvPoint{x,y,pvDot(q,eye)};minX=math.Min(minX,x);maxX=math.Max(maxX,x);minY=math.Min(minY,y);maxY=math.Max(maxY,y)}
 scale:=float64(previewSize-64)/math.Max(math.Max(maxX-minX,maxY-minY),1)
 for i,p:=range pts{pts[i].x=(p.x-(minX+maxX)/2)*scale+previewSize/2;pts[i].y=-(p.y-(minY+maxY)/2)*scale+previewSize/2}
 im:=image.NewRGBA(image.Rect(0,0,previewSize,previewSize));draw.Draw(im,im.Bounds(),&image.Uniform{color.RGBA{29,34,41,255}},image.Point{},draw.Src)
 depth:=make([]float64,previewSize*previewSize);for i:=range depth{depth[i]=math.Inf(-1)}
 type hit struct{x,z float64};hits:=make([]hit,0,128)
 for _,f:=range m.Faces{
  base:=pvColor(f.Slot);if clay{base=color.RGBA{206,207,211,255}};col:=pvShade(m,f,base,eye)
  low,high:=math.Inf(1),math.Inf(-1);for _,i:=range f.Indices{low=math.Min(low,pts[i].y);high=math.Max(high,pts[i].y)}
  y0:=max(0,int(math.Ceil(low-.5)));y1:=min(previewSize-1,int(math.Floor(high-.5)))
  for y:=y0;y<=y1;y++{
   fy:=float64(y)+.5;hits=hits[:0]
   for j,i:=range f.Indices{a,b:=pts[i],pts[f.Indices[(j+1)%len(f.Indices)]];if (a.y<=fy&&fy<b.y)||(b.y<=fy&&fy<a.y){t:=(fy-a.y)/(b.y-a.y);hits=append(hits,hit{a.x+t*(b.x-a.x),a.z+t*(b.z-a.z)})}}
   sort.Slice(hits,func(i,j int)bool{return hits[i].x<hits[j].x})
   for j:=0;j+1<len(hits);j+=2{a,b:=hits[j],hits[j+1];if b.x-a.x<1e-10{continue};x0:=max(0,int(math.Ceil(a.x-.5)));x1:=min(previewSize-1,int(math.Floor(b.x-.5)));for x:=x0;x<=x1;x++{z:=a.z+(float64(x)+.5-a.x)/(b.x-a.x)*(b.z-a.z);idx:=y*previewSize+x;if z>depth[idx]{depth[idx]=z;im.SetRGBA(x,y,col)}}}
  }
 }
 return im,nil
}
func pvSave(path string,im image.Image)error{f,e:=os.OpenFile(path,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e};e=png.Encode(f,im);ce:=f.Close();if e!=nil{return e};return ce}
func pvSheet(m grac.Mesh,dir string,clay bool)([]string,error){
 sheet:=image.NewRGBA(image.Rect(0,0,3*previewSize,2*previewSize));names:=[]string{};mode:="slots";if clay{mode="clay"}
 for i,v:=range previewViews{im,e:=pvRender(m,v,clay);if e!=nil{return nil,e};name:=mode+"_"+v.name+".png";if e=pvSave(filepath.Join(dir,name),im);e!=nil{return nil,e};names=append(names,name);x,y:=i%3*previewSize,i/3*previewSize;draw.Draw(sheet,image.Rect(x,y,x+previewSize,y+previewSize),im,image.Point{},draw.Src)}
 if e:=pvSave(filepath.Join(dir,mode+"_sheet.png"),sheet);e!=nil{return nil,e};return names,nil
}
func gracPreview(root string,args []string)error{
 if len(args)!=4&&len(args)!=5{return fmt.Errorf("usage: gotham grac preview CATALOG CAS NEW_OUTPUT_DIR [ASSET_REF]")}
 started:=time.Now();plan,e:=gracPlan(root,args[1]);if e!=nil{return e}
 var k grac.Key;var ref string
 if len(args)==5{ref=args[4];k=plan.Refs[worlddefinition.AssetRef(ref)];if k==""{return fmt.Errorf("unknown asset ref %s",ref)}}else{if len(plan.Roots)!=1{return fmt.Errorf("select ASSET_REF for a multi-root catalog")};k=plan.Roots[0];refs:=[]string{};for r,key:=range plan.Refs{if key==k{refs=append(refs,string(r))}};sort.Strings(refs);ref=strings.Join(refs,",")}
 store,e:=grac.OpenCAS(args[2]);if e!=nil{return e};builder:=grac.NewBuilder(plan,store,gracCompilers(),4)
 a,e:=builder.Resolve(context.Background(),k);if e!=nil{return e};m,e:=grac.DecodeMesh(a.Data);if e!=nil{return e}
 if len(m.Faces)>previewMaxFaces{return fmt.Errorf("preview face budget exceeded: select a smaller Definition node")}
 out,e:=filepath.Abs(args[3]);if e!=nil{return e};if e=os.Mkdir(out,0700);e!=nil{return fmt.Errorf("preview requires new output directory: %w",e)}
 lo,hi:=pvBounds(m);slots:=map[string]int{};palette:=map[string]string{};for _,f:=range m.Faces{slots[f.Slot]++;c:=pvColor(f.Slot);palette[f.Slot]=fmt.Sprintf("#%02x%02x%02x",c.R,c.G,c.B)}
 files,e:=pvSheet(m,out,false);if e!=nil{return e};clay,e:=pvSheet(m,out,true);if e!=nil{return e};files=append(files,clay...)
 report:=map[string]any{"schema":1,"scope":"authoring_geometry_only","asset_ref":ref,"recipe_key":k,"mesh_sha256":a.Record.Digest,"bounds_min_cm":lo,"bounds_max_cm":hi,"size_m":[]float64{(hi[0]-lo[0])/100,(hi[1]-lo[1])/100,(hi[2]-lo[2])/100},"vertices":len(m.Vertices),"faces":len(m.Faces),"slots":slots,"palette":palette,"views":files,"sheets":[]string{"slots_sheet.png","clay_sheet.png"},"sheet_order":[]string{"front","right","rear","left","top","axonometric"},"stats":builder.Stats(),"elapsed_ms":time.Since(started).Milliseconds(),"limitations":"Orthographic raw mesh, diagnostic palette and simple directional shading; no PBR, transparency, textures, artistic or device acceptance"}
 bytes,e:=json.MarshalIndent(report,"","  ");if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,"preview.json"),append(bytes,'\n'),0600);e!=nil{return e}
 return json.NewEncoder(os.Stdout).Encode(report)
}
