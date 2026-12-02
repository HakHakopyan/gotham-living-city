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
from reference_studio import apply_world, build_glazing_layers, apply_quality, profile, GLASS, QUALITY, BACKING_LIGHT
from reference_studio import apply_reference_finishes, local_practical, apply_ground_soiling, INTERIOR, inset_reference_core, apply_road_macro, street_camera_profile

mats={group:catalog_material(mid,architectural=group in ('Masonry','Stone')) for group,mid in catalog["bindings"].items()}

from old_01_geometry import build_geometry, ATTIC_BASE_Z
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
# Offline-only permanent repair variation, not dynamic water or runtime state.
road_macro = apply_road_macro(ground_mat, tile_m=3.0, warp_m=.60,
                             scale_per_m=.18, color_min=.60, roughness_min=.78)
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
# Replace the unmotivated facade flood with a compact light under the entrance canopy.
# Reference only: daytime still disables this source; no runtime transfer.
practical=local_practical((0,-13.60,3.55),(0,-15.0,.50),180,(1.0,.72,.48),.32)
fill=area("Entrance practical",practical["position"],practical["watts"],practical["color"],practical["diameter_m"],practical["target"])
rim=area("Rim",(-28,15,28),24000,(0.40,0.61,1.0),10,(0,0,17))
world=bpy.data.worlds.new("Overcast")
scene.world=world
apply_world(world, "night")
# Reference finishes and optics are offline-only, applied AFTER GLB export.
# Open a shallow cavity in the render-only core, leaving all facade geometry intact.
inset_reference_core(next(obj for obj in model if obj.name == "Masonry"),
                     W/2-.90, D/2-.90, .30, ATTIC_BASE_Z, INTERIOR["core_inset_m"])
finish_report = apply_reference_finishes(
    (obj, {"Masonry": "brick", "Stone": "limestone"}[obj.name])
    for obj in model if obj.name in ("Masonry", "Stone")
)
ground_soiling = apply_ground_soiling(
    (mat for obj in model if obj.name in ("Masonry", "Stone") for mat in obj.data.materials),
    ground_z=0.0, height_m=1.8, min_factor=0.65, noise_scale=0.8
)
# R32 reference-only mineral runoff from actual pane/sill geometry.
from reference_studio import apply_sill_runoff
runoff, runoff_controls = apply_sill_runoff(
    (obj for obj in model if obj.name in ("Masonry", "Stone")),
    (obj for obj in model if obj.name in ("WarmWindows", "CoolWindows", "UnlitWindows")),
    ART/"runoff-mask.png")
runoff["cases"] = {}
pane_counts = build_glazing_layers(
    (obj for obj in model if obj.name in ("WarmWindows","CoolWindows","UnlitWindows")),
    scene.collection, clearance_m=0.34 + INTERIOR["core_inset_m"], interior=INTERIOR
)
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
apply_quality(scene)
scene.render.resolution_x=720
scene.render.resolution_y=960
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(ART/"night.png")
# An additional human-eye composition, not a fourth matched control or layer E.
street_shot = street_camera_profile((22,-38,1.65),(0,-5,15),28,32)
street_shot["frames"] = {}
def render_street_shot(mode):
    old_position, old_rotation = cam.location.copy(), cam.rotation_euler.copy()
    old_lens, old_sensor = cam_data.lens, cam_data.sensor_height
    old_path = scene.render.filepath
    name = "street_" + mode + ".png"
    try:
        cam.location = street_shot["position"]
        aim(cam, street_shot["target"])
        cam_data.lens = street_shot["lens_mm"]
        cam_data.sensor_height = street_shot["sensor_height_mm"]
        scene.render.filepath = str(ART/name)
        bpy.ops.render.render(write_still=True)
        street_shot["frames"][mode] = {"filename":name,
            "sha256":hashlib.sha256((ART/name).read_bytes()).hexdigest()}
    finally:
        cam.location, cam.rotation_euler = old_position, old_rotation
        cam_data.lens, cam_data.sensor_height = old_lens, old_sensor
        scene.render.filepath = old_path
def render_runoff_pair(mode):
    # Candidate is the existing matched view 2. Compare only the runoff gain.
    old_position, old_rotation = cam.location.copy(), cam.rotation_euler.copy()
    old_path = scene.render.filepath
    def record(name):
        return {"filename":name,"sha256":hashlib.sha256((ART/name).read_bytes()).hexdigest()}
    frames={"candidate":record(mode+"_2.png")}
    try:
        cam.location=VIEWS[1][0]
        aim(cam,VIEWS[1][1])
        for label,gain in (("before",0.0),("recheck",1.0)):
            for control in runoff_controls: control.inputs[1].default_value=gain
            name=f"runoff_{mode}_{label}.png"
            scene.render.filepath=str(ART/name)
            bpy.ops.render.render(write_still=True)
            frames[label]=record(name)
    finally:
        for control in runoff_controls: control.inputs[1].default_value=1.0
        cam.location,cam.rotation_euler=old_position,old_rotation
        scene.render.filepath=old_path
    runoff["cases"][mode]={"view":2,"frames":frames}

for name in ("WarmWindows","CoolWindows"):
    socket=mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    # The existing lit material now belongs only to a ceiling fixture, not a pane.
    socket.default_value *= NIGHT_WINDOW_SCALE * INTERIOR["fixture_scale"]
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"old_01.blend"))
for i,(position,look) in enumerate(VIEWS):
    cam.location=position
    aim(cam,look)
    scene.render.filepath=str(ART/("night.png" if i==0 else f"night_{i+1}.png"))
    bpy.ops.render.render(write_still=True)
render_street_shot("night")
render_runoff_pair("night")
key.data.color=(0.90,0.95,1.0)
key.data.energy=65000
fill.data.energy=0
rim.data.energy=10000
apply_world(world, "day")
for name in ["WarmWindows","CoolWindows"]:
    mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.0
for i,(position,look) in enumerate(VIEWS):
    cam.location=position
    aim(cam,look)
    scene.render.filepath=str(ART/("day.png" if i==0 else f"day_{i+1}.png"))
    bpy.ops.render.render(write_still=True)

render_street_shot("day")
render_runoff_pair("day")

manifest={"asset":"old_01","canonical_dimensions_m":[W,D,H],"blender":bpy.app.version_string,"glb_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"source":"tools/blender/build_old_01.py","catalog_sha256":hashlib.sha256(CATALOG_PATH.read_bytes()).hexdigest(),"material_studio_sha256":hashlib.sha256((OUT/"material-studio.json").read_bytes()).hexdigest(),"revision":"S01-r8-R2R27","architectural_candidate":{"brick":"fired_brick_v2","stone":"cut_ashlar_v2"},"night_window_scale":NIGHT_WINDOW_SCALE,"views":[{"position":p,"target":t} for p,t in VIEWS],"vertical_fov_degrees":math.degrees(2*math.atan(16/35)),"reference_render":{"schema":1,"offline_only":True,"world":{"day":profile("day"),"night":profile("night")},"glazing":GLASS,"backing_pane_counts":pane_counts,"backing_light":BACKING_LIGHT,"interior_bays":{**INTERIOR,"count":pane_counts["WarmWindows"]+pane_counts["CoolWindows"],"offline_only":True},"entrance_practical":practical,"finishes":finish_report,"ground_soiling":ground_soiling,"sill_runoff":runoff,"road_macro":road_macro,"photographic_shot":{"schema":1,**street_shot},"quality":QUALITY},"license_notes":"Original geometry and authored facade PBR candidates; ambientCG CC0 source maps, see provenance.json and material-studio.json"}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("S01 asset and six control renders and two independent photographic shots completed")
