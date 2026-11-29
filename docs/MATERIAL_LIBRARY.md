# Gotham Material Library — S01-r4

## Goal
A material is a reusable asset, not an RGB constant scattered across building code. Use stable IDs and versioned recipes. Buildings refer to material IDs via bindings; dynamic day/night behavior is separate from texture color. Preserve original source bytes. Current material states are REWORK, not approved artistic references.

## Implemented
- assets/materials/catalog.json: eight initial definitions (weathered brick, neutral limestone, dark slate, bronze, three glazing states, reference asphalt). Each has ID, revision, review state, base/emission sRGB colors, roughness, metallic, normal strength, physical UV tile dimensions and optional texture set. The current slate, bronze and glazing use scalar PBR properties, not photographic texture maps. Tile, granite, plaster, painted wood, copper and wet variants are future entries.
- tools/materials/recipe.json: nine exact source-map SHA-256 values measured in run 63, source IDs, actual image dimensions, calibration parameters. Preserve CC0 provenance. Changed source bytes fail rather than silently updating approved inputs. These hashes identify source files, not artistic approval.
- tools/materials/studio.py: calibrates brick and limestone albedo into separate PNGs; original normal and roughness maps are unchanged. Outputs material-studio.json, derived albedo and a material-swatches.png contact sheet. Artistic sRGB remap, not measured physical reflectance; no baked AO yet.
- tools/materials/validate_catalog.py and test_studio.py: fast checks for bindings, ranges, UV, source locks and calibration. Blender uses catalog IDs, UV dimensions and material parameters; imported GLB records catalog SHA. Godot review and runtime hero glazing share the same catalog reader. Android export includes catalog JSON. The isolated reference ground uses the same source maps and nominal physical UV scale. Other city buildings still use their prior materials.
- Textured entries use white base color/roughness factor 1 so the map determines the value in both engines; additional tint/roughness variants should be generated offline or implemented with tested equivalent shader semantics. Keep albedo sRGB, normal/roughness as linear data. Do not fix lighting by recoloring every surface; review under neutral light and separately under night/dusk.

## Production workflow
1. Define or select material ID and revision. Prefer an existing approved material rather than producing another similar map.
2. Lock sources, calibrate variants, record tile meters, texture dimensions, normal/roughness/metallic and license.
3. Validate map format/color space, UV scale, source hashes and parameters. Produce map swatches before Blender runs.
4. Next milestone: render standardized material balls and flat wall samples under neutral daylight, warm streetlight and night; same camera/exposure in each renderer. Compare with real building frames, then mark candidate/approved only after review.
5. Freeze approved revision and processed content hashes in a durable store. Future building manifests pin exact material revision and hash, rather than following mutable aliases. Current S01 uses one catalog hash for the whole candidate; multi-revision runtime registry not yet implemented.
6. Use shared runtime material resources and compressed textures where possible. Measure VRAM and draw calls; avoid embedding copies in every GLB once moving beyond S01. Keep existing self-contained GLB validation until shared-resource handoff has equivalent checks. Add exact-input cache for source maps first, then calibrated output and standardized material previews. Cache never substitutes for clean stage validation.

## Acceptance
Compare S01-r4 against run 63 at the same three camera views; check actual colors, texture scale, glass day/night, relief, overall scene. Pixel identity across renderers is not expected. Require full GLB/Android checks, both SDK platform tests and repeat validation; no S02 or APK request while REWORK. Material ball render scene, shared GPU textures across buildings, wetness/aging variants, normal/AO baking and safe cache are next tasks, not implemented features.
