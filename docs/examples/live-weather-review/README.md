# Live surface transitions — 2026-12-06

This independent diagnostic uses the existing staged whole street, `FirstStreetWorld.apply_condition` with live weather enabled and `advance_weather(0.1)`, not the fixed-state review path. It resets stores only at the beginning of each independent track; subsequent phase changes preserve the stores. A single existing sidewalk camera and noon lighting isolate weather progression from the time of day. The authored rates, temperature, wind and cloud values are retained. The elapsed time is simulated, not wall-clock or device performance.

Exact current source 9557025164649d6c6e09d79fd3c3671c010dbeb2 was recovered from SDK source artifact 15950843921 (outer SHA-256 8d9afe5697000bfb9537e4a0253d3fffebbe334b952063df0ac45b3638c8527a). Verified script-free city artifact 15952027328 was produced by checkout 0fb6c1e20ad9c8b7762dbac328cf3431c052b01b; its package and all 112 members passed the existing bundle verifier. Current runtime staging succeeded with the exact existing style; this is not runtime adoption of the Noir_01 candidate art profile.

## Observed

- Rain for 250 simulated seconds: water 0 to 0.688502490664 mm; after another 0.5 s of clear weather, 0.687814332309 mm remains; after 400 s of drainage, 0.309364110922 mm remains.
- Snow for 3600 simulated seconds: 5.4 mm water equivalent, cover 0.54; after 2250 s at 12 C, 2.7 mm remains and water is 0.593275270595 mm. After 4500 s snow is effectively zero; meltwater still remains (0.599865963522 mm).
- 13 actual 768x432 frames produced, verified by digest, PNG CRC and full Pillow decode. The geometry signature and camera were invariant in the capture; all six tile shader materials and road wetness agreed with the independently integrated representative stores at every sample. The verifier rejected seven actual-receipt mutations (reset store, stale shader, missing frame, wrong frame digest, wrong temperature, wrong layout identity, false renderer). The dry starting frame is byte-identical across tracks. Whole-frame pixel changes reflect weather/light as well as surfaces; do not infer per-object snow coverage from them.

[Compact measured evidence](evidence.json) preserves the raw receipt hash, input identities, sample digests and store values. The run used Godot 4.5.1 Compatibility/OpenGL3, llvmpipe desktop; the external command wrapper timed out before exit status was observed, although all 13 files and final receipt were written and the process ended. It is not a clean-exit CI pass, Mobile/Vulkan, phone, motion-video or art acceptance. Storm, morning fog, per-object accumulation and physical device remain NOT_RUN; S01 remains REWORK. No engine, scene, layout, package, Android, APK, gates or workflow changes.

## Reproduction

Use the existing checked-out source and explicitly verified local city bundle directory. Stage with `tools/integration/street_runtime_bundle.py --stage-review` and the selected style. Copy [capture.gd.txt](capture.gd.txt) into the isolated staged project as `capture.gd`; the text suffix deliberately avoids adding a resource to exported production applications. Use a fresh private output directory. With the pinned Godot executable and an appropriate display/renderer, run from the staged project:

```sh
godot --rendering-method gl_compatibility --audio-driver Dummy --script capture.gd -- "$PWD/assets/generated/street/runtime-layout.json" "$PWD/assets/generated/street/style.json" "$PWD/assets/generated/street" "$NEW_OUTPUT" gl_compatibility
python "$SOURCE/docs/examples/live-weather-review/verify.py" "$PWD/assets/generated/street/runtime-layout.json" "$PWD/assets/generated/street/style.json" "$NEW_OUTPUT"
```

For Mobile use `--rendering-method mobile` and the final argument `mobile`, with a real Vulkan-capable display, and require a clean exit and independently verified frames. Do not treat this isolated example as a replacement for existing matched six-condition and motion acceptance gates. The original PNGs are not embedded in Git; the committed evidence is the compact measurement receipt and exact reproducer.
