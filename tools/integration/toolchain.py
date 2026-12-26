"""Central integration: restore only immutable, verified vendor archives."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

LOCK = Path(__file__).resolve().parents[2] / "toolchain.lock.json"


def entry(tool, version):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if lock["schema"] != 1 or lock["platform"] != "linux-x86_64":
        raise ValueError("unsupported toolchain lock")
    item = lock["tools"][tool]
    if item["version"] != version:
        raise ValueError(f"{tool}: requested version {version} differs from lock")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", item["archive"]) or item["archive"] in (".", ".."):
        raise ValueError("unsafe archive name")
    if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) or type(item["bytes"]) is not int or item["bytes"] <= 0:
        raise ValueError("invalid digest or size")
    if not item["urls"] or any(not u.startswith("https://") for u in item["urls"]):
        raise ValueError("invalid source URL")
    return item


def verify(path, item):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not a regular archive: {path}")
    if path.stat().st_size != item["bytes"]:
        raise ValueError(f"archive size mismatch: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != item["sha256"]:
        raise ValueError(f"archive SHA-256 mismatch: {path}")


def fetch(tool, version, directory):
    item = entry(tool, version)
    started = time.monotonic()
    directory = Path(directory)
    if directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError("symlink cache directory")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / item["archive"]
    if target.exists() or target.is_symlink():
        # Fail closed on corruption; an immutable Actions cache cannot be overwritten.
        verify(target, item)
        state = "hit"
    else:
        state = "miss"
        with tempfile.TemporaryDirectory(prefix=".download-", dir=directory) as tmp:
            candidate = Path(tmp) / item["archive"]
            for url in item["urls"]:
                candidate.unlink(missing_ok=True)
                print(f"Downloading pinned {tool}: {url}", file=sys.stderr)
                try:
                    subprocess.run(["curl", "-fL", "--retry", "2" if tool == "blender" else "3",
                                    "--connect-timeout", "20", "--max-time", "300", url, "-o", str(candidate)],
                                   check=True, stdout=sys.stderr)
                    verify(candidate, item)
                except (OSError, ValueError, subprocess.CalledProcessError) as error:
                    print(f"Rejected download: {error}", file=sys.stderr)
                    continue
                candidate.replace(target)
                break
            else:
                raise ValueError(f"no verified download available for {tool}")
    print(f"toolchain {tool}@{version}: cache={state}, sha256={item['sha256']}, "
          f"bytes={item['bytes']}, fetch_verify_seconds={time.monotonic()-started:.3f}", file=sys.stderr)
    return target.resolve()


def main():
    if len(sys.argv) != 4:
        raise ValueError("usage: toolchain.py TOOL VERSION CACHE_DIRECTORY")
    print(fetch(*sys.argv[1:]))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Toolchain provisioning failed: {error}", file=sys.stderr)
        sys.exit(1)
