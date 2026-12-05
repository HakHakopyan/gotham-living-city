package main
import("testing";"gotham/sdk/cmd/gotham/grac")
func TestSlotsPrepared(t *testing.T){
 m:=grac.Mesh{Schema:2}
 m.Add("wall",[]grac.Vec{{0,0,0},{100,0,0},{100,0,100},{0,0,100}},[][]int{{0,1,2,3}})
 p,e:=slotsPrepared(m,map[string]slotStyle{"wall":{Color:"#AA8866",Roughness:.8}})
 if e!=nil{t.Fatal(e)}
 if len(p.Surfaces)!=1||len(p.Surfaces[0].Indices)!=6||p.Surfaces[0].Vertices[1].PositionCM!=m.Vertices[1]{t.Fatal("geometry changed")}
 if _,e=grac.ExportCompiledGLB(p);e!=nil{t.Fatal(e)}
 if _,e=slotsPrepared(m,map[string]slotStyle{});e==nil{t.Fatal("missing slot accepted")}
}
