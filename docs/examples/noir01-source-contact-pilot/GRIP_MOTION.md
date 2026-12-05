# Source-first v3 grip clip — offline serialized motion evidence

04 December 2026. Parent `3b34eec2632e263a68b9829e4bfb0bf246517e56`. Technical diagnostic only, S01 REWORK. The reviewed v3 parameters in [GRIP_REFINEMENT](GRIP_REFINEMENT.md) are unchanged; no new fit or renderer. Extend the existing [RIG_MOTION](RIG_MOTION.md) offline exporter to apply the actual per-side grip fit on every sample, preserving all seven body anchors and source joint translations. Reuse its exact source rig, adapted motorcycle, reviewed centre snapshot material and source attribution. No new source download or public asset binaries.

## Reproduction and evidence

From this example directory, with private original sources and exact v2 centre snapshot restored:
```sh
OPENBLAS_NUM_THREADS=1 python grip_motion.py PRIVATE/rider-neutral.glb PRIVATE/vinish-noir-candidate.glb grip-params.json PRIVATE/fixed/fit-static-centre.glb clip-a
OPENBLAS_NUM_THREADS=1 python test_grip_motion.py PRIVATE/rider-neutral.glb clip-a/rider.glb grip-params.json
```
Repeat the first command in a fresh output directory for independent byte parity. Python NumPy 2.3.5, SciPy 1.17.0, VTK 9.6.2. Exact Git blobs rig_motion.py 668b8ec4b00eee4bd1af40551965e4586bf07b3f, refine_grip.py c879476e95d976d3743165ecb6ffc57107c25e01, grip_clearance.py 6ff6086bd96ca59cc5109e0d236d38e4c1589829 and grip-params.json d64dfa519538b6038bbc7a2c67173413f36f64f3 verified locally. Used the archived audit (GLB/require) and recompose.encode implementations: whitespace-normalized FNV-1a fingerprints match the relevant exact parent source regions (aa0f1c6f / 460071a7; not whole-file equality). Corrected archive v2, bike source archive and original rider archive SHA-256 verified against prior receipts; no rerun of unchanged fit.

- 121 keys at 60 Hz, stationary two-second loop; six varying rider rotation channels, one fork channel, all other fitted joint rotations retained in node transforms. 65 joints and original three meshes retained. Source buffers, skin, mesh/accessor inventory and material selection checked. Bike animated bytes equal the existing v2 motion bike.
- Independently decode serialized GLB rotation tracks and sample with quaternion SLERP at 120 Hz (241 samples: 121 keys + 120 midpoints). Compare all three actual skinned meshes and seven named bones to fresh analytic fitted poses, not only exported matrices. Keyframe maximum bone error 0.000000717 m, skin 0.0000009154 m; midpoint bone 0.000037604 m, skin 0.000042605 m. Maximum fork basis-component error 4.400e-8 at keys and 8.663e-5 at midpoints. Loop closure verified. These are numerical agreement with the fit, not physical accuracy or contact clearance.
- Two separately generated outputs byte-identical (all three files). Nine negative cases rejected: altered source buffer, mesh inventory, node transform, missing/duplicate/wrong target channel, incorrect clock, NaN rotation and mismatched parameter digest.
- SHA-256: rider.glb `3259ea0707a7e1fe0e9d48feafd7ac6eb8b45af3e40ef6d13ba6bcf50cf5016f`; bike.glb `1944681f77fb1b00b481e8fbf5f8f244b35680601bc906403518158353694b79`; motion.json `d12d46374313f35d8193d4d26542f77c5df12d754f4485427dd6f75184620591`. New tested script blob c6e600feb0d10491cd054b61e9f7a4aa97a601ec; negative test blob e5d7f5a76cfe9db396ba6ad1d6a44a48e4056765.

Next use the existing bounded Godot capture path on this exact clip; the previous v2 video does not show the v3 grip. No Godot executable or Vulkan ICD in this isolated environment; new engine frames and physical device evidence NOT_RUN. Thumb opposition, wrist alignment, unknown rays and actual intersections remain unresolved from GRIP_REFINEMENT. No production importer, world art, geometry, runtime, APK or acceptance changes.
