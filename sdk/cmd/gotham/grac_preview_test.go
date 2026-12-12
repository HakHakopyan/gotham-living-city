package main
import("bytes";"image/png";"testing";"gotham/sdk/cmd/gotham/grac")
func TestGRACPreviewOcclusionAndRepeat(t *testing.T){
 m:=grac.Mesh{Schema:2}
 m.Add("warm_windows",[]grac.Vec{{-50,-10,-50},{50,-10,-50},{50,-10,50},{-50,-10,50}},[][]int{{0,1,2,3}})
 m.Add("cool_windows",[]grac.Vec{{-50,10,-50},{50,10,-50},{50,10,50},{-50,10,50}},[][]int{{0,1,2,3}})
 a,e:=pvRender(m,previewViews[0],false);if e!=nil{t.Fatal(e)}
 c:=a.RGBAAt(previewSize/2,previewSize/2);if c.R<=c.B{t.Fatal("rear face incorrectly visible",c)}
 b,e:=pvRender(m,previewViews[0],false);if e!=nil{t.Fatal(e)}
 var x,y bytes.Buffer;if png.Encode(&x,a)!=nil||png.Encode(&y,b)!=nil||!bytes.Equal(x.Bytes(),y.Bytes()){t.Fatal("nondeterministic preview")}
 rear,e:=pvRender(m,previewViews[2],false);if e!=nil{t.Fatal(e)};c=rear.RGBAAt(previewSize/2,previewSize/2);if c.B<=c.R{t.Fatal("wrong rear projection",c)}
 clay,e:=pvRender(m,previewViews[0],true);if e!=nil{t.Fatal(e)};if bytes.Equal(clay.Pix,a.Pix){t.Fatal("clay mode not distinct")}
}
func TestGRACPreviewRejectsInvalidMesh(t *testing.T){if _,e:=pvRender(grac.Mesh{},previewViews[0],false);e==nil{t.Fatal("invalid mesh accepted")}}
