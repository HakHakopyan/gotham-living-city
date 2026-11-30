"""Compare actual legacy and GRAC GLB surface attributes and reference images.

Diagnostic only; no visual acceptance and no implicit pixel threshold.
"""
import collections
import hashlib
import json
import math
import struct
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

ROOT=Path(__file__).resolve().parents[2]
SLOTS={"Masonry","Stone","Roof","Metal","WarmWindows","CoolWindows","UnlitWindows"}
COMP={5121:("B",1),5123:("H",2),5125:("I",4),5126:("f",4)}
TYPES={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def load(path):
    data=path.read_bytes()
    require(len(data)>=28 and struct.unpack_from("<4sII",data)==(b"glTF",2,len(data)),"invalid GLB header")
    n,kind=struct.unpack_from("<I4s",data,12)
    require(kind==b"JSON" and n<=len(data)-28,"invalid JSON chunk")
    doc=json.loads(data[20:20+n])
    offset=20+n
    size,kind=struct.unpack_from("<I4s",data,offset)
    require(kind==b"BIN\0" and offset+8+size==len(data),"invalid BIN chunk")
    binary=data[offset+8:]
    require(len(doc["buffers"])==1 and "uri" not in doc["buffers"][0],"external buffers")
    def view(i):
        v=doc["bufferViews"][i];start=v.get("byteOffset",0);length=v["byteLength"]
        require(v["buffer"]==0 and 0<=start<=start+length<=len(binary),"invalid buffer view")
        return v,binary[start:start+length]
    def accessor(i):
        a=doc["accessors"][i];v,b=view(a["bufferView"])
        require(not a.get("sparse") and not a.get("normalized"),"unsupported accessor")
        code,width=COMP[a["componentType"]];count=TYPES[a["type"]]
        step=v.get("byteStride",width*count);off=a.get("byteOffset",0)
        require(0<a["count"]<=1200000 and step>=width*count and off>=0 and off+(a["count"]-1)*step+width*count<=len(b),"bad accessor bounds")
        return [struct.unpack_from("<"+code*count,b,off+j*step) for j in range(a["count"])]
    def image_digest(i):
        im=doc["images"][i];require("uri" not in im,"external texture")
        _,b=view(im["bufferView"])
        return hashlib.sha256(b).hexdigest()
    def normalize_material(v,key=None):
        if isinstance(v,dict):
            out={}
            for k,x in v.items():
                if k=="index" and key and key.endswith("Texture"):
                    t=doc["textures"][x];sampler=t.get("sampler")
                    out[k]={"image":image_digest(t["source"]),"sampler":doc.get("samplers",[])[sampler] if sampler is not None else None}
                else: out[k]=normalize_material(x,k)
            return out
        if isinstance(v,list):return [normalize_material(x,key) for x in v]
        return v
    materials={m["name"]:normalize_material(m) for m in doc["materials"]}
    groups={}
    for node in doc["nodes"]:
        if "mesh" not in node:continue
        name=node["name"];require(name in SLOTS and name not in groups,"unexpected mesh group")
        tris=0;area=0.0;attrs=set();bounds=[None,None]
        used=set()
        for p in doc["meshes"][node["mesh"]]["primitives"]:
            require(p.get("mode",4)==4,"not triangles")
            used.add(doc["materials"][p["material"]]["name"])
            a=p["attributes"];require({"POSITION","NORMAL","TEXCOORD_0"}<=set(a),"missing geometry attributes")
            positions,normals,uv=(accessor(a[k]) for k in ("POSITION","NORMAL","TEXCOORD_0"))
            require(len(positions)==len(normals)==len(uv),"attribute count mismatch")
            # Quantized positions/normals/UV tuples independent of vertex/index ordering.
            for xyz,n,tex in zip(positions,normals,uv):
                require(all(math.isfinite(x) for x in xyz+n+tex),"nonfinite mesh attribute")
                attrs.add(tuple(round(x,5) for x in xyz+n+tex))
                if bounds[0] is None:bounds=[list(xyz),list(xyz)]
                else:
                    bounds=[list(map(min,zip(bounds[0],xyz))),list(map(max,zip(bounds[1],xyz)))]
            indices=[x[0] for x in accessor(p["indices"])] if "indices" in p else list(range(len(positions)))
            require(len(indices)%3==0 and all(0<=i<len(positions) for i in indices),"invalid indices")
            tris+=len(indices)//3
            for i in range(0,len(indices),3):
                x,y,z=(positions[j] for j in indices[i:i+3]);u=[b-a for a,b in zip(x,y)];v=[b-a for a,b in zip(x,z)]
                area+=.5*math.sqrt(sum((u[j]*v[(j+1)%3]-u[(j+1)%3]*v[j])**2 for j in range(3)))
        groups[name]={"triangles":tris,"area":area,"attributes":attrs,"bounds":bounds,"materials":sorted(used),
                      "transform":{k:node[k] for k in ("matrix","translation","rotation","scale") if k in node}}
    require(set(groups)==SLOTS,"incomplete mesh groups")
    return {"sha256":hashlib.sha256(data).hexdigest(),"size":len(data),"groups":groups,"materials":materials}

def compare_glb(a,b):
    rows={}
    for name in sorted(SLOTS):
        x,y=a["groups"][name],b["groups"][name]
        rows[name]={"legacy_triangles":x["triangles"],"grac_triangles":y["triangles"],
                    "legacy_unique_attributes":len(x["attributes"]),"grac_unique_attributes":len(y["attributes"]),
                    "missing_attributes":len(x["attributes"]-y["attributes"]),"extra_attributes":len(y["attributes"]-x["attributes"]),
                    "area_delta_m2":abs(x["area"]-y["area"]),"bounds_max_delta_m":max(abs(c-d) for u,v in zip(x["bounds"],y["bounds"]) for c,d in zip(u,v)),
                    "materials_equal":x["materials"]==y["materials"],"transforms_equal":x["transform"]==y["transform"]}
    return {"legacy_sha256":a["sha256"],"grac_sha256":b["sha256"],"legacy_bytes":a["size"],"grac_bytes":b["size"],"materials_and_texture_bytes_equal":a["materials"]==b["materials"],"groups":rows}

def frames(old,new):
    report={}
    for name in ("day.png","day_2.png","day_3.png","night.png","night_2.png","night_3.png"):
        with Image.open(old/name) as a, Image.open(new/name) as b:
            require(a.size==b.size==(720,960),"unexpected frame size")
            d=ImageChops.difference(a.convert("RGB"),b.convert("RGB"));s=ImageStat.Stat(d)
            report[name]={"mean_abs_rgb":s.mean,"rms_rgb":s.rms,"max_abs_rgb":[p[1] for p in d.getextrema()],
                          "identical_pixels":d.getbbox() is None}
    return report

if __name__=="__main__":
    a=load(ROOT/"assets/generated/old_01.glb");b=load(ROOT/"build/grac-blender/old_01.glb")
    result={"schema":1,"scope":"diagnostic_only","execution_authorized_for_release":False,"glb":compare_glb(a,b),
            "frames":frames(ROOT/"build/artwork",ROOT/"build/grac-blender/reference"),
            "note":"Actual attributes and frame differences; visual and release approval remain separate. Triangulation order may differ."}
    print(json.dumps(result,sort_keys=True))
