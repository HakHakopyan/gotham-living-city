# Art production and engine integration — shared contract

World-specific visual rules, references, families and conditions are injected from the selected Definition via [CURRENT_STATE](CURRENT_STATE.md). Before authoring, follow [World Authoring](WORLD_AUTHORING.md). No art style or particular object is a generic default.

Choose the tool by task in the [World Factory art tool catalog](ART_TOOL_CATALOG.md).

## Pipeline

| Gate | Action / evidence |
|---|---|
| P00 · **Залутать материалы!** | List the visible material slots and collect masked evidence. Use the [shared material workflow](../tools/visual/reference_materials/README.md) to measure colors, project a pattern onto a mesh and review de-lighting when needed. Load versioned material definitions in Blender, check the swatch and bind the asset to the selected slots. For painted patterns, [compare a controlled sample pair](MATERIAL_LIBRARY.md#review-painted-surface-patterns). |
| P01 | Follow [Source Asset First](WORLD_AUTHORING.md#source-asset-first-mandatory); inspect actual licensed source geometry and pin source identities, rights, selected world contract, toolchain and exact dependency closure. [Review the complete asset](WORLD_AUTHORING.md#review-the-whole-asset-before-editing-parts) before choosing part edits. Use the [offline batch intake candidate](SOURCE_INTAKE.md) for embedded GLB source inventory and route checks; this does not replace rights, art or prepared-resource gates. |
| P02 | Adapt and bake coherent licensed/authored source geometry offline for complex forms; preserve needed moving parts/rigs and [verify changed geometry by part](WORLD_AUTHORING.md#bind-parts-and-check-geometry) before baking. Use suitable procedural elements only where justified; inspect actual GRAC assembly preview. |
| P03 | Validate actual GLB, named slots, normals/UV, dimensions, topology, embedded resources and budgets. |
| P04 | Use the [shared Blender workbench](WORLD_AUTHORING.md#iterate-on-the-blender-workbench) to capture affected views during local iterations. Apply the [whole-asset review rule](WORLD_AUTHORING.md#review-the-whole-asset-before-editing-parts) when a change affects the assembly. Follow the [contour and color review rule](WORLD_AUTHORING.md#compare-contours-and-colors) for numeric differences. Cover the full condition matrix for acceptance. |
| P05 | Restore verified prepared resources; import the identical bytes into Godot. Missing/corrupt required resource = BLOCKED_ASSET. |
| P06 | Capture real Godot Mobile/Vulkan views for every canonical condition, plus motion. |
| P07 | Verify inventory, decode/size, reject empty or uniform images, renderer, resolution, hashes, metadata and controlled before/after inputs; preserve required baseline metrics. |
| P08 | Agent inspects original references and actual frames; record concrete defects and per-condition verdict. |
| P09 | Required clean independent repeat on exact commit; retain all technical, visual and stage gates. |
| P10 | Explicit APK request only after required gates; verify actual archive ZIP integrity, signature, manifest/AAPT/AAPT2 package, ABI, version, unique versioned name, SHA and physical device evidence. |

Initial engineering limits per reference building (not measured GPU targets): 50,000 triangles, 120,000 exported vertices, 12 mesh primitives, 9 embedded images, 16 MiB GLB, 1K textures unless approved budget changes. No external GLB buffers or textures. Static geometry budgets exclude reference camera, lights, ground and unrelated animation; animated asset types require their explicit validated contract. Retain all actual imported node, layout and resource checks. No implicit fallback for required assets. Preserve original editable source or reproducible recipe, provenance, immutable hashes and licenses.

## Build façade walls and fit reusable parts

A façade uses two authoring paths. Generate the wall from the building layout. Fit reusable parts to locations defined by that layout. Both start with the whole façade reference and **Залутать материалы!**. Use the same prepared export and engine review for supported static outputs.

| Decision | Parametric wall assembly | Reusable parts from a library |
|---|---|---|
| Use it for | Wall planes and returns, brick courses, mortar, corners, openings and masonry that follows an opening | Window units and doors, lanterns and brackets, signs, awnings, railings and other independently replaceable parts |
| Input | Floor elevations, wall dimensions, opening profiles, course and joint dimensions, wall material and large-scale pigment pattern | Exact version of an internal asset, licensed source or original model, with the installed dimensions and material slots for this building |
| Change it when | The opening, story height, overall silhouette, masonry bond or wall color composition changes | The profile, finish, mounting, model or articulation of the individual part changes |
| Check first | Levels and openings, corners and returns, bond and mortar, color distribution across the full elevation | Shape, scale, mounts or pivots, clearance from neighboring geometry, and motion where applicable |

### Assemble the wall

1. Set the footprint, floor elevations, wall thickness and opening profiles from the building Definition. Use the same opening profile to cut masonry and fit lintels, radial arch courses, or a projecting keystone. Check the return and corner before composing the street.
2. Keep the existing parametric assembly where it already fits the façade. Control course offsets, cuts at openings, mortar setback and material slots at the wall level. Use a reusable brick or stone family if it helps the recipe. Check the color masses, wear and scale of the marks on the whole wall. The shape and color of a single brick do not determine their placement.
3. Preserve the editable wall and its material assignment. Where the wall appearance uses procedural Blender nodes, compare an export with the source under the same light. Bake the surface pattern at wall or section scale if the export drops it. Check the opening edges and corners before reviewing color.

### Fit the library parts

1. Start with the accepted internal library. For external geometry, follow [Source Asset First](WORLD_AUTHORING.md#source-asset-first-mandatory). Pin actual usable source bytes, exact version, license and any required attribution. An original model is also a source. Use a generated draft only after inspecting its shape and parts.
2. Fit the source to the space reserved by the wall. A window unit fits the masonry opening. An arch surround can reuse a library profile and the stone family, with its span and rise derived from that opening. A lamp or sign needs a mounting plane. An awning needs a span, projection and clearances at the door and window. A railing needs compatible endpoints. Keep embedded junctions and replaceable objects distinct in the source.
3. Adapt and bake in Blender where needed. Keep named material slots, authored normals and UVs, and any pivot or collision data the supported handoff needs. Use the [material workflow](MATERIAL_LIBRARY.md#blender-material-authoring) for reference projection, baking and neutral-light review. For movable or interactive parts, keep a separate asset and verify the corresponding runtime import and behavior.

### Assemble and accept the façade

Use the existing static GRAC path where the content is supported. It resolves versioned dependencies, places parts and reuses their prepared geometry and materials by digest. The current prepared assembly supports translations, quarter turns and repeats. Fit other orientations in the authoring or supported placement step. Check a static export as static geometry. Pivots, animation and behavior require their own supported handoff. [Prepared assembly](../sdk/cmd/gotham/grac/prepared.go) · [Static export](../sdk/cmd/gotham/grac/compiled.go)

First check the opening, part and neighboring wall together in a fixed neutral view. Then compare the complete elevation and its street context with the same cameras, light and weather for both versions. For a part-only change, retain the wall and its material composition as the control. For a material change across a wall, retain the geometry and compare the large patches and joints at façade scale. Use the normal engine and acceptance gates above.

## Character rigging in Blender

Use the local character-authoring profile for rig and animation edits. It runs Blender 4.2.9 LTS with its bundled Rigify and Rigger 1.2.0 from [pinned source](https://github.com/asu37/Rigger/tree/c8f1d1b9a8729582c61fa0ffa9a658ec4f4f6e77). On the working Mac, the task artifact `noir-character-studio/rigging/blender-rigging` opens that profile. Pass `-b --python-exit-code 1 --python <script>` to run a check or batch edit without a window. The profile runs offline and reuses the same add-ons and settings between runs.

| Tool | When to use it |
|---|---|
| Rigify | Build a new humanoid control rig. Fit the metarig to the character, generate controls, then check how the shoulders, knees, hands and feet move. Set key poses with IK for contacts with the ground or props. [Rigify source in Blender 4.2.9](https://github.com/blender/blender/tree/v4.2.9/scripts/addons_core/rigify) |
| Rigger | Start from an existing skinned character. Try Quick Rig in Preserve mode on a working copy. Review the bone mapping and check the limb controls before baking an existing clip. Retarget and bake only the clip being edited. [Rigger user guide](https://github.com/asu37/Rigger/blob/c8f1d1b9a8729582c61fa0ffa9a658ec4f4f6e77/docs/USER_GUIDE.md) |
| FreeMoCap | Optional input when we record an action. Captures movement from video in a separate app. Import it as a draft and fix the contacts on the character rig. [FreeMoCap documentation](https://docs.freemocap.org/) |

Use one control rig for the character. For an interaction, work against the actual prop at its scene scale. Check weight transfer, planted feet, hand contact and clearance from the side and from the game camera. Export the skinned mesh and named animation in GLB, then open it in Godot and repeat those checks. Save the editable source and record the rigging tool, clip and source revision in the task log.

### Optional Meshy rigging pilot

**Candidate, documentation verified 26.12.2026; no project asset trial yet.** Layer's [Meshy V7.5](https://layer.ai/docs/models/meshy-v7-5) supports up to four input views, A/T rest poses, remeshing, an optional skeleton and animation presets. Its `skeleton_template` includes `MIXAMO`, `UE5_MANNEQUIN`, `UNITY_HUMANOID`, `BLENDER_RIGIFY_BASIC_HUMAN` and other templates; the documented list has no Godot-specific template. For an already authored textured humanoid mesh, use Layer's separate [Meshy Rigging](https://help.layer.ai/articles/6327456975-prompt-meshy-for-rigging-and-animation) option to investigate automatic skinning without regenerating the approved appearance. Keep the existing Blender Rigify/Rigger workflow as the baseline and fallback.

1. Start from an approved character and consistent front, side and rear references; complete missing views first. Use a neutral A/T-pose with limbs apart and hands free for rigging. For a first Noir pilot, use a copy of the existing courier source, not a replacement of it. Keep the outfit, bag and prop attachments identifiable; do not assume generated cloth or accessory deformation is correct.
2. For a new V7.5 mesh, try `enable_rigging`, `pose_mode` and `skeleton_template=MIXAMO` as a first interoperable candidate, or the Blender template if the control-rig workflow warrants it. For an existing mesh, test the dedicated rigging tool instead; inspect the returned bone hierarchy and weights. Choose a face budget and review topology, UVs and materials before adopting an output. Record the provider/model version, options, authorized source/output use, identity and SHA-256 of each artifact; do not embed credentials or require a cloud service in CI/runtime.
3. Export/download the skinned GLB and a test motion; open in Blender for weight and attachment corrections, then import into Godot 4. Set and verify `BoneMap` with `SkeletonProfileHumanoid`, rest transforms, root/scale and named clips where retargeting is needed ([Godot retargeting](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/retargeting_3d_skeletons.html)). Engine compatibility is a test result, not a claim based on the template name.
4. Compare with the current rig on matching cameras and clips (idle, walk, carry and a prop-contact action); inspect foot support, hand placement, clothing and bag clearance, and actual Godot playback. Measure preparation time, geometry/texture budgets and identify any regressions. Use the existing Character Studio and prepared-resource handoff only after validation; retain the candidate separately if it fails. No promotion or change to the canonical rig, runtime or stage gates from this documentation entry.

### Fit and review the head before rigging

FaceBuilder is a Blender add-on for fitting head geometry to several images using facial landmarks. Open it in the local `blender-facebuilder` profile when likeness is the blocker. Fit against matching front and profile images at a neutral expression. Check the jaw, skull, and neck in a separate three-quarter view before transferring the mesh into the character. The Noir sketches need a pilot before using the result as a base. KeenTools Core and a license or trial are required for fitting. [FaceBuilder](https://keentools.io/products/facebuilder-for-blender) · [Installation](https://keentools.io/download/facebuilder-for-blender)

Before grooming, open the fitted head with its final skin material and inspect the forehead, temples and nape without the old hair or accessories. Mask visible hair and headwear out of the texture sources before baking. Attach new guide curves to the clean scalp. Review the part, silhouette and exposed ears against uncapped front, side and rear references. Fit the hat after that review. [Blender Hair Curves](https://docs.blender.org/manual/en/4.2/modeling/curves_new/properties.html).

### Fit and review character clothing

1. Use front, side and back reference views in the same pose to establish the cut. Mark the shoulder, hem, cuff, ankle and ground where visible. Align the render to the same landmarks and keep one scale per view. Use a monochrome blockout to compare the outline, seams and the places where layers meet. [Stylized character blockout](https://www.thegnomonworkshop.com/workshops/modeling-a-stylized-character-for-games).
2. Use the [shared material workflow](../tools/visual/reference_materials/README.md) to compare the visible regions of the outfit. Set color relationships from the turnaround. Tune base color, roughness and highlights in Material Studio, then compare the outfit under the location lighting. [Adobe Substance 3D on base color](https://www.adobe.com/learn/substance-3d-designer/web/3d-model-materials-and-shaders).
3. Give fabric volume at seams, places where it hangs, and joints where it gathers. Give shoes a toe, heel, outsole and separate upper panels. Model the large folds that define the silhouette. Use a sewn panel draft when a layered garment needs a drape study. Review the moving garment on the rig using the clip checks below. [Pixar on directing stylized drape](https://research.pixar.com/docs/2025.SiggraphTalks.CdGWE.pdf).

### Reuse and review character motion

1. Start from the closest verified clip on the same rig. Keep the neutral pose, body scale and review cameras. Write down what makes this action different: timing, prop, targets for the hands or feet, and the required end state. For prop actions, define the grip relative to the prop so a different table height only changes the approach and contact poses.
2. Block the action with simple body volumes. Mark the approach, contact, carry and release where they apply. Review from two fixed views. Check limb lengths, joint angles, clearance and changes in speed between key poses. For locomotion, check where the foot lands and whether it slides during support.
3. Run the same clip with clothing. Check the meshes after skinning and modifiers. Inspect forearm against torso and palm and fingers against the cuff over the entire clip. Intersections beyond intended seams mean REWORK. Use the frame ranges for a close-up. When only a local pose or garment changes, start with the affected interval and rerun the full clip before using it as a reference.
4. Save the editable clip, rig revision, prop or ground measurements, contact frames, review views and reports together. Keep the same action name when adapting the clip to a location. Recheck contacts against the measured scene geometry before export.

The envelope pilot is the worked example. Its local entry point is `noir-character-studio/check-envelope-motion`. It reruns four checks over the saved mannequin and clothed scenes, including tests for a 90° wrist and an injected torso intersection. Its timings and anatomical bounds belong to that clip. Reuse the checks with the targets, rig and ranges for the next action.

## Profiles / delivery

[CI policy](COMPONENT_CI.md), [commands](COMMANDS.md), [AGENTS](../AGENTS.md). Go Asset Build; explicit offline authoring with approved tools where needed; Engine Integration uses verified prepared inputs and actual Godot. FULL conservative when required. A profile name does not authorize a retired producer or release. City data delivery is separate from APK. Linux CI; no mandatory Mac or background network.

## Review and security

- Same input bytes, camera transforms/FOV, time, weather/actor state, renderer, resolution and toolchain within each controlled A/B. Record exact source and asset IDs, renderer/version, driver/environment, image hashes, exposure, color transform and quality settings; never recolor captured images. Label software Vulkan explicitly; headless dummy output is not visual evidence. Offline/desktop/CI is not physical Android.
- Inspect actual full-condition and movement evidence; missing = NOT_RUN/BLOCKED, defects = REWORK, CANDIDATE is not owner approval. Do not mask failures with a single flattering frame. Stage and physical acceptance remain in [stage gates](DEVELOPMENT_STAGES.md).
- No credential or private key in Git, no unapproved APK/release, no automatic access to shared storage, no uninstall or unsafe signing migration. Use the existing trusted private storage/transport. Actual owner/device approval and performance measurements remain mandatory: retain target 30 FPS, separate uncapped measurement, sustained thermal/lifecycle and paired battery checks per stage gates. Do not send routine APKs or merge before required approval. GitHub CI does not independently judge image aesthetics; actual image inspection is separate.
- Prior pipeline experiments, run receipts and superseded commands remain historical evidence in Git and [STAGE_VALIDATION](STAGE_VALIDATION.md); do not revive them as active work.
