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


## Static and articulated source preparation — 05 December 2026

Complement the preceding actual rig evidence with a new geometry partition, material and local-to-world transform audit of the other five exact probe GLBs. Full bytes recovered at the immutable revisions and paths in [probe.json](probe.json); all five lengths, Git blobs and SHA-256 matched the existing pins. SHA implementation passed the standard abc test vector. This is not a repeated intake/receipt scan: the new analysis works on indexed triangle corners and complete ancestor transforms. No source was modified or published.

Method: decode POSITION, NORMAL and TEXCOORD_0 where present using accessor/view offsets, component format, index accessor and byte stride. A triangle key is the lexicographically minimal cyclic rotation of its three ordered corner tuples; retain winding and multiplicity, normalize negative zero only, no rounding/tolerance or reversed-winding match. Compare multisets per surface and across surfaces. Material IDs are compared separately, not part of the geometric key. World-space bounds use column-major ancestor TRS composition (normalized quaternions); these bounds are raw glTF scene units, not approved authoring dimensions. This audit does not establish equivalence of unexamined attributes, shader semantics, collision, or visual quality.

| Exact source (see pinned receipt) | Bytes | Triangles | Raw world extent X/Y/Z | Raw lowest Y |
|---|---:|---:|---|---:|
| CommonTree_1 | 158708 | 2888 | 1.889114 / 2.480561 / 2.773136 | -0.042460 |
| CommonTree_Autumn_1 | 158724 | 2888 | 1.889114 / 2.480561 / 2.773136 | -0.042460 |
| CommonTree_Snow_1 | 164120 | 2966 | 1.889114 / 2.508995 / 2.773136 | -0.042460 |
| Streetlight_Single | 58844 | 1028 | 0.131711 / 1.090381 / 0.131711 | -0.000014 |
| car3_minivan | 92460 | 1376 | 1.353112 / 1.109440 / 2.187340 | -0.007532 |

Total 632856 source bytes and 11146 indexed triangles across five files. Counts include repeated geometry in distinct files. Raw scales/ground offsets are not canonical Noir_01 placement instructions.

### Seasonal tree: exact reusable partition, not wholesale mesh identity

All three mesh global transforms are identical. Exact oriented corner multisets (POSITION and NORMAL; no UV on these primitives):

| Comparison | Shared | Base-only | Other-only |
|---|---:|---:|---:|
| Summer vs autumn, all surfaces | 2888 | 0 | 0 |
| Summer vs autumn, Wood | 2360 | 0 | 0 |
| Summer vs autumn, Green/Orange | 528 | 0 | 0 |
| Summer vs snow, all surfaces | 2360 | 528 | 606 |
| Summer vs snow, Wood | 2360 | 0 | 0 |
| Summer Green vs snow Green | 0 | 528 | 205 |
| Summer Green vs snow Snow | 0 | 528 | 401 |

No cross-material triangle matches. The 2360-triangle Wood surface is exactly shared across the three; its decoded base color and scalar metal/roughness also match. Summer/autumn canopy geometry matches and only the examined material pigment differs: Green base (0.069954, 0.121857, 0.047888), Orange (0.397536, 0.159405, 0.058725), both metallic 0.400000 and roughness 0.415087. Snow has a different canopy (205 Green + 401 Snow), not merely 78 extra triangles on the original canopy. Snow upper bound increases from 2.438101 to 2.466535 raw Y; the wood bound stays unchanged. All are untextured in this source; wood, foliage and snow scalar metallic 0.4 are not accepted dielectric materials.

Preparation candidate: one reusable Wood surface, one shared summer/autumn canopy with separate material bindings, and separate snow canopy topology. Preserve all original bytes; do not strip/replace the canopy to fake identical seasonal geometry. This is a geometric reuse opportunity only, not a prepared CAS hit, performance measurement or accepted snow appearance. Explicit offline scale/ground and material authoring still required.

### Street equipment: separate material roles, no source lamp emission

| Primitive/material | Triangles | Raw Y interval |
|---|---:|---|
| Green (housing) | 894 | -0.000014 to 1.090367 |
| Glass | 16 | 0.957383 to 1.015405 |
| Light | 118 | 0.983020 to 1.018490 |

