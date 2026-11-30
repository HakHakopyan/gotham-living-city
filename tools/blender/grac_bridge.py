"""GRAC Mesh IR v2 -> S01 Blender material/export/render adapter."""
import json
import os
import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_old_01 import prepare_model,export_model,reference_render,write_manifest,catalog
SLOTS={"masonry":"Masonry","stone":"Stone","roof":"Roof","metal":"Metal",
       "warm_windows":"WarmWindows","cool_windows":"CoolWindows","unlit_windows":"UnlitWindows"}
OUT=ROOT/"build/grac-blender"

def mesh_groups(path):
    mesh=json.loads(path.read_text())
    if mesh.get("schema")!=2 or len(mesh["vertices_cm"])>1200000 or len(mesh["faces"])>1000000:
        raise ValueError("invalid centimetre mesh contract")
    vertices=mesh["vertices_cm"]
    groups={}
    for face in mesh["faces"]:
        name=SLOTS[face["slot"]]
        verts,faces,remap=groups.setdefault(name,([],[],{}))
        out=[]
        for i in face["indices"]:
            if type(i) is not int or not 0<=i<len(vertices):
                raise ValueError("invalid mesh index")
            if i not in remap:
                remap[i]=len(verts)
                verts.append(tuple(x/100 for x in vertices[i]))
            out.append(remap[i])
        faces.append(tuple(out))
    if set(groups)!=set(SLOTS.values()):
        raise ValueError("unexpected material group inventory")
    return {name:(v,f) for name,(v,f,_) in groups.items()}

def main():
    mode=os.environ.get("GOTHAM_GRAC_PHASE")
    if mode=="build":
        path=Path(os.environ["GOTHAM_GRAC_MESH"])
        out=ROOT/"assets/generated"
        art=ROOT/"build/artwork"
        out.mkdir(parents=True,exist_ok=True)
        model,mats=prepare_model(mesh_groups(path))
        target=out/"old_01.glb"
        export_model(model,target)
        reference_render(art,mats)
        write_manifest(out,target,"tools/blender/grac_bridge.py")
        print("GRAC S01 model and six reference renders completed")
    elif mode=="export":
        path=Path(os.environ["GOTHAM_GRAC_MESH"])
        OUT.mkdir(parents=True,exist_ok=False)
        model,mats=prepare_model(mesh_groups(path))
        target=OUT/"old_01.glb"
        export_model(model,target)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"model.blend"))
        write_manifest(OUT,target,"tools/blender/grac_bridge.py")
    elif mode=="render":
        bpy.ops.wm.open_mainfile(filepath=str(OUT/"model.blend"))
        mats={group:bpy.data.materials[mid] for group,mid in catalog["bindings"].items()}
        reference_render(OUT/"reference",mats)
    else:
        raise ValueError("GOTHAM_GRAC_PHASE must be build, export or render")

if __name__=="__main__":
    main()
