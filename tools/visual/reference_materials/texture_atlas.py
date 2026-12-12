"""Bake projected color and compare external texture candidates."""

from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from projection import select_mesh


def prepare_render(scene):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    for layer in scene.view_layers:
        layer.material_override = None


def surface_link(tree):
    output = next((node for node in tree.nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output), None)
    if output is None or not output.inputs["Surface"].is_linked:
        raise ValueError("Material needs a connected surface output")
    return output.inputs["Surface"].links[0]


def bake(scene, mesh, size, max_faces, source_color, out):
    if mesh.modifiers or not mesh.active_material or len(mesh.data.materials) != 1:
        raise ValueError("Expected a prepared mesh with one material and no modifiers")
    if mesh.data.users > 1:
        mesh.data = mesh.data.copy()
    select_mesh(mesh)
    if max_faces is not None and len(mesh.data.polygons) > max_faces:
        modifier = mesh.modifiers.new("Reduce review mesh", "DECIMATE")
        modifier.ratio = max_faces / len(mesh.data.polygons)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        if len(mesh.data.polygons) > max_faces:
            raise ValueError("Decimation exceeded the requested face budget")

    original_uv = next((layer.name for layer in mesh.data.uv_layers if layer.active_render), None)
    atlas = mesh.data.uv_layers.new(name="Reference atlas", do_init=False)
    atlas_name = atlas.name
    mesh.data.uv_layers.active = atlas
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    # This atlas is square even when the projection uses narrow source textures.
    bpy.ops.uv.smart_project(island_margin=0.003, margin_method="FRACTION", area_weight=0.25,
                             correct_aspect=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Work on a private material if the source material is also used on other objects.
    mesh.data.materials[0] = mesh.active_material.copy()
    tree = mesh.active_material.node_tree
    if tree is None:
        raise ValueError("Expected a node-based material")
    link = surface_link(tree)
    surface, output = link.from_node, link.to_node
    if source_color == "authored_base_color":
        if surface.type != "BSDF_PRINCIPLED":
            raise ValueError("Authored base color requires Principled BSDF connected to the active output")
        pigment = surface.inputs["Base Color"]
        emission = tree.nodes.new("ShaderNodeEmission")
        if pigment.is_linked:
            tree.links.new(pigment.links[0].from_socket, emission.inputs["Color"])
        else:
            emission.inputs["Color"].default_value = pigment.default_value
        tree.links.new(emission.outputs[0], output.inputs["Surface"])
    elif surface.type != "EMISSION":
        raise ValueError("Run project first or request authored_base_color")
    image = bpy.data.images.new("Reference atlas", size, size, alpha=False)
    target = tree.nodes.new("ShaderNodeTexImage")
    target.image = image
    tree.nodes.active = target
    for node in tree.nodes:
        node.select = node == target
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.render.bake.margin = 3
    bpy.ops.object.bake(type="EMIT", uv_layer=atlas_name)
    image.filepath_raw = str(out / "atlas.png")
    image.file_format = "PNG"
    image.save()

    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = atlas_name
    if source_color == "projection":
        for node in list(tree.nodes):
            if node not in (uv, target, output):
                tree.nodes.remove(node)
        surface = tree.nodes.new("ShaderNodeBsdfPrincipled")
        surface.inputs["Roughness"].default_value = 0.63
    else:
        tree.nodes.remove(emission)
    tree.links.new(uv.outputs["UV"], target.inputs["Vector"])
    tree.links.new(target.outputs["Color"], surface.inputs["Base Color"])
    tree.links.new(surface.outputs[0], output.inputs["Surface"])
    prepare_render(scene)

    mesh.data.uv_layers[atlas_name].active_render = True
    bpy.ops.wm.obj_export(filepath=str(out / "input.obj"), export_selected_objects=True,
                          export_materials=True, path_mode="RELATIVE", export_triangulated_mesh=True)
    material = (out / "input.mtl").read_text()
    if [line for line in material.splitlines() if line.startswith("map_Kd ")] != ["map_Kd atlas.png"]:
        raise ValueError("The exported OBJ material must point to the local atlas.png")
    if source_color == "authored_base_color" and original_uv:
        mesh.data.uv_layers[original_uv].active_render = True
    image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "atlas.blend"))


