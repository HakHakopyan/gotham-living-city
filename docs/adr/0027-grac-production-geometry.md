# ADR-0027 — GRAC replaces legacy S01 geometry generator
Date: 2026-11-30; accepted direction, owner approved migration and retirement; validation pending on new checkout. Baseline e7a4792e2b10e950e79e5146c8ef39f368bd3d0d, PR #13.

## Evidence
EC09-R run 46478503474 passed all four PR checks. Raw polygon equivalence 20128/20128, zero missing/extra; all seven exported groups had zero missing/extra quantized position/normal/UV tuples, equal triangle counts/bounds/materials, identical embedded material and texture bytes and 7429780-byte GLB (different SHA). Six reference frames differed by at most 5/255 in a channel; largest mean absolute channel difference 0.01250/255. Actual evidence artifact 15406739214. Visual/device approval is separate.

## Decision
Remove the old executable Python geometry recipe and its private primitive helper; preserve the verified raw mesh digest/face/material baseline and Git history. GRAC is the sole geometry producer of old_01 in the existing hero_blender task. Compile inside the verified isolated workspace, disposable local CAS for fresh runs, then Blender consumes centimetre Mesh IR and performs material binding, UV, export and reference rendering only. Keep existing task IDs, outputs, validators, APK-on-demand and FULL gates. Existing diagnostic task-level GHCR reuse remains conservative; do not silently reuse a previous FULL result. Independent recursive GHCR restore proven in EC10 but automatic production remote reuse is a separate measured promotion.

## Consequences
Legacy source can be retrieved from the baseline commit for historical investigation, never invoked by the active pipeline. Intentional artistic geometry changes require reviewed baseline update. All required CI and real engine/visual checks must pass on the new checkout; no artistic or release approval. No changes to other branches or runtime.
