"""Synthetic byte-handoff and review staging tests. No product Definition dependency."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from street_runtime_bundle import (REVIEW_FILES, REVIEW_MANIFEST, digest, stage_review,
                                   verify_bundle, verify_review, write_zip)


def put(root, name, data):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else (json.dumps(data, sort_keys=True) + "\n").encode())
    return digest(p)


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.root.mkdir()
        self.bundle = Path(self.temp.name) / "bundle"
        self.bundle.mkdir()
        self.out = Path(self.temp.name) / "review"
        for name in REVIEW_FILES:
            put(self.root, name, name.encode())
        (self.root / "weather-studio/.gdignore").touch()
        put(self.root, "project.godot", b'[application]\nrun/main_scene="res://city/preview.tscn"\n[rendering]\nrenderer/rendering_method="mobile"\nrenderer/rendering_method.mobile="mobile"\n')
        put(self.root, "export_presets.cfg", b"should never enter review")
        style = b"{}"
        self.style_path = "synthetic/style.json"
        put(self.root, self.style_path, style)
        put(self.bundle, "style.json", style)
        producer = put(self.root, "tools/materials/bake_street_light_field.py", b"producer")
        source_name = "synthetic/input.txt"
        source_hash = put(self.root, source_name, b"input")
        rh = put(self.bundle, "residual.glb.bin", b"residual")
        ph = put(self.bundle, "prepared.glb.bin", b"prepared")
        maps = {n: {"file": n + ".png", "sha256": put(self.bundle, "surface-pack/" + n + ".png.bin", n.encode())} for n in ("albedo", "normal", "orm")}
        pack = {"recipe_sha256": "a", "producer_sha256": "b", "tiles": {"tile": {"maps": maps}}, "signs": {}}
        put(self.bundle, "surface-pack/manifest.json", pack)
        self.layout = {"entities": [{"asset": "residual"}], "surface_pack": {"recipe_sha256": "a", "producer_sha256": "b"}, "factory": {"schema": 1, "fallback_allowed": False, "release_authorized": False, "residual_glbs": {"residual": rh}, "resources": {"prepared": {"glb_sha256": ph}}, "instances": [{"asset": "prepared"}], "source_hashes": {source_name: source_hash}}}
        layout_hash = put(self.bundle, "runtime-layout.json", self.layout)
        field = {"layout_sha256": layout_hash, "producer_sha256": producer, "files": {n: {"file": n + ".png", "sha256": put(self.bundle, n + ".png.bin", n.encode())} for n in ("light_north", "light_south", "wet_mask")}}
        put(self.bundle, "light-field.json", field)
        self.remanifest()

    def remanifest(self):
        files = {p.relative_to(self.bundle).as_posix(): digest(p) for p in self.bundle.rglob("*") if p.is_file() and p.name != "bundle.json"}
        m = {"schema": 1, "scope": "diagnostic_runtime_candidate", "release_authorized": False, "layout_sha256": files["runtime-layout.json"], "files": files, "bytes": sum((self.bundle / p).stat().st_size for p in files)}
        put(self.bundle, "bundle.json", m)

    def test_stage_exact_review_without_export_or_ignored_weather(self):
        source_before = digest(self.root / "project.godot")
        original = verify_bundle(self.bundle, self.root, self.style_path)
        result = stage_review(self.root, self.bundle, self.out, self.style_path)
        self.assertEqual(result, verify_review(self.out, self.root, self.style_path))
        self.assertEqual(result["bundle_manifest_sha256"], digest(self.bundle / "bundle.json"))
        self.assertEqual(digest(self.root / "project.godot"), source_before)
        self.assertIn('run/main_scene="res://city/cinematic_street.tscn"', (self.out / "project.godot").read_text())
        self.assertFalse((self.out / "weather-studio/.gdignore").exists())
        self.assertFalse((self.out / "export_presets.cfg").exists())
        self.assertFalse(result["release_authorized"])
        self.assertFalse(result["renderer_verified"])
        self.assertEqual(original, verify_bundle(self.out / "assets/generated/street"))

    def test_modified_bytes_rejected(self):
        put(self.bundle, "prepared.glb.bin", b"changed")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_bundle(self.bundle)

    def test_recomputed_outer_manifest_cannot_hide_bad_nested_asset(self):
        put(self.bundle, "prepared.glb.bin", b"changed")
        self.remanifest()
        with self.assertRaisesRegex(ValueError, "nested resource declarations"):
            verify_bundle(self.bundle)

    def test_missing_and_untracked_files_rejected(self):
        (self.bundle / "prepared.glb.bin").unlink()
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            verify_bundle(self.bundle)
        put(self.bundle, "prepared.glb.bin", b"prepared")
        put(self.bundle, "extra.glb.bin", b"extra")
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            verify_bundle(self.bundle)

    def test_stale_source_rejected_before_staging(self):
        put(self.root, "synthetic/input.txt", b"changed")
        with self.assertRaisesRegex(ValueError, "stale factory source"):
            stage_review(self.root, self.bundle, self.out, self.style_path)
        self.assertFalse(self.out.exists())

    def test_changed_review_source_rejected(self):
        stage_review(self.root, self.bundle, self.out, self.style_path)
        put(self.root, REVIEW_FILES[0], b"changed")
        with self.assertRaisesRegex(ValueError, "stale review source"):
            verify_review(self.out, self.root, self.style_path)

    def test_review_cannot_claim_release_or_renderer_verification(self):
        stage_review(self.root, self.bundle, self.out, self.style_path)
        m = json.loads((self.out / REVIEW_MANIFEST).read_text())
        m["renderer_verified"] = True
        put(self.out, REVIEW_MANIFEST, m)
        with self.assertRaisesRegex(ValueError, "invalid review contract"):
            verify_review(self.out)

    def test_symlink_rejected(self):
        file = self.bundle / "prepared.glb.bin"
        file.unlink()
        file.symlink_to(self.bundle / "residual.glb.bin")
        with self.assertRaisesRegex(ValueError, "unexpected symlink"):
            verify_bundle(self.bundle)

    def test_transport_determinism_and_source_style(self):
        a, b = self.root / "a.zip", self.root / "b.zip"
        self.assertEqual(write_zip(self.bundle, a), write_zip(self.bundle, b))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with self.assertRaisesRegex(ValueError, "new external ZIP"):
            write_zip(self.bundle, a)
        with self.assertRaisesRegex(ValueError, "explicit style path"):
            verify_bundle(self.bundle, self.root)
        put(self.root, self.style_path, b"changed")
        with self.assertRaisesRegex(ValueError, "stale style"):
            verify_bundle(self.bundle, self.root, self.style_path)

    def test_explicit_geography_can_stage_without_legacy_street_maps(self):
        self.layout["geography"]={"schema":1,"surfaces":[
            {"id":"deck","material":"deck","elevation_m":0.4,
             "points":[[0,0],[5,1],[4,3],[-1,2]]}]}
        self.layout["views"]=[{"id":"bridge","position":[0,2,-4],"target":[1,0,2],"fov":45}]
        del self.layout["surface_pack"]
        shutil.rmtree(self.bundle / "surface-pack")
        for name in ("light-field.json","light_north.png.bin","light_south.png.bin","wet_mask.png.bin"):
            (self.bundle / name).unlink()
        put(self.bundle, "runtime-layout.json", self.layout)
        for dest in (self.bundle / "style.json",self.root / self.style_path):
            put(dest.parent, dest.name, {"materials":{"deck":{}}})
        self.remanifest()
        review = stage_review(self.root, self.bundle, self.out, self.style_path)
        layout_path = next(name for name in review["files"] if name.endswith("/runtime-layout.json"))
        runtime = json.loads((self.out / layout_path).read_text())
        self.assertEqual(runtime["geography"],self.layout["geography"])
        with self.assertRaisesRegex(ValueError,"require a compatible viewer"):
            write_zip(self.bundle,self.root / "mobile.zip")
        self.assertFalse((self.root / "mobile.zip").exists())

    def test_existing_destination_rejected(self):
        self.out.mkdir()
        sentinel = self.out / "keep.txt"
        sentinel.write_text("do not modify")
        with self.assertRaisesRegex(ValueError, "new review directory required"):
            stage_review(self.root, self.bundle, self.out, self.style_path)
        self.assertEqual(sentinel.read_text(), "do not modify")


if __name__ == "__main__":
    unittest.main()
