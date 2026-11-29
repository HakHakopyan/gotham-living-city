# Lighting Studio — neutral light calibration (S01)

## Reason
Material Lab run 65 exposed a reflected-light mismatch in neutral conditions. Flat sample averages (sRGB RGB channel mean, 0–255): brick 83.56 vs 137.89, limestone 107.71 vs 171.93, slate 69.27 vs 109.69, asphalt 60.76 vs 94.09 (Blender vs Godot). Matching nominal light energy numbers is not a physical calibration. Do not recolor every material to compensate.

## Fast diagnostic workflow
- Reuse the exact sample GLB, reference PNG and material report from run 65, with immutable file hashes in tools/materials/lighting_reference.lock.json. Source run artwork and material lab passed; Android export did not finish. Reference artifacts are temporary and must be refreshed when expired or material/spec changes. Reuse is for light diagnostics only, not for the clean acceptance build.
- The standalone Lighting Studio workflow uses only Godot Mobile/Vulkan and Python/Pillow; it does not install Blender or Android SDK or build an APK. Existing full CI remains separate and mandatory.
- Render 24 images: ambient, key, fill and combined, each at six factors (0, .2, .35, .5, .7, 1). Disable emission only for neutral reflected-light diagnostics. Preserve imported PBR properties, camera and geometry. Record actual renderer, GPU, GLB/catalog/spec hashes.
- Fit additive responses in linear RGB, evaluate error in sRGB, using four opaque materials. Bronze and dark glazing are withheld from fitting. Penalize extreme differences between light factors; search bounded grid. The model approximates actual response; clipping and indirect light can violate additivity. Report measured residuals.
- Rerender chosen factors in a fresh Godot process. Validate settings and reference identity. Report actual error, predicted error, per-material errors and before/after PNGs. Experimental threshold: >=15% improvement in fit material error (strictly greater in code), with holdout mean error no more than 2 RGB levels worse. CANDIDATE here means a neutral-light calibration candidate only, never S01 acceptance.
- Visually review the real images. If improved, evaluate separately under warm/night lighting, preserve emissive appearance, then transfer a calibrated *scene-specific* rig to the hero building and runtime. Do not blindly multiply filmic hero lighting with factors derived under linear tonemap. Further work: neutral gray reference chart, calibrated reflection environment, AO/light baking and repeatability across clean CI jobs.

## Artifact
gotham-lighting-studio includes original sweep PNGs, candidate JSON, fresh candidate render and metadata, lighting-before-after.png, lighting-validation.json and a sweep contact sheet. No artistic approval is inferred. S01 remains REWORK until real art review and full double validation.

## Current status
Implementation and test definitions are committed. CI, actual fitted factors and improvement are not yet verified.
