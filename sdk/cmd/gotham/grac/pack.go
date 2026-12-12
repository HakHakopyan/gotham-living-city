package grac
import(
 "archive/zip"
 "bytes"
 "encoding/json"
 "fmt"
 "io"
 "os"
 "path/filepath"
 "sort"
)
const MaxPackBytes=512<<20
type Provenance struct {
 Repository string `json:"repository"`
 Ref string `json:"ref"`
 Checkout string `json:"checkout"`
 Run string `json:"run"`
 Attempt string `json:"attempt"`
}
type Pack struct{
 Schema int `json:"schema"`
 Producer Provenance `json:"producer"`
 Roots []Key `json:"roots"`
 Records []Record `json:"records"`
}
func recordOK(r Record)bool{
 if r.Schema!=1||!valid(r.Key)||r.Output==""||!hexKey.MatchString(r.Digest)||r.Size<1||r.Size>MaxPayload{return false}
 for _,d:=range r.Dependencies{if !valid(d.Key)||!hexKey.MatchString(d.Digest){return false}};return true
}
func packIndex(p Pack)(map[Key]Record,error){
 if p.Schema!=1||len(p.Roots)==0||len(p.Records)==0||len(p.Records)>100000{return nil,fmt.Errorf("invalid pack")}
 index:=map[Key]Record{};sizes:=map[string]int{};total:=int64(0)
 for _,r:=range p.Records{if !recordOK(r)||index[r.Key].Key!=""{return nil,fmt.Errorf("invalid/duplicate pack record")};index[r.Key]=r
  if old,ok:=sizes[r.Digest];ok{if old!=r.Size{return nil,fmt.Errorf("inconsistent digest size")}}else{sizes[r.Digest]=r.Size;total+=int64(r.Size);if total>MaxPackBytes{return nil,fmt.Errorf("pack too large")}}
 }
 state:=map[Key]uint8{}
 var visit func(Key,int)error
 visit=func(k Key,depth int)error{
  if depth>256||state[k]==1{return fmt.Errorf("cyclic/deep pack")};if state[k]==2{return nil};r,ok:=index[k];if !ok{return fmt.Errorf("missing pack dependency")};state[k]=1
  for _,d:=range r.Dependencies{child,ok:=index[d.Key];if !ok||child.Digest!=d.Digest{return fmt.Errorf("wrong dependency digest")};if e:=visit(d.Key,depth+1);e!=nil{return e}}
  state[k]=2;return nil
 }
 for _,k:=range p.Roots{if e:=visit(k,0);e!=nil{return nil,e}}
 if len(state)!=len(index){return nil,fmt.Errorf("unreachable pack record")}
 return index,nil
}
func ExportPack(s Store,roots []Key,dst string,producer Provenance)error{
 p:=Pack{Schema:1,Producer:producer,Roots:roots};seen:=map[Key]bool{}
 var visit func(Key,int)error
 visit=func(k Key,depth int)error{if depth>256{return fmt.Errorf("pack depth")};if seen[k]{return nil};seen[k]=true;r,e:=s.Lookup(k);if e!=nil{return e};for _,d:=range r.Dependencies{if e=visit(d.Key,depth+1);e!=nil{return e}};p.Records=append(p.Records,r);return nil}
 for _,k:=range roots{if e:=visit(k,0);e!=nil{return e}}
 sort.Slice(p.Records,func(i,j int)bool{return p.Records[i].Key<p.Records[j].Key})
 if _,e:=packIndex(p);e!=nil{return e}
 if e:=os.Mkdir(dst,0700);e!=nil{return e};ok:=false;defer func(){if !ok{os.RemoveAll(dst)}}()
 f,e:=os.OpenFile(filepath.Join(dst,"objects.zip"),os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e};z:=zip.NewWriter(f);written:=map[string]bool{}
 for _,r:=range p.Records{if written[r.Digest]{continue};data,e:=s.Load(r);if e!=nil{f.Close();return e};w,e:=z.Create(r.Digest);if e!=nil{f.Close();return e};if _,e=w.Write(data);e!=nil{f.Close();return e};written[r.Digest]=true}
 if e=z.Close();e!=nil{f.Close();return e};if e=f.Close();e!=nil{return e}
 b,e:=json.Marshal(p);if e!=nil{return e};if e=os.WriteFile(filepath.Join(dst,"manifest.json"),b,0600);e!=nil{return e};ok=true;return nil
}
// Verify every byte and closure before committing compatible members. A pack
// may contain older roots; only matching current recipes are imported.
func ImportPack(s Store,plan Plan,src string,trust func(Provenance)error)(int,error){
 ds,e:=os.ReadDir(src);if e!=nil{return 0,e};if len(ds)!=2{return 0,fmt.Errorf("unexpected pack inventory")}
 for _,d:=range ds{if d.Name()!="manifest.json"&&d.Name()!="objects.zip"||!d.Type().IsRegular(){return 0,fmt.Errorf("invalid pack file")}}
 b,e:=readRegular(filepath.Join(src,"manifest.json"),32<<20);if e!=nil{return 0,e};var p Pack
 dec:=json.NewDecoder(bytes.NewReader(b));dec.DisallowUnknownFields();if e=dec.Decode(&p);e!=nil{return 0,e};if e=dec.Decode(new(any));e!=io.EOF{return 0,fmt.Errorf("trailing manifest")}
 if trust==nil{return 0,fmt.Errorf("pack trust policy required")};if e=trust(p.Producer);e!=nil{return 0,e}
 index,e:=packIndex(p);if e!=nil{return 0,e}
 sizes:=map[string]int{};for _,r:=range index{sizes[r.Digest]=r.Size}
 st,e:=os.Stat(filepath.Join(src,"objects.zip"));if e!=nil||st.Size()>MaxPackBytes+32<<20{return 0,fmt.Errorf("archive too large")}
 z,e:=zip.OpenReader(filepath.Join(src,"objects.zip"));if e!=nil{return 0,e};defer z.Close()
 if len(z.File)!=len(sizes){return 0,fmt.Errorf("unexpected object inventory")}
 entries:=map[string]*zip.File{}
 readObject:=func(f *zip.File)([]byte,error){r,e:=f.Open();if e!=nil{return nil,e};defer r.Close();data,e:=io.ReadAll(io.LimitReader(r,int64(sizes[f.Name])+1));if e!=nil{return nil,e};if len(data)!=sizes[f.Name]||digest(data)!=f.Name{return nil,fmt.Errorf("bad object digest")};return data,nil}
 for _,f:=range z.File{size,ok:=sizes[f.Name];if !ok||entries[f.Name]!=nil||!f.Mode().IsRegular()||f.UncompressedSize64!=uint64(size){return 0,fmt.Errorf("invalid archive entry")};if _,e=readObject(f);e!=nil{return 0,e};entries[f.Name]=f}
 // Check compatibility recursively before importing each matching member.
 compatible:=map[Key]bool{};visited:=map[Key]bool{}
 var match func(Key)bool
 match=func(k Key)bool{if visited[k]{return compatible[k]};visited[k]=true;r,ok:=index[k];recipe,exists:=plan.Nodes[k];if !ok||!exists||r.Output!=recipe.Output||len(r.Dependencies)!=len(recipe.Edges){return false};actual,e:=RecipeKey(recipe);if e!=nil||actual!=k{return false};for i,d:=range r.Dependencies{if d.Key!=recipe.Edges[i].Key||!match(d.Key){return false}};compatible[k]=true;return true}
 for k:=range index{match(k)}
 n:=0
 for _,r:=range p.Records{if !compatible[r.Key]{continue};data,e:=readObject(entries[r.Digest]);if e!=nil{return n,e};if e=s.Commit(Artifact{r,data});e!=nil{return n,e};n++}
 return n,nil
}
