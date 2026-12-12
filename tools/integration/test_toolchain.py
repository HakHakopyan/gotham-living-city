"""Portable integrity/lock regression tests with real hashes and fixture archives."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import os
import shutil
import zipfile

import toolchain


class ToolchainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lock = self.root / "toolchain.lock.json"
        self.data = b"trusted archive fixture"
        self.item = {"version": "1", "archive": "fixture.zip",
                     "bytes": len(self.data), "sha256": hashlib.sha256(self.data).hexdigest(),
                     "urls": ["https://first.example/fixture.zip", "https://second.example/fixture.zip"]}
        self.write_lock()
        p = patch.object(toolchain, "LOCK", self.lock)
        p.start()
        self.addCleanup(p.stop)

    def write_lock(self):
        self.lock.write_text(json.dumps({"schema": 1, "platform": "linux-x86_64", "tools": {"fixture": self.item}}))

    def test_version_mismatch_no_network(self):
        with patch.object(toolchain.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "differs from lock"):
                toolchain.fetch("fixture", "2", self.root / "cache")
            run.assert_not_called()

    def test_cold_fallback_and_warm_hit(self):
        def download(args, **kwargs):
            path = Path(args[-1])
            path.write_bytes(b"bad" if "first.example" in args[-3] else self.data)
        with patch.object(toolchain.subprocess, "run", side_effect=download) as run:
            target = toolchain.fetch("fixture", "1", self.root / "cache")
            self.assertEqual(target.read_bytes(), self.data)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(toolchain.fetch("fixture", "1", self.root / "cache"), target)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_bad_cache_no_network(self):
        cache = self.root / "cache"
        cache.mkdir()
        (cache / self.item["archive"]).write_bytes(b"x" * len(self.data))
        with patch.object(toolchain.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                toolchain.fetch("fixture", "1", cache)
            run.assert_not_called()

    def test_symlink_rejected(self):
        cache = self.root / "cache"
        cache.mkdir()
        source = self.root / "source"
        source.write_bytes(self.data)
        (cache / self.item["archive"]).symlink_to(source)
        with self.assertRaisesRegex(ValueError, "not a regular archive"):
            toolchain.fetch("fixture", "1", cache)

    def test_all_downloads_rejected_no_cache_file(self):
        def download(args, **kwargs):
            Path(args[-1]).write_bytes(b"invalid")
        with patch.object(toolchain.subprocess, "run", side_effect=download):
            cache = self.root / "cache"
            with self.assertRaisesRegex(ValueError, "no verified download"):
                toolchain.fetch("fixture", "1", cache)
            self.assertEqual(list(cache.iterdir()), [])

    def test_unsafe_archive_name(self):
        self.item["archive"] = "../escape"
        self.write_lock()
        with self.assertRaisesRegex(ValueError, "unsafe archive"):
            toolchain.entry("fixture", "1")


@unittest.skipUnless(all(shutil.which(x) for x in ("bash", "unzip", "python3")), "Provisioning tools required")
class GodotProvisionTests(unittest.TestCase):
    def test_verified_editor_and_templates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scripts = root / "tools" / "integration"
            scripts.mkdir(parents=True)
            for name in ("toolchain.py", "provision_godot.sh"):
                shutil.copyfile(Path(toolchain.__file__).with_name(name), scripts / name)
            runner = root / "runner"
            home = root / "home"
            home.mkdir()
            path = root / "github_path"
            path.touch()
            version = "4.5.1-stable"
            items = {}
            for key, name, inner in (
                ("godot", "editor.zip", f"Godot_v{version}_linux.x86_64"),
                ("godot-templates", "templates.tpz", "templates/android_source.zip"),
            ):
                cache = runner / "gotham-toolchain" / key
                cache.mkdir(parents=True)
                archive = cache / name
                with zipfile.ZipFile(archive, "w") as z:
                    z.writestr(inner, b"fixture")
                items[key] = {"version": version, "archive": name, "bytes": archive.stat().st_size,
                              "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                              "urls": ["https://invalid.example/" + name]}
            (root / "toolchain.lock.json").write_text(json.dumps({
                "schema": 1, "platform": "linux-x86_64", "tools": items}))
            env = dict(os.environ, GODOT_VERSION=version, RUNNER_TEMP=str(runner),
                       GITHUB_PATH=str(path), HOME=str(home))
            result = subprocess.run(["bash", str(scripts / "provision_godot.sh"), "--templates"],
                                    env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr.count("cache=hit"), 2)
            self.assertEqual(path.read_text(), str(runner / "godot") + "\n")
            self.assertEqual((runner / "godot" / "godot").read_bytes(), b"fixture")
            self.assertEqual((home / ".local/share/godot/export_templates/4.5.1.stable/android_source.zip").read_bytes(), b"fixture")
