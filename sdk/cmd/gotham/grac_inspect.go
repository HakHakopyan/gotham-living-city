package main

// Inspector renders exact authoring mesh IR in a standalone browser file.
// It does not change recipes, prepare runtime assets, or call external tools.
import (
 "context"
 "encoding/json"
 "fmt"
 "math"
 "os"
 "path/filepath"
 "regexp"
 "strings"

 "gotham/sdk/cmd/gotham/grac"
 "gotham/sdk/worlddefinition"
)

type inspectGroup struct{
 Role string `json:"role"`
 Ref string `json:"ref"`
 Start int `json:"start"`
 End int `json:"end"`
 Size [3]float64 `json:"size_m"`
}
type inspectModel struct{
 Ref string `json:"ref"`
 RecipeKey grac.Key `json:"recipe_key"`
 MeshSHA string `json:"mesh_sha256"`
 Mesh grac.Mesh `json:"mesh"`
 Groups []inspectGroup `json:"groups"`
 Size [3]float64 `json:"size_m"`
 Center grac.Vec `json:"center_cm"`
 Palette map[string]string `json:"palette"`
 Style map[string]string `json:"style"`
}
func inspectSize(lo,hi grac.Vec)(v [3]float64){for i:=0;i<3;i++{v[i]=(hi[i]-lo[i])/100};return}
func inspectRange(m grac.Mesh,start,end int)([3]float64,error){
 if start<0||end>len(m.Faces)||start>=end{return [3]float64{},fmt.Errorf("invalid face span")}
 lo,hi:=m.Vertices[m.Faces[start].Indices[0]],m.Vertices[m.Faces[start].Indices[0]]
 for _,f:=range m.Faces[start:end]{for _,idx:=range f.Indices{p:=m.Vertices[idx];for i:=0;i<3;i++{lo[i]=math.Min(lo[i],p[i]);hi[i]=math.Max(hi[i],p[i])}}}
 return inspectSize(lo,hi),nil
}
func inspectStyle(root,profile string)(map[string]string,error){
 path,e:=inside(root,profile);if e!=nil{return nil,e}
 raw,e:=os.ReadFile(path);if e!=nil{return nil,e}
 var spec struct{Schema int `json:"schema"`;Scope string `json:"scope"`;Materials map[string]struct{Color string `json:"preview_color"`} `json:"materials"`}
 if e=json.Unmarshal(raw,&spec);e!=nil{return nil,e}
 if spec.Schema!=1||spec.Scope!="authoring_preview_candidates_not_runtime"||len(spec.Materials)==0{return nil,fmt.Errorf("invalid inspector style")}
 out:=map[string]string{};hex:=regexp.MustCompile("^#[0-9A-Fa-f]{6}$")
 for slot,m:=range spec.Materials{if !hex.MatchString(m.Color){return nil,fmt.Errorf("invalid preview color %s",slot)};out[slot]=m.Color}
 return out,nil
}
func inspectAsset(root,catalog,ref string,store grac.Store,style map[string]string)(inspectModel,error){
 out:=inspectModel{Ref:ref,Groups:[]inspectGroup{},Palette:map[string]string{},Style:style}
 path,e:=inside(root,catalog);if e!=nil{return out,e};raw,e:=os.ReadFile(path);if e!=nil{return out,e}
 c,e:=worlddefinition.DecodeAssets(raw);if e!=nil{return out,e};g,e:=worlddefinition.ResolveAssets(c);if e!=nil{return out,e}
 p,e:=authorPlan(root,catalog);if e!=nil{return out,e}
 // Prevent two reads of a concurrently edited Definition from being mixed.
 current,e:=os.ReadFile(path);if e!=nil{return out,e};if string(current)!=string(raw){return out,fmt.Errorf("catalog changed during inspection")}
 key,ok:=p.Refs[worlddefinition.AssetRef(ref)];if !ok{return out,fmt.Errorf("unknown asset ref %s",ref)}
 node:=g.Nodes[worlddefinition.AssetRef(ref)].Node;recipe:=p.Nodes[key]
 b:=grac.NewBuilder(p,store,authorCompilers(),4);ctx:=context.Background()
 a,e:=b.Resolve(ctx,key);if e!=nil{return out,e};m,e:=grac.DecodeMesh(a.Data);if e!=nil{return out,e}
 if len(m.Faces)>previewMaxFaces{return out,fmt.Errorf("inspector face budget exceeded: select a smaller Definition node")}
 out.Mesh=m;out.RecipeKey=key;out.MeshSHA=a.Record.Digest
 lo,hi:=pvBounds(m);out.Size=inspectSize(lo,hi)
 for i:=0;i<3;i++{out.Center[i]=(lo[i]+hi[i])/2}
 for _,f:=range m.Faces{col:=pvColor(f.Slot);out.Palette[f.Slot]=fmt.Sprintf("#%02x%02x%02x",col.R,col.G,col.B)}
 if style==nil{out.Style=map[string]string{};for k,v:=range out.Palette{out.Style[k]=v}}
 if len(recipe.Edges)==0{out.Groups=append(out.Groups,inspectGroup{"asset",ref,0,len(m.Faces),out.Size});return out,nil}
 if recipe.Compiler!="assembly/v1"||len(node.Parts)!=len(recipe.Edges){return out,fmt.Errorf("no exact face mapping for %s",recipe.Compiler)}
 offset:=0
 for i,edge:=range recipe.Edges{
  part:=node.Parts[i];if edge.Role!=part.Role||p.Refs[part.Ref]!=edge.Key{return out,fmt.Errorf("definition/recipe mismatch")}
  dep,e:=b.Resolve(ctx,edge.Key);if e!=nil{return out,e};dm,e:=grac.DecodeMesh(dep.Data);if e!=nil{return out,e}
  repeat:=1;if edge.Repeat!=nil{repeat=edge.Repeat.Count}
  count:=int64(len(dm.Faces))*int64(repeat);if count<1||count>int64(len(m.Faces)-offset){return out,fmt.Errorf("child face span mismatch")}
  end:=offset+int(count);size,e:=inspectRange(m,offset,end);if e!=nil{return out,e}
  out.Groups=append(out.Groups,inspectGroup{edge.Role,string(part.Ref),offset,end,size});offset=end
 }
 if offset!=len(m.Faces){return out,fmt.Errorf("assembly face coverage mismatch")}
 return out,nil
}
func gracInspect(root string,args []string)error{
 var style map[string]string
 if len(args)>=2&&args[len(args)-2]=="--style"{
  var e error;style,e=inspectStyle(root,args[len(args)-1]);if e!=nil{return e};args=args[:len(args)-2]
 }
 if len(args)!=5&&len(args)!=7{return fmt.Errorf("usage: gotham grac inspect CATALOG CAS NEW_FILE.html ASSET_REF [COMPARE_CATALOG COMPARE_REF] [--style PROFILE]")}
 out,e:=filepath.Abs(args[3]);if e!=nil{return e};if filepath.Ext(out)!=".html"{return fmt.Errorf("inspector output must be .html")}
 store,e:=grac.OpenCAS(args[2]);if e!=nil{return e}
 model,e:=inspectAsset(root,args[1],args[4],store,style);if e!=nil{return e};models:=[]inspectModel{model}
 if len(args)==7{second,e:=inspectAsset(root,args[5],args[6],store,style);if e!=nil{return e};models=append(models,second)}
 raw,e:=json.Marshal(models);if e!=nil{return e};if len(raw)>48<<20{return fmt.Errorf("inspector payload budget exceeded")}
 if strings.Count(inspectorHTML,"__GRAC_PAYLOAD__")!=1{return fmt.Errorf("invalid inspector template")}
 f,e:=os.OpenFile(out,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{return e}
 _,e=f.WriteString(strings.Replace(inspectorHTML,"__GRAC_PAYLOAD__",string(raw),1));ce:=f.Close()
 if e!=nil{os.Remove(out);return e};if ce!=nil{os.Remove(out);return ce}
 return json.NewEncoder(os.Stdout).Encode(map[string]any{"scope":"authoring_geometry_only","file":out,"models":len(models)})
}

const inspectorHTML = `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>GRAC · Definition Inspector</title><style>
*{box-sizing:border-box}body{margin:0;background:#131c29;color:#e5e9f0;font:15px system-ui,sans-serif}main{max-width:1250px;margin:auto;padding:20px}h1{font-size:23px;margin:0 0 6px}p{color:#a7b3c5;margin:6px 0 14px}button,select{background:#26354b;color:#edf0f5;border:1px solid #53637b;border-radius:6px;padding:8px;cursor:pointer}label{display:inline-flex;align-items:center;gap:8px}.controls{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:15px 0}.views{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}.panel{min-width:0;background:#1a2535;border:1px solid #34445f;border-radius:9px;padding:12px}.panel h2{font-size:15px;overflow-wrap:anywhere;margin:2px 0 8px}canvas{width:100%;display:block;border-radius:5px;touch-action:none;cursor:grab}canvas:active{cursor:grabbing}.meta{font-size:12px;color:#aab8ca;margin-top:8px;overflow-wrap:anywhere}.detail{padding:10px;margin-top:14px;border:1px solid #34445f;border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere}select{max-width:100%}.notice{font-size:12px;color:#aab8ca}input[type=range]{width:120px}
</style></head><body><main><h1>GRAC · Definition Inspector</h1><p>Фактические полигоны GRAC. Перетащите для вращения, нажмите на деталь для выбора, колесо — масштаб.</p><div class="controls"><button data-view="front">Спереди</button><button data-view="side">Справа</button><button data-view="rear">Сзади</button><button data-view="top">Сверху</button><button data-view="axo">3/4</button><label>Режим <select id="mode"><option value="style">Палитра профиля</option><option value="slots">Материальные группы</option><option value="clay">Clay</option><option value="silhouette">Силуэт</option></select></label><label>Масштаб <input id="zoom" type="range" min="0.5" max="3" step="0.05" value="1"></label><button id="clear">Снять выделение</button></div><div class="views" id="views"></div><div id="detail" class="detail">Ничего не выбрано.</div><p class="notice">Цвет профиля (если передан) — диагностическая палитра, не финальный PBR. Сравнение использует общий масштаб и один ракурс; выделяются непосредственные части выбранного узла. Геометрия не изменяется.</p></main><script id="payload" type="application/json">__GRAC_PAYLOAD__</script><script>
'use strict';
const data=JSON.parse(document.getElementById('payload').textContent);const N=448, bg=[24,36,59];let yaw=Math.PI/4,pitch=.48,zoom=1,selected=null,scheduled=false,drag=null;
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{let l=Math.hypot(...a);return l?a.map(x=>x/l):[0,0,0]};const rgb=s=>[parseInt(s.slice(1,3),16),parseInt(s.slice(3,5),16),parseInt(s.slice(5,7),16)];
const panels=data.map((d,k)=>{let el=document.createElement('section');el.className='panel';let title=document.createElement('h2');title.textContent=(data.length>1?(k?'B · ':'A · '):'')+d.ref;el.append(title);let canvas=document.createElement('canvas');canvas.width=canvas.height=N;el.append(canvas);let select=document.createElement('select');select.append(new Option('Все части',''));d.groups.forEach((g,i)=>select.append(new Option(g.role+' · '+g.ref,String(i))));el.append(select);let isolate=document.createElement('label'),check=document.createElement('input');check.type='checkbox';isolate.append(check,' Изолировать');el.append(isolate);let meta=document.createElement('div');meta.className='meta';meta.textContent=d.size_m.map(x=>x.toFixed(2)).join(' × ')+' м · '+d.mesh.faces.length+' полигонов · '+d.mesh_sha256.slice(0,12);el.append(meta);document.getElementById('views').append(el);
const faces=d.mesh.faces.map(f=>{let n=[0,0,0],v=d.mesh.vertices_cm;for(let i=0;i<f.indices.length;i++){let a=v[f.indices[i]],b=v[f.indices[(i+1)%f.indices.length]];n[0]+=(a[1]-b[1])*(a[2]+b[2]);n[1]+=(a[2]-b[2])*(a[0]+b[0]);n[2]+=(a[0]-b[0])*(a[1]+b[1])}return {indices:f.indices,slot:f.slot,n:unit(n)}});let role=new Int32Array(faces.length);role.fill(-1);d.groups.forEach((g,i)=>role.fill(i,g.start,g.end));
const panel={d,k,canvas,ctx:canvas.getContext('2d',{alpha:false}),select,check,faces,role,pick:new Int32Array(N*N)};
select.onchange=()=>{selected=select.value===''?null:{k,role:Number(select.value),face:-1};showDetail();schedule()};check.onchange=schedule;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false,k}};canvas.onpointermove=e=>{if(!drag||drag.id!==e.pointerId)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;if(Math.abs(dx)+Math.abs(dy)>1)drag.moved=true;yaw+=dx*.009;pitch=Math.max(-1.48,Math.min(1.48,pitch+dy*.009));schedule()};canvas.onpointerup=e=>{if(drag&&!drag.moved){let r=canvas.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)*N/r.width),y=Math.floor((e.clientY-r.top)*N/r.height),f=x>=0&&x<N&&y>=0&&y<N?panel.pick[y*N+x]-1:-1;if(f>=0){selected={k,role:role[f],face:f};select.value=role[f]>=0?String(role[f]):'';showDetail();schedule()}}drag=null};canvas.onpointercancel=()=>{drag=null};canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.5,Math.min(3,zoom*Math.exp(-e.deltaY*.001)));document.getElementById('zoom').value=zoom;schedule()},{passive:false});return panel});
const diameter=Math.max(...data.map(d=>Math.hypot(...d.size_m)*100),1);function render(p){let mode=document.getElementById('mode').value,eye=unit([Math.sin(yaw)*Math.cos(pitch),-Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch)]),r=unit(cross([0,0,1],eye)),u=unit(cross(eye,r)),s=N*.89/diameter*zoom,center=p.d.center_cm,pts=p.d.mesh.vertices_cm.map(v=>{let q=sub(v,center);return [N/2+dot(q,r)*s,N/2-dot(q,u)*s,dot(q,eye)]});let im=p.ctx.createImageData(N,N),pix=im.data,zbuf=new Float64Array(N*N);zbuf.fill(-Infinity);p.pick.fill(0);for(let i=0;i<N*N;i++){pix[4*i]=bg[0];pix[4*i+1]=bg[1];pix[4*i+2]=bg[2];pix[4*i+3]=255}const light=unit([-.55,-.7,1]);let isolate=p.check.checked&&p.select.value!==''?Number(p.select.value):-1;
for(let fi=0;fi<p.faces.length;fi++){let f=p.faces[fi],role=p.role[fi];if(isolate!==-1&&role!==isolate)continue;let color=mode==='silhouette'?[218,225,238]:mode==='clay'?[195,199,210]:rgb((mode==='style'?p.d.style[f.slot]:p.d.palette[f.slot])||'#8591a5');let normal=dot(f.n,eye)<0?f.n.map(x=>-x):f.n,shade=mode==='silhouette'?1:.58+.42*Math.max(0,dot(normal,light));if(selected&&selected.k===p.k&&selected.role===role&&role>=0)color=[231,170,99];color=color.map(c=>Math.round(c*shade));let low=Infinity,high=-Infinity;for(let i of f.indices){low=Math.min(low,pts[i][1]);high=Math.max(high,pts[i][1])}for(let y=Math.max(0,Math.ceil(low-.5));y<=Math.min(N-1,Math.floor(high-.5));y++){let fy=y+.5,h=[];for(let j=0;j<f.indices.length;j++){let a=pts[f.indices[j]],b=pts[f.indices[(j+1)%f.indices.length]];if((a[1]<=fy&&fy<b[1])||(b[1]<=fy&&fy<a[1])){let t=(fy-a[1])/(b[1]-a[1]);h.push([a[0]+t*(b[0]-a[0]),a[2]+t*(b[2]-a[2])])}}h.sort((a,b)=>a[0]-b[0]);for(let j=0;j+1<h.length;j+=2){let a=h[j],b=h[j+1],w=b[0]-a[0];if(w<1e-10)continue;for(let x=Math.max(0,Math.ceil(a[0]-.5));x<=Math.min(N-1,Math.floor(b[0]-.5));x++){let z=a[1]+(x+.5-a[0])*(b[1]-a[1])/w,i=y*N+x;if(z>zbuf[i]){zbuf[i]=z;p.pick[i]=fi+1;pix[4*i]=color[0];pix[4*i+1]=color[1];pix[4*i+2]=color[2]}}}}}
p.ctx.putImageData(im,0,0)}
function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(()=>{scheduled=false;panels.forEach(render)})}}
function showDetail(){let el=document.getElementById('detail');if(!selected){el.textContent='Ничего не выбрано.';return}let p=panels[selected.k],g=p.d.groups[selected.role],f=p.faces[selected.face];el.textContent=p.d.ref+'\n'+(g?g.role+' → '+g.ref+'\n'+(g.end-g.start)+' полигонов; габариты '+g.size_m.map(x=>x.toFixed(2)).join(' × ')+' м':'Часть: '+p.d.ref)+(f?'\nМатериальная группа: '+f.slot:'')+'\nMesh SHA-256: '+p.d.mesh_sha256}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{let v=b.dataset.view;[yaw,pitch]=v==='front'?[0,0]:v==='side'?[Math.PI/2,0]:v==='rear'?[Math.PI,0]:v==='top'?[0,Math.PI/2-.000001]:[Math.PI/4,.48];schedule()});document.getElementById('zoom').oninput=e=>{zoom=Number(e.target.value);schedule()};document.getElementById('mode').onchange=schedule;document.getElementById('clear').onclick=()=>{selected=null;panels.forEach(p=>{p.select.value='';p.check.checked=false});showDetail();schedule()};schedule();
</script></body></html>
`
