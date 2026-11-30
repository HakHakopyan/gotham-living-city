package grac
import(
 "context"
 "encoding/json"
 "fmt"
 "math"
 "regexp"
 "gotham/sdk/worlddefinition"
)
type Vec [3]float64
type Face struct{Slot string `json:"slot"`;Indices []int `json:"indices"`}
type Mesh struct{Schema int `json:"schema"`;Vertices []Vec `json:"vertices_mm"`;Faces []Face `json:"faces"`}
const maxVertices=1200000
const maxFaces=1000000
var slotName=regexp.MustCompile("^[a-z][a-z0-9_.-]*$")
func(m *Mesh) Add(slot string,vs []Vec,fs [][]int){
 start:=len(m.Vertices);m.Vertices=append(m.Vertices,vs...)
 for _,f:=range fs{idx:=make([]int,len(f));for i,v:=range f{idx[i]=start+v};m.Faces=append(m.Faces,Face{slot,idx})}
}
func(m Mesh) Validate()error{
 if m.Schema!=1||len(m.Vertices)==0||len(m.Vertices)>maxVertices||len(m.Faces)==0||len(m.Faces)>maxFaces{return fmt.Errorf("invalid mesh size/schema")}
 for _,v:=range m.Vertices{for _,x:=range v{if math.IsNaN(x)||math.IsInf(x,0)||math.Abs(x)>1e12{return fmt.Errorf("invalid vertex")}}}
 for _,f:=range m.Faces{
  if !slotName.MatchString(f.Slot)||len(f.Indices)<3||len(f.Indices)>128{return fmt.Errorf("invalid face")}
  seen:=map[int]bool{};for _,i:=range f.Indices{if i<0||i>=len(m.Vertices)||seen[i]{return fmt.Errorf("invalid face index")};seen[i]=true}
  // Newell area (twice polygon area); rejects collapsed polygons.
  var n Vec;for i,a:=range f.Indices{p,q:=m.Vertices[a],m.Vertices[f.Indices[(i+1)%len(f.Indices)]];n[0]+=(p[1]-q[1])*(p[2]+q[2]);n[1]+=(p[2]-q[2])*(p[0]+q[0]);n[2]+=(p[0]-q[0])*(p[1]+q[1])}
  if n[0]*n[0]+n[1]*n[1]+n[2]*n[2]<1e-12{return fmt.Errorf("degenerate polygon")}
 };return nil
}
func DecodeMesh(b []byte)(Mesh,error){var m Mesh;if e:=json.Unmarshal(b,&m);e!=nil{return m,e};return m,m.Validate()}
func(m Mesh) Encode()([]byte,error){if e:=m.Validate();e!=nil{return nil,e};return json.Marshal(m)}
var boxFaces=[][]int{{0,3,2,1},{4,5,6,7},{0,1,5,4},{1,2,6,5},{2,3,7,6},{3,0,4,7}}
func taper(m *Mesh,slot string,x,y,z,w,d,tw,td,h float64){
 m.Add(slot,[]Vec{{x-w/2,y-d/2,z},{x+w/2,y-d/2,z},{x+w/2,y+d/2,z},{x-w/2,y+d/2,z},{x-tw/2,y-td/2,z+h},{x+tw/2,y-td/2,z+h},{x+tw/2,y+td/2,z+h},{x-tw/2,y+td/2,z+h}},boxFaces)
}
func box(m *Mesh,slot string,x,y,z,w,d,h float64){taper(m,slot,x,y,z-h/2,w,d,w,d,h)}
type Point [2]float64
func head(u,z,r,rise float64)[]Point{p:=make([]Point,7);for i:=range p{v:=1-2*float64(i)/6;p[i]=Point{u+r*v,z+rise*math.Pow(1-math.Abs(v),.72)}};return p}
func prism(m *Mesh,slot string,p []Point,back,front float64){
 n:=len(p);vs:=[]Vec{};for _,d:=range []float64{back,front}{for _,v:=range p{vs=append(vs,Vec{v[0],d,v[1]})}}
 a,b:=[]int{},[]int{};for i:=0;i<n;i++{a=append(a,i);b=append(b,2*n-1-i)};fs:=[][]int{a,b};for i:=0;i<n;i++{j:=(i+1)%n;fs=append(fs,[]int{i,j,j+n,i+n})};m.Add(slot,vs,fs)
}
func ring(m *Mesh,inner,outer []Point){
 n:=len(inner);vs:=[]Vec{};for _,d:=range []float64{-580,130}{for _,p:=range [][]Point{inner,outer}{for _,v:=range p{vs=append(vs,Vec{v[0],d,v[1]})}}}
 fs:=[][]int{};for i:=0;i<n-1;i++{a,b,c,d:=i,i+1,n+i,n+i+1;fs=append(fs,[]int{a,b,d,c},[]int{2*n+b,2*n+a,2*n+c,2*n+d},[]int{b,a,2*n+a,2*n+b},[]int{c,d,2*n+d,2*n+c})}
 fs=append(fs,[]int{0,n,3*n,2*n},[]int{n-1,3*n-1,4*n-1,2*n-1});m.Add("stone",vs,fs)
}
func lancet(m *Mesh,w,spring,rise float64){
 r:=w/2;h:=head(0,spring,r,rise);outline:=append([]Point{{-r,0},{r,0}},h...);vs:=[]Vec{};idx:=[]int{}
 for i,p:=range outline{vs=append(vs,Vec{p[0],-590,p[1]});idx=append(idx,len(outline)-1-i)};m.Add("glass",vs,[][]int{idx})
 for _,sign:=range []float64{-1,1}{box(m,"stone",sign*(r+105),-255,spring/2,210,770,spring)}
 outer:=head(0,spring,r+210,rise+240);ring(m,h,outer)
 box(m,"stone",0,-150,-130,w+550,800,240)
 box(m,"metal",0,-530,spring/2,55,100,spring)
 box(m,"metal",0,-530,spring*.52,w-100,90,65)
 cap:=[]Point{};for i:=len(outer)-1;i>=0;i--{cap=append(cap,outer[i])};top:=spring+rise+260;cap=append(cap,Point{outer[0][0],top},Point{outer[len(outer)-1][0],top});prism(m,"masonry",cap,-900,0)
}
func dimension(r Recipe,names ...string)([]float64,error){
 if len(r.Parameters)!=len(names){return nil,fmt.Errorf("unexpected geometry parameters")}
 out:=[]float64{};for _,n:=range names{v,ok:=r.Parameters[n];if !ok||v<=0||v>1000000000{return nil,fmt.Errorf("invalid dimension %s",n)};out=append(out,float64(v))};return out,nil
}
type MeshCompiler struct{}
func(MeshCompiler)Compile(ctx context.Context,r Recipe,deps []Artifact)([]byte,error){
 if r.Output!="mesh"{return nil,fmt.Errorf("unsupported output")}
 m:=Mesh{Schema:1}
 switch r.Compiler{
 case "box/v1":
  if len(deps)!=0{return nil,fmt.Errorf("primitive has dependencies")};v,e:=dimension(r,"width_mm","depth_mm","height_mm");if e!=nil{return nil,e};box(&m,"surface",0,0,0,v[0],v[1],v[2])
 case "taper/v1":
  if len(deps)!=0{return nil,fmt.Errorf("primitive has dependencies")};v,e:=dimension(r,"width_mm","depth_mm","top_width_mm","top_depth_mm","height_mm");if e!=nil{return nil,e};taper(&m,"surface",0,0,0,v[0],v[1],v[2],v[3],v[4])
 case "lancet/v1":
  if len(deps)!=0{return nil,fmt.Errorf("primitive has dependencies")};v,e:=dimension(r,"width_mm","spring_mm","rise_mm");if e!=nil{return nil,e};if v[0]<=100{return nil,fmt.Errorf("window too narrow")};lancet(&m,v[0],v[1],v[2])
 case "assembly/v1":
  if len(r.Parameters)!=0||len(deps)==0||len(deps)!=len(r.Edges){return nil,fmt.Errorf("invalid assembly")}
  for i,edge:=range r.Edges{
   if e:=ctx.Err();e!=nil{return nil,e};if deps[i].Record.Key!=edge.Key||deps[i].Record.Output!="mesh"{return nil,fmt.Errorf("incompatible mesh dependency")}
   child,e:=DecodeMesh(deps[i].Data);if e!=nil{return nil,e}
   if e=appendPlaced(&m,child,edge);e!=nil{return nil,e}
  }
 default:return nil,fmt.Errorf("unknown mesh compiler %s",r.Compiler)
 }
 return m.Encode()
}
func rotate(v Vec,q int)Vec{switch q{case 0:return v;case 1:return Vec{-v[1],v[0],v[2]};case 2:return Vec{-v[0],-v[1],v[2]};case 3:return Vec{v[1],-v[0],v[2]}};return v}
func appendPlaced(m *Mesh,child Mesh,e Edge)error{
 count:=1;var step [3]int64;if e.Repeat!=nil{count=e.Repeat.Count;step=e.Repeat.StepMM}
 if count<1||count>worlddefinition.MaxPlacements||e.Transform.QuarterTurns<0||e.Transform.QuarterTurns>3||int64(len(m.Vertices))+int64(count)*int64(len(child.Vertices))>maxVertices||int64(len(m.Faces))+int64(count)*int64(len(child.Faces))>maxFaces{return fmt.Errorf("assembly budget exceeded")}
 available:=map[string]bool{};for _,f:=range child.Faces{available[f.Slot]=true};for s:=range e.Slots{if !available[s]{return fmt.Errorf("unknown slot %s",s)}}
 for i:=0;i<count;i++{
  start:=len(m.Vertices);for _,v:=range child.Vertices{v=rotate(v,e.Transform.QuarterTurns);for a:=0;a<3;a++{v[a]+=float64(e.Transform.TranslationMM[a])+float64(e.Transform.OffsetUM[a])/1000+float64(step[a])*float64(i)};m.Vertices=append(m.Vertices,v)}
  for _,f:=range child.Faces{s:=f.Slot;if x,ok:=e.Slots[s];ok{s=x};idx:=make([]int,len(f.Indices));for j,v:=range f.Indices{idx[j]=v+start};m.Faces=append(m.Faces,Face{s,idx})}
 };return nil
}