All three have metallic 0.4 and roughness 0.415087; every emissiveFactor is zero, including Light. The candidate's Light surface center is approximately (0, 1.000755, 0) in raw world coordinates. This is an authored geometric/material role to retain, not a verified emitter or accepted light placement. Offline preparation must explicitly author housing, glazing and emitter material semantics instead of interpreting bright baseColor as light. No existing street fixture replaced and no new light placed.

### Vehicle: rigid parts and coordinate/pivot constraints

Root node 6 has source translation (-3, 0, -14.730841637). Child nodes 0–5 retain local offsets; do not bake scene displacement into vehicle dimensions or collapse articulation. In root-local coordinates:

| Part | Triangles | Local pivot XYZ |
|---|---:|---|
| Body node 6 | 576 | 0, 0, 0 (relative to itself) |
| Brake-light node 0 | 24 | 0, 0, 0 |
| Head-light node 1 | 24 | 0, 0, 0 |
| Rear left wheel 2 | 188 | 0.455921412, 0.223371148, -0.686817169 |
| Rear right wheel 3 | 188 | -0.455921412, 0.223371148, -0.686817169 |
| Front left wheel 4 | 188 | 0.455921173, 0.223371148, 0.640418053 |
| Front right wheel 5 | 188 | -0.455921412, 0.223371148, 0.640418053 |

Wheel local extents are approximately 0.201779 × 0.461807 × 0.461807. The AABB center is offset along local X by approximately -0.038516 for left and +0.038516 for right; the radial Y/Z centers are within 0.000001 of the origin. This supports a provisional X spin-axis hypothesis, not a verified hinge/steering axis, clearance test or shared wheel mesh identity. Raw front/rear pivot separation Z is 1.327235222; raw track X about 0.9118428; wheel lower bounds -0.0075324. Preserve signed offsets and avoid arbitrary recentering around the mesh AABB. Both light nodes and all wheel/body surfaces use the same textured double-sided lospec material (metallic 0, roughness 0.745098, emissiveFactor zero). Separate nodes alone do not provide independent head/brake emission; later material bindings must distinguish them without losing UV/material semantics. No independent front-door nodes. This source remains a rigid diagnostic, not a selected vehicle and not compliant with the front-door gate.

### Result and limits

The five source identities and triangle partition are new evidence for the static and rigid routes, alongside the preceding two actual rig evaluations. Accounting checks: 2360 + 528 = 2888, 2360 + 205 + 401 = 2966, 894 + 16 + 118 = 1028, 576 + 4*188 + 2*24 = 1376. No production asset, prepared partition binary, actual DAG/CAS reuse, Blender adaptation, Godot frame, device result, approval, runtime or stage advance. Existing exact-reference and source-rights prerequisites remain binding. Do not repeat this analysis for the same bytes and method. Next mixed-batch work requires the missing approved chains and offline authoring/actual prepared-consumer evidence, not another motorcycle iteration.


## Independent human locomotion source candidate — 05 December 2026

