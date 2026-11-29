"""Produce a material sample GLB and real Cycles frames from the production catalog."""
import bpy
import hashlib
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools/blender"))
from material_adapter import CATALOG_PATH,catalog,catalog_material,srgb

SPEC=ROOT/"tools/materials/lab_spec.json"
spec=json.loads(SPEC.read_text())
OUT=ROOT/"assets/generated/material_lab"
ART=ROOT/"build/artwork/material-lab"
OUT.mkdir(parents=True,exist_ok=True)
ART.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
layout=spec["layout"]
ids=list(catalog["materials"])
cols=layout["columns"]
rows=math.ceil(len(ids)/cols)
assert rows<=2,"Expand the lab framing explicitly before adding more rows"
samples=[]
materials={}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def quad(name,cx,z,mat,tile):
    w,h=layout["plate_width"],layout["plate_height"]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)])
    mesh.update()
    uv=mesh.uv_layers.new(name="UVMap")
    for li in mesh.polygons[0].loop_indices:
        p=mesh.vertices[mesh.loops[li].vertex_index].co
        uv.data[li].uv=((p.x+w/2)/tile[0],(p.z+h/2)/tile[1])
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.location=(cx,0,z)
    mesh.materials.append(mat)
    return obj

for i,mid in enumerate(ids):
    row,col=divmod(i,cols)
    x=(col-(cols-1)/2)*layout["cell_width"]
    z=((rows-1)/2-row)*layout["cell_height"]
    mat=catalog_material(mid)
    materials[mid]=mat
    tile=catalog["materials"][mid]["tile_m"]
    radius=layout["radius"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=radius,location=(x-.76,0,z))
    obj=bpy.context.object
    obj.name="sample_"+mid+"_sphere"
    obj.data.name=obj.name
    obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth=True
    for loop in obj.data.uv_layers.active.data:
        loop.uv.x*=2*math.pi*radius/tile[0]
        loop.uv.y*=math.pi*radius/tile[1]
    plate=quad("sample_"+mid+"_plate",x+.76,z,mat,tile)
    samples.append({"id":mid,"center":[x,z],"sphere":obj.name,"plate":plate.name})
bpy.ops.object.select_all(action="SELECT")
target=OUT/"lab.glb"
bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",use_selection=True,export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
assert target.is_file()

def sun(name,direction):
    data=bpy.data.lights.new(name,"SUN")
    data.angle=math.radians(8)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=direction
    point_at(obj,(0,0,0))
    return obj

key=sun("Key",spec["light_vectors"]["key"])
fill=sun("Fill",spec["light_vectors"]["fill"])
cam_data=bpy.data.cameras.new("LabCamera")
cam_data.type="ORTHO"
cam_data.sensor_fit="HORIZONTAL"
cam_data.ortho_scale=spec["camera"]["width"]
cam=bpy.data.objects.new("LabCamera",cam_data)
scene.collection.objects.link(cam)
cam.location=spec["camera"]["position"]
point_at(cam,spec["camera"]["target"])
scene.camera=cam
world=bpy.data.worlds.new("LabWorld")
scene.world=world
world.use_nodes=True
nodes=world.node_tree.nodes
links=world.node_tree.links
ambient=nodes.get("Background")
bg=nodes.new("ShaderNodeBackground")
path=nodes.new("ShaderNodeLightPath")
mix=nodes.new("ShaderNodeMixShader")
links.new(path.outputs["Is Camera Ray"],mix.inputs[0])
links.new(ambient.outputs[0],mix.inputs[1])
links.new(bg.outputs[0],mix.inputs[2])
links.new(mix.outputs[0],nodes.get("World Output").inputs["Surface"])
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=16
scene.cycles.seed=19
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y=spec["resolution"]
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="Standard"
scene.view_settings.look="None"
scene.view_settings.exposure=0
scene.view_settings.gamma=1
for mode,p in spec["profiles"].items():
    bg.inputs[0].default_value=(*srgb(p["background"]),1)
    bg.inputs[1].default_value=1
    ambient.inputs[0].default_value=(*srgb(p["ambient"]),1)
    ambient.inputs[1].default_value=p["ambient_energy"]
    key.data.color=srgb(p["key"])
    key.data.energy=p["key_energy"]
    fill.data.color=srgb(p["fill"])
    fill.data.energy=p["fill_energy"]
    for mid,mat in materials.items():
        mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=catalog["materials"][mid]["emission_strength"]*p["emission_scale"]
    scene.render.filepath=str(ART/(mode+".png"))
    bpy.ops.render.render(write_still=True)
manifest={"schema":1,"spec":spec,"spec_sha256":digest(SPEC),"catalog_sha256":digest(CATALOG_PATH),"material_studio_sha256":digest(ROOT/"assets/generated/material-studio.json"),"glb_sha256":digest(target),"samples":samples,"blender":bpy.app.version_string,"tonemap":"Standard","note":"Same geometry and nominal lighting; renderer BRDF and indirect lighting differ."}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
(ART/"metadata.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("Material Lab: exported shared sample geometry and rendered three real Cycles frames")
