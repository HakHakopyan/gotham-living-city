# Source-free prepared rider capture — isolated technical proof

Base `a802684d4a3f551dd0be399e3828a4b7fc26bd3f`. No production contract, city layout, runtime, APK, new source geometry or artistic approval. The previous [prepared binding](BIND_PREPARED.md) and [rider v2](GRIP_CLEARANCE.md) are unchanged; their private source archives remain immutable. Attribution and license requirements remain in [PREPARED_PARTS](PREPARED_PARTS.md) and [pilot README](README.md).

## Executed evidence

- Recovered the exact SDK source archive from [SDK run 47231870497](https://github.com/HakHakopyan/gotham-living-city/actions/runs/47231870497), artifact 15784654806; verified outer SHA, inner source SHA and exact source commit. Recovered both previously verified private archives. Existing five prepared leaves regenerated only to restore missing local bytes; the prior receipt and bound GLB digest were unchanged, not counted as new evidence.
- [Pack/restore](source_free_capture.py) reuses the existing verified binding, shares five content-addressed prepared GLB leaves and stores three independently identified rider suffixes from the exact v2 snapshots. The original source bike buffer is not part of restored output. Restore in an isolated directory with Python `-S` needs only eight resources, a manifest, its externally trusted digest and the two stdlib-only scripts. No original source, prepared JSON, GRAC, Blender, NumPy, SciPy or VTK needed by restore. The manifest is a private diagnostic receipt, not a supported city package or phone transport.
- Two independent packs match byte-for-byte; two restores match. Four outputs: bike and three static fitted poses. Every pose has 39,409 triangles (25,091 motorcycle + 14,318 rider), 26 surfaces, eight nodes. All ordered triangle attributes, material factors/sidedness and world transforms match the original corrected pose snapshots exactly, including the rider vertex colors and UV channels. Twelve negative cases rejected before creating an output directory. 3,420,483 raw bytes (manifest included) versus 7,699,964 raw bytes for four standalone prepared GLBs, 55.6% less for this diagnostic only; not a measured network, Android or city-package improvement.
- Recovered pinned Godot 4.5.1 from [vendor bootstrap artifact 15523448919](https://github.com/HakHakopyan/gotham-living-city/actions/artifacts/15523448919), verified outer and locked inner archive hashes. Explicit Mobile/Vulkan attempt failed at missing VK_KHR_surface; the script rejected Compatibility fallback before capturing. Separate explicit Compatibility/Xvfb/llvmpipe run passed. The [capture script](capture_matched.gd) imported both exact original corrected and restored prepared snapshots at -15/0/+15 degrees, two fixed views each; actual import inventory 39,409 triangles and 26 surfaces each. Twelve real 960x640 Godot PNGs independently hash-verified; all six paired PNGs are byte-identical. No pixel adjustment. The neutral rider remains pale and stiff, with visible lack of closed grip. These are isolated desktop static frames, not Mobile/Vulkan, animation, artistic progress, or device acceptance.

Exact [receipt](source-free-capture-receipt.json) SHA-256 601c129958fdda12c0507d40a95f86e3509f1e25b0d5e65cf9bcb58e0ad5eab1. No private binary published to Git.

## Reproduction

Use the exact private adapted GLB and v2 fixed-pose archive, and five prepared leaves from the pinned receipt. See [PREPARED_PARTS](PREPARED_PARTS.md) only if leaf bytes must be recovered. Run the new [regression](test_source_free_capture.py) in a clean output directory:

```sh
python test_source_free_capture.py SOURCE_GLB prepared-parts-receipt.json PARTS_DIRECTORY V2_FIXED_DIRECTORY NEW_OUTPUT_DIRECTORY
python -S source_free_capture.py restore BUNDLE TRUSTED_MANIFEST_SHA NEW_RESTORE_DIRECTORY
```

For actual capture, create a JSON mapping left/centre/right to source/prepared entries, each with absolute GLB path and independently pinned sha256 from the receipt. Use the existing isolated project.godot and the new capture script with a fresh output directory. Renderer is explicitly checked; never label a fallback as Mobile.

```sh
xvfb-run -a godot --path . --rendering-method gl_compatibility --audio-driver Dummy --script res://capture_matched.gd -- SPEC_JSON NEW_CAPTURE_DIRECTORY gl_compatibility
```

Repeat with explicit mobile and Vulkan only in a verified environment supporting that renderer. Compare source/prepared PNG SHA and decoded pixels; keep the controlled cameras/lighting unchanged. Do not repeat this exact Compatibility proof on unchanged inputs. Next substantive work: refine wrist/finger closure on the existing v2 rig and validate true Mobile/Vulkan plus motion; runtime admission and artwork remain blocked, S01 REWORK.
