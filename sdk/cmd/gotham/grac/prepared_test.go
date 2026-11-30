package grac

import("bytes";"context";"encoding/json";"os";"path/filepath";"testing";"gotham/sdk/worlddefinition")

func TestPreparedComposition(t *testing.T){
 m:=preparedFixture()
 raw,e:=json.Marshal(m);if e!=nil{t.Fatal(e)}
 dir:=t.TempDir();dir,e=filepath.EvalSymlinks(dir);if e!=nil{t.Fatal(e)}
 h:=digest(raw);if e=os.WriteFile(filepath.Join(dir,h+".json"),raw,0600);e!=nil{t.Fatal(e)}
 c:=PreparedCompiler{InputDir:dir}
 leaf:=Recipe{Schema:2,Compiler:"prepared/"+h,Output:"prepared"}
 data,e:=c.Compile(context.Background(),leaf,nil);if e!=nil||!bytes.Equal(data,raw){t.Fatal(e)}
 k,e:=RecipeKey(leaf);if e!=nil{t.Fatal(e)}
 art:=Artifact{Record:Record{Key:k,Output:"prepared",Digest:h},Data:data}
 edge:=Edge{Role:"window",Key:k,Transform:worlddefinition.Transform{TranslationCM:[3]float64{200,0,0},QuarterTurns:1},Repeat:&worlddefinition.Repeat{Count:2,StepCM:[3]float64{0,300,0}}}
 assembly:=Recipe{Schema:2,Compiler:"prepared-assembly/v1",Output:"prepared",Edges:[]Edge{edge}}
 out,e:=c.Compile(context.Background(),assembly,[]Artifact{art});if e!=nil{t.Fatal(e)}
 got,e:=decodePrepared(out);if e!=nil{t.Fatal(e)}
 if len(got.Surfaces)!=2||got.Surfaces[0].Vertices[1].PositionCM!=(Vec{200,100,0})||got.Surfaces[1].Vertices[1].PositionCM!=(Vec{200,400,0})||got.Surfaces[1].Vertices[1].UV!=m.Surfaces[0].Vertices[1].UV{t.Fatal("placement or UV mismatch")}
 a,e:=PreparedGLB(out);if e!=nil{t.Fatal(e)};b,e:=PreparedGLB(out);if e!=nil||!bytes.Equal(a,b){t.Fatal("non-deterministic export")}
 edge.Slots=map[string]string{"stone":"unknown"};assembly.Edges[0]=edge
 if _,e=c.Compile(context.Background(),assembly,[]Artifact{art});e==nil{t.Fatal("missing slot accepted")}
 if e=os.Remove(filepath.Join(dir,h+".json"));e!=nil{t.Fatal(e)}
 if _,e=c.Compile(context.Background(),leaf,nil);e==nil{t.Fatal("missing resource accepted")}
}
