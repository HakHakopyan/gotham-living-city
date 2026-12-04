# Source intake — offline preflight (P01 candidate)

The owner paused the motorcycle-specific pilot on 2026-12-04. Preserve its evidence, do not continue grip/contact work automatically. Generalize preparation across families under [Source Asset First](WORLD_AUTHORING.md#source-asset-first-mandatory). This tool is a read-only inventory and route check, not another geometry compiler, not a license authenticator, and not a production admission gate replacing P02–P10.

## Batch contract

Run `python3 tools/integration/source_intake.py /private/authoring/manifest.json` against explicitly supplied local files. The manifest directory is the read-only source root. No network, publication, shared-folder discovery, conversion or APK. Schema 1 requires sources (1–64 unique IDs), and per source: id, source_file, source_sha256, license_file, license_sha256, creator, source_url, source_version, attribution, license_ids, rights_review, required_route. Record actual rights review as recorded_for_adaptation only after inspecting model-specific permissions and attribution. Initial supported declared licenses CC0-1.0 and CC-BY-4.0; other rights need manual review. SHA pins establish byte identity, not validity of license claims.

| Route | Intake prerequisite | Subsequent offline work |
|---|---|---|
| static | No skins or animations that would be lost | Inspect scale, silhouette, UV/materials, author and bake |
| articulated | Separate mesh nodes and explicit moving_mesh_nodes indices; no skin | Inspect actual hierarchy/pivots, travel and clearances; preserve moving groups |
| skinned | Bound skin, joint/weight attributes and valid joint/index references | Inspect actual skin, pose, animation, retarget and deformation |
 
Multiple meshes are not automatic proof of articulation. Required extensions, external buffers/images and unsupported encodings are blocked for explicit offline conversion, never silently stripped. The GLB input is bounded at 64 MiB with embedded binary. Checks cover header/chunks, buffer views and accessor bounds, triangle index range, node graph/cycles, skin bindings and animation references. Counts describe unique mesh primitives, not instances or draw calls. This is not exhaustive glTF conformance, decoded texture inspection, validated rig weights, finite vertex scan, pivot accuracy, or a render/performance test. The result is INTAKE_CANDIDATE or BLOCKED_ASSET, with no release, art, runtime, pivot or authenticated-license claim; nonzero exit if any item blocks. Existing prepared contract and all downstream gates remain unchanged.

## Tested increment

Local Python stdlib: 10/10 unit tests passed on synthetic binary GLBs (three routes, deterministic batch, wrong digests/rights, unsafe paths/symlink, duplicate ID, route mismatch, external image/extension/cycle, invalid accessor/index, multi-mesh static). Tested source Git blob 4767c711cb687456f6a7e125b7f5af6ae0ce5091 and test blob 3caa0659ac167842f4d8cfec158302370c321d29. No new dependencies or workflows.

## Real external technical probes — not selected production sources

Read actual full GLB bytes via GitHub connector, checked magic and declared file length, inspected JSON inventory. Model-specific license documents inspected at immutable KhronosGroup/glTF-Sample-Assets commit e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea. These are exploratory format probes, not a world reference or acceptance of style. No source binary published, no local Python intake PASS on these models: local network transfer blocked. Source SHA-256, attribution details and actual authoring acquisition must be pinned before admitting a source.

| Model | Git blob / bytes | Actual inventory | Finding |
|---|---|---|---|
| [Fox](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Fox) | 1ef5c0d05658caea339680fe581aa2c8302b3365 / 162852 | 576 triangles, 26 nodes, 1 skin, Survey/Walk/Run, 1 image | Skinned animal probe; CC0 + CC-BY-4.0 rig/animation/conversion |
| [CesiumMilkTruck](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/CesiumMilkTruck) | d5c7cf5a921c77a3a8d6011b9164c217db105008 / 369980 | 2856 unique-mesh triangles, 6 nodes, two wheel nodes share a mesh, Wheels animation, 1 image | Rigid-articulation probe only; CC-BY-4.0 plus excluded trademark/logo rights; not a production vehicle candidate |
| [ToyCar](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/ToyCar) | 6b3eaab83218894ab27bcf48fcc9a0f7a04be45e / 5422412 | 108936 triangles, 11 nodes, car/fabric/glass meshes, 8 images, no animation/skin | CC0 technical static probe; not approved scale/style or independent wheel geometry |
| [DiffuseTransmissionPlant](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/DiffuseTransmissionPlant) | 5ecabfb34b122c3440c9b008db1451b1983346ad / 5759100 | 68409 triangles, 17 nodes, pot/leaves/dirt/firefly/wings, 7 images, 1 unnamed clip | CC-BY-4.0 + CC0; animation presence does not establish foliage movement |

None declares required extensions. Optional extension semantics, artwork, geometry shape, UV/texture decode, rights to marks and actual animation quality not evaluated. All remain technical probes, not approved Noir_01 assets.

## Next implementation scope

Acquire actual appropriate licensed candidates for different families (vehicle, animal, vegetation), pin source/rights locally, inspect against approved per-node references and author through explicit Blender preparation. Verify separate static/articulated/skinned prepared handoff and real Godot evidence. Do not select toy/blockout or trademark-bearing substitutes to avoid source acquisition. Do not alter fixed city geometry, promote S02, or build APK. Blender and Godot unavailable in this local execution environment; actual adaptation and captures NOT_RUN. Do not reopen motorcycle tuning unless explicitly requested.

## Cross-family source-byte batch — 04 December 2026

See [batch report and immutable receipt](examples/source-intake-batch/README.md). Seven new full source-byte probes across five families and three intended routes, including real numeric accessor, skin-weight and animation-time scans. This is complementary evidence, not a local execution of `source_intake.py`, full glTF conformance, source artistic approval, or prepared handoff. No new intake tool, runtime dependency or compiler was introduced. The motorcycle pilot is parked.
