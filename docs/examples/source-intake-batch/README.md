# Cross-family source intake batch — 2026-12-04

Status: technical P01 probes, not art candidates accepted for production. Owner explicitly ended motorcycle-specific refinement and requested larger cross-family increments. Base commit: `75cf60cb04613c2457ecb1ce9ddc8acbb9e11512`. The [JSON receipt](probe.json) records full source SHA-256, Git blob/revision, per-accessor hashes and numeric inventory. Seven selected public GLB files were fetched as complete bytes through the existing GitHub connector, not inferred from filenames or thumbnail images. No source binary was uploaded to this repository.

## Results and decisions

| Family | Actual source | Unique primitive triangles | Route / capability evidence | Next adaptation gate |
|---|---|---:|---|---|
| Animal | Quaternius Shiba Inu | 1,950 | 46-joint skin, 12 clips, including idle and walk. 0 invalid joint indices and negative weights; maximum weight-sum error 1.49e-7. | Exact approved node reference, silhouette/coat study, actual deformation and gait; source lacks UVs on six primitives and has no images. |
| Person | Quaternius Suit | 6,634 | Four skinned mesh nodes (body, feet, head, legs), four 49-joint skins, no embedded animation. 0 invalid joint indices and negative weights; max weight-sum error 1.35e-7. | Select licensed compatible motion source and verify actual retarget/deformation; do not assume same joint count means compatible rigs. |
| Vegetation | Quaternius CommonTree summer/autumn/snow | 2,888 / 2,888 / 2,966 | Summer and autumn have identical decoded position/index/normal/UV-absence signatures; snow differs. | Shared immutable summer/autumn geometry candidate, separately inspect snow geometry; author proper materials and wind masks, not artificial weather from interchangeable topology. |
| Street prop | Quaternius Streetlight Single | 1,028 | Static mesh, normals present; no UV on three primitives and no images. | Candidate only; adapt silhouette and actual pigment/materials, no replacement of the existing street lamps. |
| Vehicle | Neill Bogie minivan | 1,376 | Seven mesh nodes: four separate wheels, front/rear light groups and body. No embedded animations or identified independent front-door nodes. | Low-poly technical articulation probe only, not a suitable confirmed period/style vehicle; choose a coherent licensed vehicle with front doors/pivots and correct silhouette. Do not add a toy substitute. |

All seven numeric scans completed; all reported primitives had normals. Index bounds, finite decoded accessed attributes, triangle counts, skin binding and sampled weight sums, and increasing clip time tracks were checked. No full glTF conformance, texture decoding, actual pivot/clearance, motion retargeting, artistic shape or render verification. Counts are per mesh primitive, not draw calls or runtime instance counts. No local Python intake invocation on these files, because the local environment cannot fetch the source bytes and lacks Blender/Godot. Source-byte evidence was obtained through the connector itself; no invented local build or visual claim.

## Provenance and license limits

