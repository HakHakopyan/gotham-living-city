# Gotham Material Library — S01-r4

## Goal
A material is a reusable asset, not an RGB constant scattered across building code. Use stable IDs and versioned recipes. Buildings refer to material IDs via bindings; dynamic day/night behavior is separate from texture color. Preserve original source bytes. Current material states are REWORK, not approved artistic references.

## Implemented
- assets/materials/catalog.json: eight initial definitions (weathered brick, neutral limestone, dark slate, bronze, three glazing states, reference asphalt). Each has ID, revision, review state, base/emission sRGB colors, roughness, metallic, normal strength, physical UV tile dimensions and optional texture set. The current slate, bronze and glazing use scalar PBR properties, not photographic texture maps. Tile, granite, plaster, painted wood, copper and wet variants are future entries.
- tools/materials/recipe.json: nine exact source-map SHA-256 values measured in run 63, source IDs, actual image dimensions, calibration parameters. Preserve CC0 provenance. Changed source bytes fail rather than silently updating approved inputs. These hashes identify source files, not artistic approval.
- tools/materials/studio.py: calibrates brick and limestone albedo into separate PNGs; original normal and roughness maps are unchanged. Outputs material-studio.json, derived albedo and a material-swatches.png contact sheet. Artistic sRGB remap, not measured physical reflectance; no baked AO yet.
- tools/materials/validate_catalog.py and test_studio.py: fast checks for bindings, ranges, UV, source locks and calibration. Blender uses catalog IDs, UV dimensions and material parameters; imported GLB records catalog SHA. Godot review and runtime hero glazing share the same catalog reader. Android export includes catalog JSON. The isolated reference ground uses the same source maps and nominal physical UV scale. Other city buildings still use their prior materials.
- Textured entries use white base color/roughness factor 1 so the map determines the value in both engines; additional tint/roughness variants should be generated offline or implemented with tested equivalent shader semantics. Keep albedo sRGB, normal/roughness as linear data. Do not fix lighting by recoloring every surface; review under neutral light and separately under night/dusk.

## World Definition material documentation

Keep one directory per material family under the world's `materials/`. Link its Markdown and JSON from the world material index.

| File | Contents |
| --- | --- |
| `README.md` | Shared appearance, source references and their roles, canonical review conditions and reasons to send a result for rework. Refer to a specific finish or shade when the evidence applies to it. |
| `<family>.json` | Versioned family ID, shared material properties, named finishes and shades, and the supported combinations keyed by variant ID. |

Use `defaults` for properties common to the family. Use `finishes` for differences in surface response such as roughness, normal detail or coating. Put base pigment in `shades` as sRGB. Declare supported combinations in `variants` and bind each part to a versioned variant ID. An explicit null shade preserves the donor pigment in a legacy recipe. Keep emission and weather state distinct from base pigment, and record physical scale for any texture.

Generate the Markdown variant table from JSON. Store `metallic: 0` for dielectric materials such as leather. Show the metallic column only if a variant has a nonzero value. A palette-only change adds a shade and a variant. A change to surface response adds or revises a finish. Preserve approved revisions and pin the exact JSON used by a candidate. Record missing references and pending review in the family Markdown.

## Blender material authoring

Use the [shared material workflow](../tools/visual/reference_materials/README.md) to collect source colors and patterns. Review any projected or de-lit texture before using it as a base-color map.

Use a reusable shader node group when variants share the same shading logic. Expose the inputs the family uses, such as base tint, roughness, grain size and strength, and local wear. Use physical units for detail scale.

Resolve the selected variant from Definition and apply its values to the group inputs. Save accepted values in the versioned family JSON and regenerate the Markdown table.

