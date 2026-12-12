package grac
import("bytes";"encoding/binary";"encoding/json";"testing")
func preparedFixture()CompiledMesh{return CompiledMesh{Schema:1,Units:"cm",Materials:map[string]PBRMaterial{"stone":{BaseColor:[4]float64{1,1,1,1},Roughness:1}},Surfaces:[]Surface{{Name:"wall",Material:"stone",Vertices:[]SurfaceVertex{{PositionCM:Vec{0,0,0},Normal:Vec{0,0,1}},{PositionCM:Vec{100,0,0},Normal:Vec{0,0,1},UV:[2]float64{1,0}},{PositionCM:Vec{0,100,0},Normal:Vec{0,0,1},UV:[2]float64{0,1}}},Indices:[]uint32{0,1,2}}}}}
func TestCompiledGLB(t *testing.T){m:=preparedFixture();a,e:=ExportCompiledGLB(m);if e!=nil{t.Fatal(e)};b,e:=ExportCompiledGLB(m);if e!=nil||!bytes.Equal(a,b){t.Fatal("unstable GLB")};if string(a[:4])!="glTF"||binary.LittleEndian.Uint32(a[8:12])!=uint32(len(a)){t.Fatal("header")};n:=binary.LittleEndian.Uint32(a[12:16]);var d struct{Accessors []struct{Min,Max []float64}};if e=json.Unmarshal(a[20:20+n],&d);e!=nil{t.Fatal(e)};found:=false;for _,v:=range d.Accessors{if len(v.Max)==3&&v.Max[0]==1&&v.Min[2]==-1{found=true}};if !found{t.Fatal("coordinate conversion")};m.Surfaces[0].Indices[1]=0;if _,e=ExportCompiledGLB(m);e==nil{t.Fatal("invalid index accepted")}}
func TestCompiledMissingMaterial(t *testing.T){m:=preparedFixture();delete(m.Materials,"stone");if _,e:=ExportCompiledGLB(m);e==nil{t.Fatal("missing material accepted")}}

// Legacy v1 JSON and GLB must stay byte-identical with omitted new fields.
func TestCompiledLegacyBytes(t *testing.T){
 m:=preparedFixture();j,e:=json.Marshal(m);if e!=nil{t.Fatal(e)};b,e:=ExportCompiledGLB(m);if e!=nil{t.Fatal(e)}
 if digest(j)!="d07e29c83753799e927fd21a74aa37cefee758b77f803c2322e9c2233bbd939e"||digest(b)!="997a02808e82236502d0531bd843531671f1c7747f2fc2c78e7486f3ee4220ac"{t.Fatal("legacy fixture bytes changed")}
 viaPrepared,e:=PreparedGLB(j);if e!=nil||!bytes.Equal(b,viaPrepared){t.Fatal("legacy prepared export changed",e)}
}
func TestCompiledAuthoredSidednessAndUVAbsence(t *testing.T){
 m:=legacyPrepared(preparedFixture());m.Schema=2;v:=m.Materials["stone"];v.DoubleSided=true;m.Materials["stone"]=v
 m.Surfaces[0].UVAbsent=true;for i:=range m.Surfaces[0].Vertices{m.Surfaces[0].Vertices[i].UV=[2]float64{}}
 m.Schema=1;raw,e:=json.Marshal(m);if e!=nil{t.Fatal(e)};if _,e=decodePrepared(raw);e==nil{t.Fatal("v1 accepted v2 metadata")};m.Schema=2;raw,e=json.Marshal(m);if e!=nil{t.Fatal(e)};m,e=decodePrepared(raw);if e!=nil{t.Fatal(e)}
 if !m.Materials["stone"].DoubleSided||!m.Surfaces[0].UVAbsent{t.Fatal("authored metadata lost")}
 b,e:=exportPreparedGLB(m);if e!=nil{t.Fatal(e)};n:=binary.LittleEndian.Uint32(b[12:16]);var d struct{Materials []struct{DoubleSided bool};Meshes []struct{Primitives []struct{Attributes map[string]int}};Images []any;Accessors []any}
 if e=json.Unmarshal(b[20:20+n],&d);e!=nil{t.Fatal(e)}
 attrs:=d.Meshes[0].Primitives[0].Attributes
 if !d.Materials[0].DoubleSided||len(attrs)!=2||len(d.Images)!=0||len(d.Accessors)!=3{t.Fatal("authored material or attribute inventory differs")}
 if _,ok:=attrs["TEXCOORD_0"];ok{t.Fatal("fabricated UV channel")}
 m.Surfaces[0].Vertices[1].UV=[2]float64{1,0};if e=m.validate();e==nil{t.Fatal("contradictory UV data accepted")};m.Surfaces[0].Vertices[1].UV=[2]float64{}
 m.Textures=map[string]Texture{"map":{MIME:"image/png",Data:[]byte{137,80,78,71,13,10,26,10}}}
 for _,kind:=range []string{"base","normal","orm"}{
  x:=v;switch kind{case "base":x.BaseTexture="map";case "normal":x.NormalTexture="map";case "orm":x.MetallicRoughnessTexture="map"};m.Materials["stone"]=x
  if e=m.validate();e==nil{t.Fatal("texture without UV accepted",kind)}
 }
}
