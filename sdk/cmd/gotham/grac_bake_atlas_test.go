package main
import("bytes";"testing";"gotham/sdk/cmd/gotham/grac")
func TestAtlasKernelDeterministic(t *testing.T){
 m:=grac.Mesh{Schema:2};m.Add("metal",[]grac.Vec{{0,0,0},{20,0,0},{20,0,30},{0,0,30}},[][]int{{0,1,2,3}})
 a:=atlasAppearance{Schema:1,Seed:127,Age:35,Materials:map[string]atlasMaterial{"metal":{Color:"#34445F",Worn:"#B5A078",Oxide:"#43716F",Rough:.48,Metal:.45,Wear:.7,Touch:.6,Dirt:.3,Patina:.5,Contact:.2,Relief:.1,Expose:.85,EdgeWidth:1,Scratch:.5,Chip:.4,Runoff:.3}}}
 side,x,e:=atlasRaster(m,a,true,1);if e!=nil||side!=48{t.Fatal(side,e)}
 _,y,e:=atlasRaster(m,a,true,2);if e!=nil{t.Fatal(e)}
 for i:=range x{if !bytes.Equal(x[i],y[i]){t.Fatal("worker output differs",i)}}
 _,clean,e:=atlasRaster(m,a,false,1);if e!=nil{t.Fatal(e)}
 if bytes.Equal(x[0],clean[0])||!bytes.Equal(clean[3],make([]byte,len(clean[3]))){t.Fatal("clean/aged mismatch")}
 if _,_,e=atlasRaster(m,a,true,3);e==nil{t.Fatal("worker budget ignored")}
}