Acquired complete bytes of the separate **Quaternius Universal Animation Library** GLB through the public mirror at its immutable revision (not the previously blocked Modular Men archive, no quota retry). The creator's [pack page](https://quaternius.com/packs/universalanimationlibrary.html) and [release page](https://quaternius.itch.io/universal-animation-library) declare CC0; the [mirror's pinned README](https://github.com/tilakpatell/tilakverse-assets/blob/85064399bbdacc0e8cc50807179490314bc4ff1c/README.md) independently declares the archived Quaternius packs CC0. Source pack provenance is recorded, not independently authenticated against the creator's original ZIP. No source binary was uploaded. See the [machine-readable candidate mapping and receipt](human-motion-candidate.json).

Exact new motion GLB: [UAL1.glb](https://github.com/tilakpatell/tilakverse-assets/blob/85064399bbdacc0e8cc50807179490314bc4ff1c/quaternius/universal-animation-library/Unreal-Godot/UAL1.glb), 21,378,992 bytes, Git blob `df3d91e3ec69cd2ac61a91f83c8cf81f1bd44c22`, SHA-256 `d1cb4537efa4c06a953ca951e5935062f88c2580ac68e45045592d587bddb43d`. The existing pinned Suit target retains SHA-256 `a9896c1468fadbd24a89a2f86eecd8d47ae5ec6b3ef267b2194dc3b8bb9fb3d0`. Both byte identities were checked, GLB headers/lengths parsed, SHA-256 implementation self-tested against abc.

The new source has one 65-joint skin and 120 clips. The existing target has four skins with 49 joints and no embedded clips. A candidate one-to-one mapping covers 49/49 target joints; all 48 non-root mapped parent links agree. Only one joint name matches exactly. Sixteen source joints have no target counterpart (finger leaves, distal thumb and ball/toe pairs). Raw local rest-rotation differences range 0.447 to 180 degrees, 20/49 exceed 45 degrees: direct copying of absolute local rotations is not valid. Mapping is an explicit structural hypothesis, not a Blender retarget result; thumbs/foot contact need special review. Preserve all four existing target inverse-bind matrices and their individual mesh transforms.

Actual native float32 input/output accessors of three in-place candidate clips were decoded from the verified GLB. All 585 channels had unique joint/path pairs within their clip, valid finite samples, strictly increasing nonnegative time keys, correct widths/counts and LINEAR interpolation. Root translation is constant zero in all three (not an assertion of foot locking or locomotion speed).

| Clip | Duration (s) | Channels / mapped | Channel keys | Decoded output scalars | Max mapped first/last rotation delta |
|---|---:|---:|---:|---:|---:|
| Idle_Loop | 2.5 | 195 / 147 | 14,820 | 49,400 | 0.391899° |
| Walk_Loop | 1.333333373 | 195 / 147 | 7,995 | 26,650 | 0.00000382° |
| Walk_Formal_Loop | 1.333333373 | 195 / 147 | 7,995 | 26,650 | 1.199698° |

Total 30,810 channel keys and 102,700 decoded output scalars; maximum quaternion norm error 1.32e-7. The raw source Walk endpoint is the closest match, but neither a near-closed loop nor a topology-preserving map proves acceptable target deformation. Idle and formal walk need explicit loop review. Next applicable P01 step: use this exact candidate in Blender offline with rest-basis/scale correction, preserve individual bindings, handle absent toe/thumb degrees of freedom, inspect native and mapped gait/contact, and prove prepared consumer and actual Mobile frames only after the appropriate reference gates. Actual retarget, target deformation, Blender/Godot/device, art and complete reference chain remain NOT_RUN/BLOCKED_REFERENCE. The other four P01 families and all stage gates remain unchanged; no production resource, scene, APK, new workflow or source asset binary was published.


## Rest-basis corrected human motion — actual target deformation diagnostic (05 December 2026)

Exact base `cefbe36236c086a8a1203d70191090a9d88d96ca`: SDK [47526301648](https://github.com/HakHakopyan/gotham-living-city/actions/runs/47526301648), Lighting 47526301775, prepared integration 47526301642 and Godot 47526301690 reported completed/success; push Weather Studio absent from exact-SHA listing (UNKNOWN). This is new numerical source adaptation evidence, not a new scan of the preceding channel receipt, Blender output or P01 acceptance. Exact UAL1 and Suit GLB bytes independently matched the pinned lengths, Git blobs and SHA-256 values in [human-motion-candidate.json](human-motion-candidate.json); use the existing 49-joint map, no new source download workaround or license assertion. The [numeric receipt](human-motion-retarget-receipt.json) retains all measured ranges and identities.

Three actual clips (Idle_Loop, Walk_Loop, Walk_Formal_Loop) evaluated at 61 uniform inclusive time samples per clip and mode, using shortest-path quaternion slerp. Three modes: fixed target translations/scales with rest-basis corrected rotations; the same with relative pelvis translation; and absolute source local rotations as an intentionally invalid negative control. For every sample, evaluate all 13,333 vertex records across the original four skin bindings (7,319,817 total vertex samples; 2,439,939 per mode). Use complete ancestor TRS and each skin's own inverse-bind matrices, never source bind matrices.

Reproducible mathematical procedure (quaternion order glTF xyzw, product applies right operand first):

```text
C_j = inverse(Q_target_world_rest[j]) * Q_source_world_rest[map(j)]
D_j(t) = inverse(q_source_local_rest[map(j)]) * q_source_local_sample[map(j),t]
q_target_local[j,t] = normalize(q_target_local_rest[j] * C_j * D_j(t) * inverse(C_j))
# Keep target local rest translations and scales; optional pelvis only:
delta = source_Hips_local_translation(t) - source_Hips_local_translation(0)
world_delta = source_parent_rest_Q.rotate(delta * source_parent_world_scale)
target_Hips_local_translation = target_Hips_rest_translation
    + inverse(target_parent_rest_Q).rotate(world_delta * leg_length_ratio) / target_parent_world_scale
# world position: sum_i weight_i * joint_world_matrix_i * skin_inverse_bind_i * POSITION
```

Source/target pelvis-parent world scales are 1 and 100, left leg rest lengths 0.829790 and 0.944100 raw world units, ratio 1.137758. Target rest transfer reproduces original skinned rest positions within 9.23e-16 raw units; independent rest skin versus rigid original mesh transforms max 2.80e-6. Rest-relative global rotations agree within 3.42e-6 degrees in both corrected modes; naive absolute rotation differs by almost 180 degrees and places the feet more than one raw world unit below the rest floor reference. All sampled vertices finite. This establishes that absolute track copying is concretely invalid and that rest-basis conjugation is a usable numerical starting point, not that it is the final retarget.

| Clip | Lowest-foot range relative to rest, rotation only | Relative pelvis mode | Max endpoint difference, rotation / pelvis |
|---|---:|---:|---:|
| Idle | +0.02941 to +0.04310 | +0.02928 to +0.03349 | 0.00434 / 0.00421 |
| Walk | -0.00868 to +0.04403 | +0.00850 to +0.06471 | 0 / 0 |
| Formal walk | -0.00850 to +0.03055 | +0.00123 to +0.05948 | 0.00854 / 0.00854 |

Values are raw world units, not a calibrated floor or accepted dimensions. Rotation-only Walk closes exactly at sampled endpoint, while adding pelvis motion without foot locking introduces a persistent positive lowest-foot offset for Walk and Idle. Neither candidate passes actual gait/contact review. Use fixed translation as the initial conservative in-place candidate, test the pelvis contribution with ground correction and foot constraints in Blender, preserve all original target bind matrices, and review missing toe/thumb degrees. No mesh/normal baking, serialized clip export, source binary publication, prepared/CAS admission, reference-chain approval, Godot Mobile frames, phone or art acceptance. All mixed P01 and S01 gates remain in force; no motorcycle work, placement, APK or production changes.


## Neutral Walk source interchange — 05 December 2026

Exact base `92ff4bc61ef2ed7af1fe8c7ec71db57e195162ee`: four PR workflows completed/success (Prepared 47531480309, Lighting 47531480315, SDK 47531480367, Godot 47531480319); Weather Studio push UNKNOWN. Recovered the same exact pinned public source and target, with no quota retry. The [offline reproduction](walk-interchange.mjs) generates a rotation-only GLB interchange candidate from the existing 49-joint map and native Walk_Loop keys. Preserve all original target buffer bytes, JSON mesh/skin/node/accessor structures, four distinct inverse binds, target translations and scales. Append only the new rotation channels; no source geometry or bind data copied. The exact [receipt](walk-interchange-receipt.json) records 49 channels, 2009 keys, 3969 decoded joint-time comparisons (native keys and half-keys), max global rest-delta residual 1.301e-5 degrees, and output SHA-256 `43db6ecc150ae792c40b930a56100c93cffd0e77e8febd0d918496125a8274a2` (896444 bytes). Two byte-identical serializations in the same harness; mutated original BIN and truncated output rejected. No output binary published; reproduce with Node using only explicitly provided input files and a new output path (no overwrite). The core was executed against the exact GLBs in an isolated JavaScript harness; the Node filesystem wrapper was not executed in that harness. This is a diagnostic interchange, not a new production authoring route. Blender remains mandatory for adaptation, scale and ground/contact/toe/thumb review. Blender unavailable in this run; no actual import/export, prepared consumer, scene, Mobile, device or art acceptance. All mixed P01 reference gates and S01 REWORK remain. Do not repeat this serialization unchanged or restart the closed motorcycle pilot.
