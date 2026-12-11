package main

// Asset Authoring v2: additive recipes over the existing GRAC mesh contract.
// Legacy compiler identities and production artifacts are untouched.
import (
 "context"
 "encoding/json"
 "fmt"
 "math"
 "os"
 "path/filepath"
 "runtime"
 "time"

 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

type authorCompiler struct{}

func authorDims(r grac.Recipe,names ...string)([]float64,error){
 if len(r.Parameters)!=len(names){return nil,fmt.Errorf("unexpected author parameters")}
 v:=make([]float64,len(names))
 for i,n:=range names{x,ok:=r.Parameters[n];if !ok||math.IsNaN(x)||math.IsInf(x,0)||x<=0||x>100000{return nil,fmt.Errorf("invalid %s",n)};v[i]=x}
 return v,nil
}
func authorFace(m *grac.Mesh,slot string,vs []grac.Vec,normal grac.Vec){
 n:=pvCross(pvSub(vs[1],vs[0]),pvSub(vs[2],vs[0]))
 if pvDot(n,normal)<0{for i,j:=0,len(vs)-1;i<j;i,j=i+1,j-1{vs[i],vs[j]=vs[j],vs[i]}}
 ids:=make([]int,len(vs));for i:=range ids{ids[i]=i}
 m.Add(slot,vs,[][]int{ids})
}
func authorBevel(m *grac.Mesh,w,d,h,b float64)error{
 half:=grac.Vec{w/2,d/2,h/2}
 if b>=math.Min(half[0],math.Min(half[1],half[2])){return fmt.Errorf("bevel consumes box")}
 point:=func(sign grac.Vec,axis int)grac.Vec{p:=grac.Vec{};for i:=0;i<3;i++{p[i]=sign[i]*(half[i]-b);if i==axis{p[i]=sign[i]*half[i]}};return p}
 for a:=0;a<3;a++{u,v:=(a+1)%3,(a+2)%3;for _,s:=range []float64{-1,1}{vs:=[]grac.Vec{};for _,pair:=range [][2]float64{{-1,-1},{1,-1},{1,1},{-1,1}}{q:=grac.Vec{};q[a]=s;q[u]=pair[0];q[v]=pair[1];vs=append(vs,point(q,a))};n:=grac.Vec{};n[a]=s;authorFace(m,"surface",vs,n)}}
 for a:=0;a<3;a++{for baxis:=a+1;baxis<3;baxis++{c:=3-a-baxis;for _,sa:=range []float64{-1,1}{for _,sb:=range []float64{-1,1}{q:=grac.Vec{};q[a]=sa;q[baxis]=sb;q[c]=-1;p0,p1:=point(q,a),point(q,baxis);q[c]=1;p2,p3:=point(q,baxis),point(q,a);n:=grac.Vec{};n[a]=sa;n[baxis]=sb;authorFace(m,"edge",[]grac.Vec{p0,p1,p2,p3},n)}}}}
 for _,x:=range []float64{-1,1}{for _,y:=range []float64{-1,1}{for _,z:=range []float64{-1,1}{q:=grac.Vec{x,y,z};authorFace(m,"edge",[]grac.Vec{point(q,0),point(q,1),point(q,2)},q)}}}
 return nil
}
func authorProfile(m *grac.Mesh,w,d,h,lip float64)error{
 if lip>=math.Min(d,h)/2{return fmt.Errorf("profile lip exceeds cross section")}
 // Six-vertex convex cornice profile, extruded along X.
 yz:=[][2]float64{{-d/2,-h/2+lip},{-d/2+lip,-h/2},{d/2,-h/2},{d/2,h/2},{-d/2+lip,h/2},{-d/2,h/2-lip}}
 for _,s:=range []float64{-1,1}{vs:=[]grac.Vec{};for _,p:=range yz{vs=append(vs,grac.Vec{s*w/2,p[0],p[1]})};authorFace(m,"surface",vs,grac.Vec{s,0,0})}
 for i,p:=range yz{q:=yz[(i+1)%len(yz)];n:=grac.Vec{0,q[1]-p[1],p[0]-q[0]};slot:="surface";if i==0||i==4{slot="edge"};authorFace(m,slot,[]grac.Vec{{-w/2,p[0],p[1]},{w/2,p[0],p[1]},{w/2,q[0],q[1]},{-w/2,q[0],q[1]}},n)}
 return nil
}
func authorLathe(m *grac.Mesh,base,shaft,top,h,foot,seg float64)error{
 n:=int(seg);if float64(n)!=seg||n<8||n>64||foot*2>=h||shaft>base||shaft>top{return fmt.Errorf("invalid lathe profile")}
 radii:=[]float64{base,base,shaft,shaft,top,top};zs:=[]float64{-h/2,-h/2+foot*.6,-h/2+foot,h/2-foot,h/2-foot*.6,h/2}
 ring:=func(i,j int)grac.Vec{a:=2*math.Pi*float64(j%n)/float64(n);return grac.Vec{radii[i]*math.Cos(a),radii[i]*math.Sin(a),zs[i]}}
 for i:=0;i<len(zs)-1;i++{for j:=0;j<n;j++{a:=2*math.Pi*(float64(j)+.5)/float64(n);authorFace(m,"surface",[]grac.Vec{ring(i,j),ring(i,j+1),ring(i+1,j+1),ring(i+1,j)},grac.Vec{math.Cos(a),math.Sin(a),0})}}
 for _,i:=range []int{0,len(zs)-1}{vs:=[]grac.Vec{};for j:=0;j<n;j++{vs=append(vs,ring(i,j))};s:=-1.0;if i>0{s=1};authorFace(m,"surface",vs,grac.Vec{0,0,s})}
 return nil
}
// Elliptical or opt-in rounded-rectangular sections along a principal axis.
// This is a general reusable geometry recipe, not a city-specific generator.
func authorLoft(m *grac.Mesh,r grac.Recipe)error{
    axis,segments,stations:=int(r.Parameters["axis"]),int(r.Parameters["segments"]),int(r.Parameters["stations"])
    if axis<0||axis>2||float64(axis)!=r.Parameters["axis"]||segments<8||segments>32||float64(segments)!=r.Parameters["segments"]||stations<2||stations>12||float64(stations)!=r.Parameters["stations"]{return fmt.Errorf("invalid loft parameters")}
    power,hasPower:=r.Parameters["section_power"]
    count:=3+4*stations
    if hasPower{count++;if power<2||power>4||math.IsNaN(power)||math.IsInf(power,0){return fmt.Errorf("invalid loft section power")}}else{power=2}
    if len(r.Parameters)!=count{return fmt.Errorf("unexpected loft parameters")}
    section:=func(x float64)float64{if power==2{return x};if math.Abs(x)<1e-12{return 0};return math.Copysign(math.Pow(math.Abs(x),2/power),x)}
    u,v:=(axis+1)%3,(axis+2)%3
    rings:=make([][]grac.Vec,stations);centers:=make([]grac.Vec,stations)
    for i:=0;i<stations;i++{
        key:=fmt.Sprintf("station_%d_",i);a,ok:=r.Parameters[key+"at_cm"];ru,oku:=r.Parameters[key+"radius_u_cm"];rv,okv:=r.Parameters[key+"radius_v_cm"];off,oko:=r.Parameters[key+"offset_v_cm"]
        if !ok||!oku||!okv||!oko||ru<=0||rv<=0||math.Abs(a)>1e5||math.Abs(off)>1e5||ru>1e5||rv>1e5||(i>0&&a<=centers[i-1][axis]){return fmt.Errorf("invalid loft station")}
        var c grac.Vec;c[axis]=a;c[v]=off;centers[i]=c
        for j:=0;j<segments;j++{t:=2*math.Pi*float64(j)/float64(segments);p:=c;p[u]+=ru*section(math.Cos(t));p[v]+=rv*section(math.Sin(t));rings[i]=append(rings[i],p)}
    }
    for i:=0;i<stations-1;i++{for j:=0;j<segments;j++{k:=(j+1)%segments;t:=2*math.Pi*(float64(j)+.5)/float64(segments);var n grac.Vec;n[u]=math.Cos(t);n[v]=math.Sin(t);a,b,c,d:=rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j];authorFace(m,"surface",[]grac.Vec{a,b,c},n);authorFace(m,"surface",[]grac.Vec{a,c,d},n)}}
    for _,i:=range []int{0,stations-1}{var n grac.Vec;n[axis]=-1;if i>0{n[axis]=1};authorFace(m,"cap",rings[i],n)}
    return nil
}
func(authorCompiler)Compile(ctx context.Context,r grac.Recipe,deps []grac.Artifact)([]byte,error){
 if err:=ctx.Err();err!=nil{return nil,err}
 if r.Output!="mesh"||len(deps)!=0||len(r.Edges)!=0{return nil,fmt.Errorf("invalid author primitive")}
 m:=grac.Mesh{Schema:2};var err error
 switch r.Compiler{
 case "bevel-box/v1":v,e:=authorDims(r,"width_cm","depth_cm","height_cm","bevel_cm");if e!=nil{return nil,e};err=authorBevel(&m,v[0],v[1],v[2],v[3])
 case "cornice-profile/v1":v,e:=authorDims(r,"width_cm","depth_cm","height_cm","lip_cm");if e!=nil{return nil,e};err=authorProfile(&m,v[0],v[1],v[2],v[3])
 case "loft-profile/v1":err=authorLoft(&m,r)
 case "lathe/v1":v,e:=authorDims(r,"base_radius_cm","shaft_radius_cm","top_radius_cm","height_cm","foot_cm","segments");if e!=nil{return nil,e};err=authorLathe(&m,v[0],v[1],v[2],v[3],v[4],v[5])
 default:return nil,fmt.Errorf("unknown author compiler")
 }
 if err!=nil{return nil,err};return m.Encode()
}
func authorPlan(root,catalog string)(grac.Plan,error){
 p,e:=inside(root,catalog);if e!=nil{return grac.Plan{},e};raw,e:=os.ReadFile(p);if e!=nil{return grac.Plan{},e}
 c,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return grac.Plan{},e};g,e:=worlddefinition.ResolveAssets(c);if e!=nil{return grac.Plan{},e}
 files:=map[string]string{};for _,p:=range []string{"sdk/cmd/gotham/grac/mesh.go","sdk/cmd/gotham/grac/graph.go","sdk/worlddefinition/assets.go"}{f,e:=inside(root,p);if e!=nil{return grac.Plan{},e};h,e:=digest(f);if e!=nil{return grac.Plan{},e};files[p]=h}
 ids:=map[string]string{};for _,n:=range []string{"box/v1","taper/v1","lancet/v1","assembly/v1"}{h,e:=worlddefinition.HashCanonical(struct{Compiler,Go,OS,Arch string;Files map[string]string}{n,runtime.Version(),runtime.GOOS,runtime.GOARCH,files});if e!=nil{return grac.Plan{},e};ids[n]=h}
 for _,p:=range []string{"sdk/cmd/gotham/grac_author.go","sdk/cmd/gotham/grac_preview.go"}{f,e:=inside(root,p);if e!=nil{return grac.Plan{},e};h,e:=digest(f);if e!=nil{return grac.Plan{},e};files[p]=h}
 for _,n:=range []string{"bevel-box/v1","cornice-profile/v1","lathe/v1","loft-profile/v1"}{h,e:=worlddefinition.HashCanonical(struct{Compiler,Go,OS,Arch string;Files map[string]string}{n,runtime.Version(),runtime.GOOS,runtime.GOARCH,files});if e!=nil{return grac.Plan{},e};ids[n]=h}
 return grac.MakePlan(g,ids)
}
func authorCompilers()map[string]grac.Compiler{c:=gracCompilers();for _,n:=range []string{"bevel-box/v1","cornice-profile/v1","lathe/v1","loft-profile/v1"}{c[n]=authorCompiler{}};return c}
func authorCLI(root string,args []string)error{
 if len(args)!=4{return fmt.Errorf("usage: gotham author CATALOG CAS NEW_OUTPUT_DIR ASSET_REF")}
 started:=time.Now();p,e:=authorPlan(root,args[0]);if e!=nil{return e}
 k,ok:=p.Refs[worlddefinition.AssetRef(args[3])];if !ok{return fmt.Errorf("unknown author asset ref")}
 store,e:=grac.OpenCAS(args[1]);if e!=nil{return e};comp:=authorCompilers()
 b:=grac.NewBuilder(p,store,comp,4);a,e:=b.Resolve(context.Background(),k);if e!=nil{return e};m,e:=grac.DecodeMesh(a.Data);if e!=nil{return e}
 if len(m.Faces)>previewMaxFaces{return fmt.Errorf("authoring face budget")}
 out,e:=filepath.Abs(args[2]);if e!=nil{return e};if e=os.Mkdir(out,0700);e!=nil{return e}
 if e=os.WriteFile(filepath.Join(out,"mesh.json"),a.Data,0600);e!=nil{return e}
 if _,e=pvSheet(m,out,false);e!=nil{return e};if _,e=pvSheet(m,out,true);e!=nil{return e}
 lo,hi:=pvBounds(m);receipt:=map[string]any{"schema":1,"scope":"authoring_v2","asset_ref":args[3],"recipe_key":k,"mesh_sha256":a.Record.Digest,"faces":len(m.Faces),"vertices":len(m.Vertices),"size_m":inspectSize(lo,hi),"stats":b.Stats(),"elapsed_ms":time.Since(started).Milliseconds()}
 raw,e:=json.MarshalIndent(receipt,"","  ");if e!=nil{return e};if e=os.WriteFile(filepath.Join(out,"author.json"),append(raw,'\n'),0600);e!=nil{return e}
 return json.NewEncoder(os.Stdout).Encode(receipt)
}
