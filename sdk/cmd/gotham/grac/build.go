package grac
import(
 "context"
 "fmt"
 "errors"
 "sync"
)
type Compiler interface{Compile(context.Context,Recipe,[]Artifact)([]byte,error)}
type Future struct{done chan struct{};a Artifact;err error}
type Stats struct{Built int `json:"built"`;Reused int `json:"reused"`;Shared int `json:"shared"`}
type Builder struct{
 Plan Plan
 Store Store
 Compilers map[string]Compiler
 mu sync.Mutex
 futures map[Key]*Future
 stats Stats
 sem chan struct{}
}
func NewBuilder(p Plan,s Store,c map[string]Compiler,workers int)*Builder{
 if workers<1{workers=1};return &Builder{Plan:p,Store:s,Compilers:c,futures:map[Key]*Future{},sem:make(chan struct{},workers)}
}
func(b *Builder) Stats()Stats{b.mu.Lock();defer b.mu.Unlock();return b.stats}
func(b *Builder) Resolve(ctx context.Context,k Key)(Artifact,error){
 b.mu.Lock()
 if f,ok:=b.futures[k];ok{b.stats.Shared++;b.mu.Unlock();select{case <-ctx.Done():return Artifact{},ctx.Err();case <-f.done:return f.a,f.err}}
 f:=&Future{done:make(chan struct{})};b.futures[k]=f;b.mu.Unlock()
 f.a,f.err=b.resolve(ctx,k)
 b.mu.Lock();if f.err!=nil{delete(b.futures,k)};close(f.done);b.mu.Unlock()
 return f.a,f.err
}
// Metadata closure is verified before a whole-node hit. No child payload
// is loaded for an embedded hit. Missing metadata is a conservative miss.
func(b *Builder) verifyRecord(k Key,seen map[Key]Record,active map[Key]bool)(Record,error){
 if r,ok:=seen[k];ok{return r,nil}
 if active[k]{return Record{},fmt.Errorf("record cycle")};active[k]=true;defer delete(active,k)
 r,e:=b.Store.Lookup(k);if e!=nil{return r,e};recipe,ok:=b.Plan.Nodes[k]
 if !ok||r.Key!=k||r.Output!=recipe.Output||len(r.Dependencies)!=len(recipe.Edges){return r,fmt.Errorf("incompatible metadata")}
 for i,d:=range r.Dependencies{if d.Key!=recipe.Edges[i].Key{return r,fmt.Errorf("wrong dependency")};child,e:=b.verifyRecord(d.Key,seen,active);if e!=nil{return r,e};if child.Digest!=d.Digest{return r,fmt.Errorf("wrong dependency digest")}}
 seen[k]=r;return r,nil
}
func(b *Builder) resolve(ctx context.Context,k Key)(Artifact,error){
 r,ok:=b.Plan.Nodes[k];if !ok{return Artifact{},fmt.Errorf("unknown recipe")}
 computed,e:=RecipeKey(r);if e!=nil||computed!=k{return Artifact{},fmt.Errorf("recipe key mismatch")}
 if rec,e:=b.verifyRecord(k,map[Key]Record{},map[Key]bool{});e==nil{
  data,e:=b.Store.Load(rec);if e==nil{b.mu.Lock();b.stats.Reused++;b.mu.Unlock();return Artifact{rec,data},nil}
 }else if errors.Is(e,ErrQuarantine){return Artifact{},e}
 deps:=make([]Artifact,0,len(r.Edges));dr:=make([]Dependency,0,len(r.Edges))
 for _,edge:=range r.Edges{a,e:=b.Resolve(ctx,edge.Key);if e!=nil{return Artifact{},e};deps=append(deps,a);dr=append(dr,Dependency{edge.Key,a.Record.Digest})}
 c:=b.Compilers[r.Compiler];if c==nil{return Artifact{},fmt.Errorf("unknown compiler %s",r.Compiler)}
 select{case b.sem<-struct{}{}:case <-ctx.Done():return Artifact{},ctx.Err()}
 data,e:=c.Compile(ctx,r,deps);<-b.sem;if e!=nil{return Artifact{},e}
 a:=Artifact{Record{1,k,r.Output,digest(data),len(data),dr},data}
 if e=b.Store.Commit(a);e!=nil{return Artifact{},e}
 b.mu.Lock();b.stats.Built++;b.mu.Unlock();return a,nil
}
