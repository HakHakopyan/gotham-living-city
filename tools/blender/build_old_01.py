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
NIGHT_WINDOW_SCALE = 0.48  # scene-specific window radiance; catalog remains unchanged
W, D, H = 23.0, 25.0, 29.0  # old_01 canonical dimensions; checked in Godot CI
groups = {}
model = []

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from material_adapter import CATALOG_PATH,catalog,catalog_material

mats={group:catalog_material(mid) for group,mid in catalog["bindings"].items()}

from old_01_geometry import build_geometry
facade_components = {}
groups=build_geometry(W,D,H,component_metadata=facade_components)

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

# The verified render/export uses only the seven canonical material groups.
# Designer sockets are editor-only Blender empties created AFTER GLB export,
# so they never become draw calls or accidental mobile-scene nodes.
for component in facade_components["elements"]:
    for socket in component["sockets"].values():
        marker = bpy.data.objects.new(
            "SOCKET__" + component["id"] + "__" + socket["name"], None)
        scene.collection.objects.link(marker)
        marker.empty_display_type = "PLAIN_AXES"
        marker.empty_display_size = 0.18
        marker.location = tuple(socket["position_m"])
        marker["gotham_component_id"] = component["id"]
        marker["gotham_socket_kind"] = socket["kind"]
        marker["gotham_socket_side"] = socket["side"]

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
key=area("Moon key",(25,-30,45),42000,(0.52,0.68,1.0),16,(0,0,14))
fill=area("Warm street",(-10,-19,8),7500,(1.0,0.59,0.34),7,(0,0,8))
rim=area("Rim",(-28,15,28),24000,(0.40,0.61,1.0),10,(0,0,17))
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
for name in ("WarmWindows","CoolWindows"):
    socket=mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    socket.default_value *= NIGHT_WINDOW_SCALE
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

manifest={"asset":"old_01","canonical_dimensions_m":[W,D,H],"blender":bpy.app.version_string,"glb_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"source":"tools/blender/build_old_01.py","catalog_sha256":hashlib.sha256(CATALOG_PATH.read_bytes()).hexdigest(),"material_studio_sha256":hashlib.sha256((OUT/"material-studio.json").read_bytes()).hexdigest(),"revision":"S01-r7-N02","night_window_scale":NIGHT_WINDOW_SCALE,"views":[{"position":p,"target":t} for p,t in VIEWS],"vertical_fov_degrees":math.degrees(2*math.atan(16/35)),"license_notes":"Original geometry; ambientCG CC0 material maps, see provenance.json"}
manifest["facade_components"] = facade_components
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("S01 asset and six reference renders completed")
