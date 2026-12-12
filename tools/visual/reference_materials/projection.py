"""Project masked surface colors with Blender UV Project."""

import re

import bpy
import numpy as np


def linear_color(hex_value):
    if not re.fullmatch(r"#[a-fA-F0-9]{6}", hex_value):
        raise ValueError("fallback_srgb must use #RRGGBB")
    rgb = [int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
                 for channel in rgb)


def select_mesh(mesh):
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh


def project_uv(mesh, camera, sample, alignment):
    left, top, right, bottom = sample["bbox"]
    width, height = sample["frame_size"]
    name = mesh.data.uv_layers.new(name=f"Reference {camera.name}", do_init=False).name
    modifier = mesh.modifiers.new(f"Project {camera.name}", "UV_PROJECT")
    modifier.uv_layer = name
    modifier.projectors[0].object = camera
    if alignment == "frame":
        modifier.aspect_x = max(1, width / height)
        modifier.aspect_y = max(1, height / width)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    if alignment == "frame":
        # UV Project maps the orthographic frame to 0..1 on each axis.
        return name, (width / (right - left), height / (bottom - top)), (
            -left / (right - left), -(height - bottom) / (bottom - top))

    data = mesh.data.uv_layers[name].data
    coords = np.empty((len(data), 2), dtype="float32")
    data.foreach_get("uv", coords.ravel())
    low, high = coords.min(axis=0), coords.max(axis=0)
    if np.any(high - low <= 1e-6):
        raise ValueError(f"Degenerate projection: {camera.name}")
    scale = 1 / (high - low)
    return name, scale, -low * scale


def apply(mesh, views, fallback_srgb):
    # The input may contain instanced mesh data. Work on this object only.
    mesh.data = mesh.data.copy()
    # Applying UV Project below an existing modifier would change its evaluation order.
    if mesh.modifiers:
        raise ValueError("Use a prepared mesh with modifiers applied for color projection")
    select_mesh(mesh)
    material = bpy.data.materials.new("Projected reference color")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    def node(kind, label):
        result = tree.nodes.new(kind)
        result.label = label
        return result

    def assign(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(operation, first, second, label):
        result = node("ShaderNodeMath", label)
        result.operation = operation
        assign(result.inputs[0], first)
        assign(result.inputs[1], second)
        return result.outputs[0]

    def vector(operation, first, second, label):
        result = node("ShaderNodeVectorMath", label)
        result.operation = operation
        assign(result.inputs[0], first)
        assign(result.inputs["Scale" if operation == "SCALE" else 1], second)
        return result.outputs["Value" if operation == "DOT_PRODUCT" else "Vector"]

    fallback_weight = 0.012
    total_weight = fallback_weight
    weighted_color = tuple(fallback_weight * channel for channel in linear_color(fallback_srgb))
    normal = node("ShaderNodeNewGeometry", "Surface facing").outputs["Normal"]

    for row, (camera, image_path, sample, alignment) in enumerate(views):
        name, scale, shift = project_uv(mesh, camera, sample, alignment)
        y = -row * 370
        uv = node("ShaderNodeUVMap", camera.name)
        uv.location = (-1200, y)
        uv.uv_map = name
        align = node("ShaderNodeVectorMath", f"Align {camera.name}")
        align.operation = "MULTIPLY_ADD"
        align.location = (-1000, y)
        tree.links.new(uv.outputs["UV"], align.inputs[0])
        align.inputs[1].default_value = (*scale, 1)
        align.inputs[2].default_value = (*shift, 0)
        image = node("ShaderNodeTexImage", f"{camera.name} reference")
        image.location = (-800, y)
        image.extension = "CLIP"
        image.image = bpy.data.images.load(str(image_path), check_existing=True)
        image.image.pack()
        tree.links.new(align.outputs["Vector"], image.inputs["Vector"])

        axis = tuple(camera.matrix_world.to_3x3().col[2].normalized())
        facing = vector("DOT_PRODUCT", normal, axis, f"{camera.name} facing")
        front = math("MAXIMUM", facing, 0, "Front-facing only")
        weight = math("MULTIPLY", math("POWER", front, 6, "Favor head-on view"),
                      image.outputs["Alpha"], "Ignore reference background")
        weighted_color = vector("ADD", weighted_color,
                                vector("SCALE", image.outputs["Color"], weight, camera.name),
                                "Accumulate color")
        total_weight = math("ADD", total_weight, weight, "Accumulate weight")

    color = vector("SCALE", weighted_color, math("DIVIDE", 1, total_weight, "Normalize"),
                   "Projected color")
    emission = node("ShaderNodeEmission", "Source appearance for color bake")
    emission.location = (800, 0)
    output = node("ShaderNodeOutputMaterial", "Surface")
    output.location = (1050, 0)
    tree.links.new(color, emission.inputs["Color"])
    tree.links.new(emission.outputs[0], output.inputs["Surface"])
    mesh.data.materials.clear()
    mesh.data.materials.append(material)
    for polygon in mesh.data.polygons:
        polygon.material_index = 0
