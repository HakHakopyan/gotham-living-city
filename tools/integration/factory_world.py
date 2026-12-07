"""Build a diagnostic world from registered Asset Factory resources, not proxies.

This is an orchestration adapter: GRAC owns geometry, the existing Go author-family
owns offline bakes, and its compiled exporter owns GLB. The adapter only extracts
rigid placements from the authored hierarchy and batches prepared surfaces.
"""
import argparse
import collections
import copy
import hashlib
import json
import math
import os
import struct
import subprocess
import time
from pathlib import Path
from validate_art_direction import validate as validate_art_direction


REQUIRED_MAPS = {"albedo.png", "normal.png", "orm.png", "weather_masks.png", "prepared.json", "catalog.json"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def ref(n):
    return n["id"] + "@" + n["version"]


def rotate(v, q):
    x, y, z = v
    return ((x,y,z),(-y,x,z),(-x,-y,z),(y,-x,z))[q]


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def transform(pos, turn, part, i):
    tr = part["transform"]
    local = add(tr["translation_cm"], tuple(i*x for x in part.get("repeat",{}).get("step_cm",[0,0,0])))
    return add(pos, rotate(local,turn)), (turn+tr.get("quarter_turns",0))%4


def source_index(kit, layout):
    nodes = kit["nodes"]+layout["nodes"]
    index = {ref(n):n for n in nodes}
    require(len(index)==len(nodes), "duplicate source ref")
    return index


def split(kit, layout, policy):
    require(kit["schema"]==2 and kit["units"]=="cm" and layout["schema"]==1 and layout["units"]=="m", "source units/schema")
    require(policy["schema"]==1, "binding schema")
    index = source_index(kit,layout)
    binds=policy["bindings"]
    overrides=policy.get("placement_bindings",{})
    used_overrides=set()
    required={"window","storefront","street_light"}
    require(required<=set(policy["required_kinds"]),"protected factory kinds cannot be disabled")
    required.update(policy["required_kinds"])
    required_refs=set(policy["required_refs"])
    actors={a["id"]:a for a in layout.get("actors",[])}
    lamps=policy["lamp_variants"]
    require(lamps or not layout["lights"], "BLOCKED_ASSET no prepared lamp")
    residue={}; remap={}; slot_cache={}; placements=[]; used=set()

    def slots(r):
        if r in slot_cache: return slot_cache[r]
        n=index[r]; values=set()
        if n["compiler"] in ("box/v1","taper/v1"): values={"surface"}
        elif n["compiler"]=="bevel-box/v1": values={"surface","edge"}
        else:
            require(n["compiler"]=="assembly/v1", "unsupported residual source "+r)
            for p in n["parts"]:
                values.update(p.get("slots",{}).get(s,s) for s in slots(p["ref"]))
        slot_cache[r]=values
        return values

    def remaining(r):
        if r in binds: return None,set()
        if r in remap: return remap[r]
        n=index[r]
        require(n["kind"] not in required and r not in required_refs, "BLOCKED_ASSET unbound module "+r)
        n=copy.deepcopy(n)
        if n["compiler"] in ("box/v1","taper/v1"):
            residue[r]=n;remap[r]=(r,{"surface"});return remap[r]
        require(n["compiler"]=="assembly/v1", "unexpected raw compiler "+r)
        out=[]; active=set()
        for p in n["parts"]:
            child,cs=remaining(p["ref"])
            if child is None:continue
            p["ref"]=child
            if "slots" in p:
                p["slots"]={k:v for k,v in p["slots"].items() if k in cs}
                if not p["slots"]:del p["slots"]
            active.update(p.get("slots",{}).get(s,s) for s in cs)
            out.append(p)
        if not out:
            remap[r]=(None,set());return remap[r]
        n["parts"]=out
        if n!=index[r]:
            n["id"]="factory.residual."+hashlib.sha256(canonical(n)).hexdigest()[:32];n["version"]="1.0.0"
        nr=ref(n);residue[nr]=n;remap[r]=(nr,active);return remap[r]

    def visit(r,pos,turn,parent,path,outer):
        n=index[r]
        if r in binds:
            used.add(r)
            mapped={outer.get(s,s) for s in slots(r)}
            mode="warm" if "warm_windows" in mapped else "cool" if "cool_windows" in mapped else "off"
            if actors.get(parent,{}).get("motion")=="lane":mode="warm"
            light_profile=layout.get("commercial_light_profile")
            if light_profile and mode=="off":
                if n["kind"]=="storefront" and "/front.ground." in path:
                    mode="warm"
                elif n["kind"]=="window" and "cellar" not in r and "/front.ground." not in path:
                    value=int(hashlib.sha256((light_profile["seed"]+parent+path).encode()).hexdigest()[:8],16)%100
                    warm=light_profile["upper_warm_percent"];cool=light_profile["upper_cool_percent"]
                    mode="warm" if value<warm else "cool" if value<warm+cool else "off"
            placement_id=parent+"/"+path
            binding=binds[r]
            if placement_id in overrides:
                override=overrides[placement_id]
                require(override["source_ref"]==r,"placement override source mismatch "+placement_id)
                binding=override["binding"]
                used_overrides.add(placement_id)
            placements.append({"id":placement_id,"parent":parent,"source_ref":r,"binding":binding,"position":[pos[0]/100,pos[2]/100,-pos[1]/100],"quarter_turns":turn,"lighting":mode})
            return
        require(n["kind"] not in required and r not in required_refs,"BLOCKED_ASSET unbound module "+r)
        for p in n.get("parts",[]):
            cm={s:outer.get(p.get("slots",{}).get(s,s),p.get("slots",{}).get(s,s)) for s in slots(p["ref"])}
            for i in range(p.get("repeat",{}).get("count",1)):
                pp,q=transform(pos,turn,p,i)
                visit(p["ref"],pp,q,parent,path+"/"+p["role"]+"."+str(i),cm)

    entities=[]; roots=[];ids=set()
    for e in layout["entities"]:
        require(e["id"] not in ids,"duplicate entity ID");ids.add(e["id"])
        x,y,z=e["position"];q=e.get("quarter_turns",0)
        require(type(q) is int and 0<=q<=3 and all(math.isfinite(v) for v in (x,y,z)),"invalid entity transform")
        visit(e["asset"],(x*100,-z*100,y*100),q,e["id"],"root",{})
        nr,_=remaining(e["asset"])
        if nr is not None:
            en=copy.deepcopy(e);en["asset"]=nr;entities.append(en)
            if nr not in roots:roots.append(nr)
    require(used==set(binds),"unused or missing authored bindings")
    require(used_overrides==set(overrides),"unused placement override")
    for i,position in enumerate(layout["lights"]):
        placements.append({"id":f"factory_lamp_{i}","parent":"street_lights","source_ref":"lamp-placement","binding":lamps[i%len(lamps)],"position":position,"quarter_turns":0,"lighting":"warm","light_offsets_m":lamps[i%len(lamps)]["light_offsets_m"]})
    require(len({p['id'] for p in placements})==len(placements),"duplicate factory placement")
    result=copy.deepcopy(layout);result["entities"]=entities;result["roots"]=roots;result["nodes"]=[]
    return {"schema":2,"units":"cm","nodes":list(residue.values()),"roots":roots}, result, placements


def glb_parts(path):
    raw=Path(path).read_bytes();magic,version,total=struct.unpack_from("<4sII",raw)
    require(magic==b'glTF' and version==2 and total==len(raw),"invalid GLB header")
    length,kind=struct.unpack_from("<I4s",raw,12);require(kind==b'JSON',"missing GLB JSON")
    doc=json.loads(raw[20:20+length]);size,kind=struct.unpack_from("<I4s",raw,20+length)
    require(kind==b'BIN\0' and 28+length+size==len(raw),"invalid GLB binary")
    return doc,raw[28+length:]


def validate_textures(path, expected):
    doc,data=glb_parts(path)
    actual=set()
    for im in doc.get("images",[]):
        bv=doc["bufferViews"][im["bufferView"]];offset=bv.get("byteOffset",0);length=bv["byteLength"]
        require(offset+length<=len(data),"invalid texture range")
        actual.add(hashlib.sha256(data[offset:offset+length]).hexdigest())
    require(actual==set(expected),"BLOCKED_ASSET baked textures missing or changed")
    for mat in doc["materials"]:
        require("baseColorTexture" in mat["pbrMetallicRoughness"] and "metallicRoughnessTexture" in mat["pbrMetallicRoughness"] and "normalTexture" in mat,"unprepared material")
    return len(doc["meshes"])


def validate_geometry(path, prepared):
    doc,data=glb_parts(path)
    def accessor(index, kind, component, count, expected):
        a=doc["accessors"][index];b=doc["bufferViews"][a["bufferView"]]
        start=b.get("byteOffset",0)+a.get("byteOffset",0)
        actual=data[start:start+len(expected)]
        same=actual==expected
        if not same and component==5126 and len(actual)==len(expected):
            same=all(x==y for x,y in zip(struct.unpack("<"+"f"*(len(actual)//4),actual),struct.unpack("<"+"f"*(len(expected)//4),expected)))
        require(a["type"]==kind and a["componentType"]==component and a["count"]==count and b["byteLength"]==len(expected) and same,"prepared geometry/UV/normal mismatch")
    by_name={m["name"]:m for m in doc["meshes"]}
    require(set(by_name)=={s["name"] for s in prepared["surfaces"]},"prepared semantic surfaces mismatch")
    for surface in prepared["surfaces"]:
        m=by_name[surface["name"]];require(len(m["primitives"])==1,"unexpected prepared primitive")
        p=m["primitives"][0];attrs=p["attributes"];v=surface["vertices"]
        pos=b"".join(struct.pack("<3f",x["position_cm"][0]/100,x["position_cm"][2]/100,-x["position_cm"][1]/100) for x in v)
        normals=b"".join(struct.pack("<3f",x["normal"][0],x["normal"][2],-x["normal"][1]) for x in v)
        uv=b"".join(struct.pack("<2f",*x["uv"]) for x in v)
        ind=surface["indices"];accessor(attrs["POSITION"],"VEC3",5126,len(v),pos)
        accessor(attrs["NORMAL"],"VEC3",5126,len(v),normals);accessor(attrs["TEXCOORD_0"],"VEC2",5126,len(v),uv)
        accessor(p["indices"],"SCALAR",5125,len(ind),struct.pack("<"+"I"*len(ind),*ind))


def batch_surfaces(prepared):
    """Merge only surfaces with identical material and glass semantics; no UV/normal recompute."""
    groups={}
    for s in prepared["surfaces"]:
        role=s["name"] if s["name"] in ("glass","sign_face","glass_headlamp","tail_red","display_glazing","display_luminaire") else ("display_interior" if s["name"].startswith("display_interior_") else "opaque")
        k=(s["material"],role)
        dest=groups.setdefault(k,{"name":role,"material":s["material"],"vertices":[],"indices":[]})
        offset=len(dest["vertices"]);dest["vertices"].extend(s["vertices"]);dest["indices"].extend(i+offset for i in s["indices"])
    result=copy.deepcopy(prepared);result["surfaces"]=list(groups.values())
    require(len({s['name'] for s in result['surfaces']})==len(result['surfaces']),"multiple materials per semantic batch; explicit split needed")
    return result


def run(root,exe,*args):
    return subprocess.check_output([str(exe),*map(str,args)],cwd=root,env=dict(os.environ,GOTHAM_ROOT=str(root)),text=True)


def binding_key(b):return b["family"]+":"+b["name"]


def verify_family(root,folder,b,policy):
    inv=read(folder/"resources.json");require(inv["scope"]=="candidate_resources" and inv["release_authorized"] is False,"invalid family inventory")
    asset=inv["assets"].get(b["name"]);require(asset and asset["ref"]==b["ref"],"BLOCKED_ASSET wrong family ref")
    spec=read(root/policy["family_dir"]/b["family"])
    registry=read(root/policy["registry"])
    rows=[a for a in spec["assets"] if a["name"]==b["name"] and a["ref"]==b["ref"]]
    passports=[a for a in registry["assets"] if a["id"]==b["ref"]]
    require(len(rows)==1 and len(passports)==1,"BLOCKED_ASSET missing versioned family member or art passport")
    passport=passports[0]
    require(inv["catalog"]==spec["catalog"]==passport["definition"]["path"] and asset["appearance"]==rows[0]["appearance"]==passport["appearance"]["path"],"BLOCKED_ASSET family/passport source mismatch")
    receipt=read(folder/b["name"]/"baked/receipt.json")
    require(receipt["mesh_sha256"]==asset["mesh_sha256"]==digest(folder/b["name"]/"preview/mesh.json"),"factory mesh digest mismatch")
    require(receipt["appearance_sha256"]==digest(root/asset["appearance"]),"factory appearance stale")
    variant=asset["variants"].get("aged");require(variant is not None,"BLOCKED_ASSET no aged variant")
    base=folder/b["name"]/"baked/aged"
    require(set(variant["files"])==REQUIRED_MAPS and all(digest(base/n)==h for n,h in variant["files"].items()),"BLOCKED_ASSET missing/corrupt bake")
    require(variant["prepared_sha256"]==variant["files"]["prepared.json"]==receipt["variants"]["aged"]["prepared_sha256"],"prepared identity mismatch")
    return asset,variant,base


def build(root,exe,cache,kit_path,layout_path,policy_path,style_path,capture_path,out,raw_cas=None,bake_cas=None):
    started=time.monotonic();root=root.resolve();out=out.resolve();require(out.is_relative_to(root),"output must be inside workspace")
    require(not out.exists(),"new output directory required");out.mkdir(parents=True)
    kit,layout,policy=map(lambda p:read(root/p),(kit_path,layout_path,policy_path))
    validate_art_direction(root,read(root/policy["concept"]),read(root/policy["registry"]))
    raw_cas=raw_cas or cache/"cas";bake_cas=bake_cas or cache/"bake-cas"
    residual,runtime,placements=split(kit,layout,policy)
    groups={binding_key(p["binding"]):p["binding"] for p in placements}
    families={}
    for b in groups.values():families.setdefault(b["family"],[]).append(b["name"])
    sources={str(p):digest(root/p) for p in (kit_path,layout_path,policy_path,style_path,capture_path)}
    for p in (root/"sdk").rglob("*.go"):
        if not p.name.endswith("_test.go"):sources[p.relative_to(root).as_posix()]=digest(p)
    for p in ("sdk/go.mod",policy["registry"],policy["concept"],"tools/integration/factory_world.py","tools/integration/validate_art_direction.py"):sources[p]=digest(root/p)
    if "surface_pack" in layout:
        for p in (layout["surface_pack"]["recipe"],layout["surface_pack"]["producer"],"shaders/stylized_noir.gdshader"):sources[p]=digest(root/p)
    if "cinematic_route" in layout:
        for p in ("city/first_street_world.gd","engine/camera/avenue_route.gd","weather-studio/addons/weather_studio/effects/cinematic_snow.gd","weather-studio/addons/weather_studio/shaders/cinematic_snow.gdshader","weather-studio/addons/weather_studio/core/weather_state.gd","weather-studio/addons/weather_studio/core/surface_weather_memory.gd","weather-studio/addons/weather_studio/core/city_weather.gd","weather-studio/addons/weather_studio/shaders/atmosphere_sky.gdshader","tools/materials/bake_street_light_field.py"):sources[p]=digest(root/p)
    factory=out/"factory";factory.mkdir();resources={};factory_receipts={}
    for request,names in sorted(families.items()):
        req=str(Path(policy["family_dir"])/request);spec=read(root/req);sources[req]=digest(root/req);sources[spec["catalog"]]=digest(root/spec["catalog"])
        for a in spec["assets"]:
            if a["name"] in names:sources[a["appearance"]]=digest(root/a["appearance"])
        folder=factory/Path(request).stem
        factory_receipts[request]=json.loads(run(root,exe,"author-family",req,raw_cas,bake_cas,folder,"aged",4,",".join(sorted(names))))
    for k,b in sorted(groups.items()):
        folder=factory/Path(b["family"]).stem;asset,var,base=verify_family(root,folder,b,policy)
        resource_id="prepared."+var["prepared_sha256"]
        batched=batch_surfaces(read(base/"prepared.json"));prepared_input=factory/(resource_id+".compiled.json");write(prepared_input,batched)
        path=out/(resource_id+".glb");run(root,exe,"grac","export-compiled",prepared_input.relative_to(root),path)
        expected=[var["files"][n] for n in ("albedo.png","normal.png","orm.png")]
        surface_count=validate_textures(path,expected)
        resources[resource_id]={"binding":b,"source_mesh_sha256":asset["mesh_sha256"],"prepared_sha256":var["prepared_sha256"],"glb_sha256":digest(path),"texture_sha256":expected,"surfaces":surface_count,"batch_compiled_sha256":digest(prepared_input),"art_status":"REWORK"}
    lookup={binding_key(v["binding"]):k for k,v in resources.items()}
    for p in placements:p["asset"]=lookup[binding_key(p.pop("binding"))]
    catalog=out/"residual.assets.json";write(catalog,residual)
    plan=json.loads(run(root,exe,"grac","plan",catalog.relative_to(root)));write(out/"residual-plan.json",plan)
    meshes=out/"raw-meshes";report=json.loads(run(root,exe,"grac","build",catalog.relative_to(root),raw_cas,meshes));write(out/"residual-build.json",report)
    for r in residual["roots"]:
        run(root,exe,"grac","export-slots",meshes/(plan["refs"][r]+".mesh.json"),root/style_path,out/(r+".glb"))
    sources[style_path]=digest(root/style_path)
    runtime["factory"]={"schema":1,"scope":"prepared_diagnostic_candidate","resources":resources,"instances":placements,"residual_glbs":{r:digest(out/(r+".glb")) for r in residual["roots"]},"source_hashes":sources,"fallback_allowed":False,"release_authorized":False}
    write(out/"runtime-layout.json",runtime)
    verify(root,out,kit_path,layout_path,policy_path,style_path,capture_path)
    rec={"schema":1,"status":"TECHNICAL_PASS_ART_REWORK","prepared_resources":len(resources),"prepared_instances":len(placements),"by_source_ref":dict(collections.Counter(p["source_ref"] for p in placements)),"residual_roots":len(residual["roots"]),"residual_entities":len(runtime["entities"]),"source_hashes":sources,"layout_sha256":digest(out/"runtime-layout.json"),"factory_receipts":factory_receipts,"residual_stats":report["first"],"wall_seconds":round(time.monotonic()-started,3),"release_authorized":False}
    write(out/"factory-world-receipt.json",rec);print(json.dumps(rec,ensure_ascii=False))


def verify(root,out,kit_path,layout_path,policy_path,style_path,capture_path):
    runtime=read(out/"runtime-layout.json");meta=runtime["factory"];policy=read(root/policy_path)
    validate_art_direction(root,read(root/policy["concept"]),read(root/policy["registry"]))
    require(meta["schema"]==1 and meta["fallback_allowed"] is False and meta["release_authorized"] is False,"invalid factory contract")
    require(all(digest(root/p)==h for p,h in meta["source_hashes"].items()),"stale factory source")
    essential={kit_path,layout_path,policy_path,"sdk/go.mod",policy["registry"],policy["concept"],"tools/integration/factory_world.py","tools/integration/validate_art_direction.py",style_path,capture_path}
    essential.update(p.relative_to(root).as_posix() for p in (root/"sdk").rglob("*.go") if not p.name.endswith("_test.go"))
    if "surface_pack" in runtime:
        pack=runtime["surface_pack"]
        essential.update((pack["recipe"],pack["producer"],"shaders/stylized_noir.gdshader"))
        require(digest(root/pack["recipe"])==pack["recipe_sha256"] and digest(root/pack["producer"])==pack["producer_sha256"],"stale surface pack recipe")
    if "cinematic_route" in runtime:
        essential.update(("city/first_street_world.gd","engine/camera/avenue_route.gd","weather-studio/addons/weather_studio/effects/cinematic_snow.gd","weather-studio/addons/weather_studio/shaders/cinematic_snow.gdshader","weather-studio/addons/weather_studio/core/weather_state.gd","weather-studio/addons/weather_studio/core/surface_weather_memory.gd","weather-studio/addons/weather_studio/core/city_weather.gd","weather-studio/addons/weather_studio/shaders/atmosphere_sky.gdshader","tools/materials/bake_street_light_field.py"))
    for v in meta["resources"].values():
        b=v["binding"];req=str(Path(policy["family_dir"])/b["family"]);spec=read(root/req);essential.update((req,spec["catalog"]))
        a=next(x for x in spec["assets"] if x["name"]==b["name"] and x["ref"]==b["ref"]);essential.add(a["appearance"])
    require(set(meta["source_hashes"])==essential,"incomplete factory source identity")
    residual,expected,placements=split(read(root/kit_path),read(root/layout_path),read(root/policy_path))
    require(read(out/"residual.assets.json")==residual,"residual catalog changed")
    require({k:v for k,v in runtime.items() if k!="factory"}==expected,"runtime placement changed")
    resources=meta["resources"];lookup={binding_key(v["binding"]):k for k,v in resources.items()}
    require(len(lookup)==len(resources),"duplicate prepared binding")
    for p in placements:
        k=binding_key(p.pop("binding"));require(k in lookup,"BLOCKED_ASSET missing prepared resource");p["asset"]=lookup[k]
    require(placements==meta["instances"],"factory placement mismatch")
    require(set(resources)=={p["asset"] for p in placements},"unreferenced or missing factory resource")
    for k,v in resources.items():
        require(k=="prepared."+v["prepared_sha256"],"invalid prepared resource ID")
        p=out/(k+".glb");require(p.is_file() and digest(p)==v["glb_sha256"],"BLOCKED_ASSET missing/corrupt GLB "+k)
        require(validate_textures(p,v["texture_sha256"])==v["surfaces"],"invalid prepared surfaces")
        folder=out/"factory"/Path(v["binding"]["family"]).stem
        asset,var,base=verify_family(root,folder,v["binding"],policy)
        compiled=out/"factory"/(k+".compiled.json")
        derived=batch_surfaces(read(base/"prepared.json"))
        require(digest(compiled)==v["batch_compiled_sha256"] and read(compiled)==derived,"batched prepared data changed")
        validate_geometry(p,derived)
        require(asset["mesh_sha256"]==v["source_mesh_sha256"] and var["prepared_sha256"]==v["prepared_sha256"] and v["texture_sha256"]==[var["files"][n] for n in ("albedo.png","normal.png","orm.png")],"prepared provenance mismatch")
    for r in residual["roots"]:require((out/(r+".glb")).is_file() and digest(out/(r+".glb"))==meta["residual_glbs"][r],"missing or corrupt residual GLB")
    print("FACTORY_WORLD_PASS: "+str(len(placements))+" exact prepared placements, no fallback")


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["build","verify"]);p.add_argument("--root",type=Path,required=True);p.add_argument("--sdk",type=Path);p.add_argument("--cache",type=Path);p.add_argument("--raw-cas",type=Path);p.add_argument("--bake-cas",type=Path);p.add_argument("--kit",required=True);p.add_argument("--layout",required=True);p.add_argument("--policy",required=True);p.add_argument("--style",required=True);p.add_argument("--capture",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.command=="build":build(a.root,a.sdk,a.cache,a.kit,a.layout,a.policy,a.style,a.capture,a.out,a.raw_cas,a.bake_cas)
    else:verify(a.root,a.out,a.kit,a.layout,a.policy,a.style,a.capture)


if __name__=="__main__":main()
