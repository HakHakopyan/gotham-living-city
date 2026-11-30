// Static Go declaration fingerprinting for versioned compatibility checks.
// Function bodies and comments are intentionally excluded.
package main

import (
 "bytes"
 "encoding/json"
 "fmt"
 "go/ast"
 "go/format"
 "go/parser"
 "go/token"
 "os"
 "path/filepath"
 "sort"
 "strings"
)
type request struct {
 Files map[string]string
 PrivateTypes []string
}
type decl struct {
 File string `json:"file"`
 Shape string `json:"shape"`
}
func render(fs *token.FileSet,n ast.Node)string{
 var b bytes.Buffer
 if e:=format.Node(&b,fs,n);e!=nil{panic(e)}
 return b.String()
}
func main(){
 var in request
 if e:=json.NewDecoder(os.Stdin).Decode(&in);e!=nil{panic(e)}
 names:=map[string]bool{}
 for _,n:=range in.PrivateTypes{names[n]=true}
 out:=map[string]decl{}
 paths:=[]string{};for p:=range in.Files{paths=append(paths,p)};sort.Strings(paths)
 for _,p:=range paths{
  if strings.HasSuffix(p,"_test.go"){continue}
  fs:=token.NewFileSet();f,e:=parser.ParseFile(fs,p,in.Files[p],0);if e!=nil{panic(e)}
  pkg:=filepath.ToSlash(filepath.Dir(p))
  put:=func(k,s string){key:=pkg+":"+k;if _,ok:=out[key];ok{panic("duplicate declaration "+key)};out[key]=decl{p,s}}
  for _,d:=range f.Decls{
   switch x:=d.(type){
   case *ast.FuncDecl:
    if f.Name.Name=="main"||!ast.IsExported(x.Name.Name){continue}
    name:="func "+x.Name.Name
    if x.Recv!=nil{if len(x.Recv.List)!=1{panic("invalid receiver")};r:=render(fs,x.Recv.List[0].Type);name="method "+strings.TrimPrefix(r,"*")+"."+x.Name.Name;nameShape:=r+" "+render(fs,x.Type);put(name,nameShape)}else{put(name,render(fs,x.Type))}
   case *ast.GenDecl:
    for _,s:=range x.Specs{
     switch y:=s.(type){
     case *ast.TypeSpec:
      if (f.Name.Name!="main"&&ast.IsExported(y.Name.Name))||names[y.Name.Name]{put("type "+y.Name.Name,render(fs,y))}
     case *ast.ValueSpec:
      if f.Name.Name=="main"{continue}
      for _,n:=range y.Names{if ast.IsExported(n.Name){put(x.Tok.String()+" "+n.Name.Name,render(fs,y))}}
     }
    }
   }
  }
 }
 if e:=json.NewEncoder(os.Stdout).Encode(out);e!=nil{fmt.Fprintln(os.Stderr,e);os.Exit(1)}
}
