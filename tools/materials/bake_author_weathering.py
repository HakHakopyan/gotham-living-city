"""Material Studio: deterministic offline wear atlas on exact GRAC polygon faces.
No model regeneration; convex planar inputs only. Mask channels R wear/G dirt/
B patina/A contact proxy. AO proxy is baked into color, not true ray-traced AO.
"""
import argparse
import base64
from concurrent.futures import ProcessPoolExecutor
import hashlib
import io
import json
import math
import os
import sys
import time
from pathlib import Path
from PIL import Image, ImageDraw
from author_bake_cache import cached_bake

TILE=48
PAD=2
MAX_FACES=1024

def sha(data):
    return hashlib.sha256(data).hexdigest()

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit(a):
    length=math.sqrt(dot(a,a))
    if length<1e-8:
        raise ValueError("degenerate polygon")
    return tuple(x/length for x in a)

def clamp(v):
    return max(0.,min(1.,v))

def mix(a,b,t):
    return a+(b-a)*t

def rgb(s):
    if not isinstance(s,str) or len(s)!=7 or s[0]!="#":
        raise ValueError("invalid color")
    return tuple(int(s[i:i+2],16) for i in (1,3,5))

def encode(im):
    stream=io.BytesIO()
    im.save(stream,format="PNG",compress_level=6)
    return stream.getvalue()

def basis(points):
    normal=unit(cross(sub(points[1],points[0]),sub(points[2],points[0])))
    if any(abs(dot(sub(p,points[0]),normal))>1e-5 for p in points):
        raise ValueError("nonplanar face")
    tangent=unit(sub(points[1],points[0]))
    bitangent=unit(cross(normal,tangent))
    uv=[(dot(p,tangent),dot(p,bitangent)) for p in points]
    if any((uv[(i+1)%len(uv)][0]-p[0])*(uv[(i+2)%len(uv)][1]-uv[(i+1)%len(uv)][1])-(uv[(i+1)%len(uv)][1]-p[1])*(uv[(i+2)%len(uv)][0]-uv[(i+1)%len(uv)][0])<-1e-7 for i,p in enumerate(uv)):
        raise ValueError("nonconvex face")
    lo=(min(p[0] for p in uv),min(p[1] for p in uv))
    hi=(max(p[0] for p in uv),max(p[1] for p in uv))
    if min(hi[i]-lo[i] for i in range(2))<1e-8:
        raise ValueError("collapsed UV")
    return normal,tangent,bitangent,uv,lo,hi

def noise(x,y,seed):
    # Coherent broad and narrow variation; all coordinates in cm.
    return .5+.25*math.sin(x*.071+y*.041+seed)+.25*math.sin(x*.019-y*.103+seed*.63)

def detail_fields(u,v,world,edge,mat,edge_slot,seed,vertical=True):
    """Bounded centimetre-scale coating damage and runoff; no screen noise.
    Return localized scratch, chipped coating and vertical stain intensities.
    The existing atlas resolution limits fine scratches on large faces.
    """
    scratch_strength=mat.get("scratch",0.)
    chip_strength=mat.get("chip",0.)
    runoff_strength=mat.get("runoff",0.)
    if not (scratch_strength or chip_strength or runoff_strength):
        return 0.,0.,0.
    x,y,z=world
    # Short, interrupted, slightly diagonal marks in the local face plane.
    a=u+.24*v
    b=v-.24*u
    band=math.floor(a/5.)
    shift=2.*math.sin(band*9.137+seed)
    line=abs((a+shift+2.5)%5.-2.5)
    gate=clamp((noise(b*.55,band*17.,seed+31)-.47)*3.2)
    scratch=scratch_strength*max(0.,1.-line/.85)*gate
    # Broken paint along existing convex bevels and adjacent boundaries.
    edge_gate=1. if edge_slot else math.exp(-edge/max(mat["edge_width_cm"],.1))
    patch=clamp((noise(x*1.7+y*2.1,z*1.9,seed+43)-.53)*3.7)
    chip=chip_strength*edge_gate*patch
    # Gravity-oriented irregular vertical streaks on vertical surfaces only.
    lateral=x+y*.37
    narrow=clamp((noise(lateral*2.7,z*.035,seed+53)-.62)*4.0)
    fade=clamp(noise(lateral*.12,z*.10,seed+63)*1.5)
    runoff=runoff_strength*narrow*fade if vertical else 0.
    return scratch,chip,runoff

