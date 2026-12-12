"""Build content-free scenes and check that a moved landmark stays moved in the review."""
from array import array
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import bpy


def right_shape_center(path):
    img = bpy.data.images.load(str(path))
    width, height = img.size
    pixels = array("f", [0]) * (width * height * 4)
    img.pixels.foreach_get(pixels)
    silhouette = [x for x in range(width // 2, width) for y in range(height)
                  if pixels[(y * width + x) * 4 + 3] > .5]
    bpy.data.images.remove(img)
    assert 400 < len(silhouette) < 800, (path, len(silhouette))
    return sum(silhouette) / len(silhouette)


def main():
    directory = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="reference-review-test-") as temp:
        root = Path(temp)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        bpy.ops.object.camera_add(location=(0, -6, 0), rotation=(1.57079632679, 0, 0))
        scene.camera = bpy.context.object
        scene.camera.data.type = "ORTHO"
        scene.camera.data.ortho_scale = 4
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.resolution_x = 200
        scene.render.resolution_y = 150
        scene.render.resolution_percentage = 100
        for name, x in (("fixed", -1.0), ("movable", 1.0)):
            bpy.ops.mesh.primitive_cube_add(size=.5, location=(x, 0, 0))
            bpy.context.object.name = name
        scene.render.filepath = str(root / "reference.png")
        bpy.ops.render.render(write_still=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(root / "base.blend"))
        scene.objects["movable"].location.x += .4
        bpy.ops.wm.save_as_mainfile(filepath=str(root / "candidate.blend"))
        breakdown = {"definition_node": "fixture",
                     "reference": {"path": "reference.png", "image_size_px": [200, 150],
                                   "sha256": hashlib.sha256((root / "reference.png").read_bytes()).hexdigest()},
                     "views": {"front": {"crop_px": [0, 0, 200, 150],
                                         "landmarks_px": {"a": [50, 75], "b": [150, 75]}}},
                     "parts": [{"id": "test-block", "label": "Block", "regions_px": {"front": [134, 60, 166, 90]}}]}
        cameras = {"front": {"direction": [0, -1, 0], "landmarks": {"a": "fixed", "b": "movable"}}}
        (root / "breakdown.json").write_text(json.dumps(breakdown))
        (root / "cameras.json").write_text(json.dumps(cameras))
        command = [bpy.app.binary_path, "-b", "--factory-startup", "--disable-autoexec",
                   "--python-exit-code", "1", "--python", str(directory / "render.py"), "--",
                   "--breakdown", "breakdown.json", "--cameras", "cameras.json", "--baseline",
                   "base.blend", "--candidate", "candidate.blend", "--out", "review"]
        subprocess.run(command, cwd=root, check=True)
        report = json.loads((root / "review/review.json").read_text())["views"]["front"]
        assert report["baseline_delta_px"] == {"a": [0, 0], "b": [0, 0]}, report
        assert report["candidate_delta_px"] == {"a": [0, 0], "b": [20, 0]}, report
        output = root / "review"
        frame_shift = right_shape_center(output / "front-candidate.png") - right_shape_center(output / "front-baseline.png")
        assert abs(frame_shift - 20) < .75, frame_shift
        assert (output / "index.html").is_file()
        (root / "reference.png").write_bytes(b"tamper")
        command[-1] = "tampered-review"
        bad = subprocess.run(command, cwd=root, text=True, capture_output=True)
        assert bad.returncode != 0 and "Reference SHA-256 differs" in bad.stderr and not (root / command[-1]).exists()
        print("PASS: fixed camera preserves 20 px displacement; invalid reference rejected")


if __name__ == "__main__":
    main()
