# Weather Studio build troubleshooting

## W01-CI01 — 2026-11-30
- Run: https://github.com/HakHakopyan/gotham-living-city/actions/runs/46363726429, job 141664471476, source 6728800741453e65be57791c307bbe9f9a61108d.
- Import and both contract tests PASS. Capture process exited successfully, but strict log gate failed on ALSA: `ERROR: Condition "status < 0" is true. Returning: ERR_CANT_OPEN` at `drivers/alsa/audio_driver_alsa.cpp:90`; runner has no audio device and Godot fell back to dummy.
- Fix: explicitly select `--audio-driver Dummy` for the silent visual capture process. Preserve strict error gate, frame validator and both captures; no weather/SDK logic change. Alternative of ignoring errors rejected. CI-only fix; runtime version unchanged.
- Verification: PENDING new push CI, download and inspect PNG/MP4/hashes. First failed-run artifact is diagnostic only.

## W01-OBJ02 provisioning — 2026-11-30
- Run https://github.com/HakHakopyan/gotham-living-city/actions/runs/46371077814, job 141687786953, source 1e00fa96bb4b7881c0270bc85d15c0d96ee90e86: curl exit 22, HTTP 403 from download.blender.org. All tests skipped; artifact directory missing (secondary failure).
- Reuse existing checked-in tools/integration/toolchain.py and toolchain.lock.json for Blender 4.2.9 and Godot 4.5.1-stable. Mirror fallback and exact size/SHA validation before extraction; no cache or new versions. Initialize evidence before provisioning. All existing gates unchanged. Verification PENDING.
