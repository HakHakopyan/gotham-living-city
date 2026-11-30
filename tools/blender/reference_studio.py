"""Reusable offline photographic reference profile; never modifies exported GLB."""
from math import isfinite

PROFILES = {
    "day": {"horizon": (0.50, 0.58, 0.66), "zenith": (0.18, 0.28, 0.42), "strength": 0.8},
    "night": {"horizon": (0.12, 0.17, 0.25), "zenith": (0.015, 0.028, 0.065), "strength": 0.35},
}
GLASS = {"roughness": 0.12, "metallic": 0.0, "ior": 1.5}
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
