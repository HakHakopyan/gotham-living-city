# ADR-0024 — Offline Asset Compiler pilot
2026-11-30; PR #13; owner approved; base d97d5c3837efa91eb1006b361eb3b119aaf59a99; implementation pending real validation.

## Decision
Blender is a resource compiler. Use the existing Go Core art DAG for fresh production and its plan as the exact task/output contract. Do not duplicate its commands. Existing GHCR artwork bundle is sealed with trusted producer run/attempt/checkout metadata and actual journal/file hashes. Keep existing materials/geometry/visual layer transport. No independent element GLBs are asserted yet.

Manual trusted integration without APK, with asset_reuse=true, artwork_digest, serial workers and no extracted-tool benchmark, may resolve a sealed bundle before Blender provisioning. V1 accepts only the same exact clean checkout and conservative full tracked source identity. Check regular files, exact inventory, SHA256 and original source; install without overwrites, rollback partial writes. On missing/rejected package rebuild; failed cleanup/validation blocks. On hit skip Blender archive restore, install, material generation and art DAG; rerun fresh SDK preflight and all existing engine handoff, import, tests and comparison tasks. Keep original producer evidence separate from the current receipt; never fabricate current art PASS. Fresh manual publish only after successful full producer and engine validation. No APK/release/acceptance reuse.

## Alternatives
Version-only lookup or whole-artifact reuse without exact plan rejected. New Blender workflow/executor unnecessary. Cross-commit and per-element package keys are the next target, not established by this exact-checkout pilot.

## Validation
Negative tests for incomplete or duplicate outputs, producer mismatch, symlink and rollback; ordinary serial PR checks actual plan/journal/files. Run fresh trusted manual producer and same-SHA consumer, compare actual GLB/material hashes, engine metrics, evidence and elapsed/job seconds. No performance claim until real A/B; no clean-acceptance change. S01 REWORK, S02 blocked. Future: per-task complete source and environment closure, trusted material digest inputs, independent geometry/visual packages, controlled promotion.
