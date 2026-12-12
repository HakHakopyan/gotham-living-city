# ADR-0009 — Diagnostic A/B on the actual hero building

Date: 30.11.2026. S01-13. Accepted for one diagnostic experiment; implementation verification PENDING. Owners: render (capture), quality (measurement), core (DAG), central (evidence transport). No new dependency edges.

**Context:** #81 and #83 repeat comparisons show stable geometry/Blender means but substantial Godot brightness differences between attempts, despite within-capture stability. Night hero has flat/dark masonry and weak directional modelling. Material Lab Standard-tonemap calibration cannot be applied automatically to filmic hero/runtime.

**Alternatives:** apply lab factors directly (rejected: different scene and transfer function); adjust runtime/art sources in parallel with facade PR (rejected: ownership and confounding changes); one controlled diagnostic in current isolated hero capture (selected).

**Decision:** retain all six official captures and existing validation unchanged; after them restore the same night settings, change only directional key energy 0.52→0.78 (1.5×). At each of the three manifest views capture A1/B1/B2/A2 with same GLB, camera, environment, material, exposure, renderer and warmup/stability limit. No change to production runtime, architecture, materials, Blender source, IDs or S01 gates. Explicit output contract and independent quality validator; JSON records frame hashes, clipping/mean, downsampled RGB MAE repeat noise and minimum effect. MEASURABLE only when effect > max(0.5, 3×repeat noise) at each view; otherwise INCONCLUSIVE. This heuristic is not an art score or promotion gate. Missing/flat/unstable diagnostic frames fail technical validation; no automatic art acceptance.

**Verification:** five local synthetic fixture tests on exact validator/test blobs; SDK Linux/macOS Python tests, Go race/vet, full CI and clean repeat same checkout, actual 12 diagnostic PNGs/report/sheet and existing 12 hero PNGs, APK/13 integration hashes including task journal (records all diagnostic output hashes). Compare both repeated ABBA sets across CI, including rear view as holdout, brightness/clipping, masonry relief and window readability; independent visual review. Record cross-run instability and result even if inconclusive; do not promote. At conclusion stop this bounded automation and present result/remaining owner gate. No S02 or device candidate while REWORK.

Base 7580bf91957fc97f3d52eeaab4bd2d123ea6d43d, PR #13. See STAGE_VALIDATION, CI_OPTIMIZATION, DEVELOPMENT_LOG, COMPONENT_BOUNDARIES and ADR-0007.

## Outcome — 30.11.2026

VERIFIED diagnostic, not artistic acceptance. [#86](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46338714119) r1/r2 same checkout c8b0297e9167382996bc2ed5d66d87a02e462d49, identical GLB, all 18 Godot PNGs byte-identical, MEASURABLE all views, repeat noise 0, luma +6.90–8.85%, white fraction 0. Actual separate self-review finds modest readability improvement but insufficient depth/contrast; prior between-run instability remains an open limitation outside this pair. Keep diagnostic only; no runtime changes, no device candidate, S01 REWORK. Bounded work complete; stop automation. See [STAGE_VALIDATION](../STAGE_VALIDATION.md) for downloaded evidence and exact hashes.
