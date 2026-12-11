"""Verify cached extracted tool files against the pinned vendor archive.
Never trust a manifest restored from the same cache as the executable.
"""
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from toolchain import fetch

def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()

def safe_name(name):
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or not p.parts:
        raise ValueError("unsafe archive member")
    return p.as_posix()

def expected(archive):
    result = {}
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                n = safe_name(m.filename)
                mode = m.external_attr >> 16
                if m.is_dir():
                    continue
                if stat.S_ISLNK(mode) or n in result:
                    raise ValueError("unsupported ZIP member")
                with z.open(m) as s:
                    result[n] = ("file", digest(s), bool(mode & 0o111))
    else:
        with tarfile.open(archive, "r:xz") as t:
            for m in t:
                n = safe_name(m.name)
                if m.isdir():
                    continue
                if n in result:
                    raise ValueError("duplicate archive member")
                if m.issym():
                    result[n] = ("link", m.linkname, False)
                elif m.isfile():
                    with t.extractfile(m) as s:
                        result[n] = ("file", digest(s), bool(m.mode & 0o111))
                else:
                    raise ValueError("unsupported TAR member")
    return result

def actual(folder):
    result = {}
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("invalid extracted directory")
    for root, dirs, files in os.walk(folder, followlinks=False):
        for name in list(dirs) + files:
            p = Path(root) / name
            n = p.relative_to(folder).as_posix()
            st = p.lstat()
            if stat.S_ISLNK(st.st_mode):
                result[n] = ("link", os.readlink(p), False)
                if name in dirs:
                    dirs.remove(name)
            elif stat.S_ISREG(st.st_mode):
                with p.open("rb") as s:
                    result[n] = ("file", digest(s), bool(st.st_mode & 0o111))
            elif not stat.S_ISDIR(st.st_mode):
                raise ValueError("unsupported extracted file")
    return result

def prepare(tool, version, runner):
    started = time.monotonic()
    runner = Path(runner).resolve()
    archive = fetch(tool, version, runner / "gotham-toolchain" / tool)
    root = runner / "gotham-extracted" / tool
    if root.parent.is_symlink():
        raise ValueError("unsafe cache parent")
    root.parent.mkdir(parents=True, exist_ok=True)
    state = "miss"
    # Cache is opt-in: archive comparison is expensive, measure before promotion.
    if root.exists() or root.is_symlink():
        try:
            if actual(root) == expected(archive):
                state = "verified-hit"
            else:
                state = "rejected"
        except (OSError, ValueError):
            state = "rejected"
        if state != "verified-hit":
            if root.is_symlink():
                root.unlink()
            else:
                shutil.rmtree(root)
    if state != "verified-hit":
        with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
            out = Path(tmp) / "tree"
            out.mkdir()
            if tool == "blender":
                subprocess.run(["tar", "-xf", str(archive), "-C", str(out)], check=True)
            else:
                subprocess.run(["unzip", "-q", str(archive), "-d", str(out)], check=True)
            out.rename(root)
    print(f"extracted {tool}: {state}, seconds={time.monotonic()-started:.3f}", file=sys.stderr)
    return root

if __name__ == "__main__":
    print(prepare(*sys.argv[1:]))
