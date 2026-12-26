# ADR-0055 — Native prepared runtime handoff

Status: accepted for integration; CI verification pending.

The previous integration head 2938a6329da112e8b16ac913dd8a5fe803cdec22 failed the Android workflow because the retired prepared package was absent (run 46655406433, BLOCKED_ASSET). Do not rebuild or restore that package.

- Produce the current candidate library through the explicit city bake inputs; package verified GLB files with SHA-256 and exact checkout identity.
- A separate runner downloads the artifact, verifies bytes and loads actual resources in an isolated Godot project. Keep the existing preview smoke/layout/clock checks.
- No Blender installation, historical GHCR dependency, APK or production promotion in the new integration path. Legacy release/benchmark options fail closed.
- The retired placement is removed from current layout, world catalog and lab. Keep other buildings and roads. The lab accepts explicit scene injection; its empty site is intentional.
- Publish current city resolution under a separate versioned city-definition artifact type. Raw transport and proof checks use independent fixtures.
- Retain the old static compatibility plan and its pinned sources temporarily, with all legacy CLI executions and workflow jobs blocked. Historical declarations are not executable acceptance evidence.

Remaining migration: delete the original definition, generator, registry row and specialized packaging fixtures after replacing the static plan compatibility contract and its ownership/tests. No artistic acceptance or full physical deletion claimed.
