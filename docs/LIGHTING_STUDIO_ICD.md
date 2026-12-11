# Lighting Studio — interface contract

Owner: Render. Consumer/orchestrator: Core. Materials and runtime remain suppliers of existing public lab inputs; Quality independently validates the locked Blender reference. This is a development-time module, not a network service or Android runtime component. Follow COMPONENT_BOUNDARIES.md. No new dependency edge.

## Invocation and isolation

`GOTHAM_LIGHTING_PROFILE=neutral|warm|night gotham pipeline run old_01 lighting`
(default neutral). Core prepares the pinned sample GLB, catalog and exact reference bundle, imports once, then invokes sweep, fit, actual capture, and verification. Each CI matrix job has a fresh workspace. Outputs are produced only into declared build directories. No edits to materials, GLB, city topology, product light settings or export preset. No network communication by the module itself.

## Inputs

- assets/generated/material_lab/manifest.json: sample IDs, positions in meters, spec, SHA-256 of exact GLB/catalog/spec.
- assets/generated/material_lab/lab.glb: same immutable sample meshes used for both comparisons.
- assets/materials/catalog.json: existing material definitions and emission. No overrides other than the specified profile's emission scale.
- tools/materials/lab_spec.json: profile colors, base energies, emission scale, camera, sample layout and frame dimensions. Exact bytes pinned by the reference lock.
- tools/materials/lighting_reference.lock.json: schema 2; exact Blender PNG hashes for all three profiles, GLB/catalog/spec/metadata/metrics hashes.
- tools/materials/lighting_policy.json: schema 1, policy ID, metric ID, factor grid, numeric acceptance thresholds and tie-break penalty. Independent from lab_spec; changing the policy does not invalidate reference images. Its exact SHA-256 is bound to the fitted and validated result.

## Outputs and handoff

| Stage | File or bundle | Required fields / types |
|---|---|---|
| Sweep | build/lighting-sweep/metadata.json + 24 PNGs | schema=2; profile enum; exact profile_settings/spec/samples; glb_sha256, catalog_sha256, spec_sha256 (64 lowercase hex); renderer=mobile, driver=vulkan, GPU/engine identity; frames[24] with channel enum ambient/key/fill/combined, numeric factor from six-point grid, numeric energies, filename |
| Fit | build/lighting-fit/lighting-candidate.json | schema=2; profile and source hashes; state=EXPERIMENTAL; policy_id, policy_sha256; factors (three finite nonnegative numbers from grid); reference_sha256; frame_hashes (exact 24 filenames); baseline/predicted mean fit/holdout error; selection including evaluated/feasible counts, per-material errors and violated rules |
| Actual | build/lighting-actual/metadata.json + candidate_100.png | same renderer and input identities, actual channel energies, exact candidate_sha256; one frame; re-render in fresh process |
| Verify | build/lighting-review/lighting-validation.json + lighting-before-after.png | profile, policy ID/hash, candidate/reference/baseline/actual hashes, fit/holdout errors, per-material before/after, emissive clipping fractions, preexisting clipping, violations and state CANDIDATE or REWORK |

Energies are renderer-relative dimensionless multipliers, not measured lux; colors in existing spec/catalog encodings; geometry uses meters. Mean metric is absolute sRGB-equivalent channel difference between linear-RGB ROI means, on scale 0–255. Clip fraction measures pixels with channel >=250, on scale 0–1. It is not physical colorimetry or a subjective quality rating. File paths and process environment are passed by Core; do not rely on arbitrary host paths. Return nonzero on invalid inputs, profile/hash/renderer mismatch or missing outputs. REWORK is a successful measurement, not permission to promote. Old schema-2 evidence without policy/candidate hashes is historical and cannot pass this verifier.

## Selection and gates

Search 215 nonzero combinations of the fixed six-value grid; estimate linear-RGB responses. Prefer predicted candidates satisfying all guards. If none are feasible, select a diagnostic candidate by minimum violation rather than declaring success. Report the feasible count. Recheck all guards against actual rendered pixels, never predicted metrics. Preserve existing >15% mean fit improvement and <=2 RGB holdout mean regression, and additionally limit every individual material to <=2 RGB regression, including each emissive material. Existing clip growth guard <=0.02 per channel is unchanged; explicitly report preexisting clipping (not fixed just because it did not grow). Search ranking does not establish performance or beauty. Numerical thresholds are engineering defaults for S01 diagnostics, not owner-approved art or release criteria.

## Next experiments (not implemented)

1. Repeat the identical lab scene on clean runners; separate renderer stability from material quality. Analyze spatial sphere shading and highlights, not just mean flat-plate RGB.
2. Add a dedicated actual-building A/B profile experiment with fixed three cameras, material and geometry hashes, night/day/warm lighting and controlled key/fill/rim. Preserve the existing filmic tone-mapping baseline. Track readable facade shadows and highlight clipping separately from lab fit.
3. Diagnose missing indirect illumination using a small reflection environment, AO/normal baking and local light placements; keep ownership of material/geometry/renderer responsibilities. Compare actual GPU/device cost before adopting.
4. Only after reviewed candidate and physical-device profiling, promote a versioned runtime lighting profile through the established ICD. Aim for expressive light without accumulating real-time lights; do not promise 30 FPS or battery performance until measured. No S02 before S01 acceptance.
