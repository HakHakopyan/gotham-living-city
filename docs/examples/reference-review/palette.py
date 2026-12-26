"""Prepare tagged Blender swatches from parameter-only Definition variants."""
from math import isfinite
import re

import bpy


def rgba(hex_color):
    if not isinstance(hex_color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_color):
        raise ValueError("Expected an sRGB color in #RRGGBB form")
    values = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values), 1)


def prepare_material(material_card):
    ref = material_card["id"]
    catalog = material_card["catalog_sha256"]
    matches = [mat for mat in bpy.data.materials if mat.get("definition_ref") == ref]
    if matches:
        if len(matches) != 1 or matches[0].get("definition_catalog_sha256") != catalog:
            raise ValueError(f"{ref}: existing material tag has an ambiguous or different catalog identity")
        return matches[0]

    params = material_card["parameters"]
    sockets = {"roughness": "Roughness", "metallic": "Metallic", "emission_strength": "Emission Strength"}
    colors = {"base_srgb": "Base Color", "emission_srgb": "Emission Color"}
    if set(params) - sockets.keys() - colors.keys() - {"disable_normal"}:
        raise ValueError(f"{ref}: this variant requires a prepared Blender material")
    if not {"base_srgb", "roughness", "metallic"} <= params.keys():
        raise ValueError(f"{ref}: prepare a Blender material with the variant's physical parameters")
    values = {}
    for key in params.keys() & sockets.keys():
        n = params[key]
        if (isinstance(n, bool) or not isinstance(n, (int, float)) or not isfinite(n)
                or n < 0 or (key != "emission_strength" and n > 1)):
            raise ValueError(f"{ref}: invalid {key}")
        values[sockets[key]] = n
    values.update((colors[key], rgba(params[key])) for key in params.keys() & colors.keys())
    material = bpy.data.materials.new(f"WF Swatch | {ref}")
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    for socket, value in values.items():
        shader.inputs[socket].default_value = value
    material.diffuse_color = values["Base Color"]
    material["definition_ref"] = ref
    material["definition_catalog_sha256"] = catalog
    material["world_factory_swatch"] = True
    return material
