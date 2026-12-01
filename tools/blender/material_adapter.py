"""Shared Blender material adapter for production meshes and lab samples."""
import bpy
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def srgb(hex_color):
    hex_color=hex_color.lstrip("#")
    rgb = [int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in rgb)

def material(name, color, roughness, metallic=0, emission=0, maps=None, emission_color=None, normal_strength=0.6, architectural=False):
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
            if architectural and maps in ("brick","stone"):
                p = ROOT / "build/material-studio" / f"{maps}_architectural_{role}.png"
            elif role == "albedo" and maps in ("brick","stone"):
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
def catalog_material(material_id, architectural=False):
    spec=catalog["materials"][material_id]
    return material(material_id, srgb(spec["base_color"]), spec["roughness"],
        spec["metallic"], spec["emission_strength"], spec["maps"],
        srgb(spec["emission_color"]), spec["normal_strength"], architectural=architectural)

