# Visual Direction Lock — Noir_01 / v1

Owner decision 03.12.2026. **Cinematic Painterly Noir**, not photographic PBR and not generic cartoon/fantasy. This contract supplements existing Art Bible, Concept Lock and S01 gates. Do not select or substitute a new artistic target without explicit owner approval. Do not use web image search results or attractive unrelated stylized examples as a new target.

<!-- noir-visual-lock:start -->
version: 1
primary_source_sha256: 10fb375f3395f3a7a99c1d19f1490fab90d74799a6b4ac917c2d513f1dae10b1
secondary_source_sha256: ce7c6cc4881d29cbb905099cbac153c5d12641ae0925b17404424aa3a8bb5bc5
material_comparison_source_sha256: b49a5eaba4adeaf4e66d24ac879648f67266ed1ead1c4936d2e28a55a79bc43d
rejected_cartoon_source_sha256: 7f43aad4dd5c5e3eeafe30f80ea737b7aaef2526e243e87a66be819bb94a7cca
negative_definition_commit: 2db66af8c486de3d0f092590861a48ad13fbc71c
<!-- noir-visual-lock:end -->

## Reference order (non-interchangeable)

![Primary concept preview](visual-target-01.webp)

1. **3403.webp** — sole primary target for painted material, color, light, depth and composition. Owner-selected original 1536×864 in chat. The tracked 180×101 preview is an identifier, not sufficient for detailed art review. Inspect the full original at every new artistic decision; verify its SHA-256 if transferred. Never copy the concept's buildings, placement, camera or fictional signage into the fixed city.
2. **2325.png** — positive supporting reference only for clean architectural forms, quiet surfaces and lilac dusk. Not a new geometry target.
3. **3405.png** — owner's material comparison screenshot. Its right brick example illustrates broad irregular flat pigment patches and muted relief; its left photographed brick is a negative example. This is a private reference, not a texture source.
4. **3406.png** — expressly rejected material atlas: inflated/rounded stones, heavy outlines, excessive relief, fantasy-game colors and plastic-like specular response. Do not adopt it or similar stylized packs. This is a private reference, not a texture source.

