#!/usr/bin/env python3
"""Export a pinned local SAM 2.1 Tiny checkpoint using a pinned HF conversion fork."""
import argparse
import contextlib
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SUPPORTED_COMMIT = 'fce694ed6c90a7caf14b69d5c833f0d44db9a217'
CONFIG = Path('sam2/configs/sam2.1/sam2.1_hiera_t.yaml')
PREFIX = 'SAM2_1Tiny'
FINAL_NAMES = {
    'image': PREFIX + 'ImageEncoderFLOAT16.mlpackage',
    'prompt': PREFIX + 'PromptEncoderFLOAT16.mlpackage',
    'decoder': PREFIX + 'MaskDecoderFLOAT16.mlpackage',
}
UPSTREAM_NAMES = {
    'image': PREFIX + 'ImageEncoderFLOAT16.mlpackage',
    'prompt': 'SAM2TinyPromptEncoderFLOAT16.mlpackage',
    'decoder': 'SAM2TinyMaskDecoderFLOAT16.mlpackage',
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def checked_file(path, expected, label):
    path = path.resolve(strict=True)
    if not path.is_file() or len(expected) != 64 or digest(path) != expected.lower():
        raise ValueError(f'{label} SHA-256 mismatch or not a file: {path}')
    return path


def checked_upstream(path, commit):
    root = path.resolve(strict=True)
    if commit != SUPPORTED_COMMIT:
        raise ValueError(f'unsupported upstream commit: {commit}')
    if len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit):
        raise ValueError('upstream commit must be a full lowercase 40-character git SHA')
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()
    if Path(git('rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError('upstream must be the git repository root')
    if git('rev-parse', 'HEAD') != commit:
        raise ValueError('upstream HEAD does not match pinned commit')
    if git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('upstream tracked working tree must be clean')
    for rel in (CONFIG, Path('coreml/export.py'), Path('notebooks/images/truck.jpg')):
        if not (root / rel).is_file() or not git('ls-files', '--', str(rel)):
            raise ValueError(f'missing tracked upstream input: {rel}')
    return root


def package_hashes(path):
    return {str(p.relative_to(path)): digest(p) for p in sorted(path.rglob('*')) if p.is_file()}


@contextlib.contextmanager
def working_directory(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def import_export(root):
    spec = importlib.util.spec_from_file_location('sam2_upstream_export', root / 'coreml/export.py')
    if spec is None or spec.loader is None:
        raise ValueError('cannot import upstream export.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_abi(paths, ct, np, image_path):
    """Exercise the full exported ABI for all 1..14 prompts in the advertised contract."""
    from PIL import Image
    models = {k: ct.models.MLModel(str(v), compute_units=ct.ComputeUnit.CPU_ONLY) for k, v in paths.items()}
    expected = {
        'image': ({'image'}, {'image_embedding', 'feats_s0', 'feats_s1'}),
        'prompt': ({'points', 'labels'}, {'sparse_embeddings', 'dense_embeddings'}),
        'decoder': ({'image_embedding', 'feats_s0', 'feats_s1', 'sparse_embedding', 'dense_embedding'}, {'low_res_masks', 'scores'}),
    }
    for key, model in models.items():
        spec = model.get_spec().description
        actual = ({x.name for x in spec.input}, {x.name for x in spec.output})
        if actual != expected[key]:
            raise ValueError(f'{key} ABI port mismatch: {actual}')
    image = Image.open(image_path).convert('RGB').resize((1024, 1024))
    encoded = models['image'].predict({'image': image})
    for count in range(1, 15):
        points = np.full((1, count, 2), 500, dtype=np.float32)
        labels = np.ones((1, count), dtype=np.int32)
        prompt = models['prompt'].predict({'points': points, 'labels': labels})
        decoder_input = {k: encoded[k] for k in ('image_embedding', 'feats_s0', 'feats_s1')}
        decoder_input['sparse_embedding'] = prompt['sparse_embeddings']
        decoder_input['dense_embedding'] = prompt['dense_embeddings']
        decoded = models['decoder'].predict(decoder_input)
        masks, scores = decoded['low_res_masks'], decoded['scores']
        if len(masks.shape) != 4 or masks.shape[0] != 1 or masks.shape[1] != scores.size:
            raise ValueError(f'decoder output shape mismatch for {count} points: {masks.shape}, {scores.shape}')
        if not np.isfinite(masks).all() or not np.isfinite(scores).all():
            raise ValueError(f'non-finite model outputs for {count} points')
    return {'prompt_counts_tested': list(range(1, 15)), 'ports': {k: [sorted(x), sorted(y)] for k, (x, y) in expected.items()}}


def publish_exclusive(staged, output):
    """Atomically publish a directory only if destination is still absent (macOS)."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, 'renamex_np', None)
    if rename is None:
        raise OSError('exclusive directory publication requires macOS renamex_np')
    rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(os.fsencode(staged), os.fsencode(output), 0x00000004) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(output))


def run_stage(name, fn, *args):
    try:
        return fn(*args)
    except Exception as exc:
        detail = str(exc) or type(exc).__name__
        raise RuntimeError(f'{name}: {detail}') from exc


def load_checkpoint(model, checkpoint, torch):
    payload = torch.load(str(checkpoint), map_location='cpu', weights_only=True)
    if not isinstance(payload, dict) or not isinstance(payload.get('model'), dict):
        raise ValueError('checkpoint must contain a model state dictionary')
    model.load_state_dict(payload['model'], strict=True)


def export(args):
    root = checked_upstream(args.upstream, args.upstream_commit)
    checkpoint = checked_file(args.checkpoint, args.checkpoint_sha256, 'checkpoint')
    config = checked_file(args.config, args.config_sha256, 'config')
    if config != (root / CONFIG).resolve():
        raise ValueError(f'config must be pinned upstream Tiny config: {root / CONFIG}')
    out = args.out.absolute()
    if out.exists() or out.is_symlink():
        raise ValueError(f'output already exists: {out}')
    if not out.parent.is_dir():
        raise ValueError(f'output parent does not exist: {out.parent}')
    # Model loaders and dependencies are resolved only after verifying all supplied files.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    sys.path.insert(0, str(root))
    import torch
    import coremltools as ct
    import numpy as np
    from sam2.build_sam import build_sam2
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    converter = import_export(root)
    model = build_sam2(str(CONFIG.relative_to('sam2')), ckpt_path=None, device='cpu', mode='eval')
    load_checkpoint(model, checkpoint, torch)
    predictor = SAM2ImagePredictor(model)
    predictor.model.eval()
    variant = converter.SAM2Variant.Tiny
    precision = converter.ComputePrecision.FLOAT16
    target = converter.AvailableTarget.iOS17
    compute = converter.ComputeUnit.CPU_ONLY
    with tempfile.TemporaryDirectory(prefix='.sam2-export-', dir=str(out.parent)) as tmp:
        staged = Path(tmp) / 'result'
        staged.mkdir()
        with working_directory(root / 'coreml'):
            hw = run_stage('image encoder export', converter.export_image_encoder, predictor, variant, str(staged), target, compute, precision)
            center = [[hw[1] / 2, hw[0] / 2]]
            run_stage('prompt encoder export', converter.export_points_prompt_encoder, predictor, variant, center, [1], hw, str(staged), target, compute, precision)
            run_stage('mask decoder export', converter.export_mask_decoder, predictor, variant, str(staged), target, compute, precision)
        paths = {}
        for key in FINAL_NAMES:
            src = staged / UPSTREAM_NAMES[key]
            dest = staged / FINAL_NAMES[key]
            if not src.is_dir():
                raise ValueError(f'upstream did not produce expected {key} package: {src}')
            if src != dest:
                src.rename(dest)
            paths[key] = dest
        abi = run_stage('runtime ABI validation', verify_abi, paths, ct, np, root / 'notebooks/images/truck.jpg')
        manifest = {
            'schema': 1, 'model': 'sam2.1-hiera-tiny', 'precision': 'FLOAT16',
            'upstream': str(root), 'upstream_commit': args.upstream_commit,
            'config': str(config), 'config_sha256': digest(config),
            'checkpoint': str(checkpoint), 'checkpoint_sha256': digest(checkpoint),
            'packages': {p.name: package_hashes(p) for p in paths.values()},
            'runtime_abi': abi, 'note': 'Export and finite-shape checks do not prove numerical or segmentation quality parity.'
        }
        (staged / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
        # Atomic publication on the same filesystem; existing destinations must never be replaced.
        if out.exists() or out.is_symlink():
            raise ValueError(f'output appeared during export: {out}')
        if digest(config) != args.config_sha256.lower() or digest(checkpoint) != args.checkpoint_sha256.lower():
            raise ValueError('config or checkpoint changed during export')
        checked_upstream(root, args.upstream_commit)
        publish_exclusive(staged, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('upstream', 'config', 'checkpoint', 'out'):
        parser.add_argument('--' + flag, type=Path, required=True)
    for flag in ('upstream-commit', 'config-sha256', 'checkpoint-sha256'):
        parser.add_argument('--' + flag, required=True)
    args = parser.parse_args(argv)
    try:
        export(args)
    except Exception as exc:
        parser.exit(1, f'export_checkpoint: {exc}\n')


if __name__ == '__main__':
    main()
