# Motorcycle rider fit v2 — independent radial grip audit

Status: technical diagnostic / REWORK. Source Asset First remains binding. No production placement, runtime, prepared handoff, model publication, APK, art acceptance or Android claim. The old v1 fit in RECOMPOSITION.md is historical, not the current snapshot.

## Exact inputs

Owner-authorized existing private candidate archive gotham-noir-rider-contact-corrected-v2.zip (6,598,870 bytes; SHA256 e9d136d176d40f9b4ad230a63fc05a55c5d33aa28e2a919ec62c2bb679211943); recovered, SHA and CRC verified. No model download, Blender bake or repeat of the v2 VTK intersection receipt. Source: Vintage Motorcycle by vinish.dev, CC BY 4.0, adapted palette/decimation/overlay removal; Quaternius Universal Base Characters Standard CC0 1.0, neutral diagnostic human. Preserve credits and licenses from README.md. Exact source bike SHA a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134. Posed snapshots:

| Steering | SHA-256 |
|---|---|
| -15 | 78dd6dc198032cadffaee4e54f29451fc900f8fea649be4875ed72c99602d350 |
| 0 | 6f2e2f0dd6f46659e841e345a1550bbcf669d883ad47f0adb33a31dd6e73ee91 |
| +15 | d47154c22cf00b9eff1fc86d82638ce7787db2cfca9465491164897706c0ab1a |

Existing v2 receipt candidate/rider-fit-receipt.json SHA256 a374ec780e4996484f0c836467f8a9e6a1d6ccfd54d7e07d7dd2d644e8eb8571; fixed/contacts-before-after.json SHA256 2ced26bcef846173c7cde9c4990b4e193634fb02b656a55081b589cb8787e926. It reports 43→0 painted-body and 53→0 body-rubber intersection pairs in each pose, seat 136→116, total fork pairs 645→598 / 687→592 / 637→603. These are historical measured results read from the exact archive, not newly executed collision tests. Seat anchor nearest distance about 0.62 mm, peg anchors within 1.82 mm; not physical clearance. Three actual skin meshes, unchanged 23 bike surfaces and 25,091 triangles. Archived Godot 4.7.2 log is headless import only. Existing Blender neutral frame inspected: fingers extend past the handles instead of a convincing closed grasp. No new Godot pixels.

## Newly executed result

Fit each grip axis independently to the actual neutral rubber triangles in the local fork frame; use the same local axes for all three steering poses. Nine axial stations -40..40 mm at 10 mm spacing, 72 directions at 5 degree spacing measured from projected world-up at neutral. Source selection is explicitly diagnostic and tied to the measured neutral socket; no generic authoring or geometry synthesis. Ray/triangle intersection gives first skin hit minus outer rubber hit along the same ray. This is a sampled radial difference, NOT a signed distance field, volumetric penetration depth, or proof of finger wrap. The source rubber is not assumed watertight. Missing rubber or skin hit is unknown, not clearance. The 1 mm reporting band is not an acceptance threshold. Positive/negative X identify source sides, not anatomical naming.

| Steering / side | Inside envelope (< -1 mm) | Within ±1 mm | Outside (>1 mm) | No rubber / no skin | Minimum radial gap mm |
|---|---:|---:|---:|---:|---:|
| -15 / negative X | 129 | 12 | 274 | 196 / 37 | -16.440 |
| -15 / positive X | 76 | 22 | 360 | 190 / 0 | -8.335 |
| 0 / negative X | 115 | 21 | 315 | 196 / 1 | -14.527 |
| 0 / positive X | 119 | 24 | 314 | 190 / 1 | -14.646 |
| +15 / negative X | 77 | 23 | 352 | 196 / 0 | -7.538 |
| +15 / positive X | 127 | 12 | 274 | 190 / 45 | -16.425 |

3,888 rays; 643 inside, 114 near, 1,889 outside, 1,158 without a rubber hit and 84 with rubber but no skin hit. Coverage gaps are retained explicitly. At neutral, the worst samples are at axial +30 mm, direction 215° (negative X) and 115° (positive X); at the steering extremes the worst side changes and the worst station moves to -40 mm, 90° / 270°. This supports fixing the actual wrist orientation and finger curl across steering, rather than translating the entire body or optimizing a single nearest point. Do not prescribe a rigid 16 mm wrist translation from these directional differences. The existing actual seat/foot solution should be retained while adjusting the skin rig. Re-evaluate the exact affected material/skin contacts and compare all three rendered views; do not lower or remove validation gates.

## Reproduce

Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, VTK 9.6.2. Use the already recovered private archive and this directory's exact scripts; do not commit licensed model binaries or private reference images.

    OPENBLAS_NUM_THREADS=1 python grip_clearance.py PRIVATE/fixed NEW-radial.json
    OPENBLAS_NUM_THREADS=1 python test_grip_clearance.py PRIVATE/fixed

Synthetic ray control test PASS (seven assertions: hit, reversed winding, behind ray, beyond limit, parallel, ordered multi-surface, outside triangle). Independent VTK cell locator 720 ray/mesh comparisons passed, max endpoint difference 7.00828284e-16 m, threshold 2e-6 m. Exact executed new script SHA256 5accdbd46c05710d4220686945bdd75ece2fcdf938159fd936b93abe948681fb; test SHA256 16530a545abee246ba8bf45df9d282f3f29e1cf1ad24e0cb3b53de05dbf41a65. The private archive audit.py differs in later diagnostic code; the used GLB parser/helper prefix (first 71 lines) matched current repository source (length 4321, FNV-1a 97190bfb). Full generated radial JSON SHA256 4895dbdb0592528ceb49e61a8fba7a7182b5af0b4c99431395317a806179785b (local exact evidence; not tracked binary). The report and reproducible code are committed, not a claim that the full local output or asset has been uploaded.

No Godot/Vulkan renderer available in this execution environment (Xvfb present, executable and ICD missing; direct network fetch cannot resolve host). No claim of new Blender pose, Mobile capture, real animation, successful grasp, or production-ready handoff. Do not repeat this diagnostic on unchanged inputs. Next actual pose edit requires the existing rig/Blender; then inspect real Mobile frames and verify source-material/culling/UV/part-pivot support without dummy textures.
