// Standalone central integration tool. Go's parser handles grouped imports,
// aliases, raw strings, comments and test files independently of build tags.
package main

import (
 "encoding/json"
 "fmt"
 "go/parser"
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
