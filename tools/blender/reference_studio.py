"""Reusable offline photographic reference profile; never modifies exported GLB."""
from math import isfinite, sqrt

PROFILES = {
    "day": {"horizon": (0.50, 0.58, 0.66), "zenith": (0.18, 0.28, 0.42), "strength": 0.8},
    "night": {"horizon": (0.12, 0.17, 0.25), "zenith": (0.015, 0.028, 0.065), "strength": 0.35},
}
GLASS = {"roughness": 0.12, "metallic": 0.0, "ior": 1.5, "transmission": 1.0, "thickness_m": 0.006, "backing_depth_m": 0.18, "backing_roughness": 0.78, "emission_noise_scale_per_m": 2.0, "emission_min_factor": 0.35}
QUALITY = {"samples": 48, "seed": 19, "adaptive_threshold": 0.03, "denoise": True, "view_transform": "AgX"}

def profile(mode):
    p = PROFILES[mode]
    if not isfinite(p["strength"]) or not 0 < p["strength"] <= 1:
        raise ValueError("invalid environment strength")
    for color in (p["horizon"], p["zenith"]):
        if len(color) != 3 or not all(isfinite(x) and 0 <= x <= 1 for x in color):
            raise ValueError("invalid environment color")
    return dict(p)

def apply_world(world, mode):
    """Directional environment radiance, not a screen overlay or city light bake."""
    p = profile(mode)
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    coords = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    magnitude = nodes.new("ShaderNodeMath")
    magnitude.operation = "ABSOLUTE"
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*p["horizon"], 1.0)
    ramp.color_ramp.elements[1].color = (*p["zenith"], 1.0)
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = p["strength"]
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(coords.outputs["Normal"], separate.inputs["Vector"])
    links.new(separate.outputs["Z"], magnitude.inputs[0])
    links.new(magnitude.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], background.inputs["Color"])
    links.new(background.outputs[0], output.inputs["Surface"])

def apply_glazing(materials):
    """Operate only on explicitly supplied dielectric reference materials."""
    for material in materials:
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = GLASS["roughness"]
        shader.inputs["Metallic"].default_value = GLASS["metallic"]
        shader.inputs["IOR"].default_value = GLASS["ior"]

def apply_quality(scene):
    scene.cycles.samples = QUALITY["samples"]
    scene.cycles.seed = QUALITY["seed"]
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = QUALITY["adaptive_threshold"]
    scene.cycles.use_denoising = QUALITY["denoise"]
    scene.view_settings.view_transform = QUALITY["view_transform"]



def inset_face(vertices, normal, depth_m, clearance_m):
    """Pure geometry: translate a planar outward-facing polygon into its opening."""
    if not all(isfinite(x) for x in (*normal, depth_m, clearance_m)):
        raise ValueError("nonfinite reference glazing geometry")
    if len(normal) != 3 or abs(sqrt(sum(x*x for x in normal))-1.0) > 1e-5:
        raise ValueError("glazing requires a unit outward normal")
    if not GLASS["thickness_m"] < depth_m < clearance_m:
        raise ValueError("backing must fit inside the available opening")
    if len(vertices) < 3 or any(len(v)!=3 or not all(isfinite(x) for x in v) for v in vertices):
        raise ValueError("invalid pane polygon")
    origin = vertices[0]
    if any(abs(sum((v[i]-origin[i])*normal[i] for i in range(3))) > 1e-5 for v in vertices):
        raise ValueError("nonplanar pane")
    return [tuple(v[i]-normal[i]*depth_m for i in range(3)) for v in vertices]


def vary_backing(material):
    """Use the original occupancy material as an interior diffuser, not glowing glass."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bs = nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = GLASS["backing_roughness"]
    bs.inputs["Metallic"].default_value = 0.0
    if bs.inputs["Emission Strength"].default_value <= 0.0:
        return
    tint = tuple(bs.inputs["Emission Color"].default_value)
    geometry = nodes.new("ShaderNodeNewGeometry")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = GLASS["emission_noise_scale_per_m"]
    noise.inputs["Detail"].default_value = 1.5
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (GLASS["emission_min_factor"],)*3+(1.0,)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1.0,)*4
    multiply = nodes.new("ShaderNodeMixRGB")
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1.0
    multiply.inputs[1].default_value = tint
    links.new(geometry.outputs["Position"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], multiply.inputs[2])
    links.new(multiply.outputs[0], bs.inputs["Emission Color"])


def build_glazing_layers(objects, collection, clearance_m):
    """Offline reference only, after export. Inputs are explicit pane batches.

    Keep original opening partitions and occupancy; place a nonemissive, thin
    dielectric pane in front of a recessed, softly varying opaque diffuser.
    The existing backing material references still control day/night emission.
    """
    import bpy
    objects = list(objects)
    if not objects or not GLASS["thickness_m"] < GLASS["backing_depth_m"] < clearance_m:
        raise ValueError("invalid glazing batches or clearance")
    glass = bpy.data.materials.new("Reference thin dielectric")
    glass.use_nodes = True
    apply_glazing([glass])
    bs = glass.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    bs.inputs["Transmission Weight"].default_value = GLASS["transmission"]
    counts = {}
    seen_materials = set()
    for obj in objects:
        mesh = obj.data
        if len(mesh.materials) != 1 or not mesh.polygons:
            raise ValueError("expected single-material pane batch")
        material = mesh.materials[0]
        if material.name not in seen_materials:
            vary_backing(material)
            seen_materials.add(material.name)
        verts, faces = [], []
        for face in mesh.polygons:
            points = [tuple(mesh.vertices[i].co) for i in face.vertices]
            moved = inset_face(points, tuple(face.normal), GLASS["backing_depth_m"], clearance_m)
            faces.append(tuple(range(len(verts), len(verts)+len(moved))))
            verts.extend(moved)
        backing_mesh = bpy.data.meshes.new(obj.name + "_reference_backing")
        backing_mesh.from_pydata(verts, [], faces)
        if backing_mesh.validate(verbose=False):
            raise RuntimeError("invalid reference backing mesh")
        backing_mesh.update()
        if len(backing_mesh.polygons) != len(mesh.polygons):
            raise RuntimeError("reference pane coverage changed")
        backing_mesh.materials.append(material)
        backing = bpy.data.objects.new(obj.name + "_reference_backing", backing_mesh)
        collection.objects.link(backing)
        backing.matrix_world = obj.matrix_world.copy()
        mesh.materials[0] = glass
        solidify = obj.modifiers.new("Reference pane thickness", "SOLIDIFY")
        solidify.thickness = GLASS["thickness_m"]
        solidify.offset = -1.0
        counts[obj.name] = len(faces)
    return counts
