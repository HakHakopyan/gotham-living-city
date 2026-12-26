package main
import(
 "encoding/json"
 "fmt"
 "os"
 "gotham/sdk/worlddefinition"
)
func cityCLI(root string,args []string)error{
 if len(args)>0&&args[0]=="bake"{return cityBakeCLI(root,args[1:])}
 if len(args)!=3||args[0]!="resolve"{return fmt.Errorf("usage: gotham city resolve CITY_DEFINITION ASSET_CATALOG")}
 p,e:=inside(root,args[1]);if e!=nil{return e}
 raw,e:=nativeRead(p,2<<20);if e!=nil{return e}
 city,e:=worlddefinition.DecodeCity(raw);if e!=nil{return e}
 p,e=inside(root,args[2]);if e!=nil{return e}
 raw,e=nativeRead(p,32<<20);if e!=nil{return e}
 cat,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return e}
 graph,e:=worlddefinition.ResolveAssets(cat);if e!=nil{return e}
 out,e:=worlddefinition.ResolveCity(city,graph);if e!=nil{return e}
 enc:=json.NewEncoder(os.Stdout);enc.SetIndent("","  ");return enc.Encode(out)
}
