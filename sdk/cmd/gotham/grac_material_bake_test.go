package main
import("bytes";"math";"image/png";"image/color";"os";"path/filepath";"testing";"gotham/sdk/cmd/gotham/grac")
func TestNativeMaterialCache(t *testing.T){
 m:=grac.Mesh{Schema:2};m.Add("metal",[]grac.Vec{{0,0,0},{20,0,0},{20,0,30},{0,0,30}},[][]int{{0,1,2,3}})
 a:=atlasAppearance{Schema:1,Seed:127,Age:35,Materials:map[string]atlasMaterial{"metal":{Color:"#34445F",Worn:"#B5A078",Oxide:"#43716F",Rough:.48,Metal:.45,Wear:.7,Touch:.6,Dirt:.3,Patina:.5,Contact:.2,Relief:.1,Expose:.85,EdgeWidth:1,Scratch:.5,Chip:.4,Runoff:.3}}}
 cache:=t.TempDir();key:=nativeSHA([]byte("test"))
 x,r,status,e:=nativeCached(cache,key,"aged",m,a,1);if e!=nil||status!="BUILT"{t.Fatal(status,e)}
 y,r2,status,e:=nativeCached(cache,key,"aged",m,a,2);if e!=nil||status!="HIT"||r.PreparedSHA!=r2.PreparedSHA{t.Fatal(status,e)}
 for n,b:=range x{if !bytes.Equal(b,y[n]){t.Fatal("cache byte drift",n)}}
 _,raw,e:=atlasRaster(m,a,true,2);if e!=nil{t.Fatal(e)}
 im,e:=png.Decode(bytes.NewReader(x["weather_masks.png"]));if e!=nil{t.Fatal(e)}
 // NRGBA preserves all four independently meaningful channels, including
 // nonzero RGB under zero alpha. Read straight color, not premultiplied RGBA.
 for j:=0;j<48;j++{for i:=0;i<48;i++{p:=color.NRGBAModel.Convert(im.At(i,j)).(color.NRGBA);off:=(j*48+i)*4;if !bytes.Equal([]byte{p.R,p.G,p.B,p.A},raw[3][off:off+4]){t.Fatal("mask decode mismatch")}}}
 if e=os.WriteFile(filepath.Join(cache,key,"albedo.png"),[]byte("bad"),0600);e!=nil{t.Fatal(e)}
 if _,_,_,e=nativeCached(cache,key,"aged",m,a,1);e==nil{t.Fatal("corrupt cache not rejected")}
}

// Synthetic rotational fixture: round lighting is an offline vertex-normal
// contract, independent of any city, asset family or real-world content.
func TestNativeRoundSurfaceNormals(t *testing.T){
 m:=grac.Mesh{Schema:2};if e:=authorLathe(&m,10,8,10,100,10,24);e!=nil{t.Fatal(e)}
 mat:=atlasMaterial{Color:"#34445F",Worn:"#B5A078",Oxide:"#43716F",Rough:.5,EdgeWidth:1}
 for i:=range m.Faces{m.Faces[i].Slot="metal_smooth"}
 a:=atlasAppearance{Schema:1,Seed:17,Age:35,Materials:map[string]atlasMaterial{"metal_smooth":mat,"metal":mat}}
 faces,e:=atlasPlan(m,a);if e!=nil{t.Fatal(e)};ns:=nativeSmoothNormals(m,faces)
 seen:=0
 for i,f:=range m.Faces{for _,j:=range f.Indices{n,ok:=ns[[2]int{i,j}];if math.Abs(faces[i].n[2])>.999999{if ok{t.Fatal("cap must stay hard")};continue};if !ok{t.Fatal("missing round normal")};if math.Abs(faces[i].n[2])<1e-8{p:=m.Vertices[j];radius:=math.Hypot(p[0],p[1]);if math.Hypot(n[0]-p[0]/radius,n[1]-p[1]/radius)>1e-6||math.Abs(n[2])>1e-8{t.Fatal("nonradial normal",n,p)};seen++}}}
 if seen==0{t.Fatal("empty fixture")}
 for i:=range m.Faces{m.Faces[i].Slot="metal"};faces,e=atlasPlan(m,a);if e!=nil{t.Fatal(e)};if len(nativeSmoothNormals(m,faces))!=0{t.Fatal("unmarked hard surfaces changed")}
}
