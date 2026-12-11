package grac
import(
 "bytes"
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "errors"
 "fmt"
 "io"
 "os"
 "path/filepath"
 "sync"
)
const MaxPayload=128<<20
var ErrMiss=errors.New("asset cache miss")
var ErrQuarantine=errors.New("asset key quarantined")
type Dependency struct{Key Key `json:"key"`;Digest string `json:"digest"`}
type Record struct{
 Schema int `json:"schema"`
 Key Key `json:"key"`
 Output string `json:"output"`
 Digest string `json:"digest"`
 Size int `json:"size"`
 Dependencies []Dependency `json:"dependencies"`
}
type Artifact struct{Record Record;Data []byte}
type Store interface{
 Lookup(Key)(Record,error)
 Load(Record)([]byte,error)
 Commit(Artifact)error
}
type CAS struct{root string;mu sync.Mutex}
func digest(b []byte)string{h:=sha256.Sum256(b);return hex.EncodeToString(h[:])}
func OpenCAS(root string)(*CAS,error){
 abs,e:=filepath.Abs(root);if e!=nil{return nil,e}
 if e=os.MkdirAll(abs,0700);e!=nil{return nil,e}
 real,e:=filepath.EvalSymlinks(abs);if e!=nil||real!=abs{return nil,fmt.Errorf("unsafe CAS path")}
 for _,d:=range []string{"objects","keys","quarantine"}{p:=filepath.Join(abs,d);if e=os.Mkdir(p,0700);e!=nil&&!os.IsExist(e){return nil,e};s,e:=os.Lstat(p);if e!=nil||!s.IsDir()||s.Mode()&os.ModeSymlink!=0{return nil,fmt.Errorf("unsafe CAS folder")}}
 return &CAS{root:abs},nil
}
func readRegular(p string,limit int64)([]byte,error){
 s,e:=os.Lstat(p);if os.IsNotExist(e){return nil,ErrMiss};if e!=nil{return nil,e};if !s.Mode().IsRegular()||s.Size()>limit{return nil,fmt.Errorf("invalid cache file")}
 f,e:=os.Open(p);if e!=nil{return nil,e};defer f.Close();b,e:=io.ReadAll(io.LimitReader(f,limit+1));if e!=nil{return nil,e};if int64(len(b))>limit{return nil,fmt.Errorf("cache file too large")};return b,nil
}
func (c *CAS) path(dir,k string)string{return filepath.Join(c.root,dir,k)}
func (c *CAS) Lookup(k Key)(Record,error){
 var r Record;if !valid(k){return r,fmt.Errorf("bad key")}
 if _,e:=os.Lstat(c.path("quarantine",string(k)));e==nil{return r,ErrQuarantine}else if !os.IsNotExist(e){return r,e}
 b,e:=readRegular(c.path("keys",string(k)),16<<20);if e!=nil{return r,e}
 if e=json.Unmarshal(b,&r);e!=nil{return r,e}
 if r.Schema!=1||r.Key!=k||r.Output==""||!hexKey.MatchString(r.Digest)||r.Size<1||r.Size>MaxPayload{return r,fmt.Errorf("invalid record")}
 for _,d:=range r.Dependencies{if !valid(d.Key)||!hexKey.MatchString(d.Digest){return r,fmt.Errorf("invalid dependency record")}}
 return r,nil
}
func (c *CAS) Load(r Record)([]byte,error){
 if !hexKey.MatchString(r.Digest)||r.Size<1||r.Size>MaxPayload{return nil,fmt.Errorf("invalid digest")}
 b,e:=readRegular(c.path("objects",r.Digest),MaxPayload);if e!=nil{return nil,e};if len(b)!=r.Size||digest(b)!=r.Digest{return nil,fmt.Errorf("corrupt payload")};return b,nil
}
// PublishFileOnce atomically publishes a complete file without replacing the destination.
// The source may no longer exist after success.
func PublishFileOnce(src, dst string) error { return publishFileOnce(src, dst) }

// Publish a complete file without replacing a concurrent writer.
func putImmutable(path string,b []byte)error{
 f,e:=os.CreateTemp(filepath.Dir(path),".tmp-");if e!=nil{return e};defer os.Remove(f.Name())
 if _,e=f.Write(b);e!=nil{f.Close();return e};if e=f.Sync();e!=nil{f.Close();return e};if e=f.Close();e!=nil{return e}
 if e=PublishFileOnce(f.Name(),path);e!=nil{
  if !os.IsExist(e){return e};old,e:=readRegular(path,int64(len(b)));if e!=nil||!bytes.Equal(old,b){return fmt.Errorf("immutable file conflict %s",filepath.Base(path))}
 };return nil
}
func (c *CAS) Commit(a Artifact)error{
 r:=a.Record
 if r.Schema!=1||!valid(r.Key)||r.Output==""||r.Size!=len(a.Data)||r.Size<1||r.Size>MaxPayload||digest(a.Data)!=r.Digest{return fmt.Errorf("invalid artifact")}
 for _,d:=range r.Dependencies{if !valid(d.Key)||!hexKey.MatchString(d.Digest){return fmt.Errorf("bad dependency")}}
 c.mu.Lock();defer c.mu.Unlock()
 if _,e:=os.Lstat(c.path("quarantine",string(r.Key)));e==nil{return ErrQuarantine}else if !os.IsNotExist(e){return e}
 if e:=putImmutable(c.path("objects",r.Digest),a.Data);e!=nil{return e}
 b,e:=json.Marshal(r);if e!=nil{return e}
 if e=putImmutable(c.path("keys",string(r.Key)),b);e!=nil{
  if qe:=putImmutable(c.path("quarantine",string(r.Key)),[]byte("conflicting record"));qe!=nil{return errors.Join(e,qe)}
  return errors.Join(e,ErrQuarantine)
 }
 return nil
}
