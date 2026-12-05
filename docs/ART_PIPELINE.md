# Art production and engine integration — shared contract

World-specific visual rules, references, families and conditions are injected from the selected Definition via [CURRENT_STATE](CURRENT_STATE.md). Before authoring, follow [World Authoring](WORLD_AUTHORING.md). No art style or particular object is a generic default.

## Pipeline

| Gate | Action / evidence |
|---|---|
| P01 | Follow [Source Asset First](WORLD_AUTHORING.md#source-asset-first-mandatory); inspect actual licensed source geometry and pin source identities, rights, selected world contract, toolchain and exact dependency closure. Use the [offline batch intake candidate](SOURCE_INTAKE.md) for embedded GLB source inventory and route checks; this does not replace rights, art or prepared-resource gates. |
| P02 | Adapt and bake coherent licensed/authored source geometry offline for complex forms; preserve needed moving parts/rigs and inspect actual geometry before baking. Use suitable procedural elements only where justified; inspect actual GRAC assembly preview. |
| P03 | Validate actual GLB, named slots, normals/UV, dimensions, topology, embedded resources and budgets. |
| P04 | Explicit offline reference production when required; record real comparable images and controls. |
| P05 | Restore verified prepared resources; import the identical bytes into Godot. Missing/corrupt required resource = BLOCKED_ASSET. |
| P06 | Capture real Godot Mobile/Vulkan views for every canonical condition, plus motion. |
| P07 | Verify inventory, decode/size, reject empty or uniform images, renderer, resolution, hashes, metadata and controlled before/after inputs; preserve required baseline metrics. |
| P08 | Agent inspects original references and actual frames; record concrete defects and per-condition verdict. |
| P09 | Required clean independent repeat on exact commit; retain all technical, visual and stage gates. |
| P10 | Explicit APK request only after required gates; verify actual archive ZIP integrity, signature, manifest/AAPT/AAPT2 package, ABI, version, unique versioned name, SHA and physical device evidence. |

Initial engineering limits per reference building (not measured GPU targets): 50,000 triangles, 120,000 exported vertices, 12 mesh primitives, 9 embedded images, 16 MiB GLB, 1K textures unless approved budget changes. No external GLB buffers or textures. Static geometry budgets exclude reference camera, lights, ground and unrelated animation; animated asset types require their explicit validated contract. Retain all actual imported node, layout and resource checks. No implicit fallback for required assets. Preserve original editable source or reproducible recipe, provenance, immutable hashes and licenses.

## Profiles / delivery

[CI policy](COMPONENT_CI.md), [commands](COMMANDS.md), [AGENTS](../AGENTS.md). Go Asset Build; explicit offline authoring with approved tools where needed; Engine Integration uses verified prepared inputs and actual Godot. FULL conservative when required. A profile name does not authorize a retired producer or release. City data delivery is separate from APK. Linux CI; no mandatory Mac or background network.

## Review and security

- Same input bytes, camera transforms/FOV, time, weather/actor state, renderer, resolution and toolchain within each controlled A/B. Record exact source and asset IDs, renderer/version, driver/environment, image hashes, exposure, color transform and quality settings; never recolor captured images. Label software Vulkan explicitly; headless dummy output is not visual evidence. Offline/desktop/CI is not physical Android.
- Inspect actual full-condition and movement evidence; missing = NOT_RUN/BLOCKED, defects = REWORK, CANDIDATE is not owner approval. Do not mask failures with a single flattering frame. Stage and physical acceptance remain in [stage gates](DEVELOPMENT_STAGES.md).
- No credential or private key in Git, no unapproved APK/release, no automatic access to shared storage, no uninstall or unsafe signing migration. Use the existing trusted private storage/transport. Actual owner/device approval and performance measurements remain mandatory: retain target 30 FPS, separate uncapped measurement, sustained thermal/lifecycle and paired battery checks per stage gates. Do not send routine APKs or merge before required approval. GitHub CI does not independently judge image aesthetics; actual image inspection is separate.
- Prior pipeline experiments, run receipts and superseded commands remain historical evidence in Git and [STAGE_VALIDATION](STAGE_VALIDATION.md); do not revive them as active work.
