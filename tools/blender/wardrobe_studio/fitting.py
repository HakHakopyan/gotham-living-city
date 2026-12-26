"""Append and fit garment collections on compatible Blender character rigs."""

import json
from itertools import combinations
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ITEM_KEY = "wardrobe_item_id"
SLOT_KEY = "wardrobe_slot"
SMOOTH = "Wardrobe smoothing"
SMOOTH_REGION = "Wardrobe fabric"
TINT_NODE = "Wardrobe tint"
FIT_FIELDS = ("width", "depth", "length", "height", "smooth")


def catalog(scene):
    source = Path(bpy.path.abspath(scene.wardrobe.catalog))
    data = json.loads(source.read_text())
    if data["schema"] != 1:
        raise ValueError("Unsupported wardrobe catalog schema")
    items = {item["id"]: item for item in data["items"]}
    if len(items) != len(data["items"]):
        raise ValueError("Duplicate wardrobe item ID")
    return source.parent / data["library"], items


def worn(scene):
    return [child for child in scene.collection.children if ITEM_KEY in child]


def remove(collection):
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(collection)


def update_fit(fit, context):
    collection = fit.id_data
    scale = Matrix.Diagonal((fit.width, fit.depth, fit.length, 1.))
    pivot = Vector(collection["wardrobe_pivot"])
    move = Matrix.Translation(Vector((0., 0., fit.height)) + pivot - scale.to_3x3() @ pivot)
    for obj in collection.objects:
        obj.matrix_basis = move @ scale
        modifier = obj.modifiers.get(SMOOTH)
        if modifier is not None:
            modifier.factor = fit.smooth
        for material in obj.data.materials:
            if material and material.use_nodes:
                node = material.node_tree.nodes.get(TINT_NODE)
                if node is not None:
                    node.inputs[2].default_value = (*fit.tint, 1.)
    if context is not None and context.scene:
        context.scene.wardrobe.status = ""


def install_tint(collection):
    materials = {mat for obj in collection.objects for mat in obj.data.materials
                 if mat and mat.get("wardrobe_tint")}
    for material in materials:
        shade = material.copy()
        tree = shade.node_tree
        base = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        tint = tree.nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.name = TINT_NODE
        tint.inputs[0].default_value = 1.
        tint.inputs[1].default_value = base.default_value
        if base.is_linked:
            link = base.links[0]
            source = link.from_socket
            tree.links.remove(link)
            tree.links.new(source, tint.inputs[1])
        tree.links.new(tint.outputs[0], base)
        for obj in collection.objects:
            for index, slot in enumerate(obj.data.materials):
                if slot == material:
                    obj.data.materials[index] = shade


def equip(scene, item_id):
    rig = scene.wardrobe.rig
    if rig is None or rig.type != "ARMATURE":
        raise ValueError("Select the target armature")
    path, items = catalog(scene)
    item = items[item_id]
    with bpy.data.libraries.load(str(path), link=False) as (available, loaded):
        if item["collection"] not in available.collections:
            raise ValueError(f'Collection missing in library: {item["collection"]}')
        loaded.collections = [item["collection"]]
    collection = loaded.collections[0]
    try:
        if not collection or not collection.objects or collection.children:
            raise ValueError("A garment needs one non-empty mesh collection")
        for obj in collection.objects:
            if obj.type != "MESH" or obj.parent is not None:
                raise ValueError(f"Garment piece must be a standalone mesh: {obj.name}")
            names = [group.name for group in obj.vertex_groups]
            weight_groups = {names[link.group] for vertex in obj.data.vertices
                             for link in vertex.groups if link.weight > 0
                             and names[link.group] != SMOOTH_REGION}
            missing = weight_groups.difference(rig.data.bones.keys())
            if missing:
                raise ValueError(f"{obj.name} needs rig bones {', '.join(sorted(missing))}")
            supported = {group.index for group in obj.vertex_groups
                         if group.name in rig.data.bones and rig.data.bones[group.name].use_deform}
            if any(not any(link.group in supported and link.weight > 0 for link in vertex.groups)
                   for vertex in obj.data.vertices):
                raise ValueError(f"{obj.name} has vertices without deform weights")
        collection[ITEM_KEY] = item_id
        collection[SLOT_KEY] = item["slot"]
        collection["wardrobe_pivot"] = item["pivot_m"]
        collection.name = item["name"]
        for obj in collection.objects:
            obj.parent = rig
            obj.matrix_parent_inverse = Matrix.Identity(4)
            armature = obj.modifiers.new("Wardrobe binding", "ARMATURE")
            armature.object = rig
            armature.use_deform_preserve_volume = True
            obj.modifiers.move(len(obj.modifiers) - 1, 0)
            if obj.vertex_groups.get(SMOOTH_REGION):
                smooth = obj.modifiers.new(SMOOTH, "SMOOTH")
                smooth.vertex_group = SMOOTH_REGION
                smooth.factor = 0.
                smooth.iterations = 2
                obj.modifiers.move(len(obj.modifiers) - 1, 0)
        install_tint(collection)
        update_fit(collection.wardrobe_fit, None)
    except Exception:
        if collection:
            remove(collection)
        raise
    previous = [entry for entry in worn(scene) if entry[SLOT_KEY] == item["slot"]]
    scene.collection.children.link(collection)
    for entry in previous:
        remove(entry)
    return collection


def make_tree(objects, depsgraph):
    points = []
    faces = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.data
        offset = len(points)
        points.extend(evaluated.matrix_world @ vertex.co for vertex in mesh.vertices)
        faces.extend(tuple(offset + index for index in face.vertices) for face in mesh.polygons)
    return BVHTree.FromPolygons(points, faces)


def contacts(scene, depsgraph):
    body = scene.wardrobe.body
    if body is None or body.type != "MESH":
        raise ValueError("Select a body mesh")
    avatar = make_tree([body], depsgraph)
    result = []
    clothing = worn(scene)
    for outfit in clothing:
        intersecting = []
        for obj in outfit.objects:
            if avatar.overlap(make_tree([obj], depsgraph)):
                intersecting.append(obj.name)
        result.append({"item": outfit[ITEM_KEY], "meshes": intersecting})
    shells = {outfit[ITEM_KEY]: make_tree(outfit.objects, depsgraph) for outfit in clothing}
    layers = [[first, second] for first, second in combinations(shells, 2)
              if shells[first].overlap(shells[second])]
    return {"frame": scene.frame_current, "body": result, "layers": layers}


def outfit_data(scene):
    return {"schema": 1, "items": [
        {"id": outfit[ITEM_KEY],
         "fit": {**{key: getattr(outfit.wardrobe_fit, key) for key in FIT_FIELDS},
                 "tint": list(outfit.wardrobe_fit.tint)}}
        for outfit in worn(scene)
    ]}
