package main

// Go candidate for the hot pixel loop only. Keep the existing Python producer
// and prepared contract as the reference until decoded-map parity is measured.
import (
 "crypto/sha256"
 "encoding/binary"
 "encoding/json"
 "fmt"
 "math"
 "os"
 "path/filepath"
 "strconv"
 "strings"
 "sync"

 "gotham/sdk/cmd/gotham/grac"
)

const atlasTile=48
const atlasPad=2
type atlasAppearance struct {
 Schema int `json:"schema"`
 Seed int `json:"seed"`
 Age float64 `json:"age_years"`
 Materials map[string]atlasMaterial `json:"materials"`
}
type atlasMaterial struct {
 Color string `json:"color"`
 Worn string `json:"worn_color"`
 Oxide string `json:"patina_color"`
 Rough float64 `json:"roughness"`
 Metal float64 `json:"metallic"`
 Wear float64 `json:"edge_wear"`
 Touch float64 `json:"touch_wear"`
 Dirt float64 `json:"dirt"`
 Patina float64 `json:"patina"`
 Contact float64 `json:"contact"`
 Relief float64 `json:"relief"`
 Expose float64 `json:"expose_metal"`
 EdgeWidth float64 `json:"edge_width_cm"`
 Scratch float64 `json:"scratch"`
 Chip float64 `json:"chip"`
 Runoff float64 `json:"runoff"`
 base,worn,oxide [3]float64
}
type atlasEdge struct { x,y,dx,dy,length float64 }
type atlasFace struct {
 n,t,b grac.Vec
 lo,hi [2]float64
 origin,seed float64
 edges []atlasEdge
 mat atlasMaterial
 edge,vertical,smooth bool
}
func atlasClamp(x float64)float64{return math.Max(0,math.Min(1,x))}
func atlasMix(a,b,t float64)float64{return a+(b-a)*t}
func atlasNoise(x,y,s float64)float64{return .5+.25*math.Sin(x*.071+y*.041+s)+.25*math.Sin(x*.019-y*.103+s*.63)}
func atlasByte(x float64)byte{return byte(math.RoundToEven(math.Max(0,math.Min(255,x))))}
func atlasRGB(s string)(v [3]float64,err error){
 if len(s)!=7||s[0]!='#'{return v,fmt.Errorf("invalid atlas color")}
 for i:=range v{n,e:=strconv.ParseUint(s[1+2*i:3+2*i],16,8);if e!=nil{return v,e};v[i]=float64(n)}
 return v,nil
}
func atlasUnit(v grac.Vec)(grac.Vec,error){n:=math.Sqrt(pvDot(v,v));if n<1e-8||math.IsNaN(n)||math.IsInf(n,0){return grac.Vec{},fmt.Errorf("degenerate atlas basis")};return grac.Vec{v[0]/n,v[1]/n,v[2]/n},nil}
func atlasPlan(m grac.Mesh,a atlasAppearance)([]atlasFace,error){
 if e:=m.Validate();e!=nil{return nil,e}
 if a.Schema!=1||a.Seed<0||a.Seed>2147483647||a.Age<0||a.Age>200||math.IsNaN(a.Age)||len(m.Faces)>1024{return nil,fmt.Errorf("invalid atlas input")}
 result:=make([]atlasFace,len(m.Faces))
 for i,f:=range m.Faces{
  mat,ok:=a.Materials[f.Slot];if !ok{return nil,fmt.Errorf("missing slot %s",f.Slot)}
  for _,v:=range []float64{mat.Rough,mat.Metal,mat.Wear,mat.Touch,mat.Dirt,mat.Patina,mat.Contact,mat.Relief,mat.Expose,mat.Scratch,mat.Chip,mat.Runoff}{if math.IsNaN(v)||v<0||v>1{return nil,fmt.Errorf("invalid atlas coefficient")}}
  if mat.EdgeWidth<=0||mat.EdgeWidth>20||math.IsNaN(mat.EdgeWidth){return nil,fmt.Errorf("invalid edge width")}
  var e error
  if mat.base,e=atlasRGB(mat.Color);e!=nil{return nil,e};if mat.worn,e=atlasRGB(mat.Worn);e!=nil{return nil,e};if mat.oxide,e=atlasRGB(mat.Oxide);e!=nil{return nil,e}
  age:=atlasClamp(a.Age/35)
  mat.Wear*=age;mat.Touch*=age;mat.Dirt*=age;mat.Patina*=age;mat.Contact*=age;mat.Scratch*=age;mat.Chip*=age;mat.Runoff*=age
  p:=m.Vertices[f.Indices[0]];q:=m.Vertices[f.Indices[1]];r:=m.Vertices[f.Indices[2]]
  n,e:=atlasUnit(pvCross(pvSub(q,p),pvSub(r,p)));if e!=nil{return nil,e}
  t,e:=atlasUnit(pvSub(q,p));if e!=nil{return nil,e}
  b,e:=atlasUnit(pvCross(n,t));if e!=nil{return nil,e}
  v:=atlasFace{n:n,t:t,b:b,origin:pvDot(p,n),mat:mat,edge:strings.HasSuffix(f.Slot,"_edge"),vertical:math.Abs(n[2])<.7,lo:[2]float64{math.Inf(1),math.Inf(1)},hi:[2]float64{math.Inf(-1),math.Inf(-1)}}
  // Continuous cylindrical surfaces must not acquire artificial seams at
  // every polygon boundary. Share the noise seed and suppress facet wear.
  v.smooth=strings.HasSuffix(f.Slot,"_smooth") && math.Abs(n[2])<.999999
  seedIndex:=i;if v.smooth{seedIndex=0}
  hash:=sha256.Sum256([]byte(fmt.Sprintf("%d:%s:%d",a.Seed,f.Slot,seedIndex)));v.seed=float64(binary.BigEndian.Uint32(hash[:4])%10000)/99
  poly:=make([][2]float64,len(f.Indices))
  for j,idx:=range f.Indices{p2:=m.Vertices[idx];if math.Abs(pvDot(pvSub(p2,p),n))>1e-5{return nil,fmt.Errorf("nonplanar face")};u,w:=pvDot(p2,t),pvDot(p2,b);poly[j]=[2]float64{u,w};v.lo[0]=math.Min(v.lo[0],u);v.lo[1]=math.Min(v.lo[1],w);v.hi[0]=math.Max(v.hi[0],u);v.hi[1]=math.Max(v.hi[1],w)}
  if math.Min(v.hi[0]-v.lo[0],v.hi[1]-v.lo[1])<1e-8{return nil,fmt.Errorf("collapsed UV")}
  for j,p:=range poly{q,r:=poly[(j+1)%len(poly)],poly[(j+2)%len(poly)];dx,dy:=q[0]-p[0],q[1]-p[1];if dx*(r[1]-q[1])-dy*(r[0]-q[0])< -1e-7{return nil,fmt.Errorf("nonconvex face")};v.edges=append(v.edges,atlasEdge{p[0],p[1],dx,dy,math.Max(math.Hypot(dx,dy),1e-8)})}
  result[i]=v
 }
 return result,nil
}
func atlasPixel(f *atlasFace,u,v float64,aged bool)([3]byte,[3]byte,[3]byte,[4]byte){
 m:=f.mat;s:=f.seed
 x:=f.t[0]*u+f.b[0]*v+f.n[0]*f.origin
 y:=f.t[1]*u+f.b[1]*v+f.n[1]*f.origin
 z:=f.t[2]*u+f.b[2]*v+f.n[2]*f.origin
 grain:=atlasNoise(x*3.1+y*2.7,z*3.8,s+7)
 wear,dirt,patina,contact,scratch,chip:=0.,0.,0.,0.,0.,0.
 if aged{
  edge:=math.Inf(1);for _,e:=range f.edges{edge=math.Min(edge,math.Abs(e.dx*(v-e.y)-e.dy*(u-e.x))/e.length)}
  broad:=atlasNoise(x+y*.37,z,s);streak:=atlasNoise(x*2.4+y*.91,z*.12,s+21)
  near:=math.Exp(-edge/math.Max(m.EdgeWidth,.1));if f.smooth{near=0};edgeFactor:=near*.35;if f.edge{edgeFactor=1}
  wear=atlasClamp(m.Wear*(.38+.62*grain)*edgeFactor+m.Touch*(.58+.42*broad))
  dirt=atlasClamp(m.Dirt*(.6*math.Exp(-math.Max(z,0)/65)+.4*streak*streak))
  patina=atlasClamp(m.Patina*broad*(.35+.65*streak)*(1-.7*wear));contact=atlasClamp(m.Contact*near*(1-wear))
  runoff:=0.
  if m.Scratch!=0||m.Chip!=0||m.Runoff!=0{
   a,b:=u+.24*v,v-.24*u;if f.smooth{a,b=x+y*.37,z};band:=math.Floor(a/5);shift:=2*math.Sin(band*9.137+s);q:=a+shift+2.5
   line:=math.Abs(q-5*math.Floor(q/5)-2.5)
   scratch=m.Scratch*math.Max(0,1-line/.85)*atlasClamp((atlasNoise(b*.55,band*17,s+31)-.47)*3.2)
   edgeGate:=near;if f.edge{edgeGate=1}
   chip=m.Chip*edgeGate*atlasClamp((atlasNoise(x*1.7+y*2.1,z*1.9,s+43)-.53)*3.7)
   if f.vertical{l:=x+y*.37;runoff=m.Runoff*atlasClamp((atlasNoise(l*2.7,z*.035,s+53)-.62)*4)*atlasClamp(atlasNoise(l*.12,z*.10,s+63)*1.5)}
  }
  wear=atlasClamp(wear+(1-wear)*math.Max(scratch,chip));dirt=atlasClamp(dirt+(1-dirt)*runoff)
 }
 var col [3]byte;for i:=range col{col[i]=atlasByte(atlasMix(atlasMix(m.base[i],m.worn[i],wear),m.oxide[i],patina)*(1-.38*dirt-.19*contact)*(1+.045*(grain-.5)))}
 rough:=atlasClamp(m.Rough+.24*dirt+.17*patina-.25*wear+.12*chip-.08*scratch)
 metal:=atlasClamp(m.Metal+(1-m.Metal)*wear*m.Expose)
 strength:=m.Relief*(1+.4*dirt)+.16*chip+.10*scratch
 nx:=strength*(atlasNoise(x*5+y,z*5,s)-.5);ny:=strength*(atlasNoise(x*5+y+1,z*5+2,s)-.5);l:=math.Sqrt(nx*nx+ny*ny+1)
 normal:=[3]byte{atlasByte((nx/l*.5+.5)*255),atlasByte((ny/l*.5+.5)*255),atlasByte((1/l*.5+.5)*255)}
 return col,normal,[3]byte{255,atlasByte(rough*255),atlasByte(metal*255)},[4]byte{atlasByte(wear*255),atlasByte(dirt*255),atlasByte(patina*255),atlasByte(contact*255)}
}
func atlasRaster(m grac.Mesh,a atlasAppearance,aged bool,workers int)(int,[][]byte,error){
 if workers<1||workers>2{return 0,nil,fmt.Errorf("atlas worker limit 1–2")}
 faces,e:=atlasPlan(m,a);if e!=nil{return 0,nil,e}
 cols:=int(math.Ceil(math.Sqrt(float64(len(faces)))));side:=cols*atlasTile
 maps:=[][]byte{make([]byte,side*side*3),make([]byte,side*side*3),make([]byte,side*side*3),make([]byte,side*side*4)}
 jobs:=make(chan int);var wg sync.WaitGroup
 for w:=0;w<workers;w++{wg.Add(1);go func(){defer wg.Done();for i:=range jobs{
  f:=&faces[i];ox,oy:=i%cols*atlasTile,i/cols*atlasTile
  for py:=0;py<atlasTile;py++{fv:=atlasClamp(float64(py-atlasPad)/float64(atlasTile-2*atlasPad-1));v:=f.hi[1]-(f.hi[1]-f.lo[1])*fv
   for px:=0;px<atlasTile;px++{fu:=atlasClamp(float64(px-atlasPad)/float64(atlasTile-2*atlasPad-1));u:=f.lo[0]+(f.hi[0]-f.lo[0])*fu
    c,n,o,mask:=atlasPixel(f,u,v,aged);j:=(oy+py)*side+ox+px;copy(maps[0][j*3:j*3+3],c[:]);copy(maps[1][j*3:j*3+3],n[:]);copy(maps[2][j*3:j*3+3],o[:]);copy(maps[3][j*4:j*4+4],mask[:])
   }
  }
 }}()}
 for i:=range faces{jobs<-i};close(jobs);wg.Wait()
 return side,maps,nil
}
func atlasCLI(root string,args []string)error{
 if len(args)!=5{return fmt.Errorf("usage: gotham bake-atlas MESH APPEARANCE NEW_OUT clean|aged WORKERS")}
 if args[3]!="clean"&&args[3]!="aged"{return fmt.Errorf("invalid atlas variant")}
 workers,e:=strconv.Atoi(args[4]);if e!=nil{return e}
 raw,e:=os.ReadFile(args[0]);if e!=nil{return e};if len(raw)>32<<20{return fmt.Errorf("mesh input too large")}
 mesh,e:=grac.DecodeMesh(raw);if e!=nil{return e}
 ap,e:=os.ReadFile(args[1]);if e!=nil{return e};if len(ap)>1<<20{return fmt.Errorf("appearance input too large")}
 var a atlasAppearance;if e=json.Unmarshal(ap,&a);e!=nil{return e}
 side,maps,e:=atlasRaster(mesh,a,args[3]=="aged",workers);if e!=nil{return e}
 if e=os.Mkdir(args[2],0700);e!=nil{return e}
 for i,n:=range []string{"albedo","normal","orm","weather_masks"}{if e=os.WriteFile(filepath.Join(args[2],n+".raw"),maps[i],0600);e!=nil{return e}}
 return json.NewEncoder(os.Stdout).Encode(map[string]any{"side":side,"faces":len(mesh.Faces),"workers":workers,"scope":"candidate_pixel_kernel"})
}
