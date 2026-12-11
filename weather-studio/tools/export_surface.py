"""Blender-only neutral fixture exporter; output paths supplied by caller."""
import bpy
import hashlib
import itertools
import json
import sys
from pathlib import Path

def export(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = "Sample"
    obj.dimensions = (2.4, 1.8, 1.2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mat = bpy.data.materials.new("lab_metal")
    mat.diffuse_color = (0.15, 0.18, 0.22, 1.0)
    obj.data.materials.append(mat)
    # Convert all eight local bound corners from Blender Z-up to glTF Y-up.
    corners = [(float(x), float(z), -float(y)) for x,y,z in obj.bound_box]
    low = [min(p[i] for p in corners) for i in range(3)]
    high = [max(p[i] for p in corners) for i in range(3)]
    glb = output / "sample.glb"
    result = bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", export_yup=True)
    if "FINISHED" not in result:
        raise RuntimeError("GLB export failed")
    metadata = {"schema_version":1,"asset_id":"lab.sample",
                "glb_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),
                "coordinate_system":"gltf_y_up_meters",
                "surfaces":[{"id":"shell","node_path":"Sample","material_id":"lab.metal",
                "proxy":{"kind":"local_aabb","min_m":low,"size_m":[b-a for a,b in zip(low,high)]},
                "snow_retention":0.65,"water_absorption":0.0,"drainage_per_second":0.2}]}
    (output / "sample.surface.json").write_text(json.dumps(metadata,indent=2,allow_nan=False)+"\n")
    print("Surface fixture export PASS", bpy.app.version_string)

if __name__ == "__main__":
    export(Path(sys.argv[sys.argv.index("--")+1]).resolve())
