# Agent instructions
Use Godot 4 and typed GDScript. Keep city geometry, road topology and stable IDs fixed. Separate simulation from rendering; inject clock and seeded RNG for tests. Version saves; use bounded offline catch-up. Never collect routine data without opt-in or commit personal data. Stop rendering when wallpaper is invisible; profile on Nothing Phone (3). Use original/licensed assets. Validate Android WallpaperService and Glyph SDK before promising support. Keep changes small, document tests and limitations. Develop on Apple Silicon MacBook M2. Do not claim tests passed unless executed.

## Build troubleshooting
For every CI failure, read the failed job log and append the run URL, exact error, diagnosis (distinguish hypotheses from confirmed causes), fix commit and verification status to docs/BUILD_TROUBLESHOOTING.md. Do not waive APK signature or manifest validation to obtain a green build. Verify downloadable artifacts before reporting success. Device installation and wallpaper lifecycle tests are separate from CI.

## Art pipeline
Use the single-street milestone; do not expand city districts before device art/performance approval. Keep canonical dimensions and IDs. Blender sources or generators, GLB, reference renders, provenance and geometry budgets must remain traceable. Consume the same validated runtime artifact in Godot/Android. Offline renders are not mobile screenshots; no claim of photorealism or battery performance without physical device validation. See docs/ART_PIPELINE.md.

## APK naming and traceability
Every CI-generated APK must have a unique, human-readable filename: `gotham-v<versionName>-build<GitHub run number>-r<run attempt>.apk`. Derive the version from the Android export preset, not a hardcoded duplicate. Include the exact published filename in SHA256SUMS.txt and user-facing download instructions. Do not reuse generic names such as gotham-preview.apk for published APKs. Preserve package ID unless intentionally creating a separate app; a filename change does not change Android versionCode or signing identity. Carry this rule into all future Android build workflows.
