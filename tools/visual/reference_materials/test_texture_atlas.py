"""Run with Blender background Python to verify a square atlas from a narrow source."""

from pathlib import Path
import sys
import tempfile

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import texture_atlas


def test_square_atlas():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    mesh = bpy.context.active_object
    material = bpy.data.materials.new("Narrow reference")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    source = bpy.data.images.new("Narrow source", 256, 8)
    source.generated_color = (0.32, 0.12, 0.08, 1)
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = source
    tree.nodes.active = image
    emission = tree.nodes.new("ShaderNodeEmission")
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(image.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs[0], output.inputs["Surface"])
    mesh.data.materials.append(material)

    with tempfile.TemporaryDirectory() as directory:
        texture_atlas.bake(bpy.context.scene, mesh, 128, None, "projection", Path(directory))
        atlas = mesh.data.uv_layers["Reference atlas"]
        u_values = [coord.uv.x for coord in atlas.data]
        v_values = [coord.uv.y for coord in atlas.data]
        assert max(u_values) - min(u_values) > 0.5
        assert max(v_values) - min(v_values) > 0.5
        baked = bpy.data.images["Reference atlas"]
        assert max(baked.pixels[:][0::4]) > 0.1


if __name__ == "__main__":
    test_square_atlas()
