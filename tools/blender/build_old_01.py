"""Build the first original architecture asset and its reference renders in Blender."""
import bpy
import bmesh
import math
import json
import hashlib
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "generated"
ART = ROOT / "build" / "artwork"
OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
W, D, H = 23.0, 25.0, 29.0  # old_01 canonical dimensions; checked in Godot CI
groups = {}
model = []

def srgb(hex_color):
    hex_color=hex_color.lstrip("#")
    rgb = [int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in rgb)

def material(name, color, roughness, metallic=0, emission=0, maps=None, emission_color=None, normal_strength=0.6):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    bs = nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    if emission:
        bs.inputs["Emission Color"].default_value = (*(emission_color or color), 1)
        bs.inputs["Emission Strength"].default_value = emission
    if maps:
        for role, inp in [("albedo", "Base Color"), ("roughness", "Roughness"), ("normal_gl", "Normal")]:
            p = ROOT / "assets/pbr_downloaded" / f"{maps}_{role}.jpg"
            if role == "albedo" and maps in ("brick","stone"):
                p = ROOT / "build/material-studio" / f"{maps}_albedo.png"
            image = bpy.data.images.load(str(p), check_existing=True)
            image.colorspace_settings.name = "sRGB" if role == "albedo" else "Non-Color"
            image.pack()
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = image
            if role == "normal_gl":
                normal = nodes.new("ShaderNodeNormalMap")
                normal.inputs["Strength"].default_value = normal_strength
                links.new(tex.outputs["Color"], normal.inputs["Color"])
                links.new(normal.outputs["Normal"], bs.inputs[inp])
            else:
                links.new(tex.outputs["Color"], bs.inputs[inp])
    return m

CATALOG_PATH = ROOT / "assets/materials/catalog.json"
catalog = json.loads(CATALOG_PATH.read_text())
def catalog_material(material_id):
    spec=catalog["materials"][material_id]
    return material(material_id, srgb(spec["base_color"]), spec["roughness"],
        spec["metallic"], spec["emission_strength"], spec["maps"],
        srgb(spec["emission_color"]), spec["normal_strength"])

mats={group:catalog_material(mid) for group,mid in catalog["bindings"].items()}

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from architecture import Architecture
from old_01_geometry import build_geometry
groups=build_geometry(W,D,H)

def mesh_object(name, verts, faces, mat):
    tile_u,tile_v=catalog["materials"][catalog["bindings"][name]]["tile_m"]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    if mesh.validate(verbose=False):
        raise RuntimeError(f"Invalid source mesh: {name}")
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    if name not in ("WarmWindows","CoolWindows","UnlitWindows"):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if any(p.area < 1e-8 for p in mesh.polygons):
        raise RuntimeError(f"Degenerate source polygon: {name}")
    uv=mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        n=face.normal
        axis=max(range(3),key=lambda i:abs(n[i]))
        for li in face.loop_indices:
            p=mesh.vertices[mesh.loops[li].vertex_index].co
            u,v=(p.y,p.z) if axis==0 else ((p.x,p.z) if axis==1 else (p.x,p.y))
            uv.data[li].uv=(u/tile_u,v/tile_v)
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    return obj

for name,(verts,faces) in groups.items():
    model.append(mesh_object(name,verts,faces,mats[name]))

# Export only the mobile asset (no render camera/lights/ground).
bpy.ops.object.select_all(action="DESELECT")
for obj in model:
    obj.select_set(True)
bpy.context.view_layer.objects.active=model[0]
target=OUT/"old_01.glb"
bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",use_selection=True,export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
if not target.is_file():
    raise RuntimeError("GLB export missing")

# Reference art: the same model, with offline lights and a ground plane.
ground_mat=catalog_material("asphalt_reference_01")
bpy.ops.mesh.primitive_plane_add(size=150,location=(0,0,0))
ground=bpy.context.object
ground.data.materials.append(ground_mat)
for face in ground.data.polygons:
    for li in face.loop_indices:
        v=ground.data.vertices[ground.data.loops[li].vertex_index].co
        ground.data.uv_layers.active.data[li].uv=(v.x/3.0,v.y/3.0)
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
def area(name,loc,watts,color,size,target):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=watts
    data.color=color
    data.shape="DISK"
    data.size=size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=loc
    aim(obj,target)
    return obj
key=area("Moon key",(25,-30,45),28000,(0.50,0.65,1.0),22,(0,0,14))
fill=area("Warm street",(-10,-19,8),3500,(1.0,0.56,0.30),5,(0,0,7))
rim=area("Rim",(-28,15,28),16000,(0.42,0.62,1.0),12,(0,0,17))
world=bpy.data.worlds.new("Overcast")
scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.10,0.14,0.22,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.25
cam_data=bpy.data.cameras.new("Reference camera")
cam=bpy.data.objects.new("Reference camera",cam_data)
scene.collection.objects.link(cam)
VIEWS=[((46,-62,21),(0,0,21)),((0,-34,5),(0,-10,11)),((-48,53,35),(0,0,22))]
cam.location=VIEWS[0][0]
aim(cam,VIEWS[0][1])
cam_data.sensor_fit="VERTICAL"
cam_data.sensor_height=32
cam_data.lens=35
scene.camera=cam
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=24
scene.cycles.seed=19
scene.cycles.use_denoising=True
scene.render.resolution_x=720
scene.render.resolution_y=960
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(ART/"night.png")
scene.view_settings.view_transform="AgX"
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"old_01.blend"))
for i,(position,look) in enumerate(VIEWS):
    cam.location=position
    aim(cam,look)
    scene.render.filepath=str(ART/("night.png" if i==0 else f"night_{i+1}.png"))
    bpy.ops.render.render(write_still=True)
key.data.color=(0.90,0.95,1.0)
key.data.energy=65000
fill.data.energy=0
rim.data.energy=10000
world.node_tree.nodes["Background"].inputs[1].default_value=0.8
for name in ["WarmWindows","CoolWindows"]:
    mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.0
for i,(position,look) in enumerate(VIEWS):
    cam.location=position
    aim(cam,look)
    scene.render.filepath=str(ART/("day.png" if i==0 else f"day_{i+1}.png"))
    bpy.ops.render.render(write_still=True)

manifest={"asset":"old_01","canonical_dimensions_m":[W,D,H],"blender":bpy.app.version_string,"glb_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"source":"tools/blender/build_old_01.py","catalog_sha256":hashlib.sha256(CATALOG_PATH.read_bytes()).hexdigest(),"material_studio_sha256":hashlib.sha256((OUT/"material-studio.json").read_bytes()).hexdigest(),"revision":"S01-r4","views":[{"position":p,"target":t} for p,t in VIEWS],"vertical_fov_degrees":math.degrees(2*math.atan(16/35)),"license_notes":"Original geometry; ambientCG CC0 material maps, see provenance.json"}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("S01 asset and six reference renders completed")