- Quaternius, older CC0 releases: [animals](https://quaternius.com/packs/ultimateanimatedanimals.html), [modular men](https://quaternius.com/packs/ultimatemodularcharacters.html), [nature](https://quaternius.com/packs/ultimatenature.html), [streets](https://quaternius.com/packs/modularstreets.html). Exact mirrored GLB revision and [mirror's asset-specific license mapping](https://github.com/trebeljahr/quaternius-showcase/blob/0128ca510d653bb04d6d1e4885bd8890b5050b4f/LICENSES.md) are pinned in the receipt. Mirror provenance is not authentication of the upstream original archive. Acquire original or traceable bytes and model-specific rights evidence before admitting any source.
- Neill Bogie, 2020, CC BY 4.0: [model license statement](https://github.com/nbogie/three-js-cars-2/blob/ca560f142239376952b9ca09c992095c95a04e65/models/README.md) and [license](https://github.com/nbogie/three-js-cars-2/blob/ca560f142239376952b9ca09c992095c95a04e65/models/LICENSE). Preserve attribution and record alterations if adapted.

## Handoff for one mixed production-candidate batch

Use the existing [P01 intake](../../SOURCE_INTAKE.md) with explicitly local, SHA-pinned originals and license files; no shared-folder search. The animal, person, vegetation, static object and suitable replacement vehicle are independent members of the same offline batch, not separate compilers. Verify applicable exact reference-node/ancestor chains before authoring; missing approved reference is BLOCKED_REFERENCE. Use Blender offline only for adaptation; preserve required articulated groups and skin channels, author real appearance data, then use GRAC/CAS and the existing Godot consumer. Compare real P05/P06 evidence across all members before extending the production library. Static-only prepared support is not proof of skinned or articulated consumption. No changes to S01 geography, APK, production, signing or world approvals. No further motorcycle-specific optimization unless requested.

The receipt is an independent byte probe, not a substitute for the existing intake or P02–P10. Never mark source or art accepted merely because a SHA or structural scan passed.

## Exact Noir_01 reference admission audit

Audited the complete tracked tree at `75cf60cb04613c2457ecb1ce9ddc8acbb9e11512`, using contract rev 9 and its pinned [hierarchy](../../../world-definition/noir_01/reference-hierarchy.md), blob `eaf8f539e80cc3a550bf3dbdbe1dea1601a75c46`. This is a path/status audit, not a visual review of full-resolution originals. Root sheets are registered separately; the absence of a local Git image does not erase their archive status. The hierarchy explicitly blocks production until every required descendant sheet and rule has an approved chain.

| Proposed matching node | Local Git rules along chain | Admission |
|---|---|---|
| `vehicles/civilian/passenger/minivan` | 4/4: vehicles `2f859b8`, civilian `d2e398b`, passenger `0a97b7d`, minivan `d7775b5` | BLOCKED_REFERENCE (descendant sheets); BLOCKED_ASSET (no identified front-door geometry, unsuitable unreviewed silhouette) |
| `vehicles/civilian/passenger/sedan` | 4/4, leaf `190d471` | BLOCKED_REFERENCE; the proposed 1936 sedan source has not been acquired or inspected here |
| `characters/civilian/clothing/formal` | 0/4 | BLOCKED_REFERENCE; Suit is a clothing/rig probe, not proof of an occupation; compatible animation missing |
| `animals/urban/dogs` | 0/3 | BLOCKED_REFERENCE; Shiba source geometry and coat styling not reviewed |
| `vegetation/trees/deciduous` | 0/3 | BLOCKED_REFERENCE; CommonTree is a generic topology probe, not assigned to a species leaf |
| `street_furniture/lighting/lamps` | 0/3 | BLOCKED_REFERENCE; no replacement of existing street equipment |

The selected technical probe files are not exact approved Noir_01 family assets. No full approved chain exists for these proposed mappings. Missing local rules must be authored and each distinct missing sheet reviewed in the existing reference workstream, without duplicating root artwork or declaring a candidate approved. No source binary, attribution approval, world placement, material profile, scene geometry, module, runtime identifier, package/signing identity or build workflow was changed. The historical repository locator remains unchanged; Noir_01 is the only active world.

The local environment was checked again: neither Blender nor Godot executable is present, and GitHub hostname resolution fails. Full source bytes in the connector were not silently treated as files available to Blender. The existing diagnostic source probes and this admission audit are the deliverable; adaptation/bake, prepared-consumer proof, comparable captures and device checks remain NOT_RUN. Do not repeatedly fetch the same sources or restart motorcycle experiments.


## Actual source skin deformation and clip endpoints — 05 December 2026

New P01 technical scope: evaluate the existing two real rig probes, not another structural intake scan or a new source selection. Source bytes were recovered via the exact immutable mirror revision `0128ca510d653bb04d6d1e4885bd8890b5050b4f` because the prior local source directory is not available in this session. Both complete GLB byte lengths and SHA-256 values match the original probe receipt; the SHA-256 implementation was checked against the standard abc test vector. No binary was published.

| Source | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| ShibaInu.glb | `021a72f7b781bf7a0e62a6000966c253970e5897` | `4c8d4d9361a3abd4ef08a9a09aeabf1eb5d4cbddfd4ce271aacf64a254f1dbc1` | 540592 |
| Suit.glb | `7de8d95b6ad1cab6119e4bea4e08ae6f258604ca` | `a9896c1468fadbd24a89a2f86eecd8d47ae5ec6b3ef267b2194dc3b8bb9fb3d0` | 857732 |

Method: independent JS evaluation of the actual GLB binary accessors, including byte offsets/stride, joint indices and weights, full ancestor TRS, per-skin inverse bind matrices and native LINEAR channel tracks. Column-major matrices; normalized quaternion rotations; shortest-arc spherical interpolation for rotation and linear interpolation for translation/scale. Evaluate world-space skinned positions as sum of weight times jointGlobal times inverseBindMatrix times the original vertex. For comparison, unskinned positions use meshGlobal times the original vertex. For each clip evaluate the union of native key times and all adjacent midpoints; no rounding of source keys, and no inferred retargeting. The matrix implementation passed a known translation/90-degree rotation/scale self-check. This is a finite sampled position evaluation, not continuous collision/clearance, authored motion, normal deformation, or Godot/Blender import parity. Coordinates below are raw source-scene glTF units after transforms, not normalized Noir_01 placement dimensions. Values rounded for reporting.

### Dog — 46 joints / 3,966 vertex records

| Metric | Rest | Idle | Walk |
|---|---:|---:|---:|
| Duration, seconds | — | 3.333333254 | 1.041666627 |
| Channels | — | 20 | 35 |
| Unique native key times | — | 81 | 26 |
| Samples (keys + midpoints) | 1 | 161 | 51 |
| Evaluated vertex positions | 3,966 | 638,526 | 202,266 |
| Maximum first/last vertex distance | — | 1.70e-15 | 0.096142102 |
| RMS first/last vertex distance | — | 3.70e-16 | 0.030472435 |
| Maximum adjacent sampled vertex movement | — | 0.019063306 | 0.128399674 |
| Maximum movement relative to first sample | — | 0.164905618 | 1.596505089 |
| Lowest Y, range | 0.004425349 | 0.004425349 to 0.004425349 | -0.095759499 to -0.000197627 |

All 840,792 animated vertex positions are finite. Rest skinned extent is (1.071018769, 3.088940129, 4.164762283); the raw unskinned mesh extent is (1.071047410, 3.095598171, 3.948446393). Rest skinned vs unskinned maximum distance 0.537149797, RMS 0.085000286. This is a difference between two representations, not by itself a malformed rig: the source node pose need not equal its bind pose. Preserve the actual transforms and do not silently flatten the skin. Idle endpoints match numerically at sampled precision. Walk endpoints do not match (maximum ~3.1% of the raw rest height); the lowest sampled Y is below the raw scene origin. Before loop use, inspect native timing, reference ground and gait/contact in Blender, correct only if required after visual review. Do not equate raw scene origin with accepted ground, infer physical penetration, treat a near-zero idle endpoint as proof of natural movement, or use these numbers as device performance. Raw source scale also needs explicit adaptation. Native source clips and mesh UV/material limitations remain as recorded above.

### Person — four skins / 13,333 vertex records

| Mesh node | Vertices | Same 49 joint indices/order as body | Max absolute inverse-bind entry difference vs body | Max rest skin-vs-rigid vertex distance |
|---|---:|---|---:|---:|
| Suit_Body | 5888 | yes | 0 | 8.16e-7 |
| Suit_Feet | 1056 | yes | 0.000065831468 | 2.80e-6 |
| Suit_Head | 4902 | yes | 0.000065831468 | 3.57e-7 |
| Suit_Legs | 1487 | yes | 0.000065831468 | 2.15e-6 |

The combined skinned rest extent is (1.675466697, 1.856928103, 0.371575893); all 13,333 rest positions are finite, aggregate max difference 2.798584e-6 and RMS 7.992292e-7 compared with the original mesh transforms. Joint arrays match, but inverse-bind matrices are not all identical. Preserve each skin's bind matrices and node transform, not just common joint names or counts. No embedded clips in this exact Suit source. Do not substitute the dog's animation, invent motion or claim external clip compatibility. Original licensed human motion still needs exact bytes and retarget/deformation evidence.

### Boundary and next use

The two rig evaluations expose concrete preparation constraints: dog native pose/scale and walk wrap/ground need adaptation and actual contact inspection; the four human skins share joint order but require their individual bindings and a verified motion source. Vehicle, vegetation and street-prop probes remain unchanged in the same mixed P01 batch. This supplements their existing intake evidence; it does not mark the batch complete, change any source, replace any reference or change the current P01/P02–P10, license, reference-chain, Mobile, device or art gates. No local Blender/Godot executable or isolated Android device is available. The approved visual direction and fixed street are unchanged. No production candidate, new APK, release, or completed autonomous exchange. Reuse these exact numbers for these input bytes and sampling method; do not repeat unless source/method/acceptance scope changes.
