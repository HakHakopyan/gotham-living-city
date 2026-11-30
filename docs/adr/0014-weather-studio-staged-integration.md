# ADR-0014 — Изолированная интеграция Weather Studio
30.11.2026 / W-INT01 / Accepted by owner / PR #18.

Context: weather 38db0f0d is 29 commits ahead of integration 27ea10b4, standalone CI #8 passed. Direct prod merge would include unrelated unaccepted stages. A nested lab must not inflate or interfere with root Godot import and Android export.

Decision: merge research sources into feature/component-integration, retain independent lab entry point and workflow; .gdignore marks nested project for parent scanner, verify independent project import and root exclusion in CI. Keep six central lock groups unchanged because weather is not yet a production component. Enable independent weather CI on integration branch; do not activate weather in root runtime, duplicate implementation or move prod. Alternative of direct addon activation rejected until ICD and performance review.

Next: versioned surface schema extension (normal/exposure/temperature/visual zone mapping), bounded physical zones independent of mesh count and LOD, shared material adapter, independent physical cadence, spatial broadphase and measured GPU visual particles. Verify actual weather artifacts, clean repeat, central build and APK contents, then S01 old_01 integration and device profiling. No stage promotion or claim of performance before evidence. Rollback by reverting merge or isolation change if necessary.

References: PR #18, PR #14 coordination comment 7275859543, COMPONENT_BOUNDARIES, weather-studio/docs/OBJECT_SURFACE_CONTRACT.md.
