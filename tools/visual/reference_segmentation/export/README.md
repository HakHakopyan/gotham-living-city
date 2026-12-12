# SAM 2.1 Tiny checkpoint export

Use [export_checkpoint.py](export_checkpoint.py) on macOS to turn a local Tiny checkpoint into the three Core ML packages used by the shared SAM worker. The supported inputs are a PyTorch checkpoint with a `model` state dictionary and the SAM 2.1 Tiny model configuration from the pinned export fork. The tool uses float16 for the Core ML output.

## Environment

The verified environment was Python 3.11, PyTorch 2.7.0, torchvision 0.22.0, Core ML Tools 9.0, NumPy 1.26.4, Pillow 10.3.0, Hydra Core 1.3.2, tqdm 4.67.1 and iopath 0.1.10. Install these into a separate conversion environment. Use the clean [Core ML fork](https://github.com/huggingface/segment-anything-2/tree/fce694ed6c90a7caf14b69d5c833f0d44db9a217) at the pinned revision below.

The import check permits PyTorch, Core ML Tools and SAM 2 only in this exporter. Keep them in the separate export environment described here.

## Export and review

Use the hashes recorded when the checkpoint and config were selected. The output path must be fresh. Its parent directory must exist.

```sh
"$EXPORT_PYTHON" tools/visual/reference_segmentation/export/export_checkpoint.py \\
  --upstream "$SAM2_UPSTREAM" \\
  --upstream-commit fce694ed6c90a7caf14b69d5c833f0d44db9a217 \\
  --config "$SAM2_UPSTREAM/sam2/configs/sam2.1/sam2.1_hiera_t.yaml" \\
  --config-sha256 "$CONFIG_SHA256" \\
  --checkpoint "$CHECKPOINT_PT" \\
  --checkpoint-sha256 "$CHECKPOINT_SHA256" \\
  --out "$CANDIDATE_DIR"
```

The adapter loads the checked weights with `weights_only=True` and strict state-dictionary matching. It uses the fork's image, point and mask export functions and verifies finite results for 1–14 point prompts before making the candidate directory visible. `manifest.json` records the checkpoint and config hashes, fork revision and package hashes. The Swift worker verifies the candidate package hashes and reports the checkpoint hash in the mask receipt.

Compare PyTorch and Core ML on the same images and prompts before promotion. Run the exact Swift worker on the candidate and keep its mask comparison with the manifest. See the [release criteria](../FINETUNING.md#5-выпустить-core-ml-кандидат) for switching the shared service.
