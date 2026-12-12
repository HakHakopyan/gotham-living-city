# Source-first rider v3 — independently fitted wrist and finger poses

04 December 2026. Technical candidate / REWORK; parent 1fc364c2fee37c9bf160dea998b463708c201ea6, five exact CI runs completed successfully (Godot 47245888091, SDK 47245888326, Lighting 47245888121, Prepared assets 47245888070, Component packages 47245879009). No new source download, source geometry change, production scene, engine or APK. Reuse the existing Vinish CC BY 4.0 adapted bike and Quaternius CC0 rig; retain all attribution from prior receipts. The existing v2 motion clip is not automatically updated by this offline candidate.

## Method and exact evidence

Recover the same private archives as [RIG_MOTION](RIG_MOTION.md): adapted bike SHA-256 a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134 and original rig d6f3b64cab629f6ddca9ba063811aeffd3663a8a4e49ade47cd9505dc2bbd70f. Archive digests checked against the existing receipts. No repeat of prior import, bake or static fit receipts.

The new offline optimizer uses the actual inverse-bind matrices and skin weights of the source hand subtree (1,004 source vertices per side at the original 0.99 influence-selection threshold; actual optimizer uses >0.99999). It fits each side independently with 21 bounded parameters: three wrist offsets (cm in the measured fork grip basis), three wrist rotation-vector coordinates (rad), 12 independent phalanx flex angles and three thumb rotations. All translations of the original bone hierarchy and all mesh data remain intact; analytic arm IK targets the fitted wrist and rotates the original joints. The target hand frame follows the fork rather than a world-space fixed pose. The 18 mm cylindrical objective is only a search proxy, not a physical cylinder replacing the source mesh. Validation reuses the actual grip frames and ray intersection functions from GRIP_CLEARANCE, plus actual deformed skin and VTK triangle pair intersections; the ray broad phase uses a conservative 120 mm AABB-distance bound (maximum ray extent from grip center <108 mm).

### New evidence on real geometry

31 steering angles (-15..15 degrees in 1-degree steps) evaluated, seven existing pelvis/foot/ball/spine/head anchors unchanged exactly, both wrists reached their individual analytic targets (maximum 4.751e-16 m, numerical residual, not physical accuracy). At -15, 0, +15 degrees: 3,888 actual radial samples and full Body/Fork material triangle-pair counts. Prior exact v2 totals read from its pinned report, not rerun as an unchanged receipt.

| Metric | v2 | v3 candidate A |
|---|---:|---:|
| Sampled skin hits >1 mm inside rubber outer envelope | 643 | 3 |
| Within ±1 mm of outer envelope | 114 | 165 |
| Outside >1 mm | 1889 | 1915 |
| No rubber hit | 1158 | 1158 |
| Rubber hit but no skin hit | 84 | 647 |
| Worst sampled radial gap (mm, NOT penetration depth) | -16.440 | -1.038116 |
| Painted Body intersection pairs (-15/0/+15) | 0/0/0 | 0/0/0 |
| Body rubber intersection pairs | 0/0/0 | 0/0/0 |
| Seat leather intersection pairs | 116/116/116 | 116/116/116 |
| Total Fork intersection pairs | 598/592/603 | 174/174/174 |

Missing skin rays remain unknown, not clearance. Three residual inside hits and 174 fork intersection pairs per checked pose are not an accepted grasp. Maximum forearm-to-middle-knuckle direction angle 65.751 degrees at an extreme is an additional refinement target, not a claimed anatomical limit. Contact coverage has shifted towards one end of the handle; six actual controlled VTK flat-shaded diagnostic PNGs inspected: fingers now curve around the handle rather than hanging straight, but thumb opposition and wrist alignment still need review. The six-panel sheet is VTK, not Godot or final PBR. SHA-256 5abca2a0e6f5e6f179fb126e9b8cf1e8abf5153b6b7e6387aa38d9e78192c4ab (private evidence, no image binary in Git).

Alternative B used tighter axial centering and added a wrist alignment penalty above 40 degrees at the three check poses. Rejected: maximum forearm/palm angle reduced to 58.817 degrees but 123 inside-envelope samples, 449 fork pairs per pose including 34 iron intersections, versus A's 3 and 174. Do not retry the same proxy merely for an attractive metric. Use actual contact distribution, thumb opposition and natural forearm/hand orientation to improve A, with body anchors retained; then export and validate the actual 60 Hz clip using the existing rig-motion path.

## Reproduce

NumPy 2.3.5, SciPy 1.17.0, VTK 9.6.2. Run these existing repository diagnostics from a fresh isolated output workspace; for view_fit.py use the exact source basenames rider-neutral.glb and vinish-noir-candidate.glb, plus the selected grip-params.json (copy the scripts into that workspace or use PYTHONPATH). Do not run image output in a directory containing accepted source files with the same output names.

    OPENBLAS_NUM_THREADS=1 python refine_grip.py PRIVATE/rider-neutral.glb PRIVATE/vinish-noir-candidate.glb new-params.json
    OPENBLAS_NUM_THREADS=1 python validate_grip.py PRIVATE/rider-neutral.glb PRIVATE/vinish-noir-candidate.glb new-params.json new-validation.json
    python test_grip_refinement.py PRIVATE/rider-neutral.glb PRIVATE/vinish-noir-candidate.glb new-params.json
    OPENBLAS_NUM_THREADS=1 xvfb-run -a python view_fit.py

Two independent optimizer outputs byte-identical; exact committed parameters SHA-256 a5c547ba86688959f39d6821ec0cbd56ed8261ae828a7f2ba02304b991a87139. Eight negative parameter cases rejected (source identities, missing/extra side, wrong length, NaN, wrist/curl bounds). Refactored sampling to reuse the existing ray/frame implementation and conservative AABB selection: actual validation output byte-identical, SHA-256 37fad7d2b9bd7f647fb0f060b5a7810fb9d7ad77f2831ed36c3c6a5f88d16e26. Candidate B validation SHA fbc5efe0a05f8e1ce866d9668d41ccbdfc92fb7559b9ebf1aae7ab85a43a0ed7; not the selected result. Locally reconstructed prior Rig/GLB/contacts/frame/hits function text was matched against parent via whitespace-normalized FNV-1a fingerprints; exact new script Git blob identities checked on publication. No new Godot import or Mobile/Vulkan capture, exported v3 animation, device or art acceptance. S01 remains REWORK. No need to rerun unchanged source fit or republish model binaries.