def obj_layout(path):
    vertices, uv, faces = [], [], []
    for line in path.read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "v":
            vertices.append(tuple(map(float, parts[1:4])))
        elif parts[0] == "vt":
            uv.append(tuple(map(float, parts[1:3])))
        elif parts[0] == "f":
            face = []
            for vertex in parts[1:]:
                v, t = map(int, vertex.split("/")[:2])
                if v <= 0 or t <= 0:
                    raise ValueError(f"Expected positive vertex and UV indices: {path}")
                face.append((*vertices[v - 1], *uv[t - 1]))
            # Canonicalize cyclic vertex order while preserving face winding.
            first = min(range(len(face)), key=lambda index: face[index])
            faces.append(tuple(face[first:] + face[:first]))
    if not faces:
        raise ValueError(f"No textured faces in {path}")
    return sorted(faces, key=lambda face: tuple(tuple(round(v, 5) for v in corner) for corner in face))


def check_obj(baseline, candidate, texture):
    source, result = obj_layout(baseline), obj_layout(candidate)
    if len(source) != len(result) or not np.allclose(source, result, atol=1e-6, rtol=0):
        raise ValueError("Candidate OBJ changed the review mesh or its UV layout")
    # Read the candidate's actual material binding alongside the exported texture.
    mtl_files = [line.split(maxsplit=1)[1] for line in candidate.read_text().splitlines()
                 if line.startswith("mtllib ")]
    if not mtl_files:
        raise ValueError("Candidate OBJ is missing its MTL")
    maps = []
    for name in mtl_files:
        path = (candidate.parent / name).resolve()
        if not path.is_relative_to(candidate.parent.resolve()):
            raise ValueError("Candidate MTL must be beside the OBJ")
        maps.extend(line.split(maxsplit=1)[1] for line in path.read_text().splitlines()
                    if line.startswith("map_Kd "))
    if len(maps) != 1 or (candidate.parent / maps[0]).resolve() != Path(texture).resolve():
        raise ValueError("Use the texture referenced by the candidate OBJ material")


def compare(scene, mesh, camera, candidate, out):
    prepare_render(scene)
    scene.camera = camera
    scene.eevee.taa_render_samples = 12

    tree = mesh.active_material.node_tree
    link = surface_link(tree)
    surface, output = link.from_node, link.to_node
    texture = surface.inputs["Base Color"].links[0].from_node
    original = texture.image
    versions = [("baseline", original)]
    if candidate is not None:
        result = bpy.data.images.load(str(candidate), check_existing=False)
        if tuple(result.size) != tuple(original.size):
            raise ValueError("Candidate texture dimensions differ from the baseline atlas")
        result.pack()
        texture.image = result
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "candidate.blend"))
        versions.append(("candidate", result))
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(texture.outputs["Color"], emission.inputs["Color"])

    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    area = bpy.data.lights.new("Review key", "AREA")
    area.shape = "DISK"
    key = bpy.data.objects.new("Review key", area)
    scene.collection.objects.link(key)
    bounds = [mesh.matrix_world @ Vector(corner) for corner in mesh.bound_box]
    center = sum(bounds, Vector()) / len(bounds)
    radius = max((corner - center).length for corner in bounds)
    if radius <= 0:
        raise ValueError("Cannot light a mesh with zero extent")
    area.energy = 360 * radius ** 2
    area.size = radius
    rotation = camera.matrix_world.to_quaternion()

    for name, image in versions:
        texture.image = image
        key.hide_render = True
        tree.links.new(emission.outputs[0], output.inputs["Surface"])
        render(scene, out / f"{name}-color.png")
        key.hide_render = False
        tree.links.new(surface.outputs[0], output.inputs["Surface"])
        for label, side in (("left", -1), ("right", 1)):
            key.location = center + rotation @ (Vector((side * 1.8, 1.45, 2.2)) * radius)
            key.rotation_euler = (center - key.location).to_track_quat("-Z", "Y").to_euler()
            render(scene, out / f"{name}-light-{label}.png")


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
