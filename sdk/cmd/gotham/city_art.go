package main

// AD01 is an authoring policy over the existing atlas producer. It does not
// select a renderer or alter geometry, camera, light or runtime weather.
import (
 "encoding/json"
 "fmt"
 "io"
 "bytes"
 "math"
 "strings"
 "gotham/sdk/worlddefinition"
)

type cityArtProfile struct {
 Schema int `json:"schema"`
 ID string `json:"id"`
 Concept string `json:"concept"`
 ViewIndependent bool `json:"view_independent"`
 ShapeLanguage string `json:"shape_language"`
 DetailScaleCM float64 `json:"detail_scale_cm"`
 Material artMaterialPolicy `json:"material"`
 Road artRoadPolicy `json:"road"`
 LightingIntent string `json:"lighting_intent"`
 AtmosphereIntent string `json:"atmosphere_intent"`
}
type artMaterialPolicy struct {
 Palette map[string]string `json:"palette"`
 Mix float64 `json:"palette_mix"`
 Relief float64 `json:"relief_scale"`
 Scratch float64 `json:"scratch_scale"`
 Chip float64 `json:"chip_scale"`
 Runoff float64 `json:"runoff_scale"`
 EdgeWidth float64 `json:"edge_width_scale"`
}
type artRoadPolicy struct {
 Color string `json:"color"`
 Cells int `json:"cells"`
 CrackWidth float64 `json:"crack_width_px"`
 Grain float64 `json:"grain_strength"`
 Tone float64 `json:"tone_strength"`
 PatchContrast float64 `json:"patch_contrast"`
}
func artBetween(v,lo,hi float64)bool{return !math.IsNaN(v)&&!math.IsInf(v,0)&&v>=lo&&v<=hi}
func cityArtValid(p cityArtProfile)error{
 if p.Schema!=1||!districtPolicyID.MatchString(p.ID)||!districtPolicyID.MatchString(p.Concept)||!p.ViewIndependent||strings.TrimSpace(p.ShapeLanguage)==""||strings.TrimSpace(p.LightingIntent)==""||strings.TrimSpace(p.AtmosphereIntent)==""||!artBetween(p.DetailScaleCM,1,1000){return fmt.Errorf("invalid art direction identity/intent")}
 m:=p.Material
 if (len(m.Palette)<1||len(m.Palette)>128)||!artBetween(m.Mix,0,1)||!artBetween(m.Relief,0,1)||!artBetween(m.Scratch,0,1)||!artBetween(m.Chip,0,1)||!artBetween(m.Runoff,0,2)||!artBetween(m.EdgeWidth,1,4){return fmt.Errorf("invalid art material policy")}
 for role,color:=range m.Palette{if !districtSemanticName.MatchString(role){return fmt.Errorf("invalid palette role %s",role)};if _,e:=atlasRGB(color);e!=nil{return fmt.Errorf("invalid art palette %s",role)}}
 r:=p.Road
 if _,e:=atlasRGB(r.Color);e!=nil{return e}
 if (r.Cells!=4&&r.Cells!=8)||!artBetween(r.CrackWidth,.5,4)||!artBetween(r.Grain,0,4)||!artBetween(r.Tone,0,24)||!artBetween(r.PatchContrast,0,24){return fmt.Errorf("invalid art road policy")}
 return nil
}
func readCityArt(root,path,concept string)(cityArtProfile,string,error){
 var p cityArtProfile
 raw,e:=familyRead(root,path,1<<20);if e!=nil{return p,"",e}
 d:=json.NewDecoder(bytes.NewReader(raw));d.DisallowUnknownFields()
 if e=d.Decode(&p);e!=nil{return p,"",e}
 if e=d.Decode(new(any));e!=io.EOF{return p,"",fmt.Errorf("trailing art profile")}
 if e=cityArtValid(p);e!=nil{return p,"",e}
 if p.Concept!=concept{return p,"",fmt.Errorf("art profile concept mismatch")}
 return p,nativeSHA(raw),nil
}
func artBlendColor(base,target string,t float64)(string,error){
 a,e:=atlasRGB(base);if e!=nil{return "",e};b,e:=atlasRGB(target);if e!=nil{return "",e}
 return fmt.Sprintf("#%02X%02X%02X",atlasByte(atlasMix(a[0],b[0],t)),atlasByte(atlasMix(a[1],b[1],t)),atlasByte(atlasMix(a[2],b[2],t))),nil
}
func districtApplyArt(raw []byte,a atlasAppearance,p cityArtProfile)([]byte,atlasAppearance,error){
 if e:=cityArtValid(p);e!=nil{return nil,a,e}
 materials:=map[string]atlasMaterial{}
 for slot,m:=range a.Materials{
  target,ok:=p.Material.Palette[slot]
  if !ok{target,ok=p.Material.Palette[strings.TrimSuffix(slot,"_edge")]}
  if !ok{return nil,a,fmt.Errorf("no art palette for semantic slot %s",slot)}
  color,e:=artBlendColor(m.Color,target,p.Material.Mix);if e!=nil{return nil,a,e};m.Color=color
  // Keep the existing authored wear semantics, reduce tiny scratches/chips
  // and normal noise, broaden the existing edge band. No new pixel renderer.
  m.Relief=atlasClamp(m.Relief*p.Material.Relief)
  m.Scratch=atlasClamp(m.Scratch*p.Material.Scratch)
  m.Chip=atlasClamp(m.Chip*p.Material.Chip)
  m.Runoff=atlasClamp(m.Runoff*p.Material.Runoff)
  m.EdgeWidth=math.Min(20,m.EdgeWidth*p.Material.EdgeWidth)
  materials[slot]=m
 }
 a.Materials=materials
 var meta map[string]any
 if e:=json.Unmarshal(raw,&meta);e!=nil{return nil,a,e}
 meta["materials"]=materials
 // Only material-producing fields enter bake identity; lighting intent is
 // recorded in the batch receipt, not baked into appearance or geometry.
 key,e:=worlddefinition.HashCanonical(p.Material);if e!=nil{return nil,a,e}
 meta["art_material_policy_sha256"]=key
 b,e:=nativeJSON(meta);return b,a,e
}
