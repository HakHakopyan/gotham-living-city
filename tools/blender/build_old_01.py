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

def material(name, color, roughness, metallic=0, emission=0, maps=None):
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
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
    if maps:
        for role, inp in [("albedo", "Base Color"), ("roughness", "Roughness"), ("normal_gl", "Normal")]:
            p = ROOT / "assets/pbr_downloaded" / f"{maps}_{role}.jpg"
            image = bpy.data.images.load(str(p), check_existing=True)
            image.colorspace_settings.name = "sRGB" if role == "albedo" else "Non-Color"
            image.pack()
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = image
            if role == "normal_gl":
                normal = nodes.new("ShaderNodeNormalMap")
                normal.inputs["Strength"].default_value = 0.65
                links.new(tex.outputs["Color"], normal.inputs["Color"])
                links.new(normal.outputs["Normal"], bs.inputs[inp])
            else:
                links.new(tex.outputs["Color"], bs.inputs[inp])
    return m

mats = {
    "Masonry": material("Weathered brick", (0.32,0.24,0.20), 0.86, maps="brick"),
    "Stone": material("Carved limestone", (0.40,0.38,0.34), 0.82, maps="stone"),
    "Roof": material("Slate roof", (0.045,0.06,0.075), 0.65),
    "Metal": material("Patinated bronze", (0.17,0.12,0.065), 0.48, 0.6),
    "WarmWindows": material("Warm windows", (0.75,0.39,0.12), 0.32, emission=2.2),
    "CoolWindows": material("Cool windows", (0.20,0.43,0.62), 0.32, emission=1.1),
    "UnlitWindows": material("Dark glazing", (0.018,0.033,0.05), 0.24, 0.2),
}

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from architecture import Architecture
arch=Architecture(W,D,groups)
box,taper,facade_box,shell_row=arch.box,arch.taper,arch.facade_box,arch.shell_row

# S01: a recessed masonry shell, not a solid block with stickers.
# A 0.9 m setback core leaves room for actual window reveals.
box("Masonry",0,0,H/2+0.3,W-1.8,D-1.8,H)

# Corner buttresses define the silhouette; interior core and shell stay canonical.
for sx in (-1,1):
    for sy in (-1,1):
        x,y=sx*(W/2-0.45),sy*(D/2-0.45)
        box("Stone",x,y,14.8,0.96,0.96,29.0)
        box("Stone",x,y,29.7,1.3,1.3,1.1)
        taper("Roof",x,y,30.25,1.25,1.25,0.08,0.08,3.8)
# Horizontal bands are concentrated at floor transitions, not across window panes.
for z,widen,height in [(0.48,.24,.35),(4.95,.36,.25),(5.19,.15,.16),(25.65,.24,.23),(29.12,.52,.32),(29.34,.25,.12)]:
    box("Stone",0,0,z,W+widen,D+widen,height)
taper("Roof",0,0,29.34,W*.97,D*.97,W*.66,D*.66,4.35)
box("Stone",0,0,33.78,W*.67,D*.67,.22)
# Center pavilion and stepped copper/slate crown.
box("Masonry",0,0,34.65,7.2,8.4,1.8)
taper("Roof",0,0,35.55,7.6,8.8,4.1,4.6,2.7)
taper("Roof",0,0,38.25,4.1,4.6,.18,.18,2.7)
for side in range(4):
    # Ground floor: arched portal, flanking tall shopfronts.
    ground=[]
    for u in (-8.4,-5.6,-2.8,0,2.8,5.6,8.4):
        width=2.1 if u==0 else 1.72
        ground.append((u,.68,width,2.55,.97,"WarmWindows" if u!=0 else "UnlitWindows"))
    shell_row(side,.3,4.84,ground)
    for floor in range(6):
        low=5.28+floor*3.4
        openings=[]
        for col in range(-3,4):
            u=col*2.8
            key=(floor*19+col*7+side*5)%11
            glass="UnlitWindows" if key<5 else ("CoolWindows" if key<7 else "WarmWindows")
            width=1.48 if col in (-2,0,2) else 1.20
            rise=.82 if floor in (0,5) else .52
            openings.append((u,low+.35,width,1.55,rise,glass))
        shell_row(side,low,low+3.4,openings)
    # Attic openings and uninterrupted vertical ribs between windows.
    openings=[(col*2.8,26.05,1.15,1.35,.72,"UnlitWindows") for col in range(-3,4)]
    shell_row(side,25.68,29.12,openings)
    for u in (-9.8,-4.2,4.2,9.8):
        facade_box("Stone",side,u,16.95,.28,23.05,.43,.09)
        facade_box("Stone",side,u,28.1,.62,.65,.56,.14)
    for u in (-8.4,-5.6,-2.8,2.8,5.6,8.4):
        facade_box("Stone",side,u,4.60,1.82,.16,.28,.10)
    for u in (-9.8,-4.2,4.2,9.8):
        facade_box("Stone",side,u,2.56,.52,4.45,.42,.13)
    # Rooftop dormers are deliberately shallow, inside the footprint.
    for u in (-5.6,5.6):
        if side<2:
            y=(-1 if side==0 else 1)*D*.37
            box("Stone",u,y,31.0,1.6,1.2,2.5)
            taper("Roof",u,y,32.25,2.0,1.6,.12,1.4,1.35)
        else:
            x=(-1 if side==2 else 1)*W*.37
            box("Stone",x,u,31.0,1.2,1.6,2.5)
            taper("Roof",x,u,32.25,1.6,2.0,1.4,.12,1.35)

def mesh_object(name, verts, faces, mat, tile=2.0):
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
            uv.data[li].uv=(u/tile,v/tile)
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
ground_mat=material("Wet pavement",(0.045,0.055,0.065),0.23,maps="road")
bpy.ops.mesh.primitive_plane_add(size=150,location=(0,0,0))
ground=bpy.context.object
ground.data.materials.append(ground_mat)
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

manifest={"asset":"old_01","canonical_dimensions_m":[W,D,H],"blender":bpy.app.version_string,"glb_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"source":"tools/blender/build_old_01.py","revision":"S01-r3","views":[{"position":p,"target":t} for p,t in VIEWS],"vertical_fov_degrees":math.degrees(2*math.atan(16/35)),"license_notes":"Original geometry; ambientCG CC0 material maps, see provenance.json"}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("S01 asset and six reference renders completed")
