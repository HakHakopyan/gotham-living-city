# Blender → Godot → Android art pipeline

## Goal
Use one fixed reference street, not city-wide scope growth. First authored asset: old_01 (23 × 25 × 29 m main envelope, origin at ground center, roof decoration above). Its position in district_layout.gd is unchanged. Blender creates original editable geometry, UVs and photographic CC0 PBR maps. Godot imports the actual GLB and uses existing time-of-day materials for named glazing meshes. The remaining buildings are unchanged.

## Workflow
[.github/workflows/android-preview.yml](../.github/workflows/android-preview.yml) runs on pull requests and manual dispatch, not every intermediate feature-branch commit. Superseded runs on the same ref are cancelled. Independent Godot checks run a quick procedural fallback without downloads; this is not the full asset gate.

1. Artwork job (Ubuntu 24.04, Blender 4.2.9): download official binary and verify published SHA-256; fetch ambientCG maps once and record hashes and CC0 provenance.
2. Run tools/blender/build_old_01.py headless with failure exit code. Output an editable packed .blend, GLB and two 720 × 960 CPU Cycles reference renders (day/night). Render-only ground, cameras and lights are excluded from GLB.
3. Validate GLB JSON/header, embedded resources, named mesh groups, geometry and size budgets. Publish the exact asset bundle and a separate artist review archive.
4. APK job depends on successful artwork. Download runtime assets from the same run, verify hashes again, import Godot 4.5.1 and execute both checks and integrated-scene smoke test. Missing GLB or PBR maps fail this job; local fallback is allowed only for development.
5. Export Gradle Android ARM64, check signature, AAPT/AAPT2 manifest, package ID, ABI and ZIP integrity, calculate SHA-256 and publish the debug APK.

## Artifacts (14 days)
- gotham-blender-review: old_01.blend, old_01.glb, day.png, night.png, manifest.json, validation.json, provenance.json, source-commit.txt.
- gotham-runtime-assets: exact generated and downloaded assets for the next job.
- gotham-artpipeline-arm64: signed APK and validation/provenance reports. APK filename: `gotham-v<versionName>-build<run_number>-r<run_attempt>.apk`; SHA256SUMS.txt references the same filename. The ZIP artifact label stays stable for automation. Package org.livingcity.artpipeline, independent of v0.1–0.4.

## Initial gates (engineering budgets, not measured GPU targets)
Per reference building: <=50,000 triangles, <=120,000 exported vertices, <=12 mesh primitives, <=9 embedded images, <=16 MiB GLB. Textures requested at 1K. No external GLB buffers or textures. No camera or animation in asset. Runtime checks require imported dynamic window nodes and verify canonical layout dimensions.

## MacBook M2
Install Blender 4.2.9 for Apple Silicon, Python 3, Godot 4.5.1 with matching export templates, Java 17 and Android SDK. From repo root:
```sh
python3 tools/fetch_pbr_assets.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python tools/blender/build_old_01.py
python3 tools/blender/validate_asset.py
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --editor --import
GOTHAM_REQUIRE_PBR=1 GOTHAM_REQUIRE_BLENDER=1 /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tests/preview_checks.gd
```
Open project.godot and run F5. Generated assets and private signing files are ignored. Blender source file can be edited locally; for durable edits update the generator or add a separately versioned authored source asset. For further production use, pin approved material content hashes and persist reviewed source assets; current external downloads record actual hashes but do not guarantee future byte-identical rebuilds.

## Release and art approval
CI green is not art approval. Compare offline reference renders and real Godot device screenshots at night and day; test 30 FPS, uncapped benchmark, sustained thermal behavior and battery drain. Offline Cycles lights and shadows are NOT baked into GLB; Godot uses its own mobile lighting. No lightmap baking or automatic LOD export in this iteration. Model geometry is an original scripted prototype, not a finished photorealistic street. The PBR comparison toggles procedural city materials outside the authored building; embedded Blender maps remain active. Keep previous versions for comparison. No WallpaperService yet. Do not merge until the user reviews art and verifies on the phone.

## Security and reproducibility
Read-only GitHub token; no release secrets, no public signing key. Debug keystore is temporary, so later builds of the same package may require uninstall/reinstall; no automatic releases. Record all failures and validated fixes in docs/BUILD_TROUBLESHOOTING.md. Do not bypass strict checks. Official Blender release index: https://download.blender.org/release/Blender4.2/ .
