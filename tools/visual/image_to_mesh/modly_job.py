"""Run one local Modly geometry job with the pinned World Factory runtime."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen


MODEL = "hunyuan3d-mv/generate"
MODEL_SUBDIR = "hunyuan3d-dit-v2-mv"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def wait_for_api(process, url):
    for _ in range(60):
        if process.poll() is not None:
            break
        try:
            with urlopen(f"{url}/health", timeout=1) as response:
                if json.load(response) == {"status": "ok", "service": "modly"}:
                    return
        except (URLError, TimeoutError):
            time.sleep(.5)
    raise RuntimeError("Modly did not start. See api.log.")


def stop_api(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=15)
    except ProcessLookupError:
        process.wait()
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def record_provenance(sheet, glb, weights, params, elapsed):
    with glb.open("rb") as stream:
        if stream.read(8) != b"glTF\x02\x00\x00\x00":
            raise ValueError(f"{glb} is not a binary glTF 2.0 mesh")
    provenance = {
        "model": MODEL, "parameters": params, "elapsed_seconds": elapsed,
        "input": {"path": str(sheet), "sha256": sha256(sheet)},
        "output": {"path": str(glb), "sha256": sha256(glb), "bytes": glb.stat().st_size},
        "model_sha256": sha256(weights),
    }
    (glb.parent / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")


def run(runtime, sheet, output, steps, resolution, seed, timeout):
    api_dir = runtime / "modly/api"
    cli = runtime / "modly/tools/modly-cli/agent.py"
    python = runtime / "api-venv/bin/python"
    models = runtime / "models"
    weights = models / MODEL / MODEL_SUBDIR / "model.fp16.safetensors"
    expected = [api_dir / "main.py", cli, python, weights, sheet,
                runtime / "extensions/hunyuan3d-mv/venv/bin/python",
                models / MODEL / "_hy3dgen/hy3dgen/shapegen/__init__.py",
                runtime / "u2net/u2net.onnx"]
    missing = [str(path) for path in expected if not path.is_file()]
    if missing:
        raise FileNotFoundError("Modly runtime inputs missing:\n" + "\n".join(missing))

    params = {"layout": "grid", "num_inference_steps": steps,
              "octree_resolution": resolution, "seed": seed}
    with (runtime / "job.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f"A Modly job is already using {runtime}") from error
        output.mkdir(parents=True, exist_ok=False)
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = str(reservation.getsockname()[1])
        url = f"http://127.0.0.1:{port}"
        env = dict(os.environ, MODELS_DIR=str(models), WORKSPACE_DIR=str(output / "workspace"),
                   EXTENSIONS_DIR=str(runtime / "extensions"), SELECTED_MODEL_ID=MODEL,
                   MODLY_API_URL=url, U2NET_HOME=str(runtime / "u2net"),
                   HF_HUB_OFFLINE="1", PYTHONUNBUFFERED="1")
        glb = output / "draft.glb"
        start = time.monotonic()
        with (output / "api.log").open("w") as log:
            server = subprocess.Popen([python, "-m", "uvicorn", "main:app", "--host",
                                       "127.0.0.1", "--port", port], cwd=api_dir, env=env,
                                      stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                wait_for_api(server, url)
                with (output / "modly-run.json").open("w") as receipt, (output / "progress.log").open("w") as progress:
                    subprocess.run([python, cli, "--base-url", url, "generate", "--model", MODEL,
                                    "--image", sheet, "--output", glb, "--params-json", json.dumps(params),
                                    "--timeout", str(timeout), "--progress"],
                                   stdout=receipt, stderr=progress, check=True, timeout=timeout + 45)
            finally:
                stop_api(server)
        record_provenance(sheet, glb, weights, params, round(time.monotonic() - start, 2))
        return glb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--sheet", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--steps", type=int, choices=(10, 30, 50), default=10)
    parser.add_argument("--resolution", type=int, choices=(256, 380, 512), default=256)
    parser.add_argument("--seed", type=int, default=1907)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()
    try:
        glb = run(args.runtime.resolve(), args.sheet.resolve(), args.out.resolve(),
                  args.steps, args.resolution, args.seed, args.timeout)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Modly: {error}\n")
    print(glb)


if __name__ == "__main__":
    main()
