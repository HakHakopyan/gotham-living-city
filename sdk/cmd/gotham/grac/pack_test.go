package grac
import("context";"testing";"path/filepath";"os")
func TestPackRoundtripPartial(t *testing.T){
 p:=graphFixture(t);s,e:=OpenCAS(t.TempDir());if e!=nil{t.Fatal(e)};b:=NewBuilder(p,s,map[string]Compiler{"fake":fakeCompiler{}},2)
 for _,k:=range p.Roots{if _,e=b.Resolve(context.Background(),k);e!=nil{t.Fatal(e)}}
 dir:=filepath.Join(t.TempDir(),"pack");producer:=Provenance{Repository:"fixture"}
 if e=ExportPack(s,p.Roots,dir,producer);e!=nil{t.Fatal(e)}
 dst,e:=OpenCAS(t.TempDir());if e!=nil{t.Fatal(e)}
 trust:=func(x Provenance)error{if x!=producer{t.Fatal("producer mismatch")};return nil}
 n,e:=ImportPack(dst,p,dir,trust);if e!=nil||n!=3{t.Fatal(n,e)}
 warm:=NewBuilder(p,dst,nil,1);if _,e=warm.Resolve(context.Background(),p.Roots[0]);e!=nil{t.Fatal(e)}
 delete(p.Nodes,p.Roots[1]);dst,e=OpenCAS(t.TempDir());if e!=nil{t.Fatal(e)};if n,e=ImportPack(dst,p,dir,trust);e!=nil||n!=2{t.Fatal(n,e)}
 if e=os.WriteFile(filepath.Join(dir,"objects.zip"),[]byte("bad"),0600);e!=nil{t.Fatal(e)};if _,e=ImportPack(dst,p,dir,trust);e==nil{t.Fatal("bad zip accepted")}
}