![Illustrative do/don't sheet](material-comparison.svg)

The tracked SVG is a schematic, not an actual render or authority over the primary image. Existing Definition at the exact negative baseline commit remain available for controlled A/B; retain useful geometry and functional detail. If an original reference cannot be opened, mark BLOCKED_REFERENCE and do not invent a substitute or claim art acceptance. Work on authorized independent technical tasks instead.

## Before changing art

- Open the actual primary and applicable supporting/negative references and the latest verified Godot Mobile/Vulkan images. Record the original IDs/hash, candidate base SHA, comparison run/artifact and frame hashes in Git (PR13 evidence or CURRENT_STATE). Do not count a filename or hash check as having seen an image.
- Write the observed gap to the **original target**, not merely the previous build. Name the affected material families and real consumers (shared maps versus embedded GLB maps), intended effect in normal street views and the existing invariant inputs. Reuse earlier verified evidence when exact inputs match, not a new experiment with unchanged inputs.
- Reject any proposed artistic treatment that approaches either negative extreme: photographic pores/grain/scratches or cartoon bevels, thick outlines, inflated joints and rounded toy bricks. Real scale, flat intentional pigment masses, selective edge accents, credible architectural volumes. Preserve physical geometry, IDs, placements, camera rig, weather and agreed scope.
- Work on the whole existing street, not endlessly on one component. No new renderer, APK, geography, or alternate artistic direction. Existing gates and source locks remain.

## After changing art

Review actual controlled old/new images and the primary target side by side, with identical layout, camera, weather and actor controls. Use wet night and lilac dusk, both eye-level directions, alley and sidewalk, plus continuous/sample passage evidence as required. Compare isolated material changes under equal light and tone; compare shading with equal textures. Never recolor captured PNGs. Evaluate:

| Review dimension | Must see | Hard rejection |
|---|---|---|
| Pigment and scale | Broad deliberate irregular flat paint masses, quiet seams | Photographic fine grain or thick outlined inflated bricks |
| Material form | Architecture and light provide volume; selective accents | Toy plastic, fantasy stone or uniform glossy bevels |
| Color | Rich coordinated cobalt/indigo shadows, red-violet masses, local amber | Muddy gray, random saturated blocks, global tint |
| Light and depth | Readable shadow, middle plane, lilac distance | Flat fill, opaque haze, camera-specific lighting |
| Wet surfaces | Broken broad glints with dark gaps | Continuous mirror or excessive additive glare |
| Whole frame | Cohesive cinematic illustrated city at normal viewing distance and in motion | Single hero shot that hides failures |

Record one of REWORK / CANDIDATE / BLOCKED_REFERENCE / NOT_RUN with concrete visual findings. CANDIDATE is not owner approval. Hard rejection cannot be averaged away. Green CI, pixel difference, metrics, or concept art do not establish aesthetic acceptance. Existing owner/device acceptance and S01/S02/release rules are unchanged.

## Mandatory all-weather visual regression matrix (owner decision, 03.12.2026)

Every visual candidate (including a material, lighting, weather or whole-street render revision) must be assessed across **all supported canonical weather/time-of-day scenarios** before artistic acceptance. A beautiful wet-night hero frame cannot compensate for a failed daytime or snow frame. The minimum target matrix for Living Painted Street is:

| Scenario | Current street condition or target | Required visual review |
|---|---|---|
| Clear day | day | Painterly albedo, readable architecture, colored shadows without night effects |
| Lilac dusk | dusk | Coordinated violet/indigo masses, warm practical lights, depth |
| Rainy night | wet_night | Visible rain, wet surfaces, broken highlights, no mirror glare |
| Snowfall | snow_night | Painted snow masses, accumulation/contact, readable silhouettes and warm light |
| Thunderstorm | target, not yet proven | Wind/rain, clouds and brief motivated lightning response |
| Foggy morning | target, not yet proven | Layered depth, readable foreground, no uniform gray veil |

The existing first-street Definition currently declares day, dusk, wet_night and snow_night only. Storm and foggy morning need explicit supported scenarios in the existing WeatherState pipeline; do not mark them PASS until real captures exist. Add every future supported canonical condition to this matrix; do not silently omit unsupported or failed cases. No new weather engine, APK, geography or camera-specific tricks.

The following machine-readable inventory is the same owner-approved matrix above, not new weather capability or artistic approval. The existing fixed-capture verifier must report target-only conditions and transitions as `NOT_RUN`; a new condition ID does not by itself establish the required weather effect. Update supported/target membership only with corresponding actual effect and evidence contracts. Fixed diagnostic captures reset and hold the representative ground store; their precipitation clock is not proof of surface accumulation or melt.

<!-- review-matrix:start -->
```json
{
  "schema": 1,
  "required_views": [
    "street",
    "reverse",
    "alley",
    "sidewalk_detail"
  ],
  "supported_conditions": [
    "day",
    "dusk",
    "wet_night",
    "snow_night"
  ],
  "target_only_conditions": [
    "thunderstorm",
    "foggy_morning"
  ],
  "required_transitions": [
    "rain_retained_wetness_drying",
    "snow_accumulation_melt",
    "storm_onset_clearance"
  ]
}
```
<!-- review-matrix:end -->

For each condition capture matched baseline/candidate views (street, reverse, alley, sidewalk_detail at minimum); six scenarios yield 24 pairs / 48 still images. Keep exact geometry, placement, cameras, actor progression, condition inputs and toolchain equal within each A/B pair. Verify continuous/sample passage evidence as required, and test dynamic weather transitions (rain to retained wetness/drying, snow accumulation/melt, storm onset/clearance) in the existing simulation wherever implemented. Missing condition/transition evidence is NOT_RUN or BLOCKED, never PASS. Judge each condition independently against the locked primary reference's painterly principles, not its literal rain/night palette. Review the actual images; automated metadata and hash checks do not assess aesthetics.

Record per condition the run/artifact, frame hashes, observed defects and verdict in the same visual review receipt. Overall visual acceptance requires every mandatory scenario to meet the style gate, with no hard rejection averaged away. Quick local exploratory previews may be narrower and are explicitly diagnostic, never accepted visual revisions. Reuse unchanged exact evidence only when all input/dependency digests, controls, renderer, toolchain and required purpose match; retain existing independent-repeat gates. Do not start a separate CI workflow for this rule; integrate coverage into the existing capture/validation path in the next art increment.

## Evidence receipt (copy into PR13 or CURRENT_STATE for a significant artistic increment)

- Base/candidate exact SHA; art profile ID/version; intended change; unaffected scene/material/lighting/weather controls.
- Actually opened references (full original hashes/IDs); previous verified run, artifact and observed gap.
- New run, artifact, exact image hashes, renderer, resolution, controlled pair list and motion evidence.
- Findings for each review dimension above; explicit remaining failures; verdict and next action.
- Separate technical CI and physical-device status. No invented receipts or automatic visual scoring.

The documentation validator pins reference identities, baseline commit and tracked thumbnail bytes and requires the link from AGENTS. It detects accidental contract/preview drift, not whether an agent actually saw images or whether art matches them. The full original concept and private reference screenshots remain in chat; full-resolution comparison is a required review step, not an automated capability.
