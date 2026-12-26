"""Offline regression tests for central Blender provisioning (no network or sudo)."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("provision_blender.sh")
MOCK = '''#!/usr/bin/env python3
import os, pathlib, shutil, sys, time
root = pathlib.Path(os.environ["MOCK_ROOT"])
mode = os.environ["MOCK_MODE"]
cmd = pathlib.Path(sys.argv[0]).name
# Mutual rendezvous proves both provisioning operations started independently.
me, peer = ("apt", "curl") if cmd == "sudo" else ("curl", "apt")
(root / me).touch()
if mode not in ("cache_hit", "cache_corrupt"):
    for _ in range(250):
        if (root / peer).exists():
            break
        time.sleep(0.02)
    else:
        sys.exit(90)
if cmd == "sudo":
    sys.exit(17 if mode == "apt_fail" else 0)
args = sys.argv[1:]
i = args.index("-o")
url, dest = args[i-1], pathlib.Path(args[i+1])
if "download.blender.org" in url:
    sys.exit(22)  # exercise the original mirror fallback
shutil.copyfile(root / "fixture.tar.xz", dest)
'''


@unittest.skipUnless(all(shutil.which(x) for x in ("bash", "tar", "python3")), "Provisioning tools required")
class ProvisionBlenderTest(unittest.TestCase):
    def run_case(self, mode):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            for name in ("sudo", "curl"):
                p = bin_dir / name
                p.write_text(MOCK)
                p.chmod(0o755)
            version = "4.2.9"
            directory = f"blender-{version}-linux-x64"
            archive = root / "fixture.tar.xz"
            with tarfile.open(archive, "w:xz") as tar:
                data = b"fixture"
                info = tarfile.TarInfo(f"{directory}/blender")
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
            if mode == "tar_fail":
                archive.write_bytes(b"not a tar archive")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            if mode == "bad_hash":
                digest = "0" * 64
            # Private fixture lock: never change the real vendor pins.
            scripts = root / "tools" / "integration"
            scripts.mkdir(parents=True)
            for name in ("provision_blender.sh", "toolchain.py"):
                shutil.copyfile(SCRIPT.with_name(name), scripts / name)
            item = {"version": version, "archive": f"{directory}.tar.xz",
                    "sha256": digest, "bytes": archive.stat().st_size,
                    "urls": ["https://download.blender.org/" + directory + ".tar.xz",
                             "https://mirror.clarkson.edu/" + directory + ".tar.xz"]}
            (root / "toolchain.lock.json").write_text(json.dumps({
                "schema": 1, "platform": "linux-x86_64", "tools": {"blender": item}}))

            runner = root / "runner"
            runner.mkdir()
            if mode in ("cache_hit", "cache_corrupt"):
                cached = runner / "gotham-toolchain" / "blender" / item["archive"]
                cached.parent.mkdir(parents=True)
                data = archive.read_bytes()
                if mode == "cache_corrupt":
                    data = bytes([data[0] ^ 1]) + data[1:]
                cached.write_bytes(data)
            github_path = root / "github_path"
            github_path.touch()
            env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                       MOCK_ROOT=str(root), MOCK_MODE=mode, RUNNER_TEMP=str(runner),
                       BLENDER_VERSION=version, GITHUB_PATH=str(github_path))
            result = subprocess.run(["bash", str(scripts / "provision_blender.sh")], env=env, capture_output=True, text=True, timeout=30)
            self.assertTrue((root / "apt").exists(), result.stdout + result.stderr)
            self.assertEqual((root / "curl").exists(), mode not in ("cache_hit", "cache_corrupt"))
            if mode in ("success", "cache_hit"):
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(github_path.read_text(), str(runner / directory) + "\n")
                self.assertEqual((runner / directory / "blender").read_bytes(), b"fixture")
                if mode == "success":
                    self.assertIn("mirror.clarkson.edu", result.stderr)
                    self.assertIn("cache=miss", result.stderr)
                else:
                    self.assertIn("cache=hit", result.stderr)
            else:
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(github_path.read_text(), "", result.stdout + result.stderr)
                if mode in ("bad_hash", "cache_corrupt"):
                    self.assertFalse((runner / directory).exists())

    def test_parallel_success_and_fallback(self):
        self.run_case("success")

    def test_library_failure(self):
        self.run_case("apt_fail")

    def test_bad_archive_hash(self):
        self.run_case("bad_hash")

    def test_extract_failure(self):
        self.run_case("tar_fail")

    def test_verified_cache_hit_without_download(self):
        self.run_case("cache_hit")

    def test_corrupt_cache_fails_closed(self):
        self.run_case("cache_corrupt")
