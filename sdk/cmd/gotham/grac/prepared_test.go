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

func TestPreparedAuthoredMetadataComposition(t *testing.T){
 m:=legacyPrepared(preparedFixture());m.Schema=2;s:=&m.Surfaces[0];s.UVAbsent=true;for i:=range s.Vertices{s.Vertices[i].UV=[2]float64{}}
 mat:=m.Materials["stone"];mat.DoubleSided=true;m.Materials["stone"]=mat
 raw,e:=json.Marshal(m);if e!=nil{t.Fatal(e)};h:=digest(raw);k:=Key(h)
 c:=PreparedCompiler{};art:=Artifact{Record:Record{Key:k,Output:"prepared",Digest:h},Data:raw}
 r:=Recipe{Schema:2,Compiler:"prepared-assembly/v1",Output:"prepared",Edges:[]Edge{{Role:"part",Key:k,Repeat:&worlddefinition.Repeat{Count:2}}}}
 out,e:=c.Compile(context.Background(),r,[]Artifact{art});if e!=nil{t.Fatal(e)}
 got,e:=decodePrepared(out);if e!=nil{t.Fatal(e)};if got.Schema!=2||len(got.Surfaces)!=2||!got.Materials["stone"].DoubleSided||!got.Surfaces[0].UVAbsent||!got.Surfaces[1].UVAbsent{t.Fatal("authored metadata lost in assembly")}
 old:=preparedFixture();old.Surfaces[0].Name="other";old.Materials["stone"]=PBRMaterial{BaseColor:[4]float64{1,1,1,1},Roughness:1};old.Surfaces[0].Material="other";old.Materials["other"]=old.Materials["stone"];delete(old.Materials,"stone")
 oldRaw,e:=json.Marshal(old);if e!=nil{t.Fatal(e)};oldHash:=digest(oldRaw);oldKey:=Key(oldHash);oldArt:=Artifact{Record:Record{Key:oldKey,Output:"prepared",Digest:oldHash},Data:oldRaw};mixed:=r;mixed.Edges=append(append([]Edge(nil),r.Edges...),Edge{Role:"legacy",Key:oldKey});mixedRaw,e:=c.Compile(context.Background(),mixed,[]Artifact{art,oldArt});if e!=nil{t.Fatal(e)};mixedMesh,e:=decodePrepared(mixedRaw);if e!=nil||mixedMesh.Schema!=2||len(mixedMesh.Surfaces)!=3||mixedMesh.Surfaces[2].UVAbsent||!mixedMesh.Surfaces[0].UVAbsent{t.Fatal("mixed schema assembly mismatch",e)}
 m.Textures=map[string]Texture{"map":{MIME:"image/png",Data:[]byte{137,80,78,71,13,10,26,10}}};mat.BaseTexture="map";m.Materials["textured"]=mat
 raw,e=json.Marshal(m);if e!=nil{t.Fatal(e)};h=digest(raw);k=Key(h);art=Artifact{Record:Record{Key:k,Output:"prepared",Digest:h},Data:raw};r.Edges[0].Key=k;r.Edges[0].Slots=map[string]string{"stone":"textured"}
 if _,e=c.Compile(context.Background(),r,[]Artifact{art});e==nil{t.Fatal("UV-less surface accepted textured replacement")}
}