def pixel(u,v,poly,world,mat,edge_slot,seed,aged,vertical=True):
    distances=[]
    for i,a in enumerate(poly):
        b=poly[(i+1)%len(poly)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        distances.append(abs(dx*(v-a[1])-dy*(u-a[0]))/max(math.hypot(dx,dy),1e-8))
    edge=min(distances)
    x,y,z=world
    broad=noise(x+y*.37,z,seed)
    grain=noise(x*3.1+y*2.7,z*3.8,seed+7)
    streak=noise(x*2.4+y*.91,z*.12,seed+21)
    # Distinct causes: lower-zone dirt, convex bevels/touch, sheltered contact,
    # gravity-aligned streaks. No random white speckle over all surfaces.
    near_edge=math.exp(-edge/max(mat["edge_width_cm"],.1))
    wear=clamp(mat["edge_wear"]*(.38+.62*grain)*(1. if edge_slot else near_edge*.35)+mat["touch_wear"]*(.58+.42*broad))
    dirt=clamp(mat["dirt"]*(.6*math.exp(-max(z,0)/65)+.4*streak*streak))
    patina=clamp(mat["patina"]*broad*(.35+.65*streak)*(1-.7*wear))
    contact=clamp(mat["contact"]*near_edge*(1-wear))
    scratch,chip,runoff=detail_fields(u,v,world,edge,mat,edge_slot,seed,vertical) if aged else (0.,0.,0.)
    wear=clamp(wear+(1-wear)*max(scratch,chip))
    dirt=clamp(dirt+(1-dirt)*runoff)
    if not aged:
        wear=dirt=patina=contact=0.
    color=rgb(mat["color"])
    worn=rgb(mat["worn_color"])
    oxide=rgb(mat["patina_color"])
    color=tuple(round(max(0,min(255,mix(mix(c,w,wear),p,patina)*(1-.38*dirt-.19*contact)*(1+.045*(grain-.5))))) for c,w,p in zip(color,worn,oxide))
    rough=clamp(mat["roughness"]+.24*dirt+.17*patina-.25*wear+.12*chip-.08*scratch)
    metal=clamp(mat["metallic"]+(1-mat["metallic"])*wear*mat["expose_metal"])
    # Subtle tangent-space relief, not geometry damage or true AO.
    strength=mat["relief"]*(1+.4*dirt)+.16*chip+.10*scratch
    nx=strength*(noise(x*5+y,z*5,seed)-.5)
    ny=strength*(noise(x*5+y+1,z*5+2,seed)-.5)
    normal=unit((nx,ny,1.))
    return color,tuple(round((q*.5+.5)*255) for q in normal),(255,round(rough*255),round(metal*255)),tuple(round(q*255) for q in (wear,dirt,patina,contact))

def bake(mesh,appearance,out,aged,timing=None):
    raster_started=time.perf_counter()
    if mesh.get("schema")!=2 or appearance.get("schema")!=1:
        raise ValueError("unsupported schema")
    faces=mesh["faces"]
    verts=mesh["vertices_cm"]
    materials=appearance["materials"]
    if not 0<len(faces)<=MAX_FACES:
        raise ValueError("select a bounded subassembly")
    if set(f["slot"] for f in faces)-set(materials):
        raise ValueError("unbound semantic material slot")
    cols=math.ceil(math.sqrt(len(faces)))
    side=cols*TILE
    maps=[Image.new(mode,(side,side)) for mode in ("RGB","RGB","RGB","RGBA")]
    pixels=[im.load() for im in maps]
    surfaces={}
    for i,f in enumerate(faces):
        points=[tuple(verts[j]) for j in f["indices"]]
        normal,t,b,poly,lo,hi=basis(points)
        width,height=hi[0]-lo[0],hi[1]-lo[1]
        origin=dot(points[0],normal)
        slot=f["slot"]
        mat=dict(materials[slot])
        age=clamp(appearance.get("age_years",35)/35.)
        for coefficient in ("edge_wear","touch_wear","dirt","patina","contact","scratch","chip","runoff"):
            mat[coefficient]=mat.get(coefficient,0.)*age
        seed=int(sha((str(appearance["seed"])+":"+slot+":"+str(i)).encode())[:8],16)%10000/99.
        ox,oy=i%cols*TILE,i//cols*TILE
        for py in range(TILE):
            for px in range(TILE):
                # Extend texel gutter to prevent neighboring atlas bleed at base mip.
                fu=clamp((px-PAD)/(TILE-2*PAD-1))
                fv=clamp((py-PAD)/(TILE-2*PAD-1))
                u=lo[0]+width*fu
                v=hi[1]-height*fv
                world=tuple(t[j]*u+b[j]*v+normal[j]*origin for j in range(3))
                values=pixel(u,v,poly,world,mat,slot.endswith("_edge"),seed,aged,abs(normal[2])<.7)
                for target,value in zip(pixels,values):
                    target[ox+px,oy+py]=value
        s=surfaces.setdefault(slot,{"name":slot,"material":slot,"vertices":[],"indices":[]})
        start=len(s["vertices"])
        for p,(u,v) in zip(points,poly):
            tex=[(ox+PAD+.5+(u-lo[0])/width*(TILE-2*PAD-1))/side,(oy+PAD+.5+(hi[1]-v)/height*(TILE-2*PAD-1))/side]
            s["vertices"].append({"position_cm":p,"normal":normal,"uv":tex})
        for j in range(1,len(points)-1):
            s["indices"] += [start,start+j,start+j+1]
    if timing is not None:
        timing["raster_and_uv_ms"]=round((time.perf_counter()-raster_started)*1000)
    encode_started=time.perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    names=("albedo","normal","orm","weather_masks")
    data={name:encode(im) for name,im in zip(names,maps)}
    for name,value in data.items():
        (out/(name+".png")).write_bytes(value)
    prepared={"schema":1,"units":"cm","surfaces":list(surfaces.values()),"materials":{},"textures":{}}
    tex_ids={name:"tex."+sha(data[name]) for name in names[:3]}
    mat_key="author."+sha("".join(tex_ids.values()).encode())
    for slot in surfaces:
        surfaces[slot]["material"]=mat_key
    prepared["materials"][mat_key]={"base_color_linear":[1,1,1,1],"metallic":1,"roughness":1,"base_texture":tex_ids["albedo"],"normal_texture":tex_ids["normal"],"normal_scale":.7,"metallic_roughness_texture":tex_ids["orm"],"emissive_linear":[0,0,0]}
    for name in names[:3]:
        prepared["textures"][tex_ids[name]]={"mime":"image/png","data":base64.b64encode(data[name]).decode()}
    (out/"prepared.json").write_text(json.dumps(prepared,separators=(",",":"))+"\n")
    if timing is not None:
        timing["encode_and_prepare_ms"]=round((time.perf_counter()-encode_started)*1000)
    return {"faces":len(faces),"atlas_size":side,"aged":aged,"maps":{n:sha(b) for n,b in data.items()}}

def inspector(mesh,out,records):
    # The same atlas bytes used by prepared GLB; click or choose a polygon.
    faces=mesh["faces"]
    cols=math.ceil(math.sqrt(len(faces)))
    tiles=[]
    for i,f in enumerate(faces):
        tiles.append({"index":i,"slot":f["slot"]})
    data={"tiles":tiles,"tile":TILE,"cols":cols,"images":{}}
    for mode in ("clean","aged"):
        p=out/mode
        data["images"][mode]={n:base64.b64encode((p/(n+".png")).read_bytes()).decode() for n in ("albedo","normal","orm","weather_masks")}
    # Local HTML, no network/third-party code; show exact extracted tiles.
    doc="""<!doctype html><html><meta charset="utf-8"><title>GRAC surface inspector</title><style>body{background:#18243b;color:#ecedf3;font:16px system-ui;margin:28px}select,button{padding:9px;max-width:95%}canvas{width:192px;height:192px;image-rendering:pixelated;background:#26344a}.grid{display:flex;flex-wrap:wrap;gap:14px}small{display:block;color:#a6b0c5}</style><h1>Asset Authoring v2 · surface maps</h1><p>Actual baked atlas tiles · select a face or semantic zone. Clean and worn share geometry.</p><label>Face <select id="face"></select></label> <label>Channel <select id="channel"><option>albedo</option><option>normal</option><option>orm</option><option>wear</option><option>dirt</option><option>patina</option><option>contact</option></select></label><div class="grid"><section><h2>Clean</h2><canvas id="clean" width="48" height="48"></canvas></section><section><h2>Aged</h2><canvas id="aged" width="48" height="48"></canvas></section></div><small>Contact is a local proxy, not ray-traced ambient occlusion. Mask channels are inspection sidecars; wear is baked into the standard PBR maps.</small><script id="payload" type="application/json">__PAYLOAD__</script><script>const data=JSON.parse(document.getElementById('payload').textContent);const face=document.getElementById('face'),channel=document.getElementById('channel');for(const t of data.tiles){face.add(new Option(t.index+' · '+t.slot,t.index));}let images={};for(const [mode,entries] of Object.entries(data.images)){images[mode]={};for(const [n,b] of Object.entries(entries)){let im=new Image();im.onload=render;im.src='data:image/png;base64,'+b;images[mode][n]=im;}}function render(){const i=Number(face.value),ch=channel.value,k=['wear','dirt','patina','contact'].indexOf(ch),name=k<0?ch:'weather_masks';for(const mode of ['clean','aged']){let im=images[mode]?.[name];if(!im||!im.complete||!im.naturalWidth)continue;let ctx=document.getElementById(mode).getContext('2d',{willReadFrequently:true});ctx.clearRect(0,0,48,48);if(k<0){ctx.drawImage(im,(i%data.cols)*48,Math.floor(i/data.cols)*48,48,48,0,0,48,48);}else{let c=document.createElement('canvas');c.width=c.height=48;let x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,(i%data.cols)*48,Math.floor(i/data.cols)*48,48,48,0,0,48,48);let p=x.getImageData(0,0,48,48);for(let j=0;j<p.data.length;j+=4){let v=p.data[j+k];p.data[j]=p.data[j+1]=p.data[j+2]=v;p.data[j+3]=255;}ctx.putImageData(p,0,0);}}}face.onchange=channel.onchange=render;</script>"""
    # Canvas premultiplication would destroy RGB where contact mask alpha is zero.
    # Convert every mask channel to its own opaque RGB image before browser use.
    for mode in ("clean","aged"):
        masks=Image.open(out/mode/"weather_masks.png")
        for idx,name in enumerate(("wear","dirt","patina","contact")):
            data["images"][mode][name]=base64.b64encode(encode(masks.getchannel(idx).convert("RGB"))).decode()
        del data["images"][mode]["weather_masks"]
    doc=doc.replace("name=k<0?ch:'weather_masks'","name=ch").replace("if(k<0){ctx.drawImage","if(true){ctx.drawImage")
    payload=json.dumps(data,separators=(",",":")).replace("<","\\u003c")
    (out/"surface-inspector.html").write_text(doc.replace("__PAYLOAD__",payload))
    # Representative face per semantic zone, magnified for review.
    slots={}
    for i,f in enumerate(faces):
        slots.setdefault(f["slot"],i)
    names=list(slots)
    sheet=Image.new("RGB",(900,100+len(names)*112),"#18243b")
    d=ImageDraw.Draw(sheet)
    for j,title in enumerate(("clean","aged","wear","dirt","patina","contact")):
        d.text((170+j*118,15),title,fill="white")
    a=Image.open(out/"clean/albedo.png")
    b=Image.open(out/"aged/albedo.png")
    m=Image.open(out/"aged/weather_masks.png")
    for row,name in enumerate(names):
        i=slots[name];x,y=i%cols*TILE,i//cols*TILE
        box=(x,y,x+TILE,y+TILE)
        d.text((10,65+row*112),name,fill="white")
        for j,im in enumerate([a,b,*[m.getchannel(k) for k in range(4)]]):
            sheet.paste(im.crop(box).convert("RGB").resize((96,96),Image.Resampling.NEAREST),(170+j*118,45+row*112))
    sheet.save(out/"material-zones.png")

def produce_variant(mesh_bytes,appearance_bytes,out,mode,cache):
    started=time.perf_counter()
    if cache:
        record,receipt=cached_bake(mesh_bytes,appearance_bytes,out,mode=="aged",cache,bake)
    else:
        record=bake(json.loads(mesh_bytes),json.loads(appearance_bytes),out,mode=="aged")
        receipt={"status":"UNCACHED"}
    return mode,record,receipt,round((time.perf_counter()-started)*1000)

def main():
    parser=argparse.ArgumentParser(description="Produce only requested immutable material variants.")
    parser.add_argument("mesh",type=Path)
    parser.add_argument("appearance",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--variant",choices=("clean","aged"),action="append")
    parser.add_argument("--workers",type=int,choices=(1,2),default=1)
    parser.add_argument("--no-review",action="store_true")
    args=parser.parse_args()
    mesh_path,ap_path,out=args.mesh,args.appearance,args.output
    requested=args.variant or ["clean","aged"]
    if len(set(requested))!=len(requested):
        parser.error("duplicate variant")
    started=time.perf_counter()
    mesh_bytes=mesh_path.read_bytes()
    appearance_bytes=ap_path.read_bytes()
    mesh=json.loads(mesh_bytes)
    ap=json.loads(appearance_bytes)
    if not isinstance(ap.get("seed"),int) or not 0<=ap["seed"]<=2147483647:
        raise ValueError("invalid seed")
    if not isinstance(ap.get("age_years"),(int,float)) or not 0<=ap["age_years"]<=200:
        raise ValueError("invalid age")
    for slot,m in ap["materials"].items():
        for key in ("edge_wear","touch_wear","dirt","patina","contact","relief","roughness","metallic","expose_metal"):
            if not isinstance(m.get(key),(int,float)) or not 0<=m[key]<=1:
                raise ValueError("invalid weathering coefficient "+slot+"/"+key)
        for key in ("scratch","chip","runoff"):
            if not isinstance(m.get(key,0),(int,float)) or not 0<=m.get(key,0)<=1:
                raise ValueError("invalid detail coefficient "+slot+"/"+key)
        if not 0<m.get("edge_width_cm",0)<=20:
            raise ValueError("invalid edge width")
        for key in ("color","worn_color","patina_color"):
            rgb(m[key])
    out.mkdir(exist_ok=False,parents=True)
    cache=os.environ.get("GOTHAM_AUTHOR_BAKE_CAS")
    records={}
    cache_records={}
    timings={}
    workers=min(args.workers,len(requested))
    tasks=[(mesh_bytes,appearance_bytes,out/mode,mode,cache) for mode in requested]
    if workers==1:
        results=[produce_variant(*task) for task in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            jobs=[pool.submit(produce_variant,*task) for task in tasks]
            results=[job.result() for job in jobs]
    for mode,record,receipt,elapsed in results:
        records[mode]=record
        cache_records[mode]=receipt
        timings[mode]=elapsed
    if set(requested)=={"clean","aged"} and records["clean"]["maps"]["albedo"]==records["aged"]["maps"]["albedo"] and ap["age_years"]>0:
        raise ValueError("weathering did not change albedo")
    # Use the existing prepared GRAC leaf and assembly contract; content IDs
    # prevent different atlases from conflicting in a later recursive assembly.
    inputs=out/"prepared-input"
    inputs.mkdir()
    kind=ap.get("kind","storefront")
    if kind not in ("storefront","window"):
        raise ValueError("unsupported prepared library kind")
    for mode in requested:
        raw=(out/mode/"prepared.json").read_bytes()
        digest=sha(raw)
        (inputs/(digest+".json")).write_bytes(raw)
        leaf="noir.author."+mode+".leaf."+digest
        assembly="noir.author."+mode+".assembly."+digest
        catalog={"schema":2,"units":"cm","nodes":[
            {"id":leaf,"version":"1.0.0","kind":kind,"compiler":"prepared/"+digest,"output":"prepared","parameters":{}},
            {"id":assembly,"version":"1.0.0","kind":kind,"compiler":"prepared-assembly/v1","output":"prepared","parameters":{},"parts":[{"role":"entry","ref":leaf+"@1.0.0","transform":{"translation_cm":[0,0,0]}}]}],
            "roots":[assembly+"@1.0.0"]}
        (out/mode/"catalog.json").write_text(json.dumps(catalog,indent=2)+"\n")
        records[mode]["prepared_sha256"]=digest
        records[mode]["prepared_ref"]=assembly+"@1.0.0"
    review_started=time.perf_counter()
    if not args.no_review and set(requested)=={"clean","aged"}:
        # Actual baked atlas preview (not Godot render).
        sheet=Image.new("RGB",(1024,560),"#18243b")
        draw=ImageDraw.Draw(sheet)
        for i,mode in enumerate(("clean","aged")):
            draw.text((i*512+12,12),mode+" / baked albedo",fill="white")
            im=Image.open(out/mode/"albedo.png").convert("RGB")
            im.thumbnail((500,500))
            sheet.paste(im,(i*512+6,34))
        sheet.save(out/"baked-comparison.png")
        inspector(mesh,out,records)
    (out/"receipt.json").write_text(json.dumps({"schema":1,"scope":"authoring_v2_offline","mesh_sha256":sha(mesh_bytes),"appearance_sha256":sha(appearance_bytes),"variants":records,"cache":cache_records,"timing":{"variant_ms":timings,"review_ms":round((time.perf_counter()-review_started)*1000),"wall_ms":round((time.perf_counter()-started)*1000),"workers":workers},"limitations":"Convex planar faces, per-face atlas, baked contact proxy not ray-traced AO; mip gutters only at base level; not runtime adoption."},indent=2)+"\n")
if __name__=="__main__":
    main()
