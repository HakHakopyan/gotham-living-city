"""Explicit RQ01–03 reference experiment. No production model overwrite."""
import bpy
import hashlib
import json
import math
import os
import struct
import sys
import urllib.request
from pathlib import Path
from mathutils import Vector
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/blender"))
from material_adapter import catalog_material, srgb

IN = ROOT / "build/rq-input"
OUT = ROOT / "build/rq-reference"
SOURCE = "db7f0d5b408a0551f39270c81c9dee2adb257c10"
HERO_SHA = "8fa76545fcdc5d340d90598de7e7f304bd1ab05bfd53c95c4ef6bfe69f772b26"
CAR_URL = "https://files.innerscene.com/library/graphite-four-door-sedan-eed96d12/66f81bc09e7e30a86a06/graphite-four-door-sedan.glb"
CAR_PAGE = "https://www.innerscene.com/tools/library/3d-parts/graphite-four-door-sedan-eed96d12"

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def point(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def mat(name, color, roughness, metallic=0, emission=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value = (*srgb(color), 1)
    s.inputs["Roughness"].default_value = roughness
    s.inputs["Metallic"].default_value = metallic
    s.inputs["Emission Color"].default_value = (*srgb(color),1)
    s.inputs["Emission Strength"].default_value = emission
    return m

def tex_uv(m):
    # Explicit UV0 for all base textures; UV2 reserved for baked surface evidence.
    ns, ls = m.node_tree.nodes, m.node_tree.links
    uv = ns.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    for n in list(ns):
        if n.type == "TEX_IMAGE":
            ls.new(uv.outputs["UV"], n.inputs["Vector"])

def roughness_wet(m):
    # Preserve spatial roughness variation in an actual exportable texture.
    ns = m.node_tree.nodes
    bs = ns.get("Principled BSDF")
    link = bs.inputs["Roughness"].links[0]
    tex = link.from_node
    original = tex.image
    from array import array
    a = array('f',[0.0])*len(original.pixels)
    original.pixels.foreach_get(a)
    for i in range(len(a)):
        if i%4!=3:a[i]=max(.16,min(.64,.12+.45*a[i]))
    image = bpy.data.images.new("RQ wet asphalt roughness", *original.size, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(a)
    image.filepath_raw = str(OUT/"wet-roughness.png")
    image.file_format = "PNG"
    image.save()
    image.pack()
    tex.image = image
    bs.inputs["Roughness"].default_value = 1.0

def quad(name, x0, x1, y0, y1, z, material, tile):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    bake = mesh.uv_layers.new(name="BakeUV")
    for li in mesh.polygons[0].loop_indices:
        p = mesh.vertices[mesh.loops[li].vertex_index].co
        uv.data[li].uv = ((p.x-x0)/tile,(p.y-y0)/tile)
        bake.data[li].uv = ((p.x-x0)/(x1-x0),(p.y-y0)/(y1-y0))
    mesh.uv_layers.active = uv
    uv.active_render = True
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj

def box(name, p, size, material, bevel=.015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("edge radius","BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj

def cyl(name,p,r,depth,material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=p)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    for poly in o.data.polygons:
        if len(poly.vertices)==4: poly.use_smooth=True
    return o

def external_car():
    # A new licence-checked candidate, not an immutable production asset.
    # No substitute toy/car made from primitives if source cannot be obtained.
    path = IN/"candidate-car.glb"
    record = {"source":CAR_PAGE,"url":CAR_URL,"license":"CC0-1.0",
              "status":"NOT_AVAILABLE","promotion_allowed":False}
    try:
        req=urllib.request.Request(CAR_URL, headers={"User-Agent":"Gotham reference experiment/1.0"})
        with urllib.request.urlopen(req,timeout=25) as response:
            data=response.read(12*1024*1024+1)
        if len(data)>12*1024*1024 or len(data)<100000 or data[:4]!=b"glTF":
            raise ValueError("invalid bounded GLB")
        magic,version,total=struct.unpack_from("<4sII",data)
        length,kind=struct.unpack_from("<II",data,12)
        if version!=2 or total!=len(data) or kind!=0x4e4f534a or length>len(data)-20:
            raise ValueError("invalid GLB header")
        doc=json.loads(data[20:20+length])
        if any("uri" in entry and not entry["uri"].startswith("data:") for key in ("buffers","images") for entry in doc.get(key,[])):
            raise ValueError("external dependency not allowed")
        path.write_bytes(data)
        record["sha256"]=sha(path)
    except Exception as e:
        record["reason"]=str(e)[:400]
        return record
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new=[o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    roots=[o for o in new if o.parent not in new]
    meshes=[o for o in new if o.type=="MESH"]
    if not meshes: raise ValueError("car has no mesh")
    # Normalize a real-scale candidate to parking direction +X and ground.
    corners=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in corners) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in corners) for i in range(3)))
    size=hi-lo
    if not .5 < size.z < 2.5 or not 3.5 < max(size.x,size.y) < 6.5:
        raise ValueError("unexpected car dimensions")
    root=bpy.data.objects.new("RQ_ParkedCar",None)
    bpy.context.scene.collection.objects.link(root)
    for o in roots:
        world=o.matrix_world.copy()
        o.parent=root
        o.matrix_world=world
    rot=Matrix.Rotation(math.pi/2 if size.y>size.x else 0,4,"Z")
    center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    root.matrix_world=Matrix.Translation(Vector((5,-18,0.0)))@rot@Matrix.Translation(-center)
    for o in meshes:o.data.calc_loop_triangles()
    record.update(status="DIAGNOSTIC_CANDIDATE",dimensions_m=list(size),
                  meshes=len(meshes),triangles=sum(len(o.data.loop_triangles) for o in meshes))
    return record

def bake_surface(o, kind):
    material=o.data.materials[0]
    nodes=material.node_tree.nodes
    target=nodes.new("ShaderNodeTexImage")
    image=bpy.data.images.new(o.name+"_"+kind,512,512,alpha=False,float_buffer=(kind=="indirect"))
    image.colorspace_settings.name="Non-Color"
    target.image=image
    nodes.active=target
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
    if kind=="ao":
        bpy.ops.object.bake(type="AO",uv_layer="BakeUV",margin=8)
        image.file_format="PNG"
        path=OUT/(o.name+"_ao.png")
    else:
        # Fixed-night diffuse indirect radiance approximation, not LightmapGI.
        bpy.ops.object.bake(type="DIFFUSE",pass_filter={"INDIRECT","COLOR"},uv_layer="BakeUV",margin=8)
        image.file_format="OPEN_EXR"
        path=OUT/(o.name+"_indirect.exr")
    image.filepath_raw=str(path)
    image.save()
    nodes.remove(target)
    return {"file":path.name,"sha256":sha(path),"size":[512,512]}

assert (IN/"source-commit.txt").read_text().strip()==SOURCE
assert sha(IN/"old_01.glb")==HERO_SHA
assert json.loads((IN/"manifest.json").read_text())["glb_sha256"]==HERO_SHA
OUT.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
bpy.ops.import_scene.gltf(filepath=str(IN/"old_01.glb"))
bpy.context.view_layer.update()
# Keep the prepared commercial building; no regeneration of its geometry.
glass=bpy.data.materials.get("glass_dark_01")
assert glass is not None
glass.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.18
for name in ("glass_amber_01","glass_cool_01"):
    m=bpy.data.materials.get(name)
    if m:
        bs=m.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Emission Strength"].default_value*=.42
# Entrance backing separated from reflective glass by a thin real gap.
back=mat("RQ_EntranceInterior","#8b745a",.78,emission=.55)
panes=bpy.data.objects.get("UnlitWindows")
assert panes and panes.type=="MESH"
panes.data.materials.append(back)
selected=[]
for f in panes.data.polygons:
    c=panes.matrix_world@f.center
    if abs(c.x)<1.4 and c.y<-11 and .25<c.z<4.2:
        f.material_index=len(panes.data.materials)-1
        selected.append(f.index)
assert selected,"prepared entrance not found"
cover=mat("RQ_EntranceGlass","#bdc9ce",.13)
bs=cover.node_tree.nodes.get("Principled BSDF")
bs.inputs["Alpha"].default_value=.20
cover.surface_render_method="BLENDED"
quadmesh=bpy.data.meshes.new("RQ_EntranceGlass")
quadmesh.from_pydata([(-1.27,-12.01,.36),(1.27,-12.01,.36),(1.27,-12.01,4.03),(-1.27,-12.01,4.03)],[],[(0,1,2,3)])
quadmesh.update()
obj=bpy.data.objects.new("RQ_EntranceGlass",quadmesh)
scene.collection.objects.link(obj)
quadmesh.materials.append(cover)
road_mat=catalog_material("asphalt_reference_01")
tex_uv(road_mat)
roughness_wet(road_mat)
stone=catalog_material("limestone_neutral_01")
tex_uv(stone)
road=quad("RQ_Road",-22,22,-28,-16,0,road_mat,3)
sidewalk=quad("RQ_Sidewalk",-22,22,-16,-12.5,.12,stone,2)
edge=mat("RQ_Curb","#85817a",.83)
joint=mat("RQ_Joints","#373a3a",.94)
for i in range(-11,11):
    box("RQ_Curb", (i*2+1,-16.03,.06),(1.985,.26,.18),edge,.018)
    box("RQ_PavingJoint",(i*2,-14.22,.121),(.012,3.15,.003),joint,0)
box("RQ_SidewalkJoint",(0,-14.2,.122),(44,.012,.003),joint,0)
iron=mat("RQ_CastIron","#383b3c",.52,.62)
lens=mat("RQ_LampLens","#ffe1ae",.30,emission=2.2)
cyl("RQ_LampBase",(10,-15,.31),.23,.38,iron)
cyl("RQ_LampStem",(10,-15,2.4),.075,4.4,iron)
cyl("RQ_LampShade",(10,-15,4.64),.25,.18,iron)
cyl("RQ_LampLens",(10,-15,4.47),.18,.16,lens)
before_car=set(bpy.data.objects)
try:
    car=external_car()
except Exception as exc:
    for o in list(bpy.data.objects):
        if o not in before_car:bpy.data.objects.remove(o,do_unlink=True)
    car={"source":CAR_PAGE,"url":CAR_URL,"license":"CC0-1.0","status":"REJECTED_OR_NOT_AVAILABLE","reason":str(exc)[:400],"promotion_allowed":False}
bpy.context.view_layer.update()
# Match render geometry and materials, excluding camera/light metadata.
bpy.ops.object.select_all(action="DESELECT")
for o in scene.objects:
    if o.type in {"MESH","EMPTY"}:o.select_set(True)
shared=OUT/"reference.glb"
bpy.ops.export_scene.gltf(filepath=str(shared),export_format="GLB",use_selection=True,
    export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
assert shared.is_file() and shared.stat().st_size>100000
# Verify both surface UV sets survived export.
raw=shared.read_bytes()
n=struct.unpack_from("<I",raw,12)[0]
doc=json.loads(raw[20:20+n])
for name in ("RQ_Road","RQ_Sidewalk"):
    node=next(o for o in doc["nodes"] if o.get("name")==name)
    assert all("TEXCOORD_1" in p["attributes"] for p in doc["meshes"][node["mesh"]]["primitives"]), name
# World-space practical light: fixed location and target, never camera.
def light(name,typ,pos,target):
    data=bpy.data.lights.new(name,typ)
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    o.location=pos
    point(o,target)
    return o
key=light("RQ_SkyKey","SUN",(-12,-25,35),(0,0,0))
key.data.angle=math.radians(9)
entrance=light("RQ_EntrancePractical","AREA",(0,-13.6,3.55),(0,-15.0,.5))
entrance.data.shape="DISK"
entrance.data.size=.32
lamp=light("RQ_StreetPractical","AREA",(10,-15,4.35),(10,-16,0))
lamp.data.shape="DISK"
lamp.data.size=.30
world=bpy.data.worlds.new("RQ_World")
world.use_nodes=True
scene.world=world
ambient=world.node_tree.nodes.get("Background")
camera_data=bpy.data.cameras.new("RQ_Camera")
camera_data.sensor_fit="VERTICAL"
camera_data.angle_y=math.radians(55)
camera=bpy.data.objects.new("RQ_Camera",camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
views=[{"id":"street","position":[8,-25,2.2],"target":[0,-12.5,3.1]},
       {"id":"diagonal","position":[-10,-24,2.8],"target":[0,-12.5,3.6]}]
profiles={
 "night":{"ambient":"#778ca8","world_strength":.32,"key":"#a4c0e8","key_energy":.16,
          "entrance_w":180,"lamp_w":120,"godot_ambient":.24,"godot_key":.16,"godot_entrance":1.25,"godot_lamp":1.0},
 "day":{"ambient":"#a9bacc","world_strength":.7,"key":"#fff0d9","key_energy":1.25,
        "entrance_w":0,"lamp_w":0,"godot_ambient":.55,"godot_key":1.15,"godot_entrance":0,"godot_lamp":0}}
def apply(mode):
    p=profiles[mode]
    ambient.inputs[0].default_value=(*srgb(p["ambient"]),1)
    ambient.inputs[1].default_value=p["world_strength"]
    key.data.color=srgb(p["key"])
    key.data.energy=p["key_energy"]
    entrance.data.color=srgb("#ffd2a0")
    entrance.data.energy=p["entrance_w"]
    lamp.data.color=srgb("#ffce99")
    lamp.data.energy=p["lamp_w"]
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=32
scene.cycles.seed=19
scene.cycles.use_denoising=True
scene.render.resolution_x=960
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="AgX"
apply("night")
frames={}
for mode in ("night","day"):
    apply(mode)
    for view in views:
        camera.location=view["position"]
        point(camera,view["target"])
        name="cycles_"+mode+"_"+view["id"]+".png"
        scene.render.filepath=str(OUT/name)
        bpy.ops.render.render(write_still=True)
        frames[name]=sha(OUT/name)
# Direct-vs-indirect Cycles isolation on identical night pose and geometry.
apply("night")
camera.location=views[0]["position"]
point(camera,views[0]["target"])
scene.cycles.diffuse_bounces=0
scene.render.filepath=str(OUT/"cycles_night_no_diffuse_bounce.png")
bpy.ops.render.render(write_still=True)
frames["cycles_night_no_diffuse_bounce.png"]=sha(OUT/"cycles_night_no_diffuse_bounce.png")
scene.cycles.diffuse_bounces=4
scene.cycles.samples=16
maps={o.name:{kind:bake_surface(o,kind) for kind in ("ao","indirect")} for o in (road,sidewalk)}
manifest={"schema":1,"scope":"rq01_03_diagnostic_only","source_sha":SOURCE,
 "source_glb_sha256":HERO_SHA,"shared_glb_sha256":sha(shared),"renderer":bpy.app.version_string,
 "resolution":[960,720],"fov_vertical":55,"views":views,"profiles":profiles,
 "car":car,"maps":maps,"frames":frames,"lighting_note":"Nominal positions/colors; light energy units and tone mapping differ. Indirect texture is static diffuse contribution approximation, not LightmapGI.","no_release":True}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("RQ01–03 reference exported, actual Cycles frames and surface maps saved")
