# Optional atmospheric weather diagnostic — 07 December 2026

Technical capability only, not a new city, approved artistic treatment, weather acceptance or release. The existing four runtime conditions are unchanged. The optional atmosphere input adds depth fog, a static world-direction coarse cloud shader and a bounded periodic directional-light/ambient pulse. The schema-1 physical receipt remains unchanged. This authored pulse is not stochastic lightning, a visible bolt, moving volumetric clouds or thunder audio. On absent input restore the existing sky, sun and ambient parameters; no new geometry, lights, APK or workflow. Use this test only inside a fresh staged local review, not a wallpaper process.

Reproduce using the existing GRAC factory, surface/light-field bake, data-only bundle verification and `street_runtime_bundle.py --stage-review` for the checkout. Copy `capture.gd.txt` into the fresh staged project as `capture_atmosphere.gd`; don't copy it into the data-only bundle. In that private stage, run the pinned Godot 4.5.1 executable with an actual display:

```sh
godot --path "$STAGE" --rendering-method gl_compatibility --audio-driver Dummy \
  --script res://capture_atmosphere.gd -- \
  "$STAGE/assets/generated/street/runtime-layout.json" \
  "$STAGE/assets/generated/street/style.json" \
  "$STAGE/assets/generated/street" "$NEW_OUTPUT" gl_compatibility
python docs/examples/atmospheric-weather-review/verify.py "$NEW_OUTPUT" \
  "$STAGE/assets/generated/street/runtime-layout.json" "$STAGE/assets/generated/street/style.json"
```

The local clean exit and [exact frame inventory and source pins](evidence.json) are desktop OpenGL3/llvmpipe only. All 20 actual PNGs decoded and hashed; 8 matched fixed pairs, 4 transition samples, equal geometry/poses/actor positions and physical state within each pair, measured light restoration and preserved surface memory on clearance. Fog increases depth attenuation visibly but candidate is too dense in the near field; static storm is subtle and the peak brightens the existing street. These are diagnostics, not the approved 3403 visual direction. The initial capture attempt rejected different generated SceneTree paths across fresh worlds; the final comparison uses a canonical transform/AABB/instance inventory across worlds and retains the native signature within each world, with all prepared GLB bytes independently matched. No frame recoloring. Not full-motion video, no real Mobile/Vulkan or Android test. The complete six-condition A/B matrix and S01 art gate remain open; the mixed P01 task is not superseded.

## Current exact-head CI and staged Mobile replay candidate — 07 December 2026

[Independent baseline receipt](ci-baseline-bca1a3f.json): exact PR head `bca1a3f`; the actual checkout merge commit has the identical Git tree. Current Forward Mobile/Vulkan llvmpipe street archive contains only four conditions, 64 fixed plus 84 passage PNG hashes independently verified. All compared geometry, assets, cameras, actor and weather controls match. The new data-only city archive has 112 verified members and 111 matching intersecting street archive files; no capture presentation profile in the delivery. Weather Studio push succeeded, but its selected images and compact videos are a separate Compatibility laboratory, not city/phone evidence. Full 3403 and current street inspected: insufficient local amber groups, opaque storefront depth and weak alley depth remain REWORK.

The existing Godot PR job now invokes `bash docs/examples/atmospheric-weather-review/run-mobile.sh` immediately after verified data-only production, using its pinned toolchain and a fresh private staging directory. No new workflow/job, no APK, no alternate renderer or artistic adjustment. A strict Mobile/Vulkan check binds the 20-frame diagnostic to the actual ZIP, staged manifest, layout/style, capture/verifier and Godot hashes, actual checkout/tree and PR head. The existing verifier remains mandatory; output is included in the existing street-review artifact. Local bash syntax and one positive / twelve negative synthetic provenance cases PASS (not Godot execution). New actual Mobile execution remains NOT_RUN until the exact new CI receipt is inspected. Fog and storm are opt-in diagnostic candidates, not a complete six-condition art matrix or default runtime profile.