Use the [authored part and material-slot bindings](WORLD_AUTHORING.md#bind-parts-and-check-geometry) to apply a finish to its intended surfaces. Compare variants with the same geometry, camera and exposure while changing the intended material inputs. Judge movement toward the reference on the same visible area across the reference, baseline and candidate. Use the [contour and color review rule](WORLD_AUTHORING.md#compare-contours-and-colors) to scope color samples to the same part and separate neutral-light material checks from world lighting. Review under neutral light and the representative world lighting. Check readability at normal viewing distance and in close-up.

## Production workflow
1. Define or select material ID and revision. Prefer an existing approved material rather than producing another similar map.
2. Lock sources, calibrate variants, record tile meters, texture dimensions, normal/roughness/metallic and license.
3. Validate map format/color space, UV scale, source hashes and parameters. Produce map swatches before Blender runs.
4. Next milestone: render standardized material balls and flat wall samples under neutral daylight, warm streetlight and night; same camera/exposure in each renderer. Compare with real building frames, then mark candidate/approved only after review.
5. Freeze approved revision and processed content hashes in a durable store. Future building manifests pin exact material revision and hash, rather than following mutable aliases. Current S01 uses one catalog hash for the whole candidate; multi-revision runtime registry not yet implemented.
6. Use shared runtime material resources and compressed textures where possible. Measure VRAM and draw calls; avoid embedding copies in every GLB once moving beyond S01. Keep existing self-contained GLB validation until shared-resource handoff has equivalent checks. Add exact-input cache for source maps first, then calibrated output and standardized material previews. Cache never substitutes for clean stage validation.

## Acceptance
Compare S01-r4 against run 63 at the same three camera views; check actual colors, texture scale, glass day/night, relief, overall scene. Pixel identity across renderers is not expected. Require full GLB/Android checks, both SDK platform tests and repeat validation; no S02 or APK request while REWORK. Material ball render scene, shared GPU textures across buildings, wetness/aging variants, normal/AO baking and safe cache are next tasks, not implemented features.

## Review a source before acquisition

Run `python3 tools/fetch_pbr_assets.py --plan` for the locked source inventory, or add `--material road` to see one selection. The plan prints the source page, archive variant, license, map dimensions, and each map hash. Review the source and the expected maps before fetching. The command only reads the recipe and writes JSON to stdout. The existing acquisition command verifies the downloaded or locally seeded bytes against the same lock.

## Material Lab — 3D sample validation

The lab generates 16 sample meshes (sphere + flat plate for each of the eight catalog IDs) using exactly the Blender material adapter used by the building. A shared JSON specification fixes camera, physical dimensions, layout and three lighting profiles (neutral/warm/night). Blender produces the actual sample GLB and three Cycles frames; Godot imports the same GLB and renders the matching views using Mobile/Vulkan. The lab records SHA-256 for the catalog, specification, material processing report and GLB; the validator checks sample node/material bindings and reports RGB measurements on the flat samples, plus labeled paired contact sheets. The numeric difference is diagnostic, not an artistic pass threshold: indirect illumination and BRDFs differ between renderers. Current glass is opaque emissive PBR, not physically transmitted glass. Sphere UVs approximate physical scale and have polar distortion; flat plates are the reference for texture scale. Lab geometry and its capture script are excluded from APK. The complete integration is awaiting CI and real image review.

Commands from repository root after material preparation: `blender --background --factory-startup --python-exit-code 1 --python tools/blender/build_material_lab.py`; `python3 tools/materials/validate_lab.py`; import the Godot project, run `tools/visual/capture_material_lab.gd` with real Mobile/Vulkan rendering (Xvfb in CI), then `python3 tools/materials/validate_lab.py --review build/artwork/material-lab build/material-lab-godot build/material-lab-review`. The new artifact `gotham-material-lab` carries six original PNGs, metadata, paired sheets and JSON metrics. No approval is inferred from CI passing.

## Material Studio

Open the Blender studio to tune a material on a sample and compare clean and aged variants under the same camera. Start with neutral light and a dry surface. Adjust the main light and review the material in warm dusk and under cool night light. Try the wet and snowy surface presets under the same light before changing pigments again.

The timeline markers select one of nine light and weather combinations. Rotate `Key` or `Fill` to change the light angle. The `Weather - Wet and Snow` object's custom properties affect all samples at the current frame. The shader group holds the parameters for each individual material.

Store base colors in family `shades`. A finish can specify `wear.tint_srgb`, `wear.amount` and `wear.zone` for static wear. Studio values under `weather_response` control wet darkening, wet roughness and snow retention on upward-facing surfaces. The weather settings apply only to the studio preview. Use an actual world capture to verify runtime weather and lighting.

Select the sample job from the current world's Definition and pass its path through `MATERIAL_JOB`. Run from the repository root with a fresh output directory.

```bash
blender --background --factory-startup --python-exit-code 1 \
  --python tools/blender/build_material_studio.py -- \
  --job "$MATERIAL_JOB" \
  --out build/material-studio-review
```

For a material tweak under one condition, add `--light day --surface dry` to render only that frame. Either filter can be used independently. The Blender file keeps all nine timeline presets. Run the full matrix for review.

To preview a baked material, add `baked.size_m` and the `albedo`, `normal` and `orm` file pins to its job sample. Each pin has a relative `path` and `sha256`. The scene packs the input maps. Its receipt pins the job, material families, scene and rendered frames.

### Review painted surface patterns

For a material whose visible pattern matters, record the reference region, color family, size and direction of the large patches, and where crisp or soft edges describe the form. Keep this note with the asset in its Definition. Record lighting, reflections and weather as separate observations.

Before measuring an individual element, verify its contour against the original reference. Pass the [lossless cutout and mask](../tools/visual/README.md#extract-a-reference-part-for-material-measurements) to the color analysis. Use [local SAM 2.1](../tools/visual/README.md#propose-a-mask-with-sam-21-on-a-mac) to propose the first mask when it helps. Inspect the mask at seams and occlusions. Preserve the crop coordinates so every sample can be traced back to the original.

Capture a dry baseline and a painted variant on the material sample or a workbench close-up. Keep the camera, lighting, exposure, geometry and base pigment fixed. Review the pattern at the expected viewing distance and then up close. Check one relevant world lighting condition separately during iteration and run the canonical condition matrix for acceptance.

For a point requiring markup, attach the reference and the selected frame to the same Definition node using the existing comparison pair. Label a crop from a different angle. Reuse a baseline only while its capture inputs match. In the work log, record authoring time, time to the first reviewable frame, render time and the reason for each rerender.
