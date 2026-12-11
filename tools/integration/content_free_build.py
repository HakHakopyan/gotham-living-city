"""Build the real SDK source tree with no product data and swap fixture content.

No selected-test filtering: run all Go packages, race tests, vet and CLI.
The source workspace is isolated, not an OS security sandbox.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from verify_components import ROOT

FIXTURE = "sdk/cmd/gotham/testdata/grac-contract.assets.json"
JOB = "sdk/cmd/gotham/testdata/pipeline-contract.job.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def copy_sdk(root, destination):
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "sdk"], cwd=root).decode().split("\0")
    copied = {}
    for rel in sorted(set(tracked) - {""}):
        p = Path(rel)
        if not (p.suffix == ".go" or rel in ("sdk/go.mod", "sdk/go.sum")
                or ("testdata" in p.parts and p.suffix == ".json")):
            continue
        source = root / rel
        if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()):
            raise ValueError("unsafe SDK source: " + rel)
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        copied[rel] = digest(target)
    for rel in ("sdk/go.mod", FIXTURE, JOB):
        if rel not in copied:
            raise ValueError("missing independent input " + rel)
    if (destination / "sdk/registry.json").exists():
        raise ValueError("product registry copied")
    return copied


def run(args, cwd, env, log):
    completed = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    log.write_text(completed.stdout, encoding="utf-8")
    print(completed.stdout, end="", flush=True)
    if completed.returncode:
        raise subprocess.CalledProcessError(completed.returncode, args)
    return completed.stdout


def exercise(root, binary, env, logs, manifest, job_id, expected_faces, expected_size):
    for op in ("plan", "run", "resume"):
        run([str(binary), "pipeline", "job", op, manifest], root, env,
            logs / (job_id + "-" + op + ".log"))
    folder = root / "build/jobs" / job_id
    receipt = read(folder / "report.json")
    journal = read(root / "build/pipeline" / (job_id + "-job.json"))
    if not (receipt["faces"] == expected_faces and receipt["size_m"] == expected_size
            and receipt["mesh_sha256"] == digest(folder / "mesh.mesh.json")
            and receipt["release_authorized"] is False and journal["state"] == "TECHNICAL_PASS"
            and all(row["attempts"] == 1 for row in journal["tasks"].values())):
        raise ValueError("job contract/resume mismatch: " + job_id)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {"schema": 1, "status": "FAIL", "scope": "content_free_go_sdk",
              "release_authorized": False}
    try:
        with tempfile.TemporaryDirectory(prefix="definition-free-") as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            copied = copy_sdk(ROOT, root)
            report["copied_files"] = copied
            report["absent_product_inputs"] = [
                "sdk/registry.json", "world-definition", "city", "assets", "docs", "tools"]
            if any((root / p).exists() for p in report["absent_product_inputs"]):
                raise ValueError("unexpected product inputs")
            env = {k: v for k, v in os.environ.items() if not k.startswith("GOTHAM_")}
            env.update(GOWORK="off", GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local")
            sdk = root / "sdk"
            binary = Path(tmp) / "engine"
            packages = run(["go", "list", "./..."], sdk, env, output / "packages.log").splitlines()
            report["packages"] = packages
            run(["go", "test", "-count=1", "-race", "./..."], sdk, env, output / "tests.log")
            run(["go", "vet", "./..."], sdk, env, output / "vet.log")
            run(["go", "build", "-trimpath", "-o", str(binary), "./cmd/gotham"], sdk, env,
                output / "build.log")
            report["binary_sha256"] = digest(binary)
            first = exercise(root, binary, env, output, JOB, "engine_contract", 18, [3.5, 2, 7])
            cat = read(root / FIXTURE)
            mapping = {n["id"]: "alternate.node" + str(i) for i, n in enumerate(cat["nodes"])}
            def rename(value):
                old, sep, version = value.partition("@")
                return mapping[old] + sep + version
            for node in cat["nodes"]:
                node["id"] = mapping[node["id"]]
                if node["compiler"] == "box/v1":
                    node["parameters"]["height_cm"] *= 2
                for part in node.get("parts", []):
                    part["ref"] = rename(part["ref"])
            cat["roots"] = [rename(ref) for ref in cat["roots"]]
            write(root / "alternate.assets.json", cat)
            spec = read(root / JOB)
            spec["id"] = "alternate_contract"
            for step in spec["tasks"]:
                step["input"] = step["input"].replace("build/jobs/engine_contract/", "build/jobs/alternate_contract/")
                step["output"] = step["output"].replace("build/jobs/engine_contract/", "build/jobs/alternate_contract/")
                if step["operation"] == "compile_mesh":
                    step["input"] = "alternate.assets.json"
                    step["ref"] = cat["roots"][0]
            write(root / "alternate.job.json", spec)
            second = exercise(root, binary, env, output, "alternate.job.json", "alternate_contract", 18, [3.5, 2, 10])
            if first["mesh_sha256"] == second["mesh_sha256"]:
                raise ValueError("changed fixture did not change mesh")
            report["fixture_results"] = [first, second]
            report["status"] = "PASS"
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        report["error"] = str(exc)
    finally:
        write(output / "report.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "copied_files"}, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
