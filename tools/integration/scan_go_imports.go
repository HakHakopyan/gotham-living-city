// Standalone central integration tool. Go's parser handles grouped imports,
// aliases, raw strings, comments and test files independently of build tags.
package main

import (
 "encoding/json"
 "fmt"
 "go/ast"
 "go/parser"
 "sort"
 "go/token"
 "os"
 "strconv"
)

type reference struct {
 Source string `json:"source"`
 Line int `json:"line"`
 Import string `json:"import"`
}

func main() {
 if len(os.Args)==2 && os.Args[1]=="--literals" { scanLiterals(); return }
 if len(os.Args)!=1 {fmt.Fprintln(os.Stderr,"unsupported scanner mode");os.Exit(1)}
 var files []string
 if err:=json.NewDecoder(os.Stdin).Decode(&files);err!=nil {fmt.Fprintln(os.Stderr,err);os.Exit(1)}
 refs:=[]reference{}
 for _,path:=range files {
  fs:=token.NewFileSet()
  f,err:=parser.ParseFile(fs,path,nil,parser.ImportsOnly)
  if err!=nil {fmt.Fprintln(os.Stderr,err);os.Exit(1)}
  for _,i:=range f.Imports {
   v,err:=strconv.Unquote(i.Path.Value)
   if err!=nil {fmt.Fprintln(os.Stderr,err);os.Exit(1)}
   refs=append(refs,reference{path,fs.Position(i.Pos()).Line,v})
  }
 }
 if err:=json.NewEncoder(os.Stdout).Encode(refs);err!=nil {fmt.Fprintln(os.Stderr,err);os.Exit(1)}
}

type literalReference struct {
 Source string `json:"source"`
 Line int `json:"line"`
 Value string `json:"value"`
}
func stringExpression(n ast.Node)(string,bool){
 switch x:=n.(type){
 case *ast.BasicLit:
  if x.Kind==token.STRING {v,e:=strconv.Unquote(x.Value);return v,e==nil}
 case *ast.ParenExpr:
  return stringExpression(x.X)
 case *ast.BinaryExpr:
  if x.Op==token.ADD {a,ok:=stringExpression(x.X);b,ok2:=stringExpression(x.Y);if ok&&ok2{return a+b,true}}
 }
 return "",false
}
func scanLiterals(){
 var sources map[string]string
 if e:=json.NewDecoder(os.Stdin).Decode(&sources);e!=nil{fmt.Fprintln(os.Stderr,e);os.Exit(1)}
 paths:=make([]string,0,len(sources));for p:=range sources{paths=append(paths,p)};sort.Strings(paths)
 rows:=[]literalReference{}
 for _,p:=range paths{
  fs:=token.NewFileSet();f,e:=parser.ParseFile(fs,p,sources[p],0);if e!=nil{fmt.Fprintln(os.Stderr,e);os.Exit(1)}
  ast.Inspect(f,func(n ast.Node)bool{
   if s,ok:=stringExpression(n);ok{rows=append(rows,literalReference{p,fs.Position(n.Pos()).Line,s});return false};return true
  })
 }
 if e:=json.NewEncoder(os.Stdout).Encode(rows);e!=nil{fmt.Fprintln(os.Stderr,e);os.Exit(1)}
}
