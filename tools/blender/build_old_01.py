"""Build the first original architecture asset and its reference renders in Blender."""
import bpy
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

def poly(group, verts, faces):
    v, f = groups.setdefault(group, ([], []))
    start = len(v)
    v.extend(verts)
    f.extend(tuple(start+i for i in face) for face in faces)

FACES = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def taper(group, x, y, z, w, d, top_w, top_d, h):
    a = [(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)]
    b = [(x-top_w/2,y-top_d/2,z+h),(x+top_w/2,y-top_d/2,z+h),(x+top_w/2,y+top_d/2,z+h),(x-top_w/2,y+top_d/2,z+h)]
    poly(group,a+b,FACES)

def box(group,x,y,z,w,d,h):
    taper(group,x,y,z-h/2,w,d,w,d,h)

def facade_box(group, side, u, z, width, height, depth, offset):
    # Four outward-facing planes; local horizontal coordinate u.
    if side < 2:
        sign = -1 if side == 0 else 1
        box(group,u,sign*(D/2+offset),z,width,depth,height)
    else:
        sign = -1 if side == 2 else 1
        box(group,sign*(W/2+offset),u,z,depth,width,height)

box("Masonry",0,0,H/2+0.3,W,D,H)
for z in [0.55,1.3,3.0,7.05,14.55,22.0,28.6,29.3]:
    box("Stone",0,0,z,W+0.4,D+0.4,0.24 if z < 28 else 0.48)
taper("Roof",0,0,29.3,W*0.96,D*0.96,W*0.60,D*0.60,4.2)
box("Stone",0,0,33.6,W*0.61,D*0.61,0.28)
for sx in [-1,1]:
    for sy in [-1,1]:
        x,y=sx*(W/2-0.8),sy*(D/2-0.8)
        box("Stone",x,y,30.2,0.9,0.9,2.4)
        taper("Roof",x,y,31.4,1.15,1.15,0.12,0.12,1.6)
for side in range(4):
    for u in [-10.2,-7.0,-4.2,-1.4,1.4,4.2,7.0,10.2]:
        facade_box("Stone",side,u,14.9,0.30,27.0,0.38,0.09)
        facade_box("Stone",side,u,27.5,0.51,0.55,0.55,0.16)
    for floor in range(1,8):
        z=floor*3.7
        for col in range(-3,4):
            u=col*2.8
            if floor==1 and col==0:
                continue
            key=(floor*19+col*7+side*5)%11
            glass="UnlitWindows" if key<5 else ("CoolWindows" if key<7 else "WarmWindows")
            facade_box(glass,side,u,z,1.25,2.0,0.06,0.065)
            for s in [-1,1]:
                facade_box("Stone",side,u+s*0.73,z,0.22,2.2,0.38,0.12)
            facade_box("Stone",side,u,z+1.12,1.69,0.24,0.42,0.16)
            facade_box("Stone",side,u,z-1.11,1.83,0.24,0.58,0.19)
            facade_box("Metal",side,u,z,0.06,1.97,0.08,0.13)
            facade_box("Metal",side,u,z+0.20,1.22,0.07,0.08,0.13)
    # Deep stone portal, dark door and metal mullions.
    facade_box("UnlitWindows",side,0,1.85,2.7,3.1,0.13,0.12)
    for s in [-1,1]:
        facade_box("Stone",side,s*1.52,1.8,0.42,3.35,0.68,0.21)
    facade_box("Stone",side,0,3.55,3.5,0.40,0.74,0.22)
    facade_box("Metal",side,0,1.85,0.09,3.0,0.1,0.24)
    facade_box("WarmWindows",side,0,3.95,1.7,0.40,0.08,0.17)
    # Street-level rustication bands and plinth.
    for u in [-8.4,-5.6,5.6,8.4]:
        facade_box("Stone",side,u,1.7,2.15,0.24,0.45,0.12)

def mesh_object(name, verts, faces, mat, tile=2.0):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.validate(verbose=False)
    mesh.update()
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
cam.location=(36,-47,20)
aim(cam,(0,0,16))
cam_data.lens=43
scene.camera=cam
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=720
scene.render.resolution_y=960
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(ART/"night.png")
scene.view_settings.view_transform="AgX"
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"old_01.blend"))
bpy.ops.render.render(write_still=True)
key.data.color=(0.90,0.95,1.0)
key.data.energy=65000
fill.data.energy=0
rim.data.energy=10000
world.node_tree.nodes["Background"].inputs[1].default_value=0.8
for name in ["WarmWindows","CoolWindows"]:
    mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0.0
scene.render.filepath=str(ART/"day.png")
bpy.ops.render.render(write_still=True)

manifest={"asset":"old_01","canonical_dimensions_m":[W,D,H],"blender":bpy.app.version_string,"glb_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"source":"tools/blender/build_old_01.py","license_notes":"Original geometry; ambientCG CC0 material maps, see provenance.json"}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("Asset and two reference renders completed")
