"""Offline regression tests for central Blender provisioning (no network or sudo)."""
import hashlib
import io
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
if url.endswith(".sha256"):
    dest.write_text((root / "checksum").read_text())
else:
    shutil.copyfile(root / "fixture.tar.xz", dest)
'''


@unittest.skipUnless(all(shutil.which(x) for x in ("bash", "tar", "sha256sum")), "Linux provisioning tools required")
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
            (root / "checksum").write_text(f"{digest}  {directory}.tar.xz\n")
            runner = root / "runner"
            runner.mkdir()
            github_path = root / "github_path"
            github_path.touch()
            env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                       MOCK_ROOT=str(root), MOCK_MODE=mode, RUNNER_TEMP=str(runner),
                       BLENDER_VERSION=version, GITHUB_PATH=str(github_path))
            result = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=30)
            self.assertTrue((root / "apt").exists() and (root / "curl").exists(), result.stdout + result.stderr)
            if mode == "success":
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(github_path.read_text(), str(runner / directory) + "\n")
                self.assertEqual((runner / directory / "blender").read_bytes(), b"fixture")
                self.assertIn("mirror.clarkson.edu", result.stdout)
            else:
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(github_path.read_text(), "", result.stdout + result.stderr)
                if mode == "bad_hash":
                    self.assertFalse((runner / directory).exists())

    def test_parallel_success_and_fallback(self):
        self.run_case("success")

    def test_library_failure(self):
        self.run_case("apt_fail")

    def test_bad_archive_hash(self):
        self.run_case("bad_hash")

    def test_extract_failure(self):
        self.run_case("tar_fail")
